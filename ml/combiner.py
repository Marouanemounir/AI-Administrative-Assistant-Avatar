"""Combine l'image (EfficientNet-B0) et le texte (TF-IDF sur l'OCR) pour reconnaître le type d'un document.

    python ml/combiner.py regler    # sur les anciennes données (validation et ancien test)
    python ml/combiner.py exporter  # écrit texte.npz pour l'application
    python ml/combiner.py mesurer   # sur ml/donnees/neuf, neuf2 ou neuf3, une fois la règle figée

Variable VERSION : 1 par défaut, 2 ou 3 (données et modèle classification_v2 ou v3, jeu neuf neuf2 ou neuf3).
Variable NEUF : autre jeu neuf, par exemple VERSION=2 et NEUF=neuf3 pour comparer deux versions sur les mêmes images.

Demande numpy, pandas, scikit-learn, pillow et onnxruntime.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pandas as pd
from PIL import Image
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline

ICI = Path(__file__).resolve().parent
VERSION = os.environ.get("VERSION", "1")
JEU, NEUF = {"1": ("classification", "neuf"), "2": ("classification_v2", "neuf2"), "3": ("classification_v3", "neuf3")}[VERSION]
PAR_DEFAUT, NEUF = NEUF, os.environ.get("NEUF", NEUF)
MODELE = ICI / "modeles" / JEU
R = json.loads((MODELE / "rapport.json").read_text(encoding="utf-8"))
CLASSES = R["classes"]


def preparer(im):
    """Identique au notebook d'entraînement."""
    t = R["taille"]
    im = im.convert("RGB")
    k = t / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BILINEAR)
    fond = Image.new("RGB", (t, t), (R["remplissage"],) * 3)
    fond.paste(im, ((t - im.width) // 2, (t - im.height) // 2))
    a = (np.asarray(fond, np.float32) / 255 - np.array(R["moyenne"], np.float32)) / np.array(R["ecart_type"], np.float32)
    return a.transpose(2, 0, 1)


def charger(jeu):
    d = ICI / "donnees" / jeu
    t = pd.read_csv(d / "index.csv").merge(pd.read_csv(d / "ocr.csv", keep_default_na=False), on="fichier")
    return t.assign(y=t.classe.map(CLASSES.index), chemin=[str(d / f) for f in t.fichier])


def image(table):
    """Probabilités sans température : celle du notebook rendait le réseau trop sûr de lui."""
    s = ort.InferenceSession(str(MODELE / "classification_efficientnet_b0.onnx"), providers=["CPUExecutionProvider"])
    l = np.concatenate([s.run(None, {"image": preparer(Image.open(f))[None]})[0] for f in table.chemin])
    e = np.exp(l - l.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def apprendre(train):
    m = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), strip_accents="unicode", sublinear_tf=True), LogisticRegression(max_iter=3000, C=10))
    return m.fit(train.texte, train.y)


def texte(train, table):
    return apprendre(train).predict_proba(table.texte)


def exporter(train):
    """Le serveur recalcule TF-IDF avec numpy : pas besoin d'y installer scikit-learn. Même texte, mêmes réglages que la mesure."""
    v, l = apprendre(train).steps[0][1], apprendre(train).steps[1][1]
    assert list(l.classes_) == list(range(len(CLASSES)))
    np.savez_compressed(MODELE / "texte.npz", mots=v.get_feature_names_out().astype(str), idf=v.idf_, poids=l.coef_, biais=l.intercept_, classes=np.array(CLASSES))


def combiner(pi, pt, seuil_image, seuil_texte):
    """Type accepté seulement si l'image et le texte sont d'accord et assez sûrs. Sinon -1 : on demande à la personne."""
    i, t = pi.argmax(1), pt.argmax(1)
    return np.where((i == t) & (pi.max(1) >= seuil_image) & (pt.max(1) >= seuil_texte), i, -1)


def bilan(nom, y, p):
    ok = p >= 0
    return {"méthode": nom, "macro-F1": f1_score(y, p, average="macro", labels=range(len(CLASSES)), zero_division=0) if ok.all() else np.nan,
            "acceptés": ok.mean(), "erreurs acceptées": int((p[ok] != y[ok]).sum()), "sur": len(y)}


def tableau(y, pi, pt, seuils):
    i, t = pi.argmax(1), pt.argmax(1)
    return pd.DataFrame([bilan("Image seule", y, i), bilan("Texte seul", y, t), bilan("Image, si confiance ≥ 0,9", y, np.where(pi.max(1) >= .9, i, -1)),
                         bilan("Texte, si confiance ≥ 0,9", y, np.where(pt.max(1) >= .9, t, -1)), bilan("Accord, sans seuil", y, combiner(pi, pt, 0, 0)),
                         bilan(f"Accord, seuils {seuils}", y, combiner(pi, pt, *seuils))])


# Figés avec « regler », avant de regarder le jeu neuf
SEUILS = (.5, .5)


def main(action):
    sys.stdout.reconfigure(encoding="utf-8")
    anciens = charger(JEU)
    train = anciens[anciens.jeu == "train"]
    pd.set_option("display.width", 200)
    if action == "exporter":
        exporter(train)
    elif action == "regler":
        dev = anciens[anciens.jeu != "train"]
        cache = ICI / f"donnees/dev_{JEU}.npy" if VERSION != "1" else ICI / "donnees/dev.npy"  # supprimer ce fichier si le modèle change
        if not cache.exists():
            np.save(cache, image(dev))
        pi, pt, y = np.load(cache), texte(train, dev), dev.y.to_numpy()
        print(tableau(y, pi, pt, (0, 0)).round(3).to_string(index=False))
        for a in (0, .5, .7, .8, .9):
            for b in (0, .3, .4, .5, .6, .7, .8, .9):
                x = bilan("", y, combiner(pi, pt, a, b))
                print(f"image ≥ {a}, texte ≥ {b} : {x['acceptés']:.3f} acceptés, {x['erreurs acceptées']} erreurs")
    else:
        assert SEUILS, "Lancer d'abord « regler » et figer SEUILS."
        neuf = charger(NEUF)
        pi, pt, y = image(neuf), texte(train, neuf), neuf.y.to_numpy()
        print(tableau(y, pi, pt, SEUILS).round(3).to_string(index=False))
        neuf = neuf.assign(image=[CLASSES[k] for k in pi.argmax(1)], conf_image=pi.max(1).round(3), texte_lu=[CLASSES[k] for k in pt.argmax(1)],
                           conf_texte=pt.max(1).round(3), decision=[CLASSES[k] if k >= 0 else "demander" for k in combiner(pi, pt, *SEUILS)])
        suffixe = "" if NEUF == PAR_DEFAUT else f"_v{VERSION}"
        neuf.drop(columns=["texte", "chemin", "y"]).to_csv(ICI / f"resultats/combinaison_{NEUF}{suffixe}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
