"""Compréhension guidée, sans LLM : quelques tournures fréquentes. Le reste part en recherche dans la fiche."""
import re
from typing import Literal

from ..connaissances import peut_annoncer
from ..contrats import Demarche, Motif
from ..texte import simple

STATUT = re.compile(r"\b(ou en est|etat de mon|statut|qu est ce qu il manque|il manque quoi|que manque|manque t il|mon dossier est il|est il complet|dossier complet)\b")
VEUX = r"\b(je (veux|voudrais|souhaite|dois|viens)|j aimerais|c est (un|une|pour)|pour (un|une))\b"
MOTIFS: list[tuple[Motif, str]] = [
    ("renouvellement", VEUX + r".*\brenouvel"),
    ("premiere", VEUX + r".*\b(premier|premiere)\b"),
    ("perte", r"^(c est|pour) (une perte|un vol)\b"),
]


# CNIE : pour qui est la carte
ENFANT = re.compile(r"\b(c est|pour) (mon|ma|notre|un|une) (petit |petite |jeune )?(fils|fille|enfant|bebe|garcon|mineur|mineure)\b")
QUESTION = re.compile(r"\b(combien|quand|quel|quels|quelle|quelles|comment|quoi|ou|faut|peut|peux|dois|est ce)\b")


def _pour_qui(t: str, texte: str) -> Motif | None:
    if t in ("majeur", "majeure", "personne majeure", "adulte", "un adulte", "pour moi", "c est pour moi"):
        return "majeur"
    if t in ("mineur", "mineure", "enfant", "enfant mineur", "un enfant mineur"):
        return "mineur"
    return "mineur" if ENFANT.search(t) and "?" not in texte and not QUESTION.search(t) else None


def comprendre(texte: str, demarche: Demarche = "passeport") -> tuple[Literal["motif", "statut", "question"], Motif | None]:
    t = simple(texte)
    if not peut_annoncer(texte, demarche):  # « je veux renouveler mon permis » ne change pas le dossier de passeport
        return "question", None
    if demarche == "cnie":
        if motif := _pour_qui(t, texte):
            return "motif", motif
        return ("statut", None) if STATUT.search(t) else ("question", None)
    if demarche == "permis" and t in ("permis abime", "permis expire", "permis abime ou expire", "permis perdu", "permis vole", "permis perdu ou vole"):
        return "motif", "renouvellement" if "abime" in t or "expire" in t else "perte"
    if t in ("renouvellement", "premiere demande", "perte", "vol", "perte ou vol"):
        return "motif", {"renouvellement": "renouvellement", "premiere demande": "premiere"}.get(t, "perte")
    for motif, forme in MOTIFS:
        if re.search(forme, t) and not re.search(r"\b(combien|quand|quel|quels|quelle|quelles|comment)\b", t):
            return "motif", motif
    return ("statut", None) if STATUT.search(t) else ("question", None)
