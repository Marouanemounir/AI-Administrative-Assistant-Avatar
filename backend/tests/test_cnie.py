"""Dossier de carte d'identité : règles, puis parcours complet avec les vrais spécimens."""
from datetime import date
from itertools import product

import pytest

from app import regles
from app.agent import dialogue, intentions
from app.connaissances import autre_demarche, chercher, requete
from app.regles import evaluer, fiche

from .test_dialogue import mistral  # noqa: F401
from .test_dossier import Parcours, client, ocr_une_seule_fois  # noqa: F401
from .test_regles import docs

ADULTE = ("acte_naissance", "certificat_residence", "photo_identite", "timbre")
PIECES = ("acte_naissance", "certificat_residence", "photo", "timbre_cnie")
ENFANT = ("acte_naissance_enfant", "certificat_residence_enfant", "photo", "timbre_cnie_enfant", "cnie_parent")


@pytest.fixture
def jour(monkeypatch):
    monkeypatch.setattr(regles, "aujourd_hui", lambda: date(2026, 12, 26))


def verdict(*types, motif="majeur", **k):
    return evaluer(fiche("cnie"), motif, docs(*(types or ADULTE), **{"timbre__montant": "75,00 DH", **k})).verdict


def enfant(ne, montant, **k):
    return verdict(*ADULTE, "cnie", motif="mineur", acte_naissance__date_naissance=ne, timbre__montant=montant, **k)


@pytest.mark.parametrize("motif,ne", [("majeur", "04/09/1998"), ("mineur", "10/05/2018")])
def test_complet_seulement_avec_toutes_les_pieces(jour, motif, ne):
    f = fiche("cnie")
    types = sorted(f.types)
    for choix in product([0, 1], repeat=len(types)):
        presents = {t for t, c in zip(types, choix) if c}
        attendu = all(set(p.types) & presents for p in f.pieces if p.motifs is None or motif in p.motifs)
        assert not presents or (verdict(*presents, motif=motif, acte_naissance__date_naissance=ne) == "COMPLET") == attendu, presents


@pytest.mark.parametrize("change,attendu", [
    ({}, "COMPLET"), ({"timbre__montant": "74 DH"}, "INCOMPLET"), ({"timbre__montant": "50 DH"}, "INCOMPLET"), ({"timbre__montant": None}, "À VÉRIFIER"),
    ({"certificat_residence__nom": "MODELE"}, "INCOMPLET"), ({"certificat_residence__prenom": "Nour"}, "INCOMPLET"),
    ({"certificat_residence__date_delivrance": "27/12/2026"}, "INCOMPLET"), ({"certificat_residence__date_delivrance": None}, "À VÉRIFIER"),
    ({"acte_naissance__date_naissance": "27/12/2008"}, "INCOMPLET"), ({"acte_naissance__date_naissance": "26/12/2008"}, "COMPLET"),
    ({"acte_naissance__date_naissance": "04/09/2998"}, "À VÉRIFIER")])
def test_personne_majeure(jour, change, attendu):
    assert verdict(**change) == attendu


@pytest.mark.parametrize("ne,montant,attendu", [
    ("27/12/2014", "50 DH", "COMPLET"),  # 11 ans, 12 ans demain
    ("26/12/2014", "50 DH", "INCOMPLET"),  # 12 ans aujourd'hui
    ("26/12/2014", "75 DH", "COMPLET"), ("27/12/2014", "49 DH", "INCOMPLET"), ("27/12/2014", None, "À VÉRIFIER"), (None, "50 DH", "À VÉRIFIER"),
    ("26/12/2008", "75 DH", "INCOMPLET"), ("27/12/2026", "50 DH", "À VÉRIFIER")])
def test_timbre_selon_l_age_de_l_enfant(jour, ne, montant, attendu):
    assert enfant(ne, montant) == attendu


def test_carte_du_representant(jour):
    assert enfant("10/05/2018", "50 DH", cnie__date_expiration="25/12/2026") == "INCOMPLET"
    # Le nom et la date de naissance du parent ne sont pas ceux de l'enfant : aucune comparaison
    assert enfant("10/05/2018", "50 DH", cnie__nom="AUTRE") == "COMPLET"


def test_tarif_sans_ses_reglages_refuse():
    with pytest.raises(ValueError):
        regles.Regle(id="X", controle="tarif_enfant", champs=["timbre.montant", "acte_naissance.date_naissance"], valeur=75, origine="projet", libelle="x", phrase="x")


def test_adulte_complet_valide_et_exporte():
    p = Parcours("majeur", "cnie")
    assert p.d["nom"] == "dossier de carte d'identité" and set(p.d["motifs"]) == {"majeur", "mineur"}
    assert "formulaire" not in p.d["types"] and "acte_naissance" in p.d["types"]
    p.deposer(*PIECES)
    assert p.d["verdict"] == "COMPLET" and p.d["brouillon"]["Lieu de naissance"] == "Villetest"
    assert "Adresse" in p.d["brouillon"] and "Ancien passeport" not in p.d["brouillon"]
    assert not any("représentant" in c for c in p.d["confirmations"])
    assert p.exporter().status_code == 409
    assert p.valider().status_code == 200
    r = p.exporter()
    assert r.content.startswith(b"%PDF") and "dossier-cnie.pdf" in r.headers["content-disposition"]
    assert "Carte nationale" in p.exporter("json").json()["demarche"]


def test_enfant_complet_puis_la_carte_du_parent_ne_sert_pas_a_un_adulte():
    p = Parcours("mineur", "cnie").deposer(*ENFANT)
    assert p.d["verdict"] == "COMPLET" and p.d["brouillon"]["Prénom"] == "Nour" and "Carte du représentant légal" in p.d["brouillon"]
    assert any("représentant" in c for c in p.d["confirmations"])
    p.poster("motif", {"motif": "majeur"})
    assert p.d["verdict"] == "INCOMPLET" and "Carte du représentant légal" not in p.d["brouillon"]


def test_l_avatar_montre_les_erreurs():
    p = Parcours("majeur", "cnie").deposer("acte_naissance", "certificat_residence_autre_nom", "photo", "timbre_cnie_enfant")
    assert {("timbre", "montant"), ("acte_naissance", "nom"), ("certificat_residence", "nom")} <= set(p.montre())
    p = Parcours("mineur", "cnie").deposer(*ENFANT[:4])
    assert p.montre() == [("liste", "carte_representant")]


def test_piece_d_une_autre_demarche():
    p = Parcours("majeur", "cnie").envoyer("formulaire")
    assert "pièces de la carte d'identité" in p.dit and p.d["documents"][0]["type"] == "autre" and p.d["documents"][0]["champs"] == []
    p = Parcours().envoyer("certificat_residence_autre_nom")
    assert p.d["documents"][0]["type"] in ("autre", "inconnu")


def test_motif_ou_type_d_une_autre_demarche_refuse():
    p = Parcours(None, "cnie")
    assert client.post(f"{p.url}/motif", json={"motif": "perte"}).status_code == 422
    assert client.post(f"{Parcours(None).url}/motif", json={"motif": "mineur"}).status_code == 422
    assert client.post("/api/dossiers", json={"demarche": "permis"}).status_code == 422
    p.envoyer("acte_naissance")
    doc = p.d["documents"][0]["id"]
    assert client.patch(f"{p.url}/documents/{doc}", json={"type": "passeport"}).status_code == 422


@pytest.mark.parametrize("q,attendu", [
    ("Personne majeure", ("motif", "majeur")), ("C'est pour mon fils de huit ans", ("motif", "mineur")), ("enfant", ("motif", "mineur")),
    ("Combien pour ma fille ?", ("question", None)), ("Quels papiers pour mon enfant", ("question", None)),
    ("Où en est mon dossier ?", ("statut", None)), ("Je veux renouveler mon passeport", ("question", None)), ("renouvellement", ("question", None))])
def test_intentions(q, attendu):
    assert intentions.comprendre(q, "cnie") == attendu


def test_la_question_porte_sur_la_carte():
    assert requete("Combien ça coûte ?", demarche="cnie") == "Combien ça coûte ? carte nationale d'identité"
    assert chercher("Combien ça coûte ?", "cnie").id == "cnie.cout"
    assert autre_demarche("Mon passeport", "cnie") and not autre_demarche("Ma carte", "cnie")
    p = Parcours(None, "cnie").poster("questions", {"texte": "Combien ça coûte ?"})
    assert "soixante-quinze" in p.dit and p.tour["citations"]


def test_consigne_du_llm(mistral):  # noqa: F811
    envois = mistral(passages=["cnie.delai"], reponse="Comptez trente jours de délai.")
    p = Parcours("majeur", "cnie").poster("questions", {"texte": "Quel est le délai ?"})
    assert "trente jours" in p.dit
    consigne = envois[0]["messages"][0]["content"]
    assert "dossier de carte nationale d'identité marocaine" in consigne and "{" not in consigne.split("PASSAGES")[0].replace(dialogue.CONSIGNE, "")
    assert envois[0]["response_format"]["json_schema"]["schema"]["properties"]["motif"]["enum"] == ["majeur", "mineur", "aucun"]


def test_aucune_donnee_lue_dans_ce_que_dit_l_avatar():
    p = Parcours("majeur", "cnie")
    for lot in (("acte_naissance", "certificat_residence_autre_nom"), PIECES):
        p.deposer(*lot)
        for d in p.d["documents"]:
            for c in d["champs"]:
                assert not (c["valeur"] and len(c["valeur"]) > 3 and c["valeur"].lower() in p.dit.lower())
