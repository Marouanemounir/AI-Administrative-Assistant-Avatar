"""Mesure l'écoute (Whisper chez Groq) sur 20 questions du lot « test » du RAG, lues par la voix locale Piper.

Une voix de synthèse est plus facile à comprendre qu'une vraie personne : ce résultat est un maximum.
Deux mesures : les mots faux (WER), et si la recherche trouve encore le bon passage avec le texte reconnu.
Gratuit, 43 demandes sur les 100 par jour. La limite de 10 par minute impose environ 5 minutes.

    backend/.venv/Scripts/python.exe ml/evaluer_ecoute.py
"""
import io
import json
import sys
import time
import wave
from pathlib import Path

import numpy as np
import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "backend"))
from app import ecoute, voix  # noqa: E402
from app.connaissances import trouver  # noqa: E402
from app.texte import simple  # noqa: E402

GRAINE, RSB = 7, 10  # bruit rose à 10 dB sous la voix : salle bruyante
PAUSE = 6.5


def lire(wav):
    with wave.open(io.BytesIO(wav)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float), w.getframerate()


def ecrire(x, hz):
    t = io.BytesIO()
    with wave.open(t, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hz)
        w.writeframes(np.clip(x, -32768, 32767).astype(np.int16).tobytes())
    return t.getvalue()


def bruit_rose(n, hasard):
    f = np.fft.rfft(hasard.standard_normal(n))
    f /= np.sqrt(np.maximum(np.arange(len(f)), 1))
    b = np.fft.irfft(f, n)
    return b / np.sqrt(np.mean(b ** 2))


def distance(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        avant, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            avant, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, avant + (x != y))
    return d[-1]


def entendre(son):
    debut = time.perf_counter()
    try:
        texte = ecoute.transcrire(son)
    except ecoute.RienEntendu:
        texte = ""
    ms = round((time.perf_counter() - debut) * 1000)
    time.sleep(max(0, PAUSE - ms / 1000))
    return texte, ms


def bon(q, attendus):
    return bool({p.id for p in trouver(q)} & set(attendus)) if q else False


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    hasard = np.random.default_rng(GRAINE)
    qs = [x for x in yaml.safe_load((RACINE / "donnees/questions/rag.yaml").read_text(encoding="utf-8"))["test"] if x["passages"] and "avant" not in x]
    qs = [qs[i] for i in np.linspace(0, len(qs) - 1, 20).astype(int)]
    lignes = []
    for x in qs:
        s, hz = lire(voix.piper(x["q"]))
        force = np.sqrt(np.mean(s ** 2)) / 10 ** (RSB / 20)
        for cas, son in (("calme", s), ("bruit", s + force * bruit_rose(len(s), hasard))):
            texte, ms = entendre(ecrire(son, hz))
            a, b = simple(x["q"]).split(), simple(texte).split()
            lignes.append({"cas": cas, "dit": x["q"], "entendu": texte, "erreurs": distance(a, b), "mots": len(a), "ms": ms,
                           "trouve_ecrit": bon(x["q"], x["passages"]), "trouve_dit": bon(texte, x["passages"])})
    silences = [entendre(ecrire(son, 16000))[0] for son in (np.zeros(48000), 60 * bruit_rose(48000, hasard), 900 * bruit_rose(48000, hasard))]
    for cas in ("calme", "bruit"):
        g = [r for r in lignes if r["cas"] == cas]
        print(f"{cas} : mots faux {sum(r['erreurs'] for r in g)}/{sum(r['mots'] for r in g)} ; bon passage {sum(r['trouve_dit'] for r in g)}/{len(g)} (écrit : {sum(r['trouve_ecrit'] for r in g)}) ; temps médian {sorted(r['ms'] for r in g)[len(g) // 2]} ms")
    print("silences :", silences)
    for r in lignes:
        if r["erreurs"]:
            print(f"  {r['cas']} | {r['dit']} -> {r['entendu']}")
    (RACINE / "ml/resultats/ecoute.json").write_text(json.dumps({"modele": ecoute.MODELE, "voix": "Piper siwis", "bruit_db": RSB, "graine": GRAINE, "silences": silences, "questions": lignes}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
