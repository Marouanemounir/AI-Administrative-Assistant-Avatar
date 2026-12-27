"""Type du document par son titre. Sert de secours quand les fichiers du modèle entraîné (modele.py) sont absents."""
from difflib import SequenceMatcher

import numpy as np
from PIL import Image

from ..texte import compact
from .ocr import Ligne

SEUIL_TYPE = .6
TITRES = {
    "formulaire": ["formulairededemandedepasseport", "formulairededemande", "demandederenouvellementouduplicata"],
    "cnie": ["cartenationaledidentite", "cartenationaledidentiteelectronique"],
    "timbre": ["timbreelectronique", "timbrefiscal", "recudepaiement"],
    "declaration_perte": ["declarationdeperteoudevol", "declarationdeperte", "declarationdevol"],
    "passeport": ["passeport", "passeportbiometrique"],
    "acte_naissance": ["extraitdactedenaissance", "actedenaissance"],
    "permis": ["permisdeconduire"],
    "certificat_medical": ["certificatmedical", "certificatmedicaldaptitude"],
    "certificat_residence": ["certificatderesidence", "attestationderesidence"],
}


def classer(lignes: list[Ligne], im: Image.Image) -> tuple[str, float]:
    if sum(len(compact(x.texte)) for x in lignes) < 12:
        return ("photo_identite", .8) if _portrait(im) else ("autre", 0)
    haut = min(x.y1 for x in lignes) + .35 * im.height
    lignes = [x for x in lignes if x.y1 <= haut]  # avant de comparer les tailles : une signature en bas est plus haute que le titre
    grand = max(x.h for x in lignes)
    meilleur = ("autre", 0.0)
    for x in lignes:
        if x.h < .7 * grand:
            continue
        for type_, titres in TITRES.items():
            r = max(SequenceMatcher(None, compact(x.texte), t).ratio() for t in titres) * x.score
            if r > max(.85, meilleur[1]):
                meilleur = (type_, r)
    return meilleur


def _portrait(im: Image.Image) -> bool:
    """Proportions 35 x 45 et fond clair uni en haut. Ne prouve pas la présence d'un visage."""
    if not .7 <= im.width / im.height <= .86:
        return False
    a = np.asarray(im.convert("L"), dtype=float)
    h, l = a.shape
    coins = [a[: h // 8, : l // 6], a[: h // 8, -l // 6:]]
    return all(c.mean() > 160 and c.std() < 25 for c in coins)
