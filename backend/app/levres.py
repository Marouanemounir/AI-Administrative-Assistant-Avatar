"""WAV vers formes de bouche VRM, avec Rhubarb en mode phonétique (langues autres que l'anglais)."""
import json
import subprocess
import tempfile
from pathlib import Path

from .contrats import Viseme
from .voix import RACINE

# Formes de Rhubarb vers visèmes VRM. Mesuré en français : les « a » sortent surtout en C, pas en D. À régler à l'œil selon le personnage.
FORMES = {"A": ("ferme", 0), "X": ("ferme", 0), "B": ("ih", .5), "C": ("aa", .6), "D": ("aa", 1),
          "E": ("oh", .8), "F": ("ou", .9), "G": ("ih", .2), "H": ("aa", .3)}


def executable() -> Path | None:
    return next((RACINE / "outils/rhubarb").rglob("rhubarb.exe"), None)


def convertir(cues: list[dict]) -> list[Viseme]:
    out = [Viseme(t=c["start"], forme=FORMES[c["value"]][0], force=FORMES[c["value"]][1]) for c in cues]
    return out + [Viseme(t=cues[-1]["end"], forme="ferme", force=0)] if cues else []


def analyser(wav: bytes) -> list[Viseme]:
    """Liste vide si Rhubarb est absent ou refuse le fichier : le navigateur suit alors le volume."""
    exe = executable()
    if not exe:
        return []
    with tempfile.TemporaryDirectory() as d:  # le son est effacé aussitôt
        f = Path(d) / "voix.wav"
        f.write_bytes(wav)
        try:
            # Sous Windows, Rhubarb n'écrit rien sur une sortie redirigée : il faut passer par un fichier
            sortie = f.with_suffix(".json")
            subprocess.run([str(exe), "-q", "-r", "phonetic", "-f", "json", "-o", str(sortie), str(f)], capture_output=True, timeout=30, check=True)
            return convertir(json.loads(sortie.read_text(encoding="utf-8"))["mouthCues"])
        except (subprocess.SubprocessError, OSError, ValueError, KeyError) as e:
            print(f"[lèvres] Rhubarb indisponible : {type(e).__name__}", flush=True)
            return []
