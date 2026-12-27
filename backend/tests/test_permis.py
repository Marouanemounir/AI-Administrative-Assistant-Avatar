"""Dossier de permis (renouvellement, perte ou vol) : règles, puis parcours complet avec les vrais spécimens."""
from datetime import date
from itertools import product

import pytest

from app import regles
from app.agent import intentions
from app.connaissances import chercher, peut_annoncer, requete, trouver
from app.regles import evaluer, fiche

from .test_dialogue import mistral, poser  # noqa: F401
from .test_dossier import Parcours, client, ocr_une_seule_fois  # noqa: F401
from .test_regles import docs

COMMUN = ("formulaire", "cnie", "certificat_medical", "timbre")
RENOUV = (*COMMUN, "permis")
PERTE = (*COMMUN, "photo_identite", "declaration_perte")
PIECES = ("demande_permis", "cnie", "certificat_medical", "recu_permis", "permis")
PIECES_PERTE = ("demande_permis_perte", "cnie", "certificat_medical", "recu_permis", "photo", "declaration_perte_permis")


@pytest.fixture
def jour(monkeypatch):
    monkeypatch.setattr(regles, "aujourd_hui", lambda: date(2026, 12, 26))


def evalue(*types, motif="renouvellement", **k):
    ecrit = {"renouvellement": "Renouvellement", "perte": "Perte ou vol"}[motif]
    return evaluer(fiche("permis"), motif, docs(*(types or RENOUV), **{"timbre__montant": "100 DH", "formulaire__motif": ecrit, **k}))


def verdict(*types, **k):
    return evalue(*types, **k).verdict


@pytest.mark.parametrize("motif", ["renouvellement", "perte"])
def test_complet_seulement_avec_toutes_les_pieces(jour, motif):
    f = fiche("permis")
    types = sorted(f.types)
    for choix in product([0, 1], repeat=len(types)):
        presents = {t for t, c in zip(types, choix) if c}
        if presents:
            attendu = all(set(p.types) & presents for p in f.pieces if p.motifs is None or motif in p.motifs)
            assert (verdict(*presents, motif=motif) == "COMPLET") == attendu, presents


@pytest.mark.parametrize("change,attendu", [
    ({"certificat_medical__date_delivrance": "26/09/2026"}, "COMPLET"),  # trois mois, jour pour jour
    ({"certificat_medical__date_delivrance": "25/09/2026"}, "INCOMPLET"), ({"certificat_medical__date_delivrance": "26/12/2025"}, "INCOMPLET"),
    ({"certificat_medical__date_delivrance": "27/12/2026"}, "INCOMPLET"), ({"certificat_medical__date_delivrance": None}, "À VÉRIFIER"),
    ({"certificat_medical__aptitude": "Inapte à la conduite"}, "INCOMPLET"), ({"certificat_medical__aptitude": "Non apte"}, "INCOMPLET"),
    ({"certificat_medical__aptitude": "Apte avec correction"}, "COMPLET"), ({"certificat_medical__aptitude": "À revoir"}, "À VÉRIFIER"),
    ({"certificat_medical__nom": "MODELE"}, "INCOMPLET"), ({"permis__nom": "MODELE"}, "INCOMPLET"), ({"permis__date_naissance": "05/09/1998"}, "À VÉRIFIER"),
    ({"timbre__montant": "99 DH"}, "INCOMPLET"), ({"timbre__montant": "250 DH"}, "COMPLET"), ({"formulaire__signature": ""}, "INCOMPLET"),
    ({"formulaire__motif": "Perte ou vol"}, "INCOMPLET"), ({"formulaire__motif": "Première demande"}, "INCOMPLET"),
    ({"cnie__date_expiration": "25/12/2026"}, "INCOMPLET")])
def test_chaque_regle(jour, change, attendu):
    assert verdict(**change) == attendu


def test_le_certificat_en_fin_de_mois(monkeypatch):
    monkeypatch.setattr(regles, "aujourd_hui", lambda: date(2027, 2, 28))
    assert verdict(certificat_medical__date_delivrance="30/11/2026") == "COMPLET"
    monkeypatch.setattr(regles, "aujourd_hui", lambda: date(2027, 3, 1))
    assert verdict(certificat_medical__date_delivrance="30/11/2026") == "INCOMPLET"


def test_carte_ou_passeport(jour):
    sans = ("formulaire", "certificat_medical", "timbre", "permis")
    assert verdict("passeport", *sans) == "COMPLET"
    assert verdict("passeport", *sans, passeport__date_expiration="25/12/2026") == "INCOMPLET"
    assert verdict("passeport", *sans, passeport__nom="MODELE") == "INCOMPLET"
    # Le dernier document d'identité déposé compte
    assert verdict("cnie", *sans, "passeport", cnie__date_expiration="25/12/2026") == "COMPLET"
    assert verdict("passeport", *sans, "cnie", cnie__date_expiration="25/12/2026") == "INCOMPLET"


@pytest.mark.parametrize("id_", ["passeport", "cnie", "permis"])
def test_toutes_les_lignes_tiennent_sur_la_feuille(id_):
    f = fiche(id_)
    for m in f.motifs:
        b = [p.bbox for p in evaluer(f, m, []).pieces]
        assert max(x[3] for x in b) <= 1 and all(x[3] < y[1] for x, y in zip(b, b[1:]))


def test_renouvellement_complet_valide_et_exporte():
    p = Parcours("renouvellement", "permis").deposer(*PIECES)
    assert p.d["types"]["timbre"] == "Reçu de paiement" and p.d["types"]["passeport"] == "Passeport"
    assert "Reçu de paiement" in {x["libelle"] for x in p.d["documents"]}
    assert p.d["verdict"] == "COMPLET" and p.d["brouillon"]["Numéro du permis"] == "PC417352"
    assert not any("pte à la conduite" in v for v in p.d["brouillon"].values())
    assert p.exporter().status_code == 409
    assert p.valider().status_code == 200
    r = p.exporter()
    assert r.content.startswith(b"%PDF") and "dossier-permis.pdf" in r.headers["content-disposition"]


def test_perte_complete():
    p = Parcours("perte", "permis").deposer(*PIECES_PERTE[:-1])
    assert p.d["verdict"] == "INCOMPLET" and p.montre() == [("liste", "declaration_perte")]
    p.deposer(PIECES_PERTE[-1])
    assert "31e7e316" in p.d["source"]["url"] and "e043c7c8" in Parcours("renouvellement", "permis").d["source"]["url"]
    assert p.d["verdict"] == "COMPLET" and p.d["brouillon"]["Numéro du permis"] == "PC417352"


@pytest.mark.parametrize("bon,mauvais,montre", [
    ("certificat_medical", "certificat_medical_ancien", ("certificat_medical", "date_delivrance")),
    ("certificat_medical", "certificat_medical_inapte", ("certificat_medical", "aptitude")),
    ("recu_permis", "recu_permis_faible", ("timbre", "montant")), ("permis", "permis_autre_nom", ("permis", "nom"))])
def test_l_avatar_montre_l_erreur(bon, mauvais, montre):
    p = Parcours("renouvellement", "permis").deposer(*[mauvais if x == bon else x for x in PIECES])
    assert p.d["verdict"] == "INCOMPLET" and montre in p.montre()
    for d in p.d["documents"]:
        for c in d["champs"]:
            assert not (c["valeur"] and len(c["valeur"]) > 3 and c["nom"] != "motif" and c["valeur"].lower() in p.dit.lower())


@pytest.mark.parametrize("q,attendu", [
    ("Je veux renouveler mon permis", ("motif", "renouvellement")), ("Permis perdu ou volé", ("motif", "perte")), ("perte", ("motif", "perte")),
    ("C'est mon premier permis", ("question", None)), ("première demande", ("question", None)), ("Je veux renouveler mon passeport", ("question", None)),
    ("Combien coûte le renouvellement ?", ("question", None)), ("Où en est mon dossier ?", ("statut", None))])
def test_intentions(q, attendu):
    assert intentions.comprendre(q, "permis") == attendu


def test_la_question_suit_le_motif():
    assert requete("Combien ça coûte ?", demarche="permis", motif="perte").endswith("duplicata du permis de conduire perdu ou volé")
    assert chercher("Combien ça coûte ?", "permis", "perte").id == "permis_perte.cout"
    assert chercher("Combien ça coûte ?", "permis", "renouvellement").id == "permis_renouvellement.cout"
    assert "permis_perte.cout" in [e.id for e in trouver("Combien ça coûte ?", demarche="permis", motif="perte")]


def test_perdre_ses_points_ne_choisit_pas_le_motif(mistral):  # noqa: F811
    assert not peut_annoncer("J'ai perdu les points de mon permis", "permis") and peut_annoncer("J'ai perdu mon permis", "permis")
    mistral(intention="motif", motif="perte")
    assert poser("J'ai perdu tous mes points", Parcours(None, "permis")).d["motif"] is None
    assert poser("J'ai perdu mon permis", Parcours(None, "permis")).d["motif"] == "perte"


def test_consigne_du_llm(mistral):  # noqa: F811
    envois = mistral(passages=["permis_renouvellement.delai"], reponse="Comptez soixante jours.")
    poser("Combien de jours ?", Parcours("renouvellement", "permis"))
    consigne = envois[0]["messages"][0]["content"]
    assert "duplicata du permis de conduire marocain" in consigne and "Motif choisi : Permis abîmé ou expiré" in consigne
    assert envois[0]["response_format"]["json_schema"]["schema"]["properties"]["motif"]["enum"] == ["renouvellement", "perte", "aucun"]


def test_motif_refuse():
    assert client.post(f"{Parcours(None, 'permis').url}/motif", json={"motif": "premiere"}).status_code == 422
