"""Moteur de règles, sans OCR. Le défaut le plus grave est de déclarer complet un dossier qui ne l'est pas."""
from datetime import date
from itertools import product

import pytest

from app import regles
from app.contrats import Champ, Document
from app.regles import evaluer, fiche

JOUR = date(2026, 12, 26)
BON = {
    "cnie": {"nom": "EXEMPLE", "prenom": "Salma", "date_naissance": "04/09/1998", "numero": "XX000001", "date_expiration": "12/03/2031"},
    "formulaire": {"nom": "Exemple", "prenom": "SALMA", "date_naissance": "04/09/1998", "numero_cnie": "XX000001", "motif": "Renouvellement",
                   "date_signature": "20/12/2026", "signature": "oui"},
    "timbre": {"montant": "500,00 DH", "reference": "T1", "date_paiement": "19/12/2026"}, "photo_identite": {},
    "passeport": {"nom": "EXEMPLE", "prenom": "Salma", "numero": "ZZ0000001", "date_expiration": "02/02/2027"},
    "declaration_perte": {"nom": "EXEMPLE", "prenom": "Salma", "numero_passeport": "ZZ0000001", "date_declaration": "18/12/2026"},
    "acte_naissance": {"nom": "EXEMPLE", "prenom": "Salma", "date_naissance": "04/09/1998", "lieu_naissance": "Villetest", "numero_acte": "T-1"},
    "certificat_residence": {"nom": "Exemple", "prenom": "SALMA", "adresse": "12 rue X", "date_delivrance": "15/12/2026"},
    "certificat_medical": {"nom": "EXEMPLE", "prenom": "Salma", "aptitude": "Apte à la conduite", "date_delivrance": "15/12/2026"},
    "permis": {"numero": "PC417352", "nom": "EXEMPLE", "prenom": "Salma", "date_naissance": "04/09/1998"},
}


@pytest.fixture(autouse=True)
def jour(monkeypatch):
    monkeypatch.setattr(regles, "aujourd_hui", lambda: JOUR)


def docs(*types, confiance=1.0, corrige=False, **change):
    """docs("cnie", cnie__nom="X") : documents justes, sauf les champs donnés."""
    r = []
    for t in types:
        champs = {**BON[t], **{k.split("__")[1]: v for k, v in change.items() if k.split("__")[0] == t}}
        r.append(Document(id=t, type=t, libelle=t, confiance=1, largeur=9, hauteur=9, champs=[
            Champ(id=f"{t}.{n}", nom=n, libelle=n, valeur=v, bbox=(.1, .1, .2, .2), corrige=corrige,
                  confiance=confiance if f"{t}__{n}" in change else 1.0) for n, v in champs.items()]))
    return r


RENOUV = ("cnie", "formulaire", "timbre", "photo_identite", "passeport")


def verdict(*types, motif="renouvellement", **k):
    return evaluer(fiche(), motif, docs(*(types or RENOUV), **k)).verdict


def test_dossiers_complets():
    assert verdict() == "COMPLET"
    assert verdict(*RENOUV[:4], motif="premiere", formulaire__motif="Première demande") == "COMPLET"
    assert verdict(*RENOUV[:4], "declaration_perte", motif="perte", formulaire__motif="Perte ou vol") == "COMPLET"
    # La fiche accepte un justificatif du sort de l'ancien passeport
    assert verdict(*RENOUV[:4], "declaration_perte") == "COMPLET"


@pytest.mark.parametrize("motif", ["premiere", "renouvellement", "perte"])
def test_jamais_complet_s_il_manque_une_piece(motif):
    texte = fiche().motifs[motif]
    types = sorted(fiche().types)
    for choix in product([0, 1], repeat=len(types)):
        presents = {t for t, c in zip(types, choix) if c}
        r = evaluer(fiche(), motif, docs(*presents, formulaire__motif=texte))
        attendu = all(set(p.types) & presents for p in fiche().pieces if p.motifs is None or motif in p.motifs)
        assert (r.verdict == "COMPLET") == attendu, presents


@pytest.mark.parametrize("change,attendu", [
    ({"cnie__date_expiration": "26/12/2026"}, "COMPLET"), ({"cnie__date_expiration": "25/12/2026"}, "INCOMPLET"),
    ({"formulaire__signature": ""}, "INCOMPLET"), ({"formulaire__signature": None}, "À VÉRIFIER"),
    ({"formulaire__date_signature": "27/12/2026"}, "INCOMPLET"), ({"formulaire__date_signature": "illisible"}, "À VÉRIFIER"),
    ({"timbre__montant": "300 DH"}, "INCOMPLET"), ({"timbre__montant": None}, "À VÉRIFIER"),
    ({"formulaire__motif": "Première demande"}, "INCOMPLET"), ({"formulaire__nom": "MODELE"}, "INCOMPLET"),
    ({"formulaire__nom": "EXEMPIE"}, "À VÉRIFIER"), ({"formulaire__numero_cnie": "XX000007"}, "À VÉRIFIER"),
    ({"passeport__nom": "MODELE"}, "INCOMPLET"),
    ({"cnie__date_naissance": "26/12/2008", "formulaire__date_naissance": "26/12/2008"}, "COMPLET"),
    ({"cnie__date_naissance": "27/12/2008", "formulaire__date_naissance": "27/12/2008"}, "INCOMPLET")])
def test_chaque_regle(change, attendu):
    assert verdict(**change) == attendu


@pytest.mark.parametrize("champ", [f"{t}.{n}" for t in RENOUV for n in BON[t]])
def test_un_doute_sur_un_champ_empeche_complet(champ):
    """Même sans règle : le numéro de l'ancien passeport, mal lu, partait dans le formulaire prérempli."""
    t, n = champ.split(".")
    assert verdict(confiance=.5, **{f"{t}__{n}": BON[t][n]}) == "À VÉRIFIER"


def test_deux_valeurs_relues_mais_differentes_ne_sont_plus_un_doute():
    assert verdict(corrige=True, formulaire__nom="EXEMPIE") == "INCOMPLET"


def test_sans_motif_pas_de_verdict():
    assert verdict(motif=None) is None


def test_document_illisible_ou_hors_sujet_ne_compte_pas():
    d = docs(*RENOUV)
    d[2] = d[2].model_copy(update={"lisible": False})
    assert evaluer(fiche(), "renouvellement", d).verdict == "INCOMPLET"


def test_fiche_malveillante_refusee():
    with pytest.raises(ValueError):
        regles.Regle(id="X", controle="__import__('os')", champs=["cnie.nom"], origine="projet", libelle="x", phrase="x")
