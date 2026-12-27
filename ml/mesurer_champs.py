"""Mesure la lecture des champs telle que l'application la fait : libellés seuls, modèle seul, puis la règle qui combine les deux.

    backend/.venv/Scripts/python.exe ml/mesurer_champs.py [extraction_neuf2 | extraction_neuf | validation]
"""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "backend"))
from app.contrats import Champ  # noqa: E402
from app.perception import champs, extraire  # noqa: E402
from app.perception.ocr import Ligne  # noqa: E402
from app.regles import SEUIL  # noqa: E402
from app.texte import compact  # noqa: E402


def main(jeu):
    sys.stdout.reconfigure(encoding="utf-8")
    dossier = "extraction" if jeu == "validation" else jeu
    docs = [json.loads(x) for x in (RACINE / f"ml/donnees/{dossier}/documents.jsonl").read_text(encoding="utf-8").splitlines()]
    docs = [d for d in docs if d["jeu"] == ("val" if jeu == "validation" else jeu.split("_")[1])]
    reponses = {"Libellés (avant)": [], "Modèle seul": [], "Règle combinée": []}
    for d in docs:
        mots = [(m["ligne"], Ligne(m["texte"], m["score"], *m["bbox"])) for m in d["mots"]]
        lus = champs.depuis_mots(d["type"], mots, 1, 1)
        champs.etiqueter = lambda *_, lus=lus: lus  # les mots sont déjà coupés dans le jeu
        noms = [n for n in extraire.CHAMPS[d["type"]] if n != "signature"]
        cle = {n: champs.ETIQUETTE.get((d["type"], n), n) for n in noms}
        anciens = [Champ(id=n, nom=n, libelle=n, **{k: v for k, v in (d["regles"].get(cle[n]) or {}).items() if v is not None}) for n in noms]
        reponses["Libellés (avant)"].append({cle[c.nom]: (c.valeur, c.confiance) for c in anciens})
        reponses["Modèle seul"].append({k: v[:2] for k, v in lus.items()})
        reponses["Règle combinée"].append({cle[c.nom]: (c.valeur, c.confiance) for c in champs.fusionner(d["type"], anciens, [], 1, 1)})
    genre = {champs.ETIQUETTE.get((t, n), n): v[1] for t, c in extraire.CHAMPS.items() for n, v in c.items()}
    for nom, rep in reponses.items():
        for titre, garde in (("tout", lambda d: True), ("libellés connus", lambda d: not d["libelles_nouveaux"]), ("jamais vus", lambda d: d["libelles_nouveaux"])):
            x = [(d, c, (d["champs"].get(c) or {}).get("valeur"), *r.get(c, (None, 0))) for d, r in zip(docs, rep) if garde(d) for c in d_champs(d)]
            if not x:
                continue
            juste = lambda v, l, c: bool(v and l) and champs._forme(genre[c], v) == champs._forme(genre[c], l)  # noqa: E731
            remplis, lues = sum(bool(v) for _, _, v, _, _ in x), sum(bool(l and compact(l)) for *_, l, _ in x)
            bons = sum(juste(v, l, c) for _, c, v, l, _ in x)
            surs = [(d["fichier"], c, v, l, round(p, 2), juste(v, l, c)) for d, c, v, l, p in x if l and p >= SEUIL]
            faux = [s[:5] for s in surs if not s[5]]
            print(f"{nom:18} {titre:16} F1 {2 * bons / (remplis + lues):.3f} | acceptées sans question {len(surs):3}/{remplis}, dont fausses {len(faux):2} ({100 * len(faux) / max(1, len(surs)):.1f} %)")
            if nom == "Règle combinée" and titre == "tout":
                print("\n".join(f"    {f}" for f in faux))


def d_champs(d):
    return [champs.ETIQUETTE.get((d["type"], n), n) for n in extraire.CHAMPS[d["type"]] if n != "signature"]


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "extraction_neuf2")
