"""Embeddings calculés sur ce PC avec intfloat/multilingual-e5-small (Hugging Face, MIT) : aucun envoi, aucun coût."""
import logging
from functools import lru_cache

import numpy as np

from ..voix import RACINE

DOSSIER = RACINE / "outils/e5"
FICHIER = "model_int8.onnx"
MAX_JETONS = 512


@lru_cache(maxsize=1)
def pret() -> bool:
    if not all((DOSSIER / f).exists() for f in (FICHIER, "tokenizer.json")):
        return False
    try:
        encoder(["query: essai"])
        return True
    except Exception as e:  # fichier abîmé : la recherche par mots suffit pour continuer
        logging.getLogger("uvicorn.error").warning("Recherche par les mots seulement : %s", e)
        return False


@lru_cache(maxsize=1)
def _charger():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    t = Tokenizer.from_file(str(DOSSIER / "tokenizer.json"))
    t.enable_truncation(MAX_JETONS)
    t.enable_padding(pad_id=1, pad_token="<pad>")
    o = ort.SessionOptions()
    o.intra_op_num_threads = 4
    return ort.InferenceSession(str(DOSSIER / FICHIER), o, providers=["CPUExecutionProvider"]), t


def encoder(textes: list[str]) -> np.ndarray:
    """Un vecteur de longueur 1 par texte. E5 demande le préfixe « query: » ou « passage: »."""
    session, jetons = _charger()
    e = jetons.encode_batch(textes)
    ids, masque = np.array([x.ids for x in e], np.int64), np.array([x.attention_mask for x in e], np.int64)
    entrees = {"input_ids": ids, "attention_mask": masque, "token_type_ids": np.zeros_like(ids)}
    v = session.run(None, {i.name: entrees[i.name] for i in session.get_inputs()})[0]
    v = (v * masque[..., None]).sum(1) / masque.sum(1, keepdims=True)  # moyenne des jetons, comme dans la fiche du modèle
    return v / np.linalg.norm(v, axis=1, keepdims=True)
