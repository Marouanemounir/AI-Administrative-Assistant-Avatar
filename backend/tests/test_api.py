import base64
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app import budget, levres, voix
from app.main import SONS, app

client = TestClient(app)
WAV = b"RIFF" + b"\0" * 60
CIBLE = {"document_id": "demande", "champ": "signature", "bbox": [.1, .2, .5, .3]}


@pytest.fixture
def sans_outils(monkeypatch):
    monkeypatch.setattr(voix, "piper", lambda t: WAV)
    monkeypatch.setattr(levres, "analyser", lambda w: [])


def cle(monkeypatch, reponse, **reglages):
    """Une fausse clé et une fausse réponse de Mistral. Renvoie les corps envoyés."""
    vus = []

    def post(url, **k):
        vus.append({"url": url, **k})
        return httpx.Response(**reponse, request=httpx.Request("POST", url))
    monkeypatch.setattr(voix, "reglages", lambda: {"MISTRAL_API_KEY": "secret-test", **reglages})
    monkeypatch.setattr(voix.httpx, "post", post)
    return vus


def test_mistral_recoit_voix_emotion_et_wav(monkeypatch, sans_outils):
    vus = cle(monkeypatch, {"status_code": 200, "json": {"audio_data": base64.b64encode(WAV).decode()}})
    r = client.post("/api/parler", json={"texte": "Bonjour", "expression": "souriante"}).json()
    assert r["voix"] == "mistral" and r["avertissement"] is None
    assert vus[0]["json"]["input"] == "[emotion=happy]Bonjour"
    assert vus[0]["json"]["language"] == "fr" and vus[0]["json"]["response_format"] == "wav"
    assert client.get(r["audio_url"]).content == WAV


@pytest.mark.parametrize("reponse", [{"status_code": 401}, {"status_code": 429}, {"status_code": 200, "json": {}},
                                     {"status_code": 200, "json": {"audio_data": base64.b64encode(b"ID3mp3").decode()}}])
def test_repli_local_annonce_sans_montrer_la_cle(monkeypatch, sans_outils, reponse):
    cle(monkeypatch, reponse)
    r = client.post("/api/parler", json={"texte": "Bonjour"})
    assert r.status_code == 200 and r.json()["voix"] == "piper"
    assert "Voix locale" in r.json()["avertissement"] and "secret-test" not in r.text


def test_sans_aucune_voix_erreur_claire(monkeypatch):
    monkeypatch.setattr(voix, "reglages", dict)

    def panne(t):
        raise OSError
    monkeypatch.setattr(voix, "piper", panne)
    r = client.post("/api/parler", json={"texte": "Bonjour"})
    assert r.status_code == 503 and "installer.ps1" in r.json()["detail"]


@pytest.mark.parametrize("corps", [
    {"texte": "   "}, {"texte": "a" * 401}, {"texte": "Ici", "geste": "pointer"}, {"texte": "Ici", "expression": "furieuse"},
    {"texte": "Ici", "geste": "pointer", "cible": {**CIBLE, "bbox": [.5, .2, .1, .3]}},
    {"texte": "Ici", "geste": "pointer", "cible": {**CIBLE, "bbox": [0, 0, 1, 1.4]}}])
def test_demandes_refusees(corps):
    assert client.post("/api/parler", json=corps).status_code == 422


def test_balises_du_texte_retirees():
    assert voix.sans_balises("[emotion=angry]Bonjour [pause]") == "Bonjour"


def test_toutes_les_formes_converties():
    v = levres.convertir([{"start": i / 10, "end": (i + 1) / 10, "value": x} for i, x in enumerate("ABCDEFGHX")])
    assert len(v) == 10 and v[-1].forme == "ferme"
    assert {x.forme for x in v} == {"aa", "ih", "ou", "oh", "ferme"}


def test_sons_limites_en_memoire(sans_outils, monkeypatch):
    monkeypatch.setattr(voix, "reglages", dict)
    for _ in range(45):
        client.post("/api/parler", json={"texte": "Bonjour"})
    assert len(SONS) == 40


@pytest.mark.skipif(not (voix.PIPER.exists() and levres.executable()), reason="outils non installés")
def test_chaine_locale_reelle(monkeypatch):
    monkeypatch.setattr(voix, "reglages", dict)
    r = client.post("/api/parler", json={"texte": "Il manque votre signature, juste ici.", "geste": "pointer", "cible": CIBLE}).json()
    assert r["synchro"] == "rhubarb" and len(r["visemes"]) > 8
    temps = [v["t"] for v in r["visemes"]]
    assert temps == sorted(temps) and json.dumps(r["cible"]["champ"]) == '"signature"'


BON = {"status_code": 200, "json": {"audio_data": base64.b64encode(WAV).decode()}}


def test_plafond_jamais_depasse(monkeypatch, sans_outils):
    # 100 caractères coûtent 0,0013 $ : trois phrases tiennent sous 0,004 $, pas quatre
    vus = cle(monkeypatch, BON, MISTRAL_BUDGET_USD="0.004")
    sources = [client.post("/api/parler", json={"texte": "a" * 100}).json() for _ in range(6)]
    assert [s["voix"] for s in sources] == ["mistral"] * 3 + ["piper"] * 3
    assert len(vus) == 3 and "plafond" in sources[-1]["avertissement"]
    assert sources[-1]["depense_usd"] <= 0.004


def test_plafond_tient_avec_des_demandes_simultanees():
    from concurrent.futures import ThreadPoolExecutor

    def essai(_):
        try:
            budget.reserver(100, 0.0131)
            return 1
        except budget.BudgetAtteint:
            return 0
    with ThreadPoolExecutor(8) as p:
        assert sum(p.map(essai, range(40))) == 10


def test_compteur_abime_bloque_la_depense(monkeypatch, sans_outils):
    vus = cle(monkeypatch, BON)
    budget.FICHIER.parent.mkdir()
    budget.FICHIER.write_text("{abime")
    assert client.post("/api/parler", json={"texte": "Bonjour"}).json()["voix"] == "piper" and not vus


@pytest.mark.parametrize("v,attendu", [("2", 2), ("0", 0), ("abc", 5), ("-1", 5), ("inf", 5), ("nan", 5)])
def test_plafond_lu_prudemment(v, attendu):
    assert budget.plafond({"MISTRAL_BUDGET_USD": v}) == attendu


def test_phrase_fixe_payee_une_fois_texte_libre_jamais_garde(monkeypatch, sans_outils):
    vus = cle(monkeypatch, BON)
    for _ in range(3):
        client.post("/api/parler", json={"texte": "Phrase fixe", "reutilisable": True})
    assert len(vus) == 1 and len(list(voix.CACHE.iterdir())) == 1
    client.post("/api/parler", json={"texte": "Texte saisi"})
    assert len(vus) == 2 and len(list(voix.CACHE.iterdir())) == 1


def test_refus_de_mistral_non_compte(monkeypatch, sans_outils):
    cle(monkeypatch, {"status_code": 401})
    assert client.post("/api/parler", json={"texte": "Bonjour"}).json()["depense_usd"] == 0


def test_voix_clonee_prioritaire_puis_retirable(monkeypatch, tmp_path):
    f = tmp_path / "identifiant.txt"
    monkeypatch.setattr(voix, "dotenv_values", lambda _: {"MISTRAL_VOIX": "voix_env"})
    monkeypatch.setattr(voix, "VOIX_CLONEE", f)
    assert voix.reglages()["MISTRAL_VOIX"] == "voix_env"
    f.write_text("voix_clonee\n", encoding="utf-8")
    assert voix.reglages()["MISTRAL_VOIX"] == "voix_clonee"
    f.write_text("", encoding="utf-8")
    assert voix.reglages()["MISTRAL_VOIX"] == "voix_env"
