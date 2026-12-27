"""Compréhension guidée, sans LLM : quelques tournures fréquentes. Le reste part en recherche dans la fiche."""
import re
from typing import Literal

from ..connaissances import peut_annoncer
from ..contrats import Demarche, Motif, TypeDocument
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


# Réponses dites à voix haute à « Est-ce une première demande, un renouvellement, ou une perte ? »
PERDU = r"\b(perdu|perdue|perte|vol|vole|volee|egare|egaree)\b"
REPONSES: dict[Demarche, dict[Motif, str]] = {
    "passeport": {"renouvellement": r"\b(renouvel\w*|expire|perime)\b", "premiere": r"\b(premier|premiere)\b", "perte": PERDU},
    "permis": {"renouvellement": r"\b(renouvel\w*|expire|perime|abime)\b", "perte": PERDU},
    "cnie": {"majeur": r"\b(majeur|majeure|adulte|moi)\b", "mineur": r"\b(mineur|mineure|enfant|bebe|fils|fille)\b"},
}


def _reponse(texte: str) -> str | None:
    """Une phrase courte qui affirme quelque chose. Une question ou une négation n'est pas une réponse."""
    t = simple(texte)
    return None if "?" in texte or len(t.split()) > 10 or QUESTION.search(t) or re.search(r"\b(pas|ni|ne|non)\b", t) else t


def repondre_motif(texte: str, demarche: Demarche) -> Motif | None:
    """Seulement quand aucun motif n'est choisi : une réponse courte et sans ambiguïté. Le reste suit le chemin normal."""
    t = _reponse(texte)
    if t is None or not peut_annoncer(texte, demarche):
        return None
    trouves = [m for m, forme in REPONSES[demarche].items() if re.search(forme, t)]
    return trouves[0] if len(trouves) == 1 else None


# Réponses à « Pouvez-vous me dire ce que c'est ? », de la plus précise à la plus générale : « la déclaration de perte du passeport » n'est pas un passeport
TYPES: list[tuple[TypeDocument, str]] = [
    ("declaration_perte", r"\bdeclaration\b"), ("certificat_medical", r"\b(certificat|visite) medicale?\b"),
    ("certificat_residence", r"\b(certificat|attestation|justificatif) de (residence|domicile)\b"), ("acte_naissance", r"\b(acte|extrait) (d acte )?de naissance\b"),
    ("formulaire", r"\b(formulaire|demande)\b"), ("timbre", r"\b(timbre|recu)\b"), ("photo_identite", r"\b(photo|photos)\b"),
    ("cnie", r"\b(cnie|cin|carte (nationale )?d identite|carte nationale)\b"), ("permis", r"\bpermis\b"), ("passeport", r"\bpasseport\b"),
]


def repondre_type(texte: str, types: set[str]) -> TypeDocument | None:
    """Le document nommé par la personne, s'il est utile à cette démarche."""
    t = _reponse(texte)
    if t is None or re.search(r"\b(perdu|vole|manque|veux|voudrais)\b", t) or re.search(r"\bou\b", t):
        return None
    trouve = next((k for k, forme in TYPES if re.search(forme, t)), None)
    return trouve if trouve in types else None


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
