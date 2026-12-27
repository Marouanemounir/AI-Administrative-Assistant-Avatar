"""Compréhension guidée, sans LLM : quelques tournures fréquentes. Le reste part en recherche dans la fiche."""
import re
from typing import Literal

from ..connaissances import autre_demarche
from ..contrats import Motif
from ..texte import simple

STATUT = re.compile(r"\b(ou en est|etat de mon|statut|qu est ce qu il manque|il manque quoi|que manque|manque t il|mon dossier est il|est il complet|dossier complet)\b")
VEUX = r"\b(je (veux|voudrais|souhaite|dois|viens)|j aimerais|c est (un|une|pour)|pour (un|une))\b"
MOTIFS: list[tuple[Motif, str]] = [
    ("renouvellement", VEUX + r".*\brenouvel"),
    ("premiere", VEUX + r".*\b(premier|premiere)\b"),
    ("perte", r"^(c est|pour) (une perte|un vol)\b"),
]


def comprendre(texte: str) -> tuple[Literal["motif", "statut", "question"], Motif | None]:
    t = simple(texte)
    if autre_demarche(texte):  # « je veux renouveler mon permis » ne change pas le dossier de passeport
        return "question", None
    if t in ("renouvellement", "premiere demande", "perte", "vol", "perte ou vol"):
        return "motif", {"renouvellement": "renouvellement", "premiere demande": "premiere"}.get(t, "perte")
    for motif, forme in MOTIFS:
        if re.search(forme, t) and not re.search(r"\b(combien|quand|quel|quels|quelle|quelles|comment)\b", t):
            return "motif", motif
    return ("statut", None) if STATUT.search(t) else ("question", None)
