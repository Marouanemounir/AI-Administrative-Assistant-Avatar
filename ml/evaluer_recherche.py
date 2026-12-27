"""Compare les trois recherches sur les mêmes questions. Gratuit : tout se passe sur ce PC.

    backend/.venv/Scripts/python.exe ml/evaluer_recherche.py reglage | test
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "backend"))
from app import connaissances as c  # noqa: E402


def main(lot):
    sys.stdout.reconfigure(encoding="utf-8")
    qs = [x for x in yaml.safe_load((RACINE / "donnees/questions/rag.yaml").read_text(encoding="utf-8"))[lot] if x["passages"]]
    connus = {e.id for e in c.base()}
    assert all(p in connus for x in qs for p in x["passages"]), "identifiant inconnu dans les questions"
    assert c.vecteurs.pret(), "embeddings absents : lancer scripts/installer.ps1"
    print(f"{len(qs)} questions avec réponse, {len(connus)} passages")
    bilan, rangs = {}, {}
    for m in ("bm25", "sens", "hybride"):
        debut = time.perf_counter()
        rs = [[e.id for e in c.trouver(x["q"], x.get("avant"), len(connus), m)] for x in qs]
        ms = 1000 * (time.perf_counter() - debut) / len(qs)
        rangs[m] = np.array([min([r.index(p) + 1 for p in x["passages"] if p in r], default=np.inf) for x, r in zip(qs, rs)])
        bilan[m] = {**{f"recall@{k}": round(float((rangs[m] <= k).mean()), 3) for k in (1, 3, 5)}, "MRR": round(float((1 / rangs[m]).mean()), 3), "ms": round(ms, 1)}
        print(f"  {m:8}", bilan[m])
    tirages = np.random.default_rng(2026).integers(0, len(qs), (5000, len(qs)))
    for m in ("bm25", "sens"):
        e = ((rangs["hybride"] <= 5) * 1. - (rangs[m] <= 5))[tirages].mean(1)
        print(f"  hybride - {m}, recall@5 : intervalle à 95 % [{np.quantile(e, .025):+.3f} ; {np.quantile(e, .975):+.3f}]")
    for x, *r in zip(qs, *rangs.values()):
        if max(r) > 5:
            print("   rangs bm25/sens/hybride", r, x["q"], x["passages"])
    (RACINE / f"ml/resultats/recherche_{lot}.json").write_text(json.dumps(bilan, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
