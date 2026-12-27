"""Voix de la personne vers texte, avec Whisper chez Groq (gratuit). Le son reste en mémoire et n'est jamais gardé.

Un son ne peut pas être masqué comme une question écrite : l'écran prévient avant l'envoi.
"""
import re

import httpx

from .texte import simple
from .voix import motif_panne, reglages

URL = "https://api.groq.com/openai/v1/audio/transcriptions"
MODELE = "whisper-large-v3"
OCTETS_MAX = 1024 * 1024  # 20 s de WAV à 16 kHz font 640 Ko. Au-delà de 1 Mo, le serveur écrirait le son sur le disque
LONGUEUR_MAX = 300  # comme une question écrite
VOCABULAIRE = "Question sur un passeport, une CNIE, un permis de conduire, un timbre électronique en dirhams, le caïdat, la NARSA."
# Phrases que Whisper invente sur un silence : elles viennent de sous-titres de films
INVENTEES = re.compile(r"\b(sous titr\w*|amara org|merci d avoir regarde|abonnez vous)\b")


class SonRefuse(Exception):
    """Le fichier n'est pas un son accepté."""


class RienEntendu(Exception):
    """Aucune parole reconnue."""


class EcouteIndisponible(Exception):
    """Le service ne répond pas : la personne écrit sa question."""


def format_son(son: bytes) -> str:
    """Le format est lu dans le contenu, pas dans le nom donné par le navigateur."""
    if son[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if son[:4] == b"OggS":
        return "ogg"
    if son[:4] == b"RIFF" and son[8:12] == b"WAVE":
        return "wav"
    if son[4:8] == b"ftyp":
        return "mp4"
    raise SonRefuse("Ce fichier n'est pas un enregistrement du micro.")


def transcrire(son: bytes) -> str:
    ext = format_son(son)
    cle = reglages().get("GROQ_API_KEY")
    if not cle:
        raise EcouteIndisponible("aucune clé Groq dans .env")
    try:
        rep = httpx.post(URL, timeout=15, headers={"Authorization": f"Bearer {cle}"}, files={"file": (f"question.{ext}", son, f"audio/{ext}")},
                         data={"model": MODELE, "language": "fr", "temperature": "0", "response_format": "verbose_json", "prompt": VOCABULAIRE})
        rep.raise_for_status()
        d = rep.json()
        parties = [s for s in d["segments"] if not (s["no_speech_prob"] > .6 and s["avg_logprob"] < -.5)]
        texte = " ".join(" ".join(s["text"] for s in parties).split())
    except httpx.HTTPError as e:
        raise EcouteIndisponible(motif_panne(e)) from None
    except (ValueError, KeyError, TypeError, AttributeError):
        raise EcouteIndisponible("réponse illisible") from None
    dit = simple(texte)
    # Sur un silence, Whisper peut aussi répéter le vocabulaire qu'on lui donne
    if not dit or INVENTEES.search(dit) or len(dit.split()) > 5 and dit in simple(VOCABULAIRE):
        raise RienEntendu
    return texte[:LONGUEUR_MAX]
