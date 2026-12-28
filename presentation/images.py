"""Prépare les images de la présentation, à partir des fichiers du projet."""
from pathlib import Path
from PIL import Image, ImageDraw

RACINE = Path(__file__).resolve().parent.parent
SORTIE = Path(__file__).resolve().parent / "images"
JAUNE, PAPIER, PROFOND, TRAIT = "#ffd233", "#fbfdfc", "#14505a", "#5d8589"

# L'avatar dans l'arche du décor (fond transparent autour)
E = 2
l, h, b = 668, 944, 14
arche = Image.new("L", (l * 2 * E, h * 2 * E), 0)
d = ImageDraw.Draw(arche)
def forme(dr, m, couleur):
    k = 2 * E
    dr.rounded_rectangle([m * k, m * k, (l - m) * k - 1, (h + 400) * k], (l / 2 - m) * k, fill=couleur)
forme(d, 0, 255)
cadre = Image.new("RGB", arche.size, PAPIER)
dedans = Image.new("L", arche.size, 0)
forme(ImageDraw.Draw(dedans), b, 255)
av = Image.open(RACINE / "video/public/avatar.png").convert("RGB")
k = 2680 / av.width * 2 * E
av = av.resize((round(av.width * k), round(av.height * k)), Image.LANCZOS)
fond = Image.new("RGB", arche.size, PROFOND)
fond.paste(av, (round((b - 603) * 2 * E), b * 2 * E))
cadre.paste(fond, (0, 0), dedans)
cadre.putalpha(arche)
cadre.resize((l * 2, h * 2), Image.LANCZOS).save(SORTIE / "arche.png")

# Un point par image de test : 308 acceptées sur 528
PAS, COLS = 52, 33
def points(plein):
    im = Image.new("RGBA", (COLS * PAS, 16 * PAS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for i in range(528):
        x, y = i % COLS * PAS + 26, i // COLS * PAS + 26
        if plein and i < 308: dr.ellipse([x - 18, y - 18, x + 18, y + 18], fill=JAUNE)
        if not plein and i >= 308: dr.ellipse([x - 15, y - 15, x + 15, y + 15], outline="#8fb3b5", width=5)
    return im
points(True).save(SORTIE / "points-acceptes.png")
points(False).save(SORTIE / "points-doute.png")

demo, spec = RACINE / "donnees/demo", RACINE / "donnees/specimens"
Image.open(demo / "1_premier_envoi/image_1.jpg").save(SORTIE / "carte.jpg", quality=93)
Image.open(spec / "cnie_autre_nom.jpg").crop((0, 0, 1240, 325)).save(SORTIE / "nom-carte.jpg", quality=93)
Image.open(demo / "1_premier_envoi/image_2.jpg").crop((0, 0, 1240, 325)).save(SORTIE / "nom-formulaire.jpg", quality=93)
for n in ("ancien_passeport", "cnie", "permis"):
    im = Image.open(spec / f"{n}.jpg").crop((0, 0, 1240, 800)); im.save(SORTIE / f"{n}.jpg", quality=92)
logo = Image.open(Path.home() / ".claude/skills/presentation-enset/template/assets/img/logo-enset.png").convert("RGB")
plaque = Image.new("RGB", (logo.width + 40, logo.height + 20), "white")
plaque.paste(logo, (20, 10))
plaque.save(SORTIE / "enset.png")
