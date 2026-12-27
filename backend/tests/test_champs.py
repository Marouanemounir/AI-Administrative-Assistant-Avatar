"""Champs du modèle entraîné : la règle qui le combine avec les libellés. Aucun fichier du modèle n'est nécessaire, sauf pour le dernier test."""
import pytest

from app.contrats import Champ
from app.perception import champs
from app.perception.ocr import Ligne


def fusion(monkeypatch, type_, nom, modele, libelle=None, confiance=.96):
    monkeypatch.setattr(champs, "etiqueter", lambda *_: {champs.ETIQUETTE.get((type_, nom), nom): (modele, .97, (10, 10, 50, 20))} if modele else {})
    c = Champ(id=nom, nom=nom, libelle=nom, valeur=libelle, confiance=confiance if libelle else 0, bbox=(0, 0, .5, .5))
    return champs.fusionner(type_, [c], [], 100, 100)[0]


def test_accord_ou_libelle_inconnu(monkeypatch):
    for libelle in ("EXEMPLE", None):
        c = fusion(monkeypatch, "cnie", "nom", "EXEMPLE", libelle)
        assert (c.valeur, c.confiance) == ("EXEMPLE", .97) and c.bbox[0] == pytest.approx(.085)


def test_un_doute_demande_une_confirmation(monkeypatch):
    assert fusion(monkeypatch, "cnie", "nom", "EXEMPLE", "MODELE").confiance < .9  # désaccord
    assert fusion(monkeypatch, "cnie", "date_naissance", "10/o9/1998").confiance < .9  # lettre o lue à la place de zéro
    assert fusion(monkeypatch, "cnie", "date_naissance", "10/o9/1998", "10/o9/1998").confiance < .9  # même faute deux fois
    c = fusion(monkeypatch, "cnie", "numero", None, "Téléphone")  # mauvais format, une seule lecture
    assert c.valeur is None and c.bbox is not None
    assert fusion(monkeypatch, "cnie", "nom", None).valeur is None


def test_une_seule_lecture_bien_formee_suffit(monkeypatch):
    c = fusion(monkeypatch, "passeport", "numero", None, "ZZ4170352")
    assert (c.valeur, c.confiance) == ("ZZ4170352", .96)


def test_deux_ecritures_de_la_meme_date_sont_d_accord(monkeypatch):
    assert fusion(monkeypatch, "cnie", "date_naissance", "04-09-1998", "04/09/1998").confiance == .97


def test_la_signature_reste_une_mesure_d_encre(monkeypatch):
    c = fusion(monkeypatch, "formulaire", "signature", "oui", "", .95)
    assert c.valeur == ""


def test_sans_fichiers_les_libelles_restent(monkeypatch, tmp_path):
    monkeypatch.setattr(champs, "DOSSIER", tmp_path)
    for f in (champs.pret, champs._charger):
        f.cache_clear()
    assert champs.pret() is False
    for f in (champs.pret, champs._charger):
        f.cache_clear()


@pytest.mark.skipif(not (champs.DOSSIER / "rapport.json").exists(), reason="modèle non installé (ml/modeles/extraction)")
def test_modele_lit_une_phrase_sans_libelle():
    lignes = [Ligne("Déclaration de perte", .99, 60, 20, 500, 60), Ligne("Je soussigné(e) Salma FICTIF déclare la perte de mon passeport", .99, 60, 150, 900, 180),
              Ligne("numéro ZZ4170352.", .99, 60, 200, 330, 230), Ligne("Fait à Villetest, le 18/12/2026.", .99, 60, 300, 480, 330)]
    lu = {k: v[0] for k, v in champs.etiqueter("declaration_perte", lignes, 1000, 1400).items()}
    assert lu == {"nom": "FICTIF", "prenom": "Salma", "numero_passeport": "ZZ4170352", "date_declaration": "18/12/2026"}
