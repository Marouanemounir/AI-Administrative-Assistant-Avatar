"""Mesure la référence simple (OCR + titres + libellés) sur le jeu synthétique, et la recherche sur les questions.

    python ml/generer.py --eval
    python ml/evaluer.py [A|B|A_acte|B_certificat...]   début du nom des images

Attention : ces documents et cet extracteur ont le même auteur. Ces scores ne disent rien des vraies photos.
"""
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "backend"))
from app import perception  # noqa: E402
from app.connaissances import chercher, trouver  # noqa: E402
from app.perception import extraire, image  # noqa: E402
from app.regles import SEUIL, fiche  # noqa: E402
from app.texte import compact, en_montant  # noqa: E402


def pareil(genre, a, b):
    if genre == "montant":
        return en_montant(a) == en_montant(b)
    return a == b if genre == "date" else compact(a) == compact(b)


def iou(a, b):
    l = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    aire = lambda c: (c[2] - c[0]) * (c[3] - c[1])  # noqa: E731
    return l / (aire(a) + aire(b) - l)


def documents(gabarit):
    dossier = RACINE / "ml/donnees/eval"
    verite = {f: v for f, v in json.loads((dossier / "verite.json").read_text(encoding="utf-8")).items() if f.startswith(gabarit)}
    types, champs, temps, ious, erreurs = Counter(), Counter(), [], [], []
    for f, v in verite.items():
        im = image.ouvrir((dossier / f).read_bytes())
        t = time.perf_counter()
        d = perception.analyser(im, "d")
        temps.append(time.perf_counter() - t)
        types["demandé" if d.type == "inconnu" else d.type == v["type"]] += 1
        if d.type == "inconnu":  # la personne répond, puis le document est relu avec le bon type
            d = perception.analyser(im, "d", v["type"])
        if d.type != v["type"]:
            erreurs.append(f"{f}: {v['type']} lu {d.type} ({d.confiance})")
        lus = {c.nom: c for c in d.champs}
        for nom, x in v["champs"].items():
            c = lus.get(nom)
            juste = bool(c and c.valeur is not None and pareil(extraire.genre(v["type"], nom), c.valeur, x["valeur"]))
            sur = bool(c and c.valeur is not None and c.confiance >= SEUIL)
            champs[("juste" if juste else "faux", "sûr" if sur else "à confirmer")] += 1
            if not juste:
                erreurs.append(f"{f} {nom}: {x['valeur']!r} lu {c and c.valeur!r} ({c and c.confiance})")
            if juste and c.bbox:
                ious.append(iou(c.bbox, x["bbox"]))
    n = champs.total()
    print(f"Gabarit {gabarit} : {len(verite)} images, {n} champs")
    print(f"  type exact        {types[True]}/{types.total()}, demandé à la personne {types['demandé']}, faux {types[False]}")
    print(f"  champ exact       {champs['juste', 'sûr'] + champs['juste', 'à confirmer']}/{n}")
    print(f"  faux et sûr       {champs['faux', 'sûr']}   (erreur qui passerait sans question)")
    print(f"  juste à confirmer {champs['juste', 'à confirmer']}   (question inutile), seuil {SEUIL}")
    print(f"  position, IoU     médiane {statistics.median(ious):.2f}, minimum {min(ious):.2f}")
    print(f"  temps par image   médiane {statistics.median(temps):.2f} s, maximum {max(temps):.2f} s")
    print("\n".join("  " + e for e in erreurs))


def signatures(n=40, graine=100):
    """Beaucoup de formulaires dégradés, sans OCR. L'erreur grave est « absente » lue « présente »."""
    import random

    import generer
    from app.perception.ocr import Ligne
    r, bilan = random.Random(graine), Counter()
    for i in range(n):
        signe = i % 2 == 0
        im, v = generer.document("formulaire", {**generer.SALMA, "signature": "oui" if signe else ""}, "AB"[i // 2 % 2], r.random())
        im, v = generer.degrader(im, v, r)
        x1, y1, x2, y2 = v["signature"]["bbox"]
        h = r.uniform(34, 50)  # hauteur du libellé, telle que l'OCR la mesure
        lu, _, _ = extraire._signature(Ligne("Signature", 1, x1, y1 - 12 - h, x1 + 300, y1 - 12), image.ouvrir(image.jpeg(im)))
        bilan["présente" if signe else "absente", {"oui": "présente", "": "absente", None: "on demande"}[lu]] += 1
    print(f"Signature, {n} formulaires :", ", ".join(f"{a} lue {b} {k}" for (a, b), k in sorted(bilan.items())))


def recherche(demarche="passeport"):
    qs = yaml.safe_load((RACINE / f"donnees/questions/{demarche}.yaml").read_text(encoding="utf-8"))
    bon, refus, cinq = [], [], []
    for x in qs:
        p = chercher(x["q"], demarche, x.get("motif"))
        if x["attendu"]:
            cinq.append(x["attendu"] in [e.id for e in trouver(x["q"], demarche=demarche, motif=x.get("motif"))])
        ok = (p.id if p else None) == x["attendu"]
        (refus if x["attendu"] is None else bon).append(ok)
        if not ok:
            print(f"  {x['q']} -> {p.id if p else None}, attendu {x['attendu']}")
    print(f"Recherche {demarche}, bon passage parmi les {len(trouver('x'))} donnés au LLM : {sum(cinq)}/{len(cinq)}")
    print(f"Recherche BM25 {demarche} : {sum(bon)}/{len(bon)} bonnes réponses, {sum(refus)}/{len(refus)} refus corrects")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        documents(sys.argv[1])
    else:
        recherche()
        recherche("cnie")
        recherche("permis")
        signatures()
        documents("A")
        documents("B")
