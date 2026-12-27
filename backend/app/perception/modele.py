"""Deuxième avis sur le type d'un document : notre EfficientNet-B0 (image) et TF-IDF + régression logistique (texte de l'OCR).

Entraînement et mesures : ml/classification_v2.ipynb, ml/combiner.py, docs/jalon-2-classification.md.
Les calculs doivent rester identiques à ceux de ml/combiner.py.
"""
import json
import logging
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

DOSSIER = Path(__file__).resolve().parents[3] / "ml/modeles/classification_v2"
FICHIERS = ("classification_efficientnet_b0.onnx", "rapport.json", "texte.npz")
SEUIL_IMAGE = SEUIL_TEXTE = .5  # figés avant la mesure sur le jeu neuf


@lru_cache(maxsize=1)
def pret() -> bool:
    """Faux si un fichier manque ou est abîmé : l'application se sert alors des titres (classer.py)."""
    try:
        if not all((DOSSIER / f).exists() for f in FICHIERS):
            raise FileNotFoundError("fichiers du modèle absents de ml/modeles/classification_v2")
        decider(Image.new("RGB", (640, 480), "white"), "")
        return True
    except Exception as e:
        logging.getLogger("uvicorn.error").warning("Classification par les titres seulement : %s", e)
        return False


@lru_cache(maxsize=1)
def _charger():
    import onnxruntime as ort
    o = ort.SessionOptions()
    o.intra_op_num_threads = 4
    r = json.loads((DOSSIER / "rapport.json").read_text(encoding="utf-8"))
    with np.load(DOSSIER / "texte.npz", allow_pickle=False) as z:
        t = {k: z[k] for k in z.files}
    if list(t["classes"]) != r["classes"]:
        raise RuntimeError("Le modèle de texte et le modèle d'image n'ont pas les mêmes types.")
    t["index"] = {m: i for i, m in enumerate(t["mots"].tolist())}
    return ort.InferenceSession(str(DOSSIER / FICHIERS[0]), o, providers=["CPUExecutionProvider"]), r, t


def _softmax(l: np.ndarray) -> np.ndarray:
    e = np.exp(l - l.max())
    return e / e.sum()


def preparer(im: Image.Image) -> np.ndarray:
    r = _charger()[1]
    t = r["taille"]
    im = im.convert("RGB")
    k = t / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BILINEAR)
    fond = Image.new("RGB", (t, t), (r["remplissage"],) * 3)
    fond.paste(im, ((t - im.width) // 2, (t - im.height) // 2))
    a = (np.asarray(fond, np.float32) / 255 - np.array(r["moyenne"], np.float32)) / np.array(r["ecart_type"], np.float32)
    return a.transpose(2, 0, 1)


def avis_image(im: Image.Image) -> np.ndarray:
    return _softmax(_charger()[0].run(None, {"image": preparer(im)[None]})[0][0])


def _morceaux(texte: str):
    """Suites de 2 à 4 lettres dans chaque mot, comme TfidfVectorizer(analyzer="char_wb")."""
    t = "".join(c for c in unicodedata.normalize("NFKD", texte.lower()) if not unicodedata.combining(c))
    for mot in re.sub(r"\s\s+", " ", t).split():
        mot = f" {mot} "
        for n in (2, 3, 4):
            yield mot[:n]
            for i in range(1, len(mot) - n + 1):
                yield mot[i:i + n]
            if len(mot) <= n:
                break


def avis_texte(texte: str) -> np.ndarray:
    t = _charger()[2]
    n = Counter(t["index"][m] for m in _morceaux(texte) if m in t["index"])
    i = np.fromiter(n.keys(), int, len(n))
    v = (1 + np.log(np.fromiter(n.values(), float, len(n)))) * t["idf"][i]
    if len(v):
        v /= np.linalg.norm(v)
    return _softmax(t["poids"][:, i] @ v + t["biais"])


def decider(im: Image.Image, texte: str) -> tuple[str | None, float, list[str]]:
    """(type si les deux avis sont d'accord et assez sûrs, sinon None ; confiance ; les deux avis)."""
    classes, pi, pt = _charger()[1]["classes"], avis_image(im), avis_texte(texte)
    i, t = int(pi.argmax()), int(pt.argmax())
    accord = i == t and pi[i] >= SEUIL_IMAGE and pt[t] >= SEUIL_TEXTE
    return classes[i] if accord else None, float(min(pi[i], pt[t])), list(dict.fromkeys([classes[t], classes[i]]))
