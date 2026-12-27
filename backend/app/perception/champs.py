"""Champs lus par notre LayoutLMv3 (sans image), à partir des mots de l'OCR et de leur place.

Entraînement et mesures : ml/extraction.ipynb, docs/jalon-2-extraction.md. Les calculs doivent rester identiques à ceux du notebook.
"""
import json
import logging
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..contrats import Champ
from ..texte import compact, en_date, en_montant
from . import extraire
from .mots import couper
from .ocr import Ligne

DOSSIER = Path(__file__).resolve().parents[3] / "ml/modeles/extraction"
# Nom du champ dans l'application -> étiquette du modèle, quand il diffère
ETIQUETTE = {("cnie", "numero"): "numero_cnie", ("passeport", "numero"): "numero_passeport"}


def _forme(genre: str, v: str):
    return {"date": en_date, "montant": en_montant}.get(genre, compact)(v) or compact(v)


def fusionner(type_: str, champs: list[Champ], lignes: list[Ligne], largeur: int, hauteur: int) -> list[Champ]:
    """Combine deux lectures : le modèle et les libellés. Règle choisie sur la validation, mesurée sur un jeu neuf.

    D'accord : la confiance la plus haute. Une seule des deux répond : la sienne. Elles se contredisent : la valeur du modèle, à confirmer.
    Un mauvais format (« 10/o9/2027 ») est toujours à confirmer. La signature n'est pas concernée.
    """
    lus = etiqueter(type_, lignes, largeur, hauteur)
    for c in champs:
        genre = extraire.genre(type_, c.nom)
        if genre == "signature":
            continue
        if trouve := lus.get(ETIQUETTE.get((type_, c.nom), c.nom)):
            ancienne, avant = c.valeur, c.confiance
            c.valeur, confiance, boite = trouve
            if ancienne and _forme(genre, ancienne) == _forme(genre, c.valeur):
                confiance = max(confiance, avant)
            elif ancienne:
                confiance *= .5
            c.confiance = round(confiance if extraire.valide(genre, c.valeur) else min(confiance, .5), 3)
            c.bbox = extraire.proportion(boite, largeur, hauteur)
        elif not c.valeur or not extraire.valide(genre, c.valeur):
            c.valeur, c.confiance = None, 0  # la place du libellé reste : l'avatar montre où la valeur manque
    return champs


@lru_cache(maxsize=1)
def pret() -> bool:
    """Faux si un fichier manque ou est abîmé : l'application garde alors les libellés (extraire.py)."""
    try:
        etiqueter("timbre", [Ligne("Montant : 500,00 DH", 1, 0, 0, 200, 20)], 640, 480)
        return True
    except Exception as e:
        logging.getLogger("uvicorn.error").warning("Champs lus par les libellés seulement : %s", e)
        return False


@lru_cache(maxsize=1)
def _charger():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    r = json.loads((DOSSIER / "rapport.json").read_text(encoding="utf-8"))
    if r["image_utilisee"]:
        raise RuntimeError("cette version du modèle demande aussi l'image")
    o = ort.SessionOptions()
    o.intra_op_num_threads = 4
    t = Tokenizer.from_file(str(DOSSIER / "tokenizer.json"))
    t.no_padding()
    t.no_truncation()
    return ort.InferenceSession(str(DOSSIER / r["fichier"]), o, providers=["CPUExecutionProvider"]), t, r


def etiqueter(type_: str, lignes: list[Ligne], largeur: int, hauteur: int) -> dict[str, tuple[str, float, tuple]]:
    """{étiquette: (valeur, confiance, boîte en pixels)}. Un champ absent n'est pas dans la réponse."""
    return depuis_mots(type_, [(n, m) for n, x in enumerate(lignes) for m in couper(x)], largeur, hauteur)


def depuis_mots(type_: str, mots: list[tuple[int, Ligne]], largeur: float, hauteur: float) -> dict[str, tuple[str, float, tuple]]:
    """Même réponse à partir des mots déjà coupés, chacun avec le rang de sa ligne."""
    session, jetons, r = _charger()
    if type_ not in r["champs"] or not mots:
        return {}
    e = jetons.encode([m.texte for _, m in mots], is_pretokenized=True)
    place = lambda m: [int(round(min(1, max(0, v / t)) * 1000)) for v, t in ((m.x1, largeur), (m.y1, hauteur), (m.x2, largeur), (m.y2, hauteur))]  # noqa: E731
    ids, qui = e.ids[:r["max_jetons"]], e.word_ids[:r["max_jetons"]]
    boites = [[0] * 4 if m is None else place(mots[m][1]) for m in qui]
    l = session.run(None, {"input_ids": np.array([ids], np.int64), "bbox": np.array([boites], np.int64),
                           "attention_mask": np.ones((1, len(ids)), np.int64)})[0][0] / r["temperature"][r["choisi_sur_validation"]]
    p = np.exp(l - l.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    permis = [0] + [r["etiquettes"].index(c) for c in r["champs"][type_]]
    groupes, vus = [], set()
    for i, m in enumerate(qui):
        if m is None or m in vus:  # seul le premier jeton d'un mot compte
            continue
        vus.add(m)
        k = permis[int(p[i, permis].argmax())]
        if k == 0:
            continue
        nom = r["etiquettes"][k]
        if groupes and groupes[-1][0] == nom and groupes[-1][1][-1][0] == m - 1 and mots[m - 1][0] == mots[m][0]:
            groupes[-1][1].append((m, float(p[i, k])))
        else:
            groupes.append((nom, [(m, float(p[i, k]))]))
    sortie, notes = {}, {}
    for nom, suite in groupes:
        note, ms = float(np.mean([q for _, q in suite])), [mots[m][1] for m, _ in suite]
        valeur = re.sub(r"^[ .,;:]+|[ .,;:]+$", "", " ".join(m.texte for m in ms))
        if compact(valeur) and note > notes.get(nom, -1):  # un seul endroit par champ : le plus sûr
            notes[nom] = note
            sortie[nom] = (valeur, min(q * mots[m][1].score for m, q in suite), (min(m.x1 for m in ms), min(m.y1 for m in ms), max(m.x2 for m in ms), max(m.y2 for m in ms)))
    return sortie
