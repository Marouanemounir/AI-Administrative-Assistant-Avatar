"""Dossiers gardés en mémoire vive seulement : rien sur le disque, tout disparaît après une heure d'inactivité."""
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from threading import Lock, RLock

from PIL import Image

from .contrats import Appel, Champ, Demarche, Document, DossierVue, Motif
from .perception import CHOIX, extraire
from .regles import Fiche, Resultat, evaluer, fiche

DUREE = 3600
MAX_DOSSIERS = 30
MAX_DOCUMENTS = 12


class Trop(Exception):
    """Une limite est atteinte. Le message est montré à l'utilisateur."""


@dataclass
class Dossier:
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    demarche: Demarche = "passeport"
    version: int = 1
    motif: Motif | None = None
    etape: str = "accueil"
    documents: list[Document] = field(default_factory=list)
    images: dict[str, bytes] = field(default_factory=dict)
    # Images à analyser, avec le type si une personne l'a donné. Elles ne passent pas par l'état du graphe, qui est gardé à chaque étape
    recues: list[tuple[str, Image.Image, str | None]] = field(default_factory=list)
    version_validee: int | None = None
    pdf: bytes | None = None
    journal: list[Appel] = field(default_factory=list)
    vu: float = field(default_factory=time.monotonic)
    verrou: RLock = field(default_factory=RLock)

    @property
    def fiche(self) -> Fiche:
        return fiche(self.demarche)

    @property
    def valide(self) -> bool:
        return self.version_validee == self.version

    def change(self):
        """Toute modification annule la validation humaine : elle portait sur l'ancienne version."""
        self.version += 1
        self.version_validee = self.pdf = None

    def ajouter(self, d: Document, octets: bytes):
        """Une nouvelle pièce remplace l'ancienne du même type. Un document non reconnu ne remplace rien."""
        self.documents = [x for x in self.documents if x.id != d.id and (d.type in ("autre", "inconnu") or x.type != d.type)] + [d]
        self.images[d.id] = octets
        self.images = {x.id: self.images[x.id] for x in self.documents}
        self.change()

    def oublier_rates(self):
        """Les photos ratées de l'envoi précédent n'ont plus d'intérêt quand un nouvel envoi arrive."""
        self.documents = [x for x in self.documents if x.type != "autre"]
        self.images = {x.id: self.images[x.id] for x in self.documents}

    @contextmanager
    def en_main(self):
        """Une action à la fois par dossier. Une action qui attendait pendant une suppression s'arrête."""
        with self.verrou:
            if self.id not in RESERVE.tous:
                raise Trop("Ce dossier vient d'être supprimé.")
            yield

    def champ(self, id_: str) -> tuple[Document, Champ] | None:
        return next(((d, c) for d in self.documents for c in d.champs if c.id == id_), None)

    def resultat(self) -> Resultat:
        return evaluer(self.fiche, self.motif, self.documents)

    def valeurs_personnelles(self) -> list[str]:
        """Tout ce qui a été lu ou saisi et peut désigner une personne : à masquer avant un envoi au LLM."""
        return [v for d in self.documents for c in d.champs if c.nom not in ("motif", "signature", "montant") for v in (c.valeur, c.valeur_lue) if v]

    def brouillon(self) -> dict[str, str]:
        """Formulaire prérempli avec les champs que la fiche nomme, dans son ordre."""
        lus = {f"{d.type}.{c.nom}": c.valeur for d in self.documents if d.type in self._utiles() for c in d.champs if c.valeur}
        lignes = {"Démarche": self.fiche.titre, "Motif": self.fiche.motifs.get(self.motif, "")}
        lignes |= {k: next((lus[c] for c in cs if c in lus), "") for k, cs in self.fiche.brouillon.items()}
        return {k: v for k, v in lignes.items() if v}

    def _utiles(self) -> set[str]:
        """Une pièce déposée pour un autre motif (carte d'un parent, puis « personne majeure ») ne remplit rien."""
        return {t for p in self.fiche.pieces if p.motifs is None or self.motif in p.motifs for t in p.types}

    def confirmations(self) -> list[str]:
        """Ce que la machine ne peut pas garantir : la personne qui valide le confirme point par point."""
        r = self.fiche.confirmations(self.motif)
        n = sum(c.corrige for d in self.documents for c in d.champs)
        if n:
            r.append(f"J'ai comparé {'la valeur saisie' if n == 1 else f'les {n} valeurs saisies'} à la main avec le document.")
        n = sum(d.choisi and d.type != "autre" for d in self.documents)
        if n:
            r.append(f"J'ai vérifié {'le type du document que' if n == 1 else f'le type des {n} documents que'} j'ai choisi moi-même.")
        return r

    def vue(self) -> DossierVue:
        r, f = self.resultat(), self.fiche
        return DossierVue(id=self.id, version=self.version, demarche=f.id, titre=f.titre, nom=f.nom, motif=self.motif, motifs=f.motifs, types={k: v for k, v in CHOIX.items() if k in f.types or k == "autre"}, etape=self.etape, verdict=r.verdict,
                          pieces=r.pieces,
                          documents=[d.model_copy(update={"image_url": f"/api/dossiers/{self.id}/documents/{d.id}/image"}) for d in self.documents],
                          controles=r.controles, brouillon=self.brouillon(), titre_brouillon=f.titre_brouillon,
                          confirmations=self.confirmations(), valide=self.valide, expire_dans_min=round((self.vu + DUREE - time.monotonic()) / 60),
                          source=f.citation(f.titre, ""), journal=self.journal[-40:])


def corrigeable(d: Document, c: Champ, seuil: float) -> bool:
    """Une signature clairement absente ne se corrige pas au clavier : il faut un formulaire signé."""
    return extraire.genre(d.type, c.nom) != "signature" or c.corrige or c.valeur is None or c.confiance < seuil


class Reserve:
    def __init__(self):
        self.tous: dict[str, Dossier] = {}
        self.verrou = Lock()
        self.a_la_suppression = lambda id_: None

    def creer(self, demarche: Demarche = "passeport") -> Dossier:
        self.purger()
        with self.verrou:
            if len(self.tous) >= MAX_DOSSIERS:
                raise Trop("Trop de dossiers ouverts. Supprimez un dossier ou réessayez plus tard.")
            d = Dossier(demarche=demarche)
            self.tous[d.id] = d
            return d

    def lire(self, id_: str) -> Dossier | None:
        d = self.tous.get(id_)
        if d and time.monotonic() - d.vu > DUREE:
            self.supprimer(id_)
            return None
        if d:
            d.vu = time.monotonic()
        return d

    def supprimer(self, id_: str):
        with self.verrou:
            d = self.tous.pop(id_, None)
        if d:
            with d.verrou:
                d.documents, d.images, d.recues, d.pdf = [], {}, [], None
                self.a_la_suppression(id_)

    def purger(self):
        for id_, d in list(self.tous.items()):
            if time.monotonic() - d.vu > DUREE:
                self.supprimer(id_)


RESERVE = Reserve()
