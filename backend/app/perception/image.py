"""Ouverture prudente des fichiers reçus et mesure de netteté."""
import io

import cv2
import numpy as np
from PIL import Image, ImageOps

COTE_MAX = 1800
PIXELS_MAX = 40_000_000
# Mesuré le 26/12/2026 : spécimen flou 3, images correctes 21 et plus
SEUIL_NETTETE = 12


class ImageRefusee(Exception):
    """Le message est montré à l'utilisateur."""


def ouvrir(octets: bytes) -> Image.Image:
    """Le type vient du contenu, jamais du nom du fichier. Les métadonnées (GPS, appareil) sont perdues."""
    try:
        im = Image.open(io.BytesIO(octets), formats=("JPEG", "PNG"))
        if im.width * im.height > PIXELS_MAX:
            raise ImageRefusee("Image trop grande. Maximum : 40 millions de pixels.")
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im)
        im = im.convert("RGB")
    except ImageRefusee:
        raise
    except Exception:
        raise ImageRefusee("Fichier illisible. Utilisez une image JPG ou PNG.") from None
    if min(im.size) < 300:
        raise ImageRefusee("Image trop petite. Il faut au moins 300 pixels de côté.")
    im.thumbnail((COTE_MAX, COTE_MAX))
    return im


def jpeg(im: Image.Image) -> bytes:
    t = io.BytesIO()
    im.save(t, "JPEG", quality=88)
    return t.getvalue()


def nettete(im: Image.Image) -> float:
    """Force des contours les plus marqués, à taille fixe. Un document flou n'en a aucun."""
    g = np.asarray(im.convert("L"))
    e = 1000 / max(g.shape)
    g = cv2.resize(g, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
    return float(np.percentile(np.abs(cv2.Laplacian(g, cv2.CV_64F)), 99.5))
