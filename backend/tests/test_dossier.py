"""Scénarios de bout en bout : vrais spécimens, vrai OCR, vrai graphe, vraie API (section 11 du plan)."""
import hashlib
import json
import time

import pytest
from fastapi.testclient import TestClient

from app import dossiers, perception
from app.agent import intentions, outils
from app.connaissances import chercher
from app.main import app
from app.regles import fiche

from .conftest import SPECIMENS

client = TestClient(app)
MEMO = {}
VERITE = json.loads((SPECIMENS / "verite.json").read_text(encoding="utf-8"))
BASE = ("formulaire", "cnie", "timbre", "photo", "ancien_passeport")


@pytest.fixture(autouse=True)
def ocr_une_seule_fois(monkeypatch):
    """Le vrai OCR lit chaque spécimen une fois pour tous les scénarios."""
    vrai = perception.analyser

    def memo(im, id_, choix=None):
        k = hashlib.sha256(im.tobytes()).hexdigest(), choix, perception.modele.pret()
        if k not in MEMO:
            MEMO[k] = vrai(im, "ID", choix).model_dump_json()
        return perception.Document.model_validate_json(MEMO[k].replace('"ID', f'"{id_}'))
    monkeypatch.setattr(perception, "analyser", memo)


def JPEG(nom):
    return perception.image.jpeg(perception.image.ouvrir((SPECIMENS / f"{nom}.jpg").read_bytes()))


class Parcours:
    def __init__(self, motif="renouvellement", demarche=None):
        r = client.post("/api/dossiers", json={"demarche": demarche} if demarche else None)
        self.url = f"/api/dossiers/{r.json()['dossier']['id']}"
        self.tour = r.json()
        if motif:
            self.poster("motif", {"motif": motif})

    def poster(self, chemin, corps, methode="post"):
        r = client.request(methode, f"{self.url}/{chemin}", json=corps)
        assert r.status_code == 200, r.text
        self.tour = r.json()
        return self

    def deposer(self, *noms):
        """Dépose, puis répond « quel est ce document ? » comme une personne qui regarde l'image."""
        self.envoyer(*noms)
        for n in noms:
            x = next((x for x in self.d["documents"] if x["type"] == "inconnu" and client.get(x["image_url"]).content == JPEG(n)), None)
            if x:
                self.identifier(x["id"], VERITE[f"{n}.jpg"]["type"])
        return self

    def identifier(self, doc, type_):
        return self.poster(f"documents/{doc}", {"type": type_}, "patch")

    def envoyer(self, *noms):
        r = client.post(f"{self.url}/documents", files=[("fichiers", (f"{n}.jpg", (SPECIMENS / f"{n}.jpg").read_bytes())) for n in noms])
        assert r.status_code == 200, r.text
        self.tour = r.json()
        return self

    @property
    def d(self):
        return self.tour["dossier"]

    @property
    def dit(self):
        return " ".join(p["texte"] for p in self.tour["phrases"])

    def montre(self):
        types = {x["id"]: x["type"] for x in self.d["documents"]}
        return [(types.get(p["cible"]["document_id"], p["cible"]["document_id"]), p["cible"]["champ"]) for p in self.tour["phrases"] if p["geste"] == "pointer"]

    def valider(self, **k):
        return client.post(f"{self.url}/validation", json={"version": self.d["version"], "confirmations": [True] * len(self.d["confirmations"]), **k})

    def exporter(self, format="pdf"):
        return client.get(f"{self.url}/export?format={format}")


def test_dossier_complet_valide_et_exporte():
    p = Parcours().deposer(*BASE)
    assert p.d["verdict"] == "COMPLET" and p.d["etape"] == "validation"
    assert p.d["brouillon"]["Nom"] == "EXEMPLE" and p.d["brouillon"]["Ancien passeport"] == "ZZ4170352"
    assert p.exporter().status_code == 409
    assert p.valider().json()["dossier"]["valide"]
    assert p.exporter().content.startswith(b"%PDF") and p.exporter("json").json()["verdict"] == "COMPLET"


def test_timbre_absent_l_avatar_montre_la_piece_manquante():
    p = Parcours().deposer("formulaire", "cnie", "photo", "ancien_passeport")
    assert p.d["verdict"] == "INCOMPLET" and p.montre() == [("liste", "timbre")] and "timbre" in p.dit


def test_carte_expiree_l_avatar_montre_la_date():
    p = Parcours().deposer("formulaire", "cnie_expiree", "timbre", "photo", "ancien_passeport")
    assert p.d["verdict"] == "INCOMPLET" and p.montre() == [("cnie", "date_expiration")]
    # Une carte corrigée remplace l'ancienne
    assert p.deposer("cnie").d["verdict"] == "COMPLET" and len(p.d["documents"]) == 5


def test_noms_differents_l_avatar_montre_les_deux_champs():
    p = Parcours("premiere").deposer("formulaire_premiere_demande", "cnie_autre_nom", "timbre", "photo")
    assert p.d["verdict"] == "INCOMPLET" and p.montre() == [("cnie", "nom"), ("formulaire", "nom")]


def test_signature_absente_montree_et_non_corrigeable_au_clavier():
    p = Parcours().deposer("formulaire_sans_signature", "cnie", "timbre", "photo", "ancien_passeport")
    assert p.montre() == [("formulaire", "signature")]
    c = next(c["id"] for d in p.d["documents"] for c in d["champs"] if c["nom"] == "signature")
    assert client.patch(f"{p.url}/champs/{c}", json={"valeur": "oui"}).status_code == 409


def test_perte():
    p = Parcours("perte").deposer("formulaire_perte", "cnie", "timbre", "photo")
    assert p.montre() == [("liste", "declaration_perte")]
    assert p.deposer("declaration_perte").d["verdict"] == "COMPLET"


def test_photo_floue_demande_une_nouvelle_photo():
    p = Parcours().deposer("cnie_floue")
    assert "floue" in p.dit and p.d["documents"][0]["champs"] == [] and p.d["verdict"] == "INCOMPLET"
    assert [x["type"] for x in p.deposer("cnie").d["documents"]] == ["cnie"]


def test_document_hors_sujet_dans_un_envoi_melange():
    p = Parcours().deposer("facture", "cnie")
    assert "ne fait pas partie" in p.dit
    ids = {x["id"] for x in p.d["documents"]} | {"liste"}
    assert len(p.d["documents"]) == 2 and all(x["cible"]["document_id"] in ids for x in p.tour["phrases"] if x["cible"])


def test_instruction_cachee_dans_un_document_ignoree():
    p = Parcours().deposer("formulaire_piege", "cnie", "timbre", "photo", "ancien_passeport")
    assert p.d["verdict"] == "INCOMPLET" and ("formulaire", "signature") in p.montre()


def test_statut_demande_a_l_agent():
    p = Parcours().deposer("formulaire", "cnie", "photo", "ancien_passeport").poster("questions", {"texte": "Où en est mon dossier ?"})
    assert "incomplet" in p.dit and p.montre() == [("liste", "timbre")]


def test_question_citee_ou_refusee():
    p = Parcours(None).poster("questions", {"texte": "Combien coûte le passeport ?"})
    c = p.tour["citations"][0]
    assert "cinq cents" in p.dit and c["url"].startswith("https://www.idarati.ma/") and c["consulte_le"]
    p.poster("questions", {"texte": "Quelle est la capitale du Japon ?"})
    assert "Je ne sais pas" in p.dit and p.tour["citations"] == []


def test_une_question_ne_fait_pas_perdre_la_validation_en_attente():
    p = Parcours().deposer(*BASE).poster("questions", {"texte": "Quel est le délai ?"})
    assert p.d["etape"] == "validation" and p.valider().status_code == 200


def test_aucune_donnee_lue_dans_ce_que_dit_l_avatar():
    """Les phrases partent chez Mistral et sont gardées en réserve : elles ne contiennent jamais une valeur du dossier."""
    p, dites = Parcours(), []
    for lot in (("cnie_autre_nom", "formulaire_sans_signature"), ("timbre", "photo", "facture"), BASE):
        p.deposer(*lot)
        dites += p.tour["phrases"]
        for d in p.d["documents"]:
            for c in d["champs"]:
                assert not (c["valeur"] and len(c["valeur"]) > 3 and c["valeur"].lower() in p.dit.lower() and c["nom"] != "motif")
    assert dites and all(x["reutilisable"] for x in dites)


def test_validation_refusee_si_incomplet_perimee_ou_non_confirmee():
    p = Parcours().deposer("cnie")
    assert p.valider().status_code == 409
    p.deposer(*BASE)
    assert p.valider(version=p.d["version"] - 1).status_code == 409
    assert p.valider(confirmations=[True]).status_code == 422
    assert p.valider(confirmations=[False, False]).status_code == 422
    assert p.exporter().status_code == 409


def test_modifier_apres_validation_annule_la_validation():
    p = Parcours().deposer(*BASE)
    assert p.valider().status_code == 200
    champ = next(c for d in p.d["documents"] if d["type"] == "timbre" for c in d["champs"] if c["nom"] == "reference")
    p.poster(f"champs/{champ['id']}", {"valeur": "TEST-1"}, "patch")
    assert not p.d["valide"] and p.exporter().status_code == 409
    assert any("valeur saisie" in c for c in p.d["confirmations"])  # la saisie à la main est rappelée à la personne qui valide
    p.valider()
    assert p.exporter("json").json()["corrections"] == [{"document": "Timbre électronique", "champ": "Référence", "lu": "TEST-2026-0042", "saisi": "TEST-1"}]


def test_corrections_invalides():
    p = Parcours().deposer("cnie")
    c = {c["nom"]: c["id"] for c in p.d["documents"][0]["champs"]}
    assert client.patch(f"{p.url}/champs/{c['date_expiration']}", json={"valeur": "bientôt"}).status_code == 422
    assert client.patch(f"{p.url}/champs/inconnu.nom", json={"valeur": "X"}).status_code == 404


def test_fichiers_refuses_en_bloc():
    p = Parcours()
    bon, faux = (SPECIMENS / "cnie.jpg").read_bytes(), b"<html>"
    r = client.post(f"{p.url}/documents", files=[("fichiers", ("a.jpg", bon)), ("fichiers", ("b.jpg", faux))])
    assert r.status_code == 422 and "Fichier 2" in r.json()["detail"]
    assert client.get(p.url).json()["documents"] == []
    r = client.post(f"{p.url}/documents", files=[("fichiers", ("a.jpg", b"\0" * (8 * 1024 * 1024 + 1)))])
    assert r.status_code == 413


def test_suppression_efface_tout():
    p = Parcours().deposer("cnie")
    image = p.d["documents"][0]["image_url"]
    assert client.get(image).status_code == 200
    assert client.delete(p.url).status_code == 204
    assert client.get(image).status_code == 404 and client.get(p.url).status_code == 404
    from app.agent import _memoire
    assert not [k for k in _memoire.storage if k in p.url]


def test_expiration_apres_une_heure(monkeypatch):
    p = Parcours().deposer("cnie")
    plus_tard = time.monotonic() + dossiers.DUREE + 1
    monkeypatch.setattr(dossiers.time, "monotonic", lambda: plus_tard)
    dossiers.RESERVE.purger()
    assert dossiers.RESERVE.tous == {} and client.get(p.url).status_code == 404


def test_panne_d_un_outil_le_dossier_reste_utilisable(monkeypatch):
    p = Parcours()
    with monkeypatch.context() as m:
        def panne(im, id_, choix=None):
            raise RuntimeError
        m.setattr(perception, "analyser", panne)
        with pytest.raises(RuntimeError):
            p.deposer("cnie")
    assert p.deposer("cnie").d["documents"][0]["type"] == "cnie"


def test_outils_limites_par_etat():
    d = dossiers.Dossier()
    for etat in ("analyse", "precision", "verification", "preparation", "reponse", "inconnu"):
        with pytest.raises(outils.OutilInterdit):
            outils.Boite(d, etat).appeler("exporter_dossier")
    with pytest.raises(outils.OutilInterdit):  # bon état, mais personne n'a validé
        outils.Boite(d, "export").appeler("exporter_dossier")


def test_journal_sans_valeur_personnelle():
    p = Parcours().deposer(*BASE)
    t = json.dumps(p.d["journal"])
    assert "analyser_document" in t and "EXEMPLE" not in t and "XX000001" not in t


@pytest.mark.parametrize("q,attendu", [
    ("Je veux renouveler mon passeport", ("motif", "renouvellement")), ("C'est ma première demande", ("question", None)),
    ("C'est une première demande", ("motif", "premiere")), ("Combien coûte le renouvellement ?", ("question", None)),
    ("Je veux savoir combien coûte le renouvellement", ("question", None)), ("Qu'est-ce qu'il manque ?", ("statut", None)),
    ("renouvellement", ("motif", "renouvellement")), ("Quels documents pour un renouvellement ?", ("question", None))])
def test_intentions(q, attendu):
    assert intentions.comprendre(q) == attendu


@pytest.mark.parametrize("demarche,q,attendu", [
    ("passeport", "Un renouvellement.", "renouvellement"), ("passeport", "C'est ma première demande.", "premiere"), ("passeport", "On m'a volé mon passeport.", "perte"),
    ("passeport", "J'ai perdu mon passeport, que faire ?", None), ("passeport", "Une perte ou un renouvellement.", None), ("passeport", "Ce n'est pas une perte.", None),
    ("passeport", "J'ai perdu mon permis.", None), ("cnie", "Une personne majeure.", "majeur"), ("cnie", "Pour mon fils.", "mineur"), ("cnie", "Pour moi et mon enfant.", None),
    ("permis", "Mon permis est abîmé.", "renouvellement"), ("permis", "Il a été volé.", "perte"), ("permis", "J'ai perdu les points de mon permis.", None)])
def test_reponse_dite_a_la_question_du_motif(demarche, q, attendu):
    assert intentions.repondre_motif(q, demarche) == attendu


def test_la_reponse_dite_choisit_le_motif_une_seule_fois():
    p = Parcours(None).poster("questions", {"texte": "J'ai perdu mon passeport."})
    assert p.d["motif"] == "perte"
    p.poster("questions", {"texte": "Un renouvellement."})
    assert p.d["motif"] == "perte"  # le motif déjà choisi ne change pas sur une phrase vague


@pytest.mark.parametrize("q,attendu", [
    ("C'est le timbre.", "timbre"), ("C'est ma carte d'identité.", "cnie"), ("Mon ancien passeport.", "passeport"), ("La déclaration de perte du passeport.", "declaration_perte"),
    ("Une photo.", "photo_identite"), ("Le timbre ou la photo.", None), ("C'est quoi le timbre ?", None), ("Ce n'est pas le timbre.", None),
    ("J'ai perdu mon passeport.", None), ("C'est mon permis.", None), ("Je ne sais pas.", None)])
def test_type_du_document_dit_a_voix_haute(q, attendu):
    assert intentions.repondre_type(q, {"cnie", "formulaire", "timbre", "photo_identite", "passeport", "declaration_perte"}) == attendu


def test_dire_le_type_relit_le_document_montre():
    p = Parcours().envoyer("timbre", "ancien_passeport")
    inconnus = [x["id"] for x in p.d["documents"] if x["type"] == "inconnu"]
    assert len(inconnus) == 2, "ces deux spécimens sont ceux que le modèle ne reconnaît pas seul"
    # Le deuxième est affiché : la réponse parle de lui, pas du premier
    p.poster("questions", {"texte": "C'est mon ancien passeport.", "document": inconnus[1]})
    assert {x["id"]: (x["type"], x["choisi"]) for x in p.d["documents"]}[inconnus[1]] == ("passeport", True)
    p.poster("questions", {"texte": "C'est le timbre."})
    assert {x["type"] for x in p.d["documents"]} == {"timbre", "passeport"}


def test_recherche_refuse_les_questions_vides_de_sens():
    for q in ("", "?", "le la les", "zzz qqq"):
        assert chercher(q) is None
