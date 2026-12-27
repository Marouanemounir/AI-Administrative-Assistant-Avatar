"""Mesure le dialogue, contre la recherche locale, avec le service choisi dans .env (LLM_REDACTION).

Mistral est payant (environ 0,00014 $ par question, compté). Groq est gratuit mais limité : 10 demandes par minute et 100 par jour.

    backend/.venv/Scripts/python.exe ml/evaluer_dialogue.py reglage | test | test2 | rag_reglage | rag_test
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "backend"))
from app import budget  # noqa: E402
from app.agent import dialogue, intentions  # noqa: E402
from app.connaissances import chercher, trouver  # noqa: E402


def local(q):
    but, motif = intentions.comprendre(q)
    p = chercher(q) if but == "question" else None
    return but, motif, [p.id] if p else []


class LimiteDuJour(Exception):
    pass


def patient(*a):
    """Attend quand Groq dit que la limite par minute est atteinte. Une attente longue veut dire : limite du jour."""
    for _ in range(6):
        try:
            debut = time.perf_counter()
            return dialogue.demander(*a), round((time.perf_counter() - debut) * 1000)
        except dialogue.Indisponible as e:
            if not e.attente:
                raise
            if float(e.attente) > 90:
                raise LimiteDuJour(f"limite du jour : relancer dans {float(e.attente) / 60:.0f} min, les réponses déjà reçues sont gardées") from None
            time.sleep(float(e.attente) + 1)
    raise LimiteDuJour("limite toujours atteinte : relancer plus tard")


def llm(x):
    but, motif = intentions.comprendre(x["q"])
    if but != "question":  # comme dans l'application : gratuit
        return but, motif, [], "", "règle", 0
    avant = chercher(x["avant"]) if "avant" in x else None
    histo = [{"question": x["avant"], "reponse": avant.texte}] if avant else []
    passages = trouver(x["q"], x.get("avant"))
    try:
        r, ms = patient(passages, dialogue.masquer(x["q"]), None, histo)
    except dialogue.Indisponible as e:  # comme dans l'application : la recherche locale répond
        return *local(x["q"]), "", f"secours : {e}", 0
    c = dialogue.controler(passages, r, x["q"]) if r.intention == "question" else None
    return r.intention, r.motif, [p.id for p in c[1]] if c else [], c[0] if c else "", "recopié" if c and c[2] else "libre" if c else "", ms


def juste(x, but, motif, passages):
    if but != x["intention"] or motif != x.get("motif") and x["intention"] == "motif":
        return False
    if x["intention"] != "question":
        return True
    attendu = x["passages"]
    return ("vide" in attendu or not attendu) if not passages else passages[0] in attendu


def main(lot):
    sys.stdout.reconfigure(encoding="utf-8")
    fichier, lot_yaml = ("rag", lot[4:]) if lot.startswith("rag_") else ("dialogue", lot)
    qs = [{"intention": "question", **x} for x in yaml.safe_load((RACINE / f"donnees/questions/{fichier}.yaml").read_text(encoding="utf-8"))[lot_yaml]]
    avant = budget.depense()
    llm_nom = dialogue.service(dialogue.reglages())
    print(llm_nom, dialogue.MODELES[llm_nom])
    sortie = RACINE / f"ml/resultats/dialogue_{lot}{'' if llm_nom == 'mistral' else '_' + llm_nom}.json"
    partiel = sortie.with_suffix(".partiel")  # permet de reprendre après la limite du jour
    rs = json.loads(partiel.read_text(encoding="utf-8"))["reponses"] if partiel.exists() else []
    with ThreadPoolExecutor(3 if llm_nom == "mistral" else 1) as p:
        try:
            for x, r in zip(qs[len(rs):], p.map(llm, qs[len(rs):])):
                rs.append(r)
                partiel.write_text(json.dumps({"modele": dialogue.MODELES[llm_nom], "reponses": rs}, ensure_ascii=False), encoding="utf-8")
        except LimiteDuJour as e:
            raise SystemExit(f"{len(rs)}/{len(qs)} questions faites ; {e}") from None
    groupes = {"réponse dans la fiche": lambda x: x["intention"] == "question" and x["passages"], "à refuser": lambda x: x["intention"] == "question" and not x["passages"],
               "motif, statut, politesse": lambda x: x["intention"] != "question"}
    for nom, garde in groupes.items():
        g = [(x, r) for x, r in zip(qs, rs) if garde(x)]
        if not g:
            continue
        print(f"{nom:26} {llm_nom} {sum(juste(x, *r[:3]) for x, r in g)}/{len(g)} | recherche locale {sum(juste(x, *local(x['q'])) for x, _ in g)}/{len(g)}")
    for x, r in zip(qs, rs):
        print("  ok   " if juste(x, *r[:3]) else "  FAUX ", x["q"], "->", r[0], r[1] or "", r[2], r[4], "|", r[3])
    temps = sorted(r[5] for r in rs if r[5])
    cout = budget.depense() - avant
    print(f"temps médian {temps[len(temps) // 2]} ms, maximum {temps[-1]} ms ; coût {cout:.5f} $ ; compteur {budget.depense():.4f} $")
    sortie.write_text(json.dumps([{**x, "obtenu": r} for x, r in zip(qs, rs)], ensure_ascii=False, indent=1), encoding="utf-8")
    partiel.unlink(missing_ok=True)


if __name__ == "__main__":
    main(sys.argv[1])
