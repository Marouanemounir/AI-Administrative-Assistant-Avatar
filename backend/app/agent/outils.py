"""Outils de l'agent. L'autorisation est ici, dans le code, pas dans une consigne."""
import time

from .. import export, perception
from ..connaissances import Extrait, chercher, trouver
from ..contrats import Appel, Cible, Demande, Document
from ..dossiers import Dossier
from ..perception import image
from ..regles import LISTE, Resultat
from . import dialogue

PERMIS = {
    "analyse": {"analyser_document"},
    "precision": {"demander_precision", "demander_type"},
    "verification": {"verifier_dossier", "montrer_champ"},
    "preparation": {"preremplir_formulaire"},
    "export": {"exporter_dossier"},
    "reponse": {"chercher_procedure", "dialoguer", "chercher_par_mots"},
}


class OutilInterdit(Exception):
    pass


class Boite:
    def __init__(self, dossier: Dossier, etat: str):
        self.dossier, self.etat = dossier, etat

    def appeler(self, nom: str, **arguments):
        """Vérifie le droit, exécute, puis note l'appel sans aucune valeur personnelle."""
        if nom not in PERMIS.get(self.etat, ()):
            raise OutilInterdit(f"{nom} n'est pas permis dans l'état {self.etat}")
        debut, ok = time.perf_counter(), False
        try:
            r = getattr(self, "_" + nom)(**arguments)
            ok = True
            return r
        finally:
            self.dossier.journal.append(Appel(outil=nom, etat=self.etat, ok=ok, ms=round((time.perf_counter() - debut) * 1000)))

    def _analyser_document(self) -> Document:
        id_, im, choix = self.dossier.recues.pop(0)
        d = perception.analyser(im, id_, choix)
        f = self.dossier.fiche
        if d.type not in f.types | {"autre", "inconnu"}:  # bien reconnu, mais utile à une autre démarche
            d = d.model_copy(update={"type": "autre", "champs": []})
        d.libelle = f.libelles.get(d.type, d.libelle)
        if d.type == "autre" and d.lisible:
            d.message = f"Ce document ne fait pas partie des pièces {f.de}."
        d.suggestions = list(dict.fromkeys(t if t in f.types else "autre" for t in d.suggestions))
        self.dossier.ajouter(d, image.jpeg(im))
        return d

    def _demander_precision(self, document_id: str, lisible: bool) -> Demande:
        texte = f"Ce document ne fait pas partie des pièces {self.dossier.fiche.de}." if lisible else \
            "Cette photo est trop floue, je n'arrive pas à la lire. Pouvez-vous la reprendre ?"
        return Demande(texte=texte, expression="interrogative" if not lisible else "preoccupee", geste="expliquer", reutilisable=True,
                       cible=Cible(document_id=document_id, champ="page", bbox=(0, 0, 1, 1)))

    def _demander_type(self, document_id: str) -> Demande:
        return Demande(texte="J'ai un doute sur ce document. Pouvez-vous me dire ce que c'est ?", expression="interrogative", geste="expliquer",
                       reutilisable=True, cible=Cible(document_id=document_id, champ="page", bbox=(0, 0, 1, 1)))

    def _verifier_dossier(self) -> Resultat:
        return self.dossier.resultat()

    def _montrer_champ(self, demande: Demande | None) -> Demande:
        return demande or Demande(texte="Elles sont écrites sur cette feuille.", geste="expliquer", reutilisable=True,
                                  cible=Cible(document_id=LISTE, champ="page", bbox=(0, 0, 1, 1)))

    def _preremplir_formulaire(self) -> dict[str, str]:
        return self.dossier.brouillon()

    def _chercher_procedure(self, question: str, avant: str | None) -> list[Extrait]:
        return trouver(question, avant, demarche=self.dossier.demarche, motif=self.dossier.motif)

    def _chercher_par_mots(self, question: str) -> Extrait | None:
        return chercher(question, self.dossier.demarche, self.dossier.motif)

    def _dialoguer(self, passages: list[Extrait], question: str, historique: list[dict]) -> dialogue.Reponse:
        return dialogue.demander(passages, question, self.dossier.motif, historique, self.dossier.demarche)

    def _exporter_dossier(self) -> None:
        d = self.dossier
        if not d.valide or d.resultat().verdict != "COMPLET":
            raise OutilInterdit("export sans validation humaine")
        d.pdf = export.en_pdf(d)
