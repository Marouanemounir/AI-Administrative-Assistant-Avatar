"""Classification image + texte : accord, question à la personne, secours. Un faux avis remplace le modèle, sauf mention contraire."""
import numpy as np
import pytest

from app import perception
from app.agent.outils import Boite
from app.dossiers import Dossier
from app.perception import analyser, image, modele

from .conftest import SPECIMENS
from .test_dossier import BASE, Parcours, client, ocr_une_seule_fois  # noqa: F401

vrai_modele = pytest.mark.skipif(not all((modele.DOSSIER / f).exists() for f in modele.FICHIERS), reason="modèle entraîné absent (non suivi par Git)")


def specimen(nom):
    return image.ouvrir((SPECIMENS / f"{nom}.jpg").read_bytes())


@pytest.fixture
def avis(monkeypatch):
    """Fixe l'avis de l'image et celui du texte : (type, confiance)."""
    classes = ["autre", "cnie", "permis", "timbre"]
    monkeypatch.setattr(modele, "pret", lambda: True)
    monkeypatch.setattr(modele, "_charger", lambda: (None, {"classes": classes}, None))

    def fixer(im, texte):
        p = lambda t, c: np.array([c if x == t else (1 - c) / 3 for x in classes])  # noqa: E731
        monkeypatch.setattr(modele, "avis_image", lambda _: p(*im))
        monkeypatch.setattr(modele, "avis_texte", lambda _: p(*texte))
    return fixer


def test_accord_accepte(avis):
    avis(("cnie", .9), ("cnie", .8))
    d = analyser(specimen("cnie"), "d")
    assert d.type == "cnie" and d.confiance == .8 and d.par_modele and not d.choisi and d.champs


@pytest.mark.parametrize("im,texte,suggestions", [(("timbre", .99), ("cnie", .99), ["cnie", "timbre"]), (("cnie", .45), ("cnie", .99), ["cnie"]),
                                                  (("cnie", .99), ("cnie", .45), ["cnie"]), (("permis", .9), ("autre", .9), ["autre", "permis"])])
def test_doute_demande_a_la_personne(avis, im, texte, suggestions):
    avis(im, texte)
    d = analyser(specimen("cnie"), "d")
    assert d.type == "inconnu" and d.par_modele and d.suggestions == suggestions and d.champs == []


def test_type_hors_demarche_reconnu_mais_ignore(avis, monkeypatch):
    monkeypatch.setattr(perception, "analyser", analyser)  # sans la mémoire des autres tests : l'avis est faux
    avis(("permis", .9), ("permis", .9))
    dossier = Dossier(recues=[("d", specimen("cnie"), None)])
    d = Boite(dossier, "analyse").appeler("analyser_document")
    assert (d.type, d.libelle, d.champs) == ("autre", "Permis de conduire", [])


def test_type_choisi_ou_photo_floue_pas_attribue_au_modele(avis):
    avis(("cnie", .9), ("cnie", .9))
    d = analyser(specimen("cnie"), "d", "timbre")
    assert d.choisi and not d.par_modele
    assert not analyser(specimen("cnie_floue"), "d").par_modele


@pytest.mark.parametrize("casse", ["absent", "abime"])
def test_sans_modele_les_titres_servent_de_secours(monkeypatch, tmp_path, casse):
    if casse == "abime":
        for f in modele.FICHIERS:
            (tmp_path / f).write_bytes(b"x")
    monkeypatch.setattr(modele, "DOSSIER", tmp_path)
    modele.pret.cache_clear()
    modele._charger.cache_clear()
    try:
        d = analyser(specimen("cnie"), "d")
        assert not modele.pret() and d.type == "cnie" and not d.par_modele
    finally:
        modele.pret.cache_clear()
        modele._charger.cache_clear()


@vrai_modele
def test_vrai_modele_jamais_un_faux_type_sur_les_specimens():
    assert modele.pret()
    assert analyser(specimen("cnie"), "d").type == "cnie"
    assert analyser(specimen("facture"), "d").type == "autre"


@vrai_modele
def test_texte_vide_ou_inconnu():
    for t in ("", "   ", "漢字", "a"):
        p = modele.avis_texte(t)
        assert np.isfinite(p).all() and abs(p.sum() - 1) < 1e-9


# --- Parcours ---

@pytest.fixture
def doute_sur_le_timbre(monkeypatch, ocr_une_seule_fois):  # noqa: F811
    lire, timbre = perception.analyser, specimen("timbre").tobytes()

    def analyse(im, id_, choix=None):
        if choix is None and im.tobytes() == timbre:
            return perception.Document(id=id_, largeur=im.width, hauteur=im.height, type="inconnu", libelle="Document à identifier", confiance=.4,
                                       suggestions=["timbre", "autre"])
        return lire(im, id_, choix)
    monkeypatch.setattr(perception, "analyser", analyse)


def inconnu(p):
    return next(x for x in p.d["documents"] if x["type"] == "inconnu")


def test_l_avatar_demande_puis_le_dossier_devient_complet(doute_sur_le_timbre):
    p = Parcours().deposer(*(x for x in BASE if x != "timbre")).envoyer("timbre")
    x = inconnu(p)
    assert p.tour["phrases"][-1]["cible"]["document_id"] == x["id"] and "doute" in p.dit and "timbre" not in p.dit
    assert p.d["verdict"] == "À VÉRIFIER" and p.valider().status_code == 409
    avant = len(p.d["confirmations"])
    p.identifier(x["id"], "timbre")
    t = next(d for d in p.d["documents"] if d["type"] == "timbre")
    assert p.d["verdict"] == "COMPLET" and t["id"] == x["id"] and t["choisi"] and t["champs"]
    assert len(p.d["confirmations"]) >= max(1, avant) and any("choisi" in c for c in p.d["confirmations"])
    assert p.valider().status_code == 200 and "Timbre électronique" in p.exporter("json").json()["types_choisis"]


def test_document_inconnu_declare_autre_ne_bloque_pas_le_dossier(doute_sur_le_timbre):
    p = Parcours().deposer(*(x for x in BASE if x != "timbre")).envoyer("timbre")
    p.identifier(inconnu(p)["id"], "autre")
    assert p.d["verdict"] == "INCOMPLET" and ("liste", "timbre") in p.montre()


def test_statut_repose_la_question(doute_sur_le_timbre):
    p = Parcours().envoyer("timbre").poster("questions", {"texte": "Où en est mon dossier ?"})
    assert "doute" in p.dit


def test_document_hors_sujet_apres_un_dossier_complet_laisse_valider():
    p = Parcours().deposer(*BASE).deposer("facture")
    assert p.d["verdict"] == "COMPLET" and p.d["etape"] == "validation" and p.valider().status_code == 200


def test_type_refuse():
    p = Parcours().envoyer("cnie_floue")
    url = f"{p.url}/documents/{p.d['documents'][0]['id']}"
    assert client.patch(url, json={"type": "cnie"}).status_code == 409
    assert client.patch(url, json={"type": "inconnu"}).status_code == 422
    assert client.patch(f"{p.url}/documents/absent", json={"type": "cnie"}).status_code == 404
