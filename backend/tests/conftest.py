from pathlib import Path

import pytest

from app import budget, ecoute, voix
from app.agent import dialogue
from app.dossiers import RESERVE

SPECIMENS = Path(__file__).resolve().parents[2] / "donnees/specimens"


@pytest.fixture(autouse=True)
def isole(monkeypatch, tmp_path):
    """Aucun test ne touche au vrai compteur, au vrai cache ni au réseau."""
    def interdit(*a, **k):
        raise AssertionError("appel réseau réel pendant un test")
    monkeypatch.setattr(budget, "FICHIER", tmp_path / "local/depenses.json")
    monkeypatch.setattr(voix, "CACHE", tmp_path / "voix")
    monkeypatch.setattr(dialogue, "reglages", dict)  # sans clé : la recherche locale répond
    monkeypatch.setattr(ecoute, "reglages", dict)
    monkeypatch.setattr(voix.httpx, "post", interdit)
    yield
    for id_ in list(RESERVE.tous):
        RESERVE.supprimer(id_)
