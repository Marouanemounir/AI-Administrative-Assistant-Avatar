"""Champs par libellé et position. Référence simple, et secours si le modèle entraîné (champs.py) est absent."""
import re
from difflib import SequenceMatcher

import cv2
import numpy as np
from PIL import Image

from ..contrats import Champ
from ..texte import compact, en_date, en_montant
from .ocr import Ligne

NOM = ("Nom", "texte", ["nom", "nomdefamille"])
PRENOM = ("Prénom", "texte", ["prenom", "prenoms"])
NAISSANCE = ("Date de naissance", "date", ["datedenaissance", "neele", "nele"])
CHAMPS: dict[str, dict[str, tuple[str, str, list[str]]]] = {
    "cnie": {"nom": NOM, "prenom": PRENOM, "date_naissance": NAISSANCE,
             "numero": ("Numéro de la carte", "numero", ["ncnie", "numerodelacarte", "numerocnie"]),
             "date_expiration": ("Valable jusqu'au", "date", ["valablejusquau", "datedexpiration", "expirele"])},
    "formulaire": {"nom": NOM, "prenom": PRENOM, "date_naissance": NAISSANCE,
                   "numero_cnie": ("Numéro de la carte", "numero", ["ncnie", "numerodelacartedidentite", "numerocnie"]),
                   "motif": ("Motif", "motif", ["motifdelademande", "motif"]),
                   "date_signature": ("Date de signature", "date", ["faitle", "datedesignature"]),
                   "signature": ("Signature", "signature", ["signaturedudemandeur", "signature"])},
    "timbre": {"montant": ("Montant", "montant", ["montant", "montantpaye"]),
               "reference": ("Référence", "libre", ["reference", "referencedutimbre"]),
               "date_paiement": ("Date de paiement", "date", ["payele", "datedepaiement"])},
    "passeport": {"numero": ("Numéro du passeport", "numero", ["ndupasseport", "numerodupasseport"]), "nom": NOM, "prenom": PRENOM,
                  "date_expiration": ("Date d'expiration", "date", ["datedexpiration", "expirele"])},
    "declaration_perte": {"nom": NOM, "prenom": PRENOM,
                          "numero_passeport": ("Numéro du document perdu", "numero", ["ndupasseport", "numerodupasseport", "ndupermis", "numerodupermis"]),
                          "date_declaration": ("Date de déclaration", "date", ["declarele", "datededeclaration"])},
    # LayoutLMv3 n'a pas appris les types qui suivent : seuls les libellés les lisent
    "acte_naissance": {"nom": NOM, "prenom": PRENOM, "date_naissance": NAISSANCE,
                       "lieu_naissance": ("Lieu de naissance", "texte", ["lieudenaissance", "neea", "nea"]),
                       "numero_acte": ("Numéro de l'acte", "libre", ["ndelacte", "numerodelacte"])},
    "certificat_residence": {"nom": NOM, "prenom": PRENOM, "adresse": ("Adresse", "libre", ["adresse", "demeurantau"]),
                             "date_delivrance": ("Date de délivrance", "date", ["delivrele", "datededelivrance"])},
    "certificat_medical": {"nom": NOM, "prenom": PRENOM, "aptitude": ("Aptitude", "texte", ["aptitude", "conclusion"]),
                           "date_delivrance": ("Date de délivrance", "date", ["delivrele", "datededelivrance"])},
    "permis": {"numero": ("Numéro du permis", "numero", ["ndupermis", "numerodupermis"]), "nom": NOM, "prenom": PRENOM, "date_naissance": NAISSANCE},
}
MOTIFS = {"premiere": "premieredemande", "renouvellement": "renouvellement", "perte": "perteouvol"}
SIGNE, VIDE = .015, .003  # part de pixels d'encre : au-dessus signé, au-dessous vide, entre les deux on ne sait pas


def motif(v: str) -> str | None:
    c = compact(v)
    return next((k for k, t in MOTIFS.items() if c and SequenceMatcher(None, c, t).ratio() > .85), None)


def valide(genre: str, v: str) -> bool:
    return {"date": lambda: en_date(v) is not None, "montant": lambda: en_montant(v) is not None, "motif": lambda: motif(v) is not None,
            "numero": lambda: bool(re.fullmatch(r"[A-Z]{1,2}\d{5,7}", v)), "signature": lambda: v in ("oui", ""),
            "texte": lambda: len(compact(v)) >= 2 and not re.search(r"\d", v), "libre": lambda: len(v) >= 2}[genre]()


def genre(type_: str, nom: str) -> str:
    return CHAMPS[type_][nom][1]


def extraire(type_: str, lignes: list[Ligne], im: Image.Image, doc: str) -> list[Champ]:
    modele = CHAMPS.get(type_, {})
    tous = [t for _, _, ts in modele.values() for t in ts]
    # Chaque ligne : (libellé reconnu, valeur sur la même ligne, début de la valeur)
    lues = [_couper(x, tous) for x in lignes]
    libres = [x for x, (lib, _, _) in zip(lignes, lues) if lib is None]
    champs = []
    for nom, (libelle, g, titres) in modele.items():
        c = Champ(id=f"{doc}.{nom}", nom=nom, libelle=libelle)
        trouve = next(((x, v, d) for x, (lib, v, d) in zip(lignes, lues) if lib in titres), None)
        if trouve:
            x, v, debut = trouve
            if g == "signature":
                c.valeur, c.confiance, zone = _signature(x, im)
                c.bbox = proportion(zone, im.width, im.height)
            else:
                boite, score = (x.x1 + debut * (x.x2 - x.x1), x.y1, x.x2, x.y2), x.score
                if not v and (y := _voisine(x, libres)):
                    v, boite, score = y.texte, (y.x1, y.y1, y.x2, y.y2), y.score
                if v:
                    c.valeur = v.strip()
                    c.confiance = round(score if valide(g, c.valeur) else score * .5, 3)
                c.bbox = proportion(boite if v else (x.x1, x.y1, x.x2, x.y2), im.width, im.height)
        champs.append(c)
    return champs


def _couper(x: Ligne, tous: list[str]) -> tuple[str | None, str, float]:
    avant, deux_points, apres = x.texte.partition(":")
    c = compact(avant)
    proche = max(tous, key=lambda t: SequenceMatcher(None, c, t).ratio(), default="")
    if c and (c == proche or len(c) > 5 and SequenceMatcher(None, c, proche).ratio() >= .9):
        return proche, apres.strip(), (len(avant) + 1) / max(1, len(x.texte)) if deux_points else 0
    return None, "", 0


def _voisine(x: Ligne, libres: list[Ligne]) -> Ligne | None:
    """Valeur juste dessous, sinon à droite sur la même ligne."""
    dessous = [y for y in libres if 0 <= y.y1 - x.y1 and y.y1 - x.y2 < 1.3 * x.h and y.y1 > x.y1 + .5 * x.h and abs(y.x1 - x.x1) < 2 * x.h]
    droite = [y for y in libres if y.x1 >= x.x2 - 5 and abs((y.y1 + y.y2) - (x.y1 + x.y2)) < x.h and y.x1 - x.x2 < 12 * x.h]
    return min(dessous, key=lambda y: y.y1, default=None) or min(droite, key=lambda y: y.x1, default=None)


def _signature(x: Ligne, im: Image.Image) -> tuple[str | None, float, tuple[float, float, float, float]]:
    """Cherche de l'encre sous le libellé. Dit seulement s'il y a un tracé, pas à qui il appartient."""
    zone = (x.x1, x.y2 + .2 * x.h, min(im.width, x.x1 + 15.5 * x.h), min(im.height, x.y2 + 5 * x.h))
    # On évite le cadre de la case
    dedans = (zone[0] + .9 * x.h, zone[1] + .7 * x.h, zone[2] - .9 * x.h, zone[3] - 1.1 * x.h)
    if dedans[3] - dedans[1] < x.h:
        return None, 0, (x.x1, x.y1, x.x2, x.y2)
    a = np.asarray(im.convert("L").crop(tuple(map(int, dedans))), dtype=float)
    encre = (a < np.median(a) - 55).astype(np.uint8)
    # Un trait qui touche le bord peut être le cadre, le bord de la feuille ou la table : il ne prouve pas une signature
    n, zones, stats, _ = cv2.connectedComponentsWithStats(encre, connectivity=8)
    bords = set(zones[0]) | set(zones[-1]) | set(zones[:, 0]) | set(zones[:, -1])
    sure = sum(int(stats[i, cv2.CC_STAT_AREA]) for i in range(1, n) if i not in bords) / encre.size
    if sure >= SIGNE:
        return "oui", .95, zone
    return ("", .95, zone) if encre.mean() <= VIDE else (None, .5, zone)


def proportion(b, largeur: float, hauteur: float):
    x1, y1, x2, y2 = b
    m = .15 * (y2 - y1)
    return (max(0, (x1 - m) / largeur), max(0, (y1 - m) / hauteur), min(1, (x2 + m) / largeur), min(1, (y2 + m) / hauteur))
