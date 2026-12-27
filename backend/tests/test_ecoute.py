"""Écoute, avec de fausses réponses : aucun appel réel."""
import httpx
import pytest
from fastapi.testclient import TestClient

from app import budget, ecoute
from app.main import app

client = TestClient(app)
WEBM = b"\x1a\x45\xdf\xa3" + b"\0" * 60


def segment(texte, silence=.01, sur=-.1):
    return {"text": texte, "no_speech_prob": silence, "avg_logprob": sur}


@pytest.fixture
def groq(monkeypatch):
    vus = []

    def brancher(*segments, code=200, contenu=None):
        def post(url, **k):
            vus.append({"url": url, **k})
            return httpx.Response(code, json=contenu if contenu is not None else {"segments": list(segments)}, request=httpx.Request("POST", url))
        monkeypatch.setattr(ecoute, "reglages", lambda: {"GROQ_API_KEY": "fausse-groq", "MISTRAL_API_KEY": "fausse-mistral"})
        monkeypatch.setattr(ecoute.httpx, "post", post)
        return vus
    return brancher


def envoyer(son=WEBM):
    id_ = client.post("/api/dossiers").json()["dossier"]["id"]
    return client.post(f"/api/dossiers/{id_}/ecoute", files={"son": ("nom.exe", son, "text/plain")})


def test_le_texte_revient_sans_depense_mistral(groq):
    vus = groq(segment(" Combien coûte"), segment(" le passeport ?"))
    assert envoyer().json() == {"texte": "Combien coûte le passeport ?"}
    assert vus[0]["url"].startswith("https://api.groq.com/") and vus[0]["files"]["file"][0] == "question.webm"
    assert vus[0]["data"]["language"] == "fr" and budget.depense() == 0


@pytest.mark.parametrize("s", [segment(""), segment(" Merci.", .9, -.9), segment(" Sous-titres réalisés par la communauté d'Amara.org"), segment(" " + ecoute.VOCABULAIRE)])
def test_silence_n_invente_pas_de_question(groq, s):
    groq(s)
    r = envoyer()
    assert r.status_code == 422 and "entendu" in r.json()["detail"]


def test_un_seul_mot_du_vocabulaire_reste_une_question(groq):
    groq(segment(" Permis de conduire."))
    assert envoyer().json()["texte"] == "Permis de conduire."


@pytest.mark.parametrize("panne", [{"code": 401}, {"code": 429}, {"code": 503}, {"contenu": {}}, {"contenu": []}])
def test_panne_propose_le_clavier_sans_montrer_la_cle(groq, panne):
    vus = groq(**panne)
    r = envoyer()
    assert r.status_code == 503 and "Écrivez votre question" in r.json()["detail"] and "fausse" not in r.text
    assert len(vus) == 1


def test_sans_cle_aucun_envoi():
    assert envoyer().status_code == 503


def test_fichier_refuse_avant_envoi(groq):
    vus = groq(segment("Bonjour"))
    assert envoyer(b"MZ" + b"\0" * 60).status_code == 422
    assert envoyer(WEBM + b"\0" * ecoute.OCTETS_MAX).status_code == 413
    assert vus == []


def test_dossier_absent(groq):
    vus = groq(segment("Bonjour"))
    assert client.post("/api/dossiers/inconnu/ecoute", files={"son": ("a", WEBM)}).status_code == 404 and vus == []


def test_texte_trop_long_coupe_comme_une_question(groq):
    groq(segment("a" * 900))
    assert len(envoyer().json()["texte"]) == 300
