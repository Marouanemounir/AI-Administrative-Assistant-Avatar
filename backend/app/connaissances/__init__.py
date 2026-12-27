"""Recherche dans toutes les fiches officielles, par le sens (embeddings). BM25, par les mots, sert de secours et de comparaison.

Mesures et choix : docs/jalon-2-rag.md.

Une cinquantaine de passages tient en mémoire : un produit de matrices suffit, sans base vectorielle à installer.
"""
import math
import re
from collections import Counter
from functools import lru_cache
from typing import Literal

import yaml
from pydantic import BaseModel, Field

from ..contrats import Citation, Demarche, Motif
from ..regles import Source, fiche
from ..texte import simple
from ..voix import RACINE
from . import vecteurs

K1, B = 1.4, .6
SEUIL_COUVERTURE = .5  # sans LLM : part de la question, pondérée par la rareté des mots, que le passage choisi connaît
FUSION = 60  # constante habituelle de la fusion par rangs (RRF), non réglée
NOMBRE = 5  # passages envoyés à Mistral
Methode = Literal["bm25", "sens", "hybride"]
VIDES = set(simple("""a ai as au aux avec avoir ce ces cette comment d dans de des dois doit du elle en est et etre faire fait faut il ils
 j je l la le les leur lui m ma mais me mes mon n ne nous on ou par pas pour peut peux plus puis qu quand que quel quelle quelles quels qui
 quoi s sa se ses si son sont sur t te tu un une vos votre vous y c ca cela est ce marche grave sera peuvent demande""").split())
CARTE, PERMIS = "carte cnie cin identite nationale", "permis conduire conduite points"
# Par démarche : les mots des autres démarches, ses propres mots, et le sujet ajouté à une question qui n'en nomme aucun
AUTRES = {"passeport": set(f"{PERMIS} {CARTE}".split()), "cnie": set(f"{PERMIS} passeport".split()), "permis": set(f"{CARTE} passeport".split())}
PROPRES = {"passeport": {"passeport"}, "cnie": set(CARTE.split()), "permis": set(PERMIS.split())}
SUJET = {"passeport": "passeport", "cnie": "carte nationale d'identité", "permis": "permis de conduire"}
# Le permis a une fiche par motif : le motif choisi précise le sujet
SUJET_MOTIF = {("permis", "renouvellement"): "renouvellement du permis de conduire", ("permis", "perte"): "duplicata du permis de conduire perdu ou volé"}
# Dans un dossier de permis, « j'ai perdu mes points » ou « mon premier permis » n'est ni une perte ni un renouvellement
HORS_MOTIF = set("point points examen premier premiere".split())
# Une fiche « à l'étranger » ne répond qu'à une question qui parle de l'étranger
ETRANGER = set("etranger consulat consulaire ambassade mre france europe espagne belgique italie canada allemagne".split())
# Mots qui nomment une démarche. Sans eux, la question porte sur la démarche du dossier
SUJETS = set("passeport permis conduire conduite carte cnie cin identite nationale consulat points".split())


class Extrait(BaseModel):
    """Un passage de fiche, avec la page officielle d'où il vient."""
    id: str  # « démarche.passage »
    demarche: str
    titre: str
    mots: str = ""
    texte: str = Field(max_length=390)
    source: Source

    def citation(self) -> Citation:
        return Citation(titre=f"{self.demarche} : {self.titre}", texte=self.texte, source=self.source.nom, url=self.source.url, consulte_le=self.source.consulte_le)


@lru_cache(maxsize=1)
def base() -> list[Extrait]:
    f = fiche()
    fiches = [{"id": f.id, "titre": "Passeport", "source": f.source.model_dump(), "passages": [p.model_dump() for p in f.passages]}]
    for x in sorted((RACINE / "donnees/connaissances").glob("*.yaml")):
        fiches += yaml.safe_load(x.read_text(encoding="utf-8"))
    r = [Extrait(**{**p, "id": f"{x['id']}.{p['id']}"}, demarche=x["titre"], source=x["source"]) for x in fiches for p in x["passages"]]
    if len({e.id for e in r}) != len(r):
        raise ValueError("deux passages ont le même identifiant")
    return r


def mots(t: str) -> list[str]:
    """Racine approximative : assez pour « déposer / dépose » ou « documents / document »."""
    r = []
    t = re.sub(r"\boù\b", "lieu", t, flags=re.I)  # sans accent, « où » se confondrait avec « ou »
    for m in simple(t).split():
        if m in VIDES:
            continue
        for fin in ("ements", "ement", "ations", "ation", "aient", "erait", "ees", "ee", "er", "ez", "es", "e", "s"):
            if m.endswith(fin) and len(m) - len(fin) >= 4:
                m = m[: -len(fin)]
                break
        r.append(m)
    return r


def autre_demarche(question: str, demarche: Demarche = "passeport") -> bool:
    """La question porte sur une autre démarche : elle ne doit pas changer le motif du dossier."""
    m = set(simple(question).split())
    return bool(m & AUTRES[demarche]) and not m & PROPRES[demarche]


def peut_annoncer(question: str, demarche: Demarche = "passeport") -> bool:
    """La phrase peut choisir le motif du dossier."""
    return not autre_demarche(question, demarche) and not (demarche == "permis" and HORS_MOTIF & set(simple(question).split()))


def requete(question: str, avant: str | None = None, demarche: Demarche = "passeport", motif: Motif | None = None) -> str:
    """Question autonome : une suite (« et pour une perte ? ») reprend la question d'avant, sans son sujet s'il a changé."""
    nomme = lambda t: bool(set(simple(t).split()) & SUJETS)  # noqa: E731
    if avant and (simple(question).startswith("et ") or len(mots(question)) < 2):
        if nomme(question):
            avant = " ".join(m for m in avant.split() if not nomme(m))
        question = f"{avant} {question}"
    return question if nomme(question) else f"{question} {SUJET_MOTIF.get((demarche, motif), SUJET[demarche])}"


@lru_cache(maxsize=1)
def _index() -> tuple[list[Counter], float]:
    docs = [Counter(mots(f"{e.demarche} {e.titre} {e.titre} {e.mots} {e.texte}")) for e in base()]
    return docs, sum(d.total() for d in docs) / len(docs)


def _poids(m: str) -> float:
    docs, _ = _index()
    n = sum(m in d for d in docs)
    return math.log(1 + (len(docs) - n + .5) / (n + .5))


def par_mots(q: str) -> list[int]:
    """Rangs BM25, du meilleur au moins bon. Un passage sans aucun mot commun n'est pas classé."""
    docs, moy = _index()
    poids = {m: _poids(m) for m in mots(q)}
    notes = [sum(p * d[m] * (K1 + 1) / (d[m] + K1 * (1 - B + B * d.total() / moy)) for m, p in poids.items()) for d in docs]
    return sorted((i for i, n in enumerate(notes) if n > 0), key=lambda i: -notes[i])


@lru_cache(maxsize=1)
def _matrice():
    return vecteurs.encoder([f"passage: {e.demarche}, {e.titre} : {e.texte}" for e in base()])


def prechauffer():
    if vecteurs.pret():
        _matrice()


def par_sens(q: str) -> list[int]:
    return (-(_matrice() @ vecteurs.encoder([f"query: {q}"])[0])).argsort().tolist()


def trouver(question: str, avant: str | None = None, nombre: int = NOMBRE, methode: Methode = "sens", demarche: Demarche = "passeport",
            motif: Motif | None = None) -> list[Extrait]:
    """Les passages les plus proches, à donner à Mistral. Il peut n'y en avoir aucun de juste : c'est lui qui refuse."""
    q = requete(question, avant, demarche, motif)
    if methode != "bm25" and not vecteurs.pret():
        methode = "bm25"
    if methode == "hybride":
        notes = Counter()
        for rangs in (par_mots(q), par_sens(q)):
            for r, i in enumerate(rangs, 1):
                notes[i] += 1 / (FUSION + r)
        rangs = [i for i, _ in notes.most_common()]
    else:
        rangs = par_mots(q) if methode == "bm25" else par_sens(q)
    return [base()[i] for i in rangs[:nombre]]


def chercher(question: str, demarche: Demarche = "passeport", motif: Motif | None = None) -> Extrait | None:
    """Sans Mistral : un seul passage, ou rien si la question contient trop de mots qu'il ne connaît pas."""
    q = mots(question)
    # Sans LLM pour relire, on reste dans la démarche nommée : le mot « perdu » existe aussi dans la fiche du permis
    ailleurs = autre_demarche(question, demarche)
    dehors = bool(ETRANGER & set(simple(question).split()))
    rangs = [i for i in par_mots(requete(question, demarche=demarche, motif=motif))
             if base()[i].id.startswith(demarche) != ailleurs and (dehors or "etranger" not in base()[i].id)] if q else []
    if not rangs:
        return None
    # Un mot inconnu de toutes les fiches est le plus rare : « visa » ou « demain » pèsent lourd contre la réponse
    couverture = sum(_poids(m) for m in q if m in _index()[0][rangs[0]]) / sum(map(_poids, q))
    return base()[rangs[0]] if couverture >= SEUIL_COUVERTURE else None
