"""Plafond local de dépense Mistral, commun à la voix et au dialogue. Groq, sans carte bancaire, bloque de lui-même à sa limite : il n'est pas compté ici. Ne voit pas les autres usages de la même clé."""
import json
import os
from pathlib import Path
from threading import Lock

FICHIER = Path(__file__).resolve().parents[2] / ".local/depenses.json"
USD_PAR_CARACTERE = 13 / 1_000_000  # Voxtral Mini TTS 3.1, tarif relevé le 26/12/2026
# mistral-small-2603, par jeton envoyé et reçu, tarif relevé le 27/12/2026
USD_PAR_JETON = .15 / 1_000_000, .60 / 1_000_000
DEFAUT = 5.0
_verrou = Lock()


class BudgetAtteint(Exception):
    """La phrase ferait dépasser le plafond, ou le compteur est illisible."""


def plafond(r: dict[str, str]) -> float:
    try:
        v = float(r.get("MISTRAL_BUDGET_USD", DEFAUT))
    except ValueError:
        return DEFAUT
    return v if 0 <= v < float("inf") else DEFAUT


def _lire() -> tuple[int, float]:
    """Caractères prononcés et dollars de dialogue. Un ancien compteur n'a que les caractères."""
    if not FICHIER.exists():
        return 0, 0.0
    try:
        d = json.loads(FICHIER.read_text(encoding="utf-8"))
        n, usd = d["caracteres"], d.get("dialogue_usd", 0.0)
        if type(n) is int and n >= 0 and type(usd) in (int, float) and 0 <= usd < float("inf"):
            return n, float(usd)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    # Compteur abîmé : on ne sait plus combien a été dépensé, donc on ne dépense plus
    raise BudgetAtteint("compteur de dépense illisible (.local/depenses.json)")


def _ecrire(n: int, usd: float):
    FICHIER.parent.mkdir(exist_ok=True)
    tmp = FICHIER.with_suffix(".tmp")
    tmp.write_text(json.dumps({"caracteres": n, "dialogue_usd": round(usd, 9)}), encoding="utf-8")
    os.replace(tmp, FICHIER)


def cout_texte(envoyes: int, recus: int) -> float:
    return envoyes * USD_PAR_JETON[0] + recus * USD_PAR_JETON[1]


def depense() -> float | None:
    try:
        n, usd = _lire()
    except BudgetAtteint:
        return None
    return n * USD_PAR_CARACTERE + usd


def _ajouter(caracteres: int, usd: float, limite: float | None = None):
    with _verrou:
        n, total = _lire()
        n, total = max(0, n + caracteres), max(0.0, total + usd)
        if limite is not None and n * USD_PAR_CARACTERE + total > limite:
            raise BudgetAtteint(f"plafond de {limite:g} $ atteint")
        _ecrire(n, total)


def reserver(caracteres: int, limite: float):
    """Compte la phrase avant l'appel : deux demandes simultanées ne peuvent pas dépasser ensemble."""
    _ajouter(caracteres, 0, limite)


def rendre(caracteres: int):
    """Seulement quand Mistral a refusé la demande, donc n'a rien facturé."""
    _ajouter(-caracteres, 0)


def engager(usd: float, limite: float):
    """Compte le coût maximal d'un appel de dialogue avant de l'envoyer."""
    _ajouter(0, usd, limite)


def solder(reserve: float, reel: float):
    """Remplace le coût réservé par le coût réel. Sans réponse, la réserve reste comptée : l'appel a pu être facturé."""
    _ajouter(0, reel - reserve)
