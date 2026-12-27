"""Plafond local de dépense pour la voix Mistral. Ne voit pas les autres usages de la même clé."""
import json
import os
from pathlib import Path
from threading import Lock

FICHIER = Path(__file__).resolve().parents[2] / ".local/depenses.json"
USD_PAR_CARACTERE = 13 / 1_000_000  # Voxtral Mini TTS 3.1, tarif relevé le 26/12/2026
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


def _lire() -> int:
    if not FICHIER.exists():
        return 0
    try:
        n = json.loads(FICHIER.read_text(encoding="utf-8"))["caracteres"]
        if isinstance(n, int) and n >= 0:
            return n
    except (OSError, ValueError, KeyError, TypeError):
        pass
    # Compteur abîmé : on ne sait plus combien a été dépensé, donc on ne dépense plus
    raise BudgetAtteint("compteur de dépense illisible (.local/depenses.json)")


def _ecrire(n: int):
    FICHIER.parent.mkdir(exist_ok=True)
    tmp = FICHIER.with_suffix(".tmp")
    tmp.write_text(json.dumps({"caracteres": n}), encoding="utf-8")
    os.replace(tmp, FICHIER)


def depense() -> float | None:
    try:
        return _lire() * USD_PAR_CARACTERE
    except BudgetAtteint:
        return None


def reserver(caracteres: int, limite: float):
    """Compte la phrase avant l'appel : deux demandes simultanées ne peuvent pas dépasser ensemble."""
    with _verrou:
        n = _lire() + caracteres
        if n * USD_PAR_CARACTERE > limite:
            raise BudgetAtteint(f"plafond de {limite:g} $ atteint")
        _ecrire(n)


def rendre(caracteres: int):
    """Seulement quand Mistral a refusé la demande, donc n'a rien facturé."""
    with _verrou:
        _ecrire(max(0, _lire() - caracteres))
