"""Moteur de règles déterministe : il décide seul du verdict, à partir d'une fiche relue à la main."""
import re
from datetime import date, datetime
from difflib import SequenceMatcher
from functools import lru_cache
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator

from ..contrats import Champ, Cible, Citation, Controle, Demande, Demarche, Document, Motif, Origine, Piece, TypeDocument, Verdict
from ..perception import extraire
from ..texte import compact, en_date, en_montant, simple
from ..voix import RACINE

SEUIL = .9  # sous cette confiance, une personne doit confirmer. Voir ml/evaluer.py
LISTE = "liste"  # identifiant de la feuille qui montre les pièces
DOUTE = "Je ne suis pas sûre d'avoir bien lu, ici. Pouvez-vous confirmer cette valeur ?"
ABSENT = "Je n'ai pas trouvé une information sur ce document. Pouvez-vous la compléter ?"
SIGNATURE = "Je ne vois pas bien la signature. Est-elle présente, ici ?"
SECOND = "Et voici l'autre document. Lequel est juste ?"


class PieceAttendue(BaseModel):
    id: str
    types: list[TypeDocument]
    libelle: str
    origine: Origine
    motifs: list[Motif] | None = None
    phrase: str = Field(max_length=200)


class Regle(BaseModel):
    id: str
    # Liste fermée : une fiche ne peut pas faire exécuter autre chose
    controle: Literal["present", "non_expire", "date_passee", "majeur", "mineur", "au_moins", "tarif_enfant", "moins_de_mois", "apte", "identique", "motif"]
    champs: list[str] = Field(min_length=1, max_length=2)
    valeur: float | None = None
    valeur_enfant: float | None = None  # tarif_enfant : montant suffisant avant cet âge
    avant_age: int | None = None
    motifs: list[Motif] | None = None
    origine: Origine
    libelle: str
    phrase: str = Field(max_length=200)

    @model_validator(mode="after")
    def coherence(self):
        for c in self.champs:
            type_, nom = c.split(".")
            extraire.genre(type_, nom)  # KeyError si la fiche nomme un champ inconnu
        enfant = self.controle == "tarif_enfant"
        if (self.controle == "identique" or enfant) != (len(self.champs) == 2) or (self.controle in ("au_moins", "moins_de_mois") or enfant) != (self.valeur is not None) \
                or enfant != (self.valeur_enfant is not None) or enfant != (self.avant_age is not None):
            raise ValueError(f"règle {self.id} mal écrite")
        return self


class Source(BaseModel):
    nom: str
    url: str
    consulte_le: str


class Passage(BaseModel):
    id: str
    titre: str
    mots: str = ""
    texte: str = Field(max_length=390)


class Confirmation(BaseModel):
    texte: str
    motifs: list[Motif] | None = None


class Consigne(BaseModel):
    """Mots propres à la démarche dans la consigne du LLM."""
    dossier: str
    autres: str
    annonce: str
    jamais: str
    sujet: str


class Fiche(BaseModel):
    id: Demarche
    titre: str
    nom: str  # « dossier de passeport »
    de: str  # « du passeport »
    demande: str  # titre du PDF
    accueil: str
    question_motif: str
    rappel_motif: str
    phrase_complet: str
    titre_brouillon: str
    consigne: Consigne
    source: Source
    sources: dict[Motif, Source] = {}
    motifs: dict[Motif, str]
    libelles: dict[TypeDocument, str] = {}  # nom d'un document dans cette démarche, quand il change
    pieces: list[PieceAttendue]
    regles: list[Regle]
    brouillon: dict[str, list[str]]
    a_confirmer: list[str | Confirmation]
    passages: list[Passage] = []

    @model_validator(mode="after")
    def coherence(self):
        for c in (c for cs in self.brouillon.values() for c in cs):
            extraire.genre(*c.split("."))  # KeyError si la fiche nomme un champ inconnu
        for x in [*self.pieces, *self.regles, *(c for c in self.a_confirmer if isinstance(c, Confirmation))]:
            if not set(x.motifs or []) <= set(self.motifs):
                raise ValueError(f"fiche {self.id} : motif inconnu")
        return self

    @property
    def types(self) -> set[str]:
        """Documents utiles à cette démarche. Les autres sont signalés hors sujet."""
        return {t for p in self.pieces for t in p.types}

    def confirmations(self, motif: Motif | None) -> list[str]:
        return [c if isinstance(c, str) else c.texte for c in self.a_confirmer if isinstance(c, str) or _applique(c.motifs, motif)]

    def source_de(self, motif: Motif | None) -> Source:
        return self.sources.get(motif, self.source)

    def citation(self, titre: str, texte: str, motif: Motif | None = None) -> Citation:
        s = self.source_de(motif)
        return Citation(titre=titre, texte=texte, source=s.nom, url=s.url, consulte_le=s.consulte_le)


class Resultat(BaseModel):
    verdict: Verdict | None
    pieces: list[Piece]
    controles: list[Controle]


@lru_cache
def fiche(id_: Demarche = "passeport") -> Fiche:
    return Fiche(**yaml.safe_load((RACINE / f"donnees/procedures/{id_}.yaml").read_text(encoding="utf-8")))


def aujourd_hui() -> date:
    return datetime.now().date()


def _applique(motifs: list | None, motif: str | None) -> bool:
    return motifs is None or motif in motifs


def _place(i: int, n: int):
    """Ligne i de la feuille « liste ». Le site dessine la feuille avec ces mêmes positions."""
    pas = min(.155, .775 / n)  # six lignes tiennent aussi sur la feuille
    return (.05, .2 + i * pas, .95, .2 + i * pas + pas - .03)


def _age(d: date) -> int:
    j = aujourd_hui()
    return j.year - d.year - ((j.month, j.day) < (d.month, d.day))


def _controler(r: Regle, valeurs: list[Champ], motif: Motif | None) -> str:
    if any(c.valeur is None or c.confiance < SEUIL for c in valeurs):
        return "incertain"
    v = [c.valeur for c in valeurs]
    if r.controle == "identique":
        a, b = map(compact, v)
        if a == b:
            return "ok"
        # Presque pareil : faute de lecture possible, sauf si une personne a déjà relu les deux
        proche = SequenceMatcher(None, a, b).ratio() >= .8 and not all(c.corrige for c in valeurs)
        return "incertain" if proche else "echec"
    if r.controle == "present":
        return "ok" if v[0] else "echec"
    if r.controle == "motif":
        return "ok" if extraire.motif(v[0]) == motif else "echec"
    if r.controle == "au_moins":
        m = en_montant(v[0])
        return "incertain" if m is None else "ok" if m >= r.valeur else "echec"
    if r.controle == "tarif_enfant":
        m, d = en_montant(v[0]), en_date(v[1])
        if m is None or d is None:
            return "incertain"
        return "ok" if m >= (r.valeur_enfant if _age(d) < r.avant_age else r.valeur) else "echec"
    if r.controle == "apte":
        t = simple(v[0])
        return "echec" if re.search(r"\b(inapte|non apte|pas apte)\b", t) else "ok" if re.match(r"apte\b", t) else "incertain"
    d, j = en_date(v[0]), aujourd_hui()
    if d is None:
        return "incertain"
    if r.controle == "non_expire":
        return "ok" if d >= j else "echec"
    if r.controle == "moins_de_mois":  # du 15 septembre au 15 décembre compris
        mois = (j.year - d.year) * 12 + j.month - d.month
        return "ok" if d <= j and (mois, j.day) <= (r.valeur, d.day) else "echec"
    if r.controle == "date_passee":
        return "ok" if d <= j else "echec"
    if d > j:  # une naissance dans le futur est une erreur de lecture ou de saisie, pas un enfant
        return "incertain"
    return "ok" if (_age(d) >= 18) == (r.controle == "majeur") else "echec"


def _montrer(texte: str, doc: Document, c: Champ | None, expression="preoccupee") -> Demande:
    if c and c.bbox:
        return Demande(texte=texte, expression=expression, geste="pointer", reutilisable=True,
                       cible=Cible(document_id=doc.id, champ=c.nom, bbox=c.bbox))
    return Demande(texte=texte, expression=expression, geste="expliquer", reutilisable=True,
                   cible=Cible(document_id=doc.id, champ="page", bbox=(0, 0, 1, 1)))


def _confirmer(doc: Document, c: Champ) -> Demande:
    texte = SIGNATURE if c.nom == "signature" else ABSENT if c.valeur is None else DOUTE
    return _montrer(texte, doc, c, "interrogative")


def retenus(f: Fiche, motif: Motif | None, documents: list[Document]) -> list[Document]:
    """Un document par pièce attendue : le dernier déposé. Un passeport valable déposé après une carte expirée la remplace."""
    r = []
    for a in f.pieces:
        if _applique(a.motifs, motif):
            r += [d for d in documents if d.lisible and d.type in a.types][-1:]
    return r


def evaluer(f: Fiche, motif: Motif | None, documents: list[Document]) -> Resultat:
    """Le dernier document lisible de chaque pièce compte."""
    par_type = {d.type: d for d in retenus(f, motif, documents)}
    attendues = [a for a in f.pieces if _applique(a.motifs, motif)]
    pieces: list[Piece] = []
    for a in attendues:
        d = next((par_type[t] for t in a.types if t in par_type), None)
        p = Piece(id=a.id, libelle=a.libelle, origine=a.origine, etat="ok" if d else "manquante", document_id=d and d.id, bbox=_place(len(pieces), len(attendues)))
        if not d:
            p.problemes = ["Pièce manquante"]
            p.demandes = [Demande(texte=a.phrase, expression="preoccupee", geste="pointer", reutilisable=True,
                                  cible=Cible(document_id=LISTE, champ=a.id, bbox=p.bbox))]
        pieces.append(p)

    controles, demandes_faites = [], set()
    for r in f.regles:
        if not _applique(r.motifs, motif):
            continue
        docs = [par_type.get(c.split(".")[0]) for c in r.champs]
        if not all(docs) or r.controle == "motif" and motif is None:
            controles.append(Controle(id=r.id, libelle=r.libelle, origine=r.origine, etat="non_evalue"))
            continue
        champs = [next(x for x in d.champs if x.nom == c.split(".")[1]) for d, c in zip(docs, r.champs)]
        etat = _controler(r, champs, motif)
        controles.append(Controle(id=r.id, libelle=r.libelle, origine=r.origine, etat=etat, champs=[c.id for c in champs]))
        # Le problème s'affiche sur la pièce du dernier document cité (le formulaire plutôt que la carte)
        p = next((p for p in reversed(pieces) if p.document_id in {d.id for d in docs}), None) if etat != "ok" else None
        if p is None:
            continue
        if etat == "echec":
            p.etat = "a_corriger"
            p.problemes.append(f"Condition non remplie : {r.libelle[0].lower()}{r.libelle[1:]}")
            p.demandes.append(_montrer(r.phrase, docs[0], champs[0]))
            if r.controle == "identique":
                p.demandes.append(_montrer(SECOND, docs[1], champs[1], "interrogative"))
        else:
            if p.etat == "ok":
                p.etat = "a_verifier"
            p.problemes.append(f"À confirmer : {r.libelle[0].lower()}{r.libelle[1:]}")
            i = min(range(len(champs)), key=lambda k: champs[k].confiance)
            if champs[i].id not in demandes_faites:
                demandes_faites.add(champs[i].id)
                p.demandes.append(_confirmer(docs[i], champs[i]))

    # Un champ douteux que personne ne contrôle finirait quand même dans le formulaire prérempli
    for p in pieces:
        d = next((d for d in documents if d.id == p.document_id), None)
        for c in d.champs if d else []:
            if (c.valeur is None or c.confiance < SEUIL) and c.id not in demandes_faites:
                p.etat = "a_verifier" if p.etat == "ok" else p.etat
                p.problemes.append(f"À confirmer : {c.libelle[0].lower()}{c.libelle[1:]}")
                p.demandes.append(_confirmer(d, c))

    etats = {p.etat for p in pieces} | {{"echec": "a_corriger", "incertain": "a_verifier"}.get(c.etat, "ok") for c in controles}
    verdict: Verdict | None = None
    if motif is not None:
        # Tant qu'un document n'est pas identifié, on ne peut pas dire qu'une pièce manque ni que tout est là
        inconnu = any(d.type == "inconnu" for d in documents)
        if "a_corriger" in etats or "manquante" in etats and not inconnu:
            verdict = "INCOMPLET"
        elif inconnu or "a_verifier" in etats or any(c.etat != "ok" and not _facultatif(c, f, attendues, par_type) for c in controles):
            verdict = "À VÉRIFIER"
        else:
            verdict = "COMPLET"
    return Resultat(verdict=verdict, pieces=pieces, controles=controles)


def _facultatif(c: Controle, f: Fiche, attendues: list[PieceAttendue], par_type: dict) -> bool:
    """R11 compare l'ancien passeport : sans objet si une déclaration de perte le remplace. De même pour la carte et le passeport du permis."""
    r = next(r for r in f.regles if r.id == c.id)
    absents = {x.split(".")[0] for x in r.champs} - set(par_type)
    return c.etat == "non_evalue" and bool(absents) and all(any(t in a.types and any(u in par_type for u in a.types) for a in attendues) for t in absents)
