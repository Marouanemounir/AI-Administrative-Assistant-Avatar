"""Texte vers WAV : Mistral d'abord, Piper en local si Mistral manque ou échoue."""
import base64
import hashlib
import io
import re
import wave
from functools import lru_cache
from pathlib import Path

import httpx
from dotenv import dotenv_values

from . import budget

RACINE = Path(__file__).resolve().parents[2]
PIPER = RACINE / "outils/piper/fr_FR-siwis-medium.onnx"
VOIX_CLONEE = RACINE / "voix/identifiant.txt"  # voix de la personne chez Mistral, hors de Git
CACHE = RACINE / ".local/voix"  # phrases fixes de la démonstration, jamais un texte saisi
URL = "https://api.mistral.ai/v1/audio/speech"
# Emotions acceptées par Voxtral TTS 3
EMOTIONS = {"souriante": "happy", "preoccupee": "apologetic", "interrogative": "curious"}


class VoixIndisponible(Exception):
    """Aucune voix n'a pu produire le son."""


def reglages() -> dict[str, str]:
    """Relu à chaque phrase : une clé ajoutée dans .env marche sans redémarrer."""
    r = {k: v.strip() for k, v in dotenv_values(RACINE / ".env").items() if v and v.strip()}
    if VOIX_CLONEE.exists() and (clonee := VOIX_CLONEE.read_text(encoding="utf-8").strip()):
        r["MISTRAL_VOIX"] = clonee  # retirer ce fichier rend la voix de .env
    return r


def sans_balises(texte: str) -> str:
    """Le texte vient de l'extérieur : il ne doit pas piloter la voix avec ses propres balises."""
    return re.sub(r"\[[^\]]*\]", " ", texte).strip()


def mistral(texte: str, expression: str, r: dict[str, str], reutilisable: bool = False) -> bytes:
    emotion = EMOTIONS.get(expression)
    corps = {"model": r.get("MISTRAL_MODELE_VOIX", "voxtral-mini-tts-3-1"),
             "voice_id": r.get("MISTRAL_VOIX", "fr_marie_neutral"),
             "input": (f"[emotion={emotion}]" if emotion else "") + texte,
             "language": "fr", "response_format": "wav"}
    pret = CACHE / (hashlib.sha256(repr(sorted(corps.items())).encode()).hexdigest()[:32] + ".wav")
    if reutilisable and pret.exists():
        return pret.read_bytes()
    n = len(corps["input"])
    budget.reserver(n, budget.plafond(r))
    rep = httpx.post(URL, timeout=20, headers={"Authorization": f"Bearer {r['MISTRAL_API_KEY']}"}, json=corps)
    if 400 <= rep.status_code < 500:
        budget.rendre(n)
    rep.raise_for_status()
    son = base64.b64decode(rep.json()["audio_data"])
    if son[:4] != b"RIFF":
        raise ValueError("le son reçu n'est pas un WAV")
    if reutilisable:
        CACHE.mkdir(parents=True, exist_ok=True)
        pret.write_bytes(son)
    return son


@lru_cache(maxsize=1)
def _voix_piper():
    from piper_tts import PiperVoice
    return PiperVoice.load(str(PIPER))


def piper(texte: str) -> bytes:
    tampon = io.BytesIO()
    with wave.open(tampon, "wb") as w:
        _voix_piper().synthesize_wav(texte, w)
    return tampon.getvalue()


def motif_panne(e: Exception) -> str:
    """Message court, sans la clé ni le texte prononcé."""
    if isinstance(e, httpx.HTTPStatusError):
        code = e.response.status_code
        return {401: "clé refusée (401)", 402: "crédit insuffisant (402)", 429: "limite d'appels atteinte (429)"}.get(code, f"erreur {code}")
    return "délai dépassé" if isinstance(e, httpx.TimeoutException) else type(e).__name__


def dire(texte: str, expression: str, reutilisable: bool = False) -> tuple[bytes, str, str | None]:
    """Renvoie le WAV, la voix utilisée et un avertissement éventuel."""
    r, texte = reglages(), sans_balises(texte)
    if not texte:
        raise VoixIndisponible("il ne reste aucun texte à prononcer")
    if r.get("MISTRAL_API_KEY"):
        try:
            return mistral(texte, expression, r, reutilisable), "mistral", None
        except budget.BudgetAtteint as e:
            souci = f"Mistral : {e}. Voix locale utilisée."
        except (httpx.HTTPError, KeyError, ValueError) as e:
            souci = f"Mistral : {motif_panne(e)}. Voix locale utilisée."
    else:
        souci = "Aucune clé Mistral dans .env. Voix locale utilisée."
    try:
        return piper(texte), "piper", souci
    except Exception as e:
        raise VoixIndisponible(f"{souci} La voix locale ne marche pas non plus ({type(e).__name__}). Lancez scripts/installer.ps1.") from e
