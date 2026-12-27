"""Modèles PP-OCRv6 de PaddleOCR, exécutés en local par RapidOCR (ONNX, CPU)."""
from dataclasses import dataclass
from functools import lru_cache
from statistics import median
from threading import Lock

import numpy as np
from PIL import Image

from ..texte import compact

_verrou = Lock()


@dataclass
class Ligne:
    texte: str
    score: float
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def h(self):
        return self.y2 - self.y1


@lru_cache(maxsize=1)
def _moteur():
    from rapidocr import RapidOCR
    return RapidOCR(params={"Global.log_level": "error"})


def prechauffer():
    """Charge les modèles au démarrage : le premier document est lu aussi vite que les autres."""
    lire(Image.new("RGB", (640, 480), "white"))


def lire(im: Image.Image) -> list[Ligne]:
    """Lignes de haut en bas, en pixels, sans les morceaux du filigrane « SPÉCIMEN »."""
    with _verrou:
        r = _moteur()(np.asarray(im)[:, :, ::-1])
    if r.boxes is None:
        return []
    lignes = [Ligne(t.replace("：", ":"), float(s), *map(float, (*b.min(0), *b.max(0)))) for b, t, s in zip(r.boxes, r.txts, r.scores)]
    h = median(x.h for x in lignes)
    lignes = [x for x in lignes if not _filigrane(x, h)]
    return sorted(lignes, key=lambda x: (x.y1, x.x1))


def _filigrane(x: Ligne, h: float) -> bool:
    """Le filigrane est en biais : sa boîte est très haute. Il est parfois mal lu (« CIMI »), donc la hauteur compte autant que le texte."""
    t = compact(x.texte)
    return t == "specimen" or x.h > 1.6 * h and t in "specimen" or x.h > 3 * h and len(t) <= 9
