"""Dialogue avec Groq ou Mistral, avec de fausses réponses : aucun appel réel, aucune dépense."""
import json

import httpx
import pytest

from app import budget
from app.agent import dialogue
from app.connaissances import base, chercher, requete, trouver, vecteurs
from app.regles import fiche

from .test_dossier import BASE, Parcours, ocr_une_seule_fois  # noqa: F401


@pytest.fixture
def mistral(monkeypatch):
    """Branche une fausse réponse et garde ce qui a été envoyé."""
    envois, adresses = [], []

    def brancher(intention="question", passages=(), reponse="", motif=None, code=200, contenu=None, budget_usd="5", llm="mistral"):
        monkeypatch.setattr(dialogue, "reglages", lambda: {"MISTRAL_API_KEY": "fausse-mistral", "GROQ_API_KEY": "fausse-groq", "MISTRAL_BUDGET_USD": budget_usd, "LLM_REDACTION": llm})
        corps = contenu or json.dumps({"intention": intention, "motif": motif, "passages": list(passages), "reponse": reponse})

        def post(url, **k):
            envois.append(k["json"])
            adresses.append((url, k["headers"]["Authorization"]))
            return httpx.Response(code, headers={"retry-after": "7"} if code == 429 else {}, request=httpx.Request("POST", url), json={"choices": [{"message": {"content": corps}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 100}})
        monkeypatch.setattr(dialogue.httpx, "post", post)
        return envois
    brancher.adresses = adresses
    return brancher


def poser(q, p=None):
    return (p or Parcours(None)).poster("questions", {"texte": q})


def test_reponse_libre_avec_sa_source(mistral):
    mistral(passages=["passeport.delai"], reponse="Comptez quinze jours de délai.")
    p = poser("Ce sera long ?")
    assert p.dit == "Comptez quinze jours de délai." and p.tour["avertissement"] is None
    assert [c["titre"] for c in p.tour["citations"]] == ["Passeport : Délai"] and p.tour["phrases"][0]["reutilisable"] is False
    assert budget.depense() == pytest.approx(1000 * .15e-6 + 100 * .6e-6)


@pytest.mark.parametrize("texte", ["Le délai est de 3 jours.", "Le délai annoncé est de trois jours.", "Le délai est toujours de quinze jours.", "Il n'y a pas de délai annoncé.", "Passeport.delai", "Votre passeport est accordé, félicitations, voyagez tranquillement !", ""])
def test_texte_qui_s_eloigne_de_la_fiche_remplace_par_le_passage(mistral, texte):
    mistral(passages=["passeport.delai"], reponse=texte)
    assert poser("Ce sera long ?").dit == "Le délai annoncé est de quinze jours."


@pytest.mark.parametrize("passages", [[], ["invente"]])
def test_sans_source_l_avatar_dit_qu_il_ne_sait_pas(mistral, passages):
    mistral(passages=passages, reponse="Le guichet ouvre à neuf heures.")
    p = poser("Quand ouvre le guichet ?")
    assert "Je ne sais pas" in p.dit and p.tour["citations"] == []


def test_aucune_donnee_du_dossier_n_est_envoyee(mistral):
    p = Parcours().deposer(*BASE)
    envois = mistral(passages=["passeport.cnie"], reponse="Il faut une copie de la carte.")
    poser("Je suis Salma EXEMPLE, née le 04/09/1998, carte XX000001, tél 06 12 34 56 78, a@b.ma. Que dois-je copier ?", p)
    poser("Et ensuite ?", p)
    envoye = json.dumps(envois, ensure_ascii=False)
    for v in [*p.d["brouillon"].values(), "Salma", "EXEMPLE", "1998", "XX000001", "34 56", "a@b.ma", p.d["id"]]:
        assert v in ("Renouvellement", fiche().titre) or v not in envoye, v
    assert "[masqué]" in envoye and len(envois[1]["messages"]) == 4  # l'échange précédent suit


def test_mistral_ne_decide_ni_verdict_ni_changement_de_motif(mistral):
    p = Parcours().deposer(*BASE)
    mistral(intention="motif", motif="perte")
    poser("Finalement on me l'a pris", p)
    assert p.d["motif"] == "renouvellement" and p.d["etape"] == "validation" and p.valider().status_code == 200
    q = Parcours(None)
    poser("On me l'a pris", q)
    assert q.d["motif"] == "perte" and q.d["verdict"] == "INCOMPLET"
    mistral(intention="statut")
    assert "incomplet" in poser("J'ai oublié un papier ?", q.deposer("cnie")).dit


@pytest.mark.parametrize("panne", [{"code": 401}, {"code": 503}, {"contenu": "pas du JSON"}, {"budget_usd": "0"}])
def test_panne_ou_plafond_la_fiche_locale_repond(mistral, panne):
    envois = mistral(**panne)
    p = poser("Combien coûte le passeport ?")
    assert "cinq cents" in p.dit and p.tour["citations"] and "Réponse prise dans la fiche" in p.tour["avertissement"]
    assert bool(envois) == ("budget_usd" not in panne)
    if panne.get("code") == 401 or "budget_usd" in panne:
        assert budget.depense() == pytest.approx(0)


def test_voix_et_dialogue_partagent_le_plafond():
    budget.reserver(100, 1)
    with pytest.raises(budget.BudgetAtteint):
        budget.engager(.001, .002)
    budget.engager(.0005, .002)
    with pytest.raises(budget.BudgetAtteint):
        budget.reserver(100, .002)
    budget.solder(.0005, 0)
    assert budget.depense() == pytest.approx(.0013)


def test_ancien_compteur_garde_sa_depense():
    budget.FICHIER.parent.mkdir(exist_ok=True)
    budget.FICHIER.write_text('{"caracteres": 1000}')
    budget.engager(.001, 5)
    assert budget.depense() == pytest.approx(.014)


def test_les_nombres_courts_restent_lisibles():
    assert dialogue.masquer("Un timbre de 500 DH, photo 35 x 45 ?") == "Un timbre de 500 DH, photo 35 x 45 ?"


def test_seuls_les_passages_trouves_partent(mistral):
    envois = mistral(passages=["permis_perte.pieces"], reponse="Il faut la déclaration de perte ou de vol.")
    p = poser("J'ai perdu mon permis de conduire")
    consigne = envois[0]["messages"][0]["content"]
    assert consigne.count("\n[") == 5 < len(base()) and "[permis_perte.pieces]" in consigne
    assert p.d["motif"] is None and "31e7e316" in p.tour["citations"][0]["url"]


def test_renouveler_un_permis_ne_change_pas_le_dossier(mistral):
    p = Parcours("premiere")
    envois = mistral(intention="motif", motif="renouvellement")
    poser("Je veux renouveler mon permis de conduire expiré", p)
    assert p.d["motif"] == "premiere" and "motif" not in envois[0]["response_format"]["json_schema"]["schema"]["properties"]["intention"]["enum"]


def test_perdre_ses_points_ne_change_pas_le_motif(mistral):
    mistral(intention="motif", motif="perte", llm="groq")
    assert poser("J'ai perdu tous mes points").d["motif"] is None


def test_question_de_suite_complete():
    assert requete("Et pour le permis ?", "Combien coûte le passeport ?") == "Combien coûte le ? Et pour le permis ?"
    assert requete("Combien ça coûte ?") == "Combien ça coûte ? passeport"
    assert requete("Quel est le délai pour la carte nationale ?", "Où déposer ?") == "Quel est le délai pour la carte nationale ?"


def test_sans_embeddings_la_recherche_par_mots_repond(monkeypatch):
    monkeypatch.setattr(vecteurs, "pret", lambda: False)
    assert "cnie.cout" in [e.id for e in trouver("Combien coûte la carte nationale ?")]
    assert chercher("J'ai perdu mon passeport, que faire ?").id == "passeport.perte"
    assert chercher("On m'a volé mon permis").id.startswith("permis")
    assert chercher("Combien coûte un visa pour la France ?") is None


def test_chaque_passage_a_une_source_officielle():
    assert len(base()) == 44 and all(e.source.url.startswith("https://www.idarati.ma/") and e.source.consulte_le for e in base())


@pytest.mark.skipif(not (vecteurs.DOSSIER / vecteurs.FICHIER).exists(), reason="embeddings non installés")
def test_le_sens_trouve_sans_mot_commun():
    assert "cnie_etranger_renouvellement.perte" in [e.id for e in trouver("On m'a dérobé ma carte nationale en Allemagne", nombre=3)]


def test_groq_par_defaut_sans_toucher_au_credit_mistral(mistral):
    envois = mistral(passages=["passeport.delai"], reponse="Comptez quinze jours de délai.", motif="aucun", llm="")
    p = poser("Ce sera long ?")
    assert p.dit == "Comptez quinze jours de délai." and p.tour["citations"]
    assert mistral.adresses == [("https://api.groq.com/openai/v1/chat/completions", "Bearer fausse-groq")]
    assert envois[0]["model"] == "openai/gpt-oss-120b" and budget.depense() == 0


@pytest.mark.parametrize("panne", [{"code": 429}, {"code": 401}, {"code": 503}, {"contenu": "{}"}])
def test_panne_de_groq_n_appelle_jamais_mistral(mistral, panne):
    mistral(llm="groq", **panne)
    p = poser("Combien coûte le passeport ?")
    assert "cinq cents" in p.dit and "Groq" in p.tour["avertissement"] and "fausse" not in p.tour["avertissement"]
    assert len(mistral.adresses) == 1 and "groq" in mistral.adresses[0][0] and budget.depense() == 0


def test_sans_cle_groq_mistral_n_est_pas_utilise(monkeypatch):
    monkeypatch.setattr(dialogue, "reglages", lambda: {"MISTRAL_API_KEY": "fausse"})
    assert "aucune clé Groq" in poser("Combien coûte le passeport ?").tour["avertissement"]
