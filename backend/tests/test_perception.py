"""Lecture réelle des spécimens : OCR, type, champs et positions, comparés à la vérité du générateur."""
import json

import pytest
from PIL import Image, ImageDraw

from app.perception import analyser, extraire, image, ocr

from .conftest import SPECIMENS

VERITE = json.loads((SPECIMENS / "verite.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("fichier", [f for f in VERITE if f != "cnie_floue.jpg"])
def test_specimen_lu_sans_erreur(fichier):
    im, attendu = image.ouvrir((SPECIMENS / fichier).read_bytes()), VERITE[fichier]["type"]
    d = analyser(im, "d")
    if d.type == "inconnu":  # doute permis, mais le bon type doit être proposé
        assert attendu in d.suggestions
        d = analyser(im, "d", attendu)
    assert d.type == attendu
    lus = {c.nom: c for c in d.champs}
    for nom, x in VERITE[fichier]["champs"].items():
        c = lus[nom]
        assert c.valeur == x["valeur"] and c.confiance >= .9, nom
        # Le centre de la vraie valeur est dans la zone que l'avatar montre
        (x1, y1, x2, y2), (a, b, e, f) = c.bbox, x["bbox"]
        assert x1 <= (a + e) / 2 <= x2 and y1 <= (b + f) / 2 <= y2, nom


def test_image_floue_refusee_sans_invention():
    d = analyser(image.ouvrir((SPECIMENS / "cnie_floue.jpg").read_bytes()), "d")
    assert not d.lisible and d.type == "autre" and d.champs == []


@pytest.mark.parametrize("octets", [b"", b"%PDF-1.7", b"GIF89a" + b"\0" * 40, b"\xff\xd8\xff" + b"\0" * 40])
def test_fichiers_refuses(octets):
    with pytest.raises(image.ImageRefusee):
        image.ouvrir(octets)


def test_metadonnees_perdues():
    import io
    e = Image.Exif()
    e[0x010F] = "MarqueTelephone"
    t = io.BytesIO()
    Image.new("RGB", (400, 400), "white").save(t, "JPEG", exif=e)
    assert b"MarqueTelephone" in t.getvalue() and b"MarqueTelephone" not in image.jpeg(image.ouvrir(t.getvalue()))


@pytest.mark.parametrize("genre,v,ok", [("date", "31/02/2026", False), ("date", "04/09/1998", True), ("numero", "XX00000l", False),
                                        ("numero", "XX000001", True), ("montant", "500,00 DH", True), ("montant", "cinq", False),
                                        ("texte", "EL ESSAI", True), ("texte", "S4LMA", False), ("motif", "Renouvelement", True), ("motif", "Voyage", False)])
def test_format_des_valeurs(genre, v, ok):
    assert extraire.valide(genre, v) is ok


@pytest.mark.parametrize("texte,hauteur,filigrane", [("CIMI", 374, True), ("ÉCIMP", 495, True), ("CIMEN", 80, True), ("SPÉCIMEN", 45, True),
                                                     ("Passeport", 64, False), ("MODELE", 48, False), ("Carte nationale d'identité", 72, False)])
def test_filigrane_mal_lu_ne_passe_pas_pour_un_titre(texte, hauteur, filigrane):
    assert ocr._filigrane(ocr.Ligne(texte, 1, 0, 0, 200, hauteur), 45) is filigrane


@pytest.mark.parametrize("trace,table,attendu", [(False, False, ""), (True, False, "oui"), (True, True, "oui"), (False, True, None)])
def test_bord_sombre_de_la_table_ne_passe_pas_pour_une_signature(trace, table, attendu):
    """Erreur grave trouvée à la mesure : une signature absente lue présente donnait un faux COMPLET."""
    im = Image.new("RGB", (1000, 400), "white")
    d = ImageDraw.Draw(im)
    if trace:
        d.line([(150 + i * 12, 140 + 45 * (i % 2)) for i in range(20)], fill="#1d2f86", width=5)
    if table:
        d.polygon([(250, 235), (700, 200), (700, 400), (250, 400)], fill="#444444")
    assert extraire._signature(ocr.Ligne("Signature", 1, 50, 50, 250, 90), im)[0] == attendu


def test_mots_colles_par_l_ocr():
    from app.perception.mots import couper
    from app.perception.ocr import Ligne
    mots = lambda t: [m.texte for m in couper(Ligne(t, .9, 0, 0, 100, 10))]  # noqa: E731
    assert mots("Nom:EXEMPLE") == ["Nom", ":", "EXEMPLE"]
    assert mots("n°ZZ123.") == ["n°", "ZZ123."]
    assert mots("Moi,Salma EXEMPLE") == ["Moi,", "Salma", "EXEMPLE"]
    assert mots("500,00 DH") == ["500,00", "DH"]
    a, _, b = couper(Ligne("Nom:EXEMPLE", .9, 0, 0, 110, 10))
    assert (a.x1, a.x2, b.x1, b.x2) == (0, 30, 40, 110)
