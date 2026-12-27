"""Jeu de données synthétique pour extraire les champs (jalon J2, LayoutLMv3).

    backend/.venv/Scripts/python.exe ml/jeu_extraction.py

Écrit ml/donnees/extraction/ : images réduites et documents.jsonl, puis extraction.zip. Environ 40 minutes, surtout pour l'OCR.
Une ligne de documents.jsonl = un document : mots lus par l'OCR de l'application, étiquette de chaque mot,
vraie valeur de chaque champ, et réponse de la référence simple (libellés et positions, extraire.py).

JEU=extraction_neuf ou extraction_neuf2 fabrique un jeu à part, pour mesurer une seule fois la règle de l'application (ml/mesurer_champs.py).

Mises en page inventées, marquées SPÉCIMEN, sans emblème ni élément de sécurité. Identités inventées.
Séparation : chaque gabarit, police, nom et prénom n'appartient qu'à un seul jeu.
La moitié des gabarits de test a des libellés jamais vus à l'entraînement.
"""
import json
import math
import os
import random
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import jeu_classification as jc

SORTIE = Path(__file__).resolve().parent / "donnees" / os.environ.get("JEU", "extraction")
GRAINE = 2027
TYPES = ["cnie", "declaration_perte", "formulaire", "passeport", "timbre"]
ETIQUETTES = ["O", "nom", "prenom", "date_naissance", "numero_cnie", "numero_passeport", "date_expiration", "motif",
              "date_signature", "montant", "reference", "date_paiement", "date_declaration"]
# Nom du champ dans l'application (extraire.CHAMPS) -> étiquette du modèle. La signature reste une mesure d'encre.
CHAMPS = {
    "cnie": {"nom": "nom", "prenom": "prenom", "date_naissance": "date_naissance", "numero": "numero_cnie", "date_expiration": "date_expiration"},
    "formulaire": {"nom": "nom", "prenom": "prenom", "date_naissance": "date_naissance", "numero_cnie": "numero_cnie", "motif": "motif", "date_signature": "date_signature"},
    "timbre": {"montant": "montant", "reference": "reference", "date_paiement": "date_paiement"},
    "passeport": {"numero": "numero_passeport", "nom": "nom", "prenom": "prenom", "date_expiration": "date_expiration"},
    "declaration_perte": {"nom": "nom", "prenom": "prenom", "numero_passeport": "numero_passeport", "date_declaration": "date_declaration"},
}
JEUX = {
    "train": {"gabarits": range(100, 140), "docs": 6, "polices": ["arial", "calibri", "times", "verdana"],
              "syllabes": ["ba", "do", "fi", "ka", "lo", "mi", "nu", "ra", "ta", "zo"], "ville": ["Villetest", "Bourg-Exemple", "Démoville", "Sidi Modèle"],
              "prenoms": ["Salma", "Élias", "Zoé", "Rayan", "Inès", "Hélène", "Omar", "Lina", "Samir", "Fatima Zahra", "Anas", "Julie", "Nadia", "Yassine",
                          "Marc", "Khadija", "Othmane", "Imane", "Paul", "Meryem", "Amine", "Chloé", "Hassan", "Leïla", "Driss", "Mohamed Ali"]},
    "val": {"gabarits": range(140, 148), "docs": 5, "polices": ["georgia", "tahoma"], "syllabes": ["be", "du", "ga", "li", "mo", "sa"],
            "ville": ["Port-Essai", "Mont-Modèle"], "prenoms": ["Adam", "Nour", "Yasmine", "Anne-Marie", "Reda", "Safae", "Hugo", "Jean Paul"]},
    "test": {"gabarits": range(148, 158), "docs": 4, "polices": ["trebuc", "cour", "Candara", "segoeui"], "syllabes": ["bo", "chi", "fa", "me", "ri", "tu"],
             "ville": ["Rive-Fictive", "Col-Témoin"], "prenoms": ["Karim", "Sofia", "Ilyas", "Marie Lou", "Hiba", "Younes", "Clara", "Saad"]},
    "neuf": {"gabarits": range(158, 166), "docs": 4, "polices": ["constan", "corbel", "ebrima", "gadugi"], "syllabes": ["pe", "vo", "ha", "ju", "si", "ny"],
             "ville": ["Val-Imaginaire", "Lac-Essai"], "prenoms": ["Aya", "Hamza", "Louise", "Idriss", "Anne Sophie", "Mehdi", "Ghita", "Simon"]},
    "neuf2": {"gabarits": range(166, 174), "docs": 4, "polices": ["malgun", "pala", "consola", "framd"], "syllabes": ["ga", "ze", "wi", "co", "ru", "ly"],
              "ville": ["Fort-Chimère", "Baie-Fictive"], "prenoms": ["Sara", "Bilal", "Emma", "Zakaria", "Rose Marie", "Tarik", "Malak", "Victor"]},
}
# étiquette -> (libellés d'entraînement et de validation, libellés réservés à la moitié du test)
LIBELLES = {
    "nom": (["Nom", "Nom de famille", "NOM", "Nom du titulaire"], ["Patronyme", "Nom usuel"]),
    "prenom": (["Prénom", "Prénoms", "PRÉNOM", "Prénom(s)"], ["Prénom usuel", "Petit nom"]),
    "date_naissance": (["Date de naissance", "Né(e) le", "Naissance"], ["Jour de naissance", "Venu au monde le"]),
    "numero_cnie": (["N° CNIE", "Numéro de la carte", "Numéro de la carte d'identité", "CNIE n°"], ["Carte nationale n°", "Identifiant CNIE"]),
    "numero_passeport": (["N° du passeport", "Numéro du passeport", "Passeport n°"], ["Numéro du document de voyage", "Réf. passeport"]),
    "date_expiration": (["Valable jusqu'au", "Date d'expiration", "Expire le"], ["Fin de validité", "Échéance"]),
    "motif": (["Motif de la demande", "Motif", "Type de demande"], ["Raison de la demande", "Objet"]),
    "date_signature": (["Fait le", "Date de signature", "Signé le"], ["Date du jour", "Établi le"]),
    "montant": (["Montant", "Montant payé", "Somme"], ["Total réglé", "Prix du timbre"]),
    "reference": (["Référence", "Référence du timbre", "Code"], ["Identifiant du timbre", "Numéro de quittance"]),
    "date_paiement": (["Payé le", "Date de paiement", "Date du paiement"], ["Réglé le", "Date d'achat"]),
    "date_declaration": (["Déclaré le", "Date de déclaration", "Déclaration du"], ["Signalé le", "Jour de la déclaration"]),
}


class Valeur(str):
    """Texte à retrouver : `champ` est son étiquette."""
    champ = None


def val(champ, texte):
    v = Valeur(texte)
    v.champ = champ
    return v


class Page(jc.Doc):
    """Reprend le dessin du jeu de classification et note où chaque valeur est écrite."""

    def __init__(self, classe, gabarit, jeu, graine):
        c = JEUX[jeu]
        g = self.g = random.Random(f"extraction-{classe}-{gabarit}")
        r = self.r = random.Random(graine)
        self.classe, self.gabarit, self.verite = classe, gabarit, {}
        self.police = c["polices"][gabarit % len(c["polices"])]
        nom = r.choice(["", "", "", "Ben", "El ", "Ait "]) + "".join(r.choices(c["syllabes"], k=r.randint(2, 4))).capitalize()
        self.nom = nom.upper() if g.random() < .7 else nom
        self.prenom, self.ville = r.choice(c["prenoms"]), r.choice(c["ville"])
        self.encre = g.choice(["#1c2b2e", "#20242c", "#2a2118", "#0f2f44"])
        self.gris = g.choice(["#4b5a5e", "#5a5a5a", "#5d5348", "#1c2b2e"])
        self.accent = g.choice(["#2f6f73", "#7a4b1f", "#40518a", "#6d2f45", "#3e6b35", "#555555"])
        self.papier = g.choice(["#fbfbf7", "#ffffff", "#f3efe4", "#eaf1f0", "#f4eef2", "#eef0f7"])
        self.bandeau, self.centre, self.cadre = g.random() < .4, g.random() < .5, g.random() < .3
        self.nouveaux = jeu in ("test", "neuf", "neuf2") and gabarit % 2 == 1  # libellés jamais vus
        self.lib = {k: g.choice(v[self.nouveaux]) for k, v in LIBELLES.items()}
        self.sep = g.choice(["/", "/", "/", "-", "."])

    def date(self, a=1960, b=2030):
        return super().date(a, b).replace("/", self.sep)

    def ecrire(self, x, y, t, taille, gras=False, couleur=None, ancre="la"):
        super().ecrire(x, y, t, taille, gras, couleur, ancre)
        if isinstance(t, Valeur) and t:
            f = jc.police(self.police, taille, gras)
            self.verite[t.champ] = {"valeur": str(t), "bbox": self.d.textbbox((x, y), t, font=f, anchor=ancre)}

    def titre(self, taille):
        # Le titre dépend du gabarit : il est tiré ici, car les gabarits 100 et plus n'existent pas dans l'autre jeu
        t = self.g.choice((jc.TITRES_NEUFS if self.nouveaux else jc.TITRES)[self.classe])
        t = t.upper() if self.g.random() < .4 else t
        while jc.police(self.police, taille, True).getlength(t) > self.l - 110:
            taille -= 2
        if self.bandeau:
            self.d.rectangle((0, 0, self.l, taille * 2.3), fill=self.accent)
        x, a = (self.l / 2, "ma") if self.centre else (55, "la")
        self.ecrire(x, taille * .6, t, taille, True, "#ffffff" if self.bandeau else self.encre, a)
        return int(taille * 2.9)

    def lignes(self):
        """Champs utiles et champs pièges (autres dates, autres noms) : seuls les premiers sont étiquetés."""
        r, g = self.r, self.g
        zz = lambda n: f"{r.choice('XZ')}{r.choice('XZ')}{r.randint(0, 10 ** n - 1):0{n}d}"  # noqa: E731
        valeurs = {
            "nom": self.nom, "prenom": self.prenom, "date_naissance": self.date(1945, 2008), "numero_cnie": zz(r.choice([5, 6])), "numero_passeport": zz(7),
            "date_expiration": self.date(2020, 2036), "motif": r.choice(["Première demande", "Renouvellement", "Perte ou vol"]), "date_signature": self.date(2025, 2027),
            "montant": r.choice(["500,00 DH", "300,00 DH", "150,00 DH", "500 DH", "300 DH", "750,00 MAD"]),
            "reference": r.choice([f"TEST-{r.randint(2025, 2027)}-{r.randint(0, 9999):04d}", f"TEST-{r.randint(0, 999999):06d}"]),
            "date_paiement": self.date(2025, 2027), "date_declaration": self.date(2025, 2027)}
        for k in valeurs:  # case laissée vide : le modèle doit savoir ne rien répondre
            if r.random() < .06:
                valeurs[k] = ""
        utiles = [(self.lib[k], val(k, valeurs[k])) for k in CHAMPS[self.classe].values()]
        autre_prenom = r.choice(["Test", "Démo", "Essai"])
        pieges = {
            "cnie": [("Délivrée le", self.date(2010, 2025)), ("Lieu de naissance", self.ville), ("Nationalité", "Fictive"), ("Nom du père", f"{autre_prenom} {self.nom}"), ("Sexe", r.choice("FM")), ("Taille", f"1,{r.randint(50, 95)} m")],
            "passeport": [("Délivré le", self.date(2012, 2025)), ("Date de naissance", self.date(1945, 2008)), ("N° CNIE", zz(6)), ("Lieu de naissance", self.ville), ("Nationalité", "Fictive"), ("Autorité", f"Bureau de {self.ville}")],
            "formulaire": [("Adresse", f"{r.randint(1, 200)} rue de l'Exemple, {self.ville}"), ("Téléphone", f"06 00 00 {r.randint(0, 99):02d} {r.randint(0, 99):02d}"), ("Carte valable jusqu'au", self.date(2025, 2036)), ("Ancien passeport", zz(7)), ("Nom de la mère", f"{autre_prenom} Fictif"), ("Profession", r.choice(["Étudiant", "Ingénieur", "Artisan"]))],
            "timbre": [("Démarche", "Passeport"), ("Payé par", f"{self.prenom} {self.nom}"), ("Valable jusqu'au", self.date(2027, 2029)), ("Frais", f"{r.randint(1, 20)},00 DH"), ("Transaction", str(r.randint(10 ** 7, 10 ** 8 - 1))), ("Imprimé le", self.date(2025, 2027))],
            "declaration_perte": [("Lieu", self.ville), ("Date de naissance", self.date(1945, 2008)), ("Perdu le", self.date(2024, 2026)), ("N° CNIE", zz(6)), ("Reçue par", f"Agent {autre_prenom}"), ("Objet", r.choice(["Perte", "Vol"]))],
        }[self.classe]
        # Un libellé qui voudrait dire deux choses sur la même page rendrait la vérité fausse
        pris = {a for a, _ in utiles}
        pieges = [p for p in g.sample(pieges, g.randint(0, 4)) if p[0] not in pris]
        tout = utiles + pieges
        if g.random() < .5:
            g.shuffle(tout)
        return tout

    def champs(self, lignes, x, y, l, pas, t):
        """Quatre places pour la valeur, tableau ou cases en option. Tout vient du gabarit."""
        g, style = self.g, self.style
        if style in ("ligne", "colonne"):  # libellé et valeur doivent tenir dans la page
            def large(t):
                a, b = ([jc.police(self.police, t, k).getlength(x[k] + " : " * (not k)) for x in lignes] for k in (0, 1))
                return max(a) + max(b) + 25 if style == "colonne" else max(map(sum, zip(a, b))) + .35 * t
            while t > 13 and large(t) > l:
                t -= 1
        reg = jc.police(self.police, t)
        deux_points = g.choice([" :", ":", " : "]) if style == "ligne" or g.random() < .3 else ""
        gras, cases, tableau = g.random() < .7, g.random() < .3, g.random() < .3
        col = max(reg.getlength(a + "  :") for a, _ in lignes) + 25
        for i, (lib, v) in enumerate(lignes):
            X, Y, larg = x, y + i * pas, l
            if style == "deux_colonnes":
                larg = l / 2 - 20
                X, Y = x + (i % 2) * l / 2, y + (i // 2) * pas * 1.35
            if tableau and style != "deux_colonnes":
                self.d.line((x - 12, Y - t * .35, x + l, Y - t * .35), fill=self.gris, width=2)
            if style in ("ligne", "colonne"):
                self.ecrire(X, Y, lib + deux_points, t, couleur=self.gris)
                vx = X + (col if style == "colonne" else reg.getlength(lib + deux_points) + t * .35)
                vy, tv = Y, t
            else:
                self.ecrire(X, Y, lib + deux_points, t * .75, couleur=self.gris)
                if cases:
                    self.d.rectangle((X, Y + t * .95, X + min(larg, 640), Y + t * 2.35), outline=self.gris, width=2)
                vx, vy, tv = X + 8, Y + t * 1.05, t
            f = tv
            while f > 14 and jc.police(self.police, f, gras).getlength(v) > X + larg - vx:
                f -= 1
            self.ecrire(vx, vy, v, f, gras)

    def phrases(self, segments, x, y, t):
        """Texte suivi. Une valeur n'est jamais coupée entre deux lignes."""
        f, X = jc.police(self.police, t), x
        morceaux = [m for s in segments for m in ([s] if isinstance(s, Valeur) else s.split())]
        for m in morceaux:
            if not m:
                m = "........"
            colle = m in (".", ",")
            large = f.getlength(m)
            if X > x and X + large > self.l - x and not colle:
                X, y = x, y + t * 1.7
            self.ecrire(X - (f.getlength(" ") if colle else 0), y, m, t)
            X += large + (0 if colle else f.getlength(" "))
        return y + t * 2.6

    def dessiner(self):
        g, r, c = self.g, self.r, self.classe
        formats = {"cnie": [(1000, 640), (1100, 700), (900, 760), (1000, 800)], "passeport": [(1000, 700), (1000, 1380), (760, 1000), (1000, 1000), (1400, 950)],
                   "formulaire": [(1000, 1400), (1000, 1250), (1100, 1400), (900, 1300)], "timbre": [(1000, 620), (1000, 480), (700, 1000), (1000, 800), (560, 1000)],
                   "declaration_perte": [(1000, 1400), (1000, 1100), (1000, 900), (800, 1000)]}[c]
        l, h = g.choice(formats)
        l, h = int(l * g.uniform(.93, 1.07)), int(h * g.uniform(.93, 1.07))
        lignes = self.lignes()
        self.page(l, h)
        y, x0, bas = self.titre(g.randint(36, 56)), g.randint(40, 90), h - 40
        if g.random() < .5:
            self.ecrire(x0, y - 18, "Document fictif, sans valeur", 22, couleur=self.gris)
            y += 28
        x, large = x0, l - 2 * x0
        if c == "passeport" and h > 1.2 * l and g.random() < .5:  # double page
            self.d.line((0, h // 2, l, h // 2), fill=self.gris, width=4)
            y = h // 2 + 40
        if c in ("cnie", "passeport"):
            p = int(min(l * .25, (bas - y) * .55))
            gauche = g.random() < .5
            self.visage(x0 if gauche else l - p - x0, y, p, int(p * 1.22))
            x, large = x0 + (p + 40 if gauche else 0), large - p - 40
        prose = c == "declaration_perte" and g.random() < .5
        if prose:
            v = {t.champ: t for _, t in lignes if isinstance(t, Valeur)}
            debut = g.choice([["Je soussigné(e)", v["prenom"], v["nom"]], ["Je soussigné(e)", v["nom"], v["prenom"]], ["Moi,", v["prenom"], v["nom"]]])
            if self.nouveaux:
                debut = ["La personne nommée", v["prenom"], v["nom"]]
            verbe = g.choice(["déclare", "certifie", "signale"])
            fin = g.choice([["Fait à", self.ville, ", le", v["date_declaration"], "."], ["Déclaration faite le", v["date_declaration"], "à", self.ville, "."]])
            t = g.randint(24, 32)
            y = self.phrases([*debut, verbe, r.choice(["la perte", "le vol"]), "de mon passeport", g.choice(["numéro", "n°", "portant le numéro"]), v["numero_passeport"], g.choice([".", f", survenu à {self.ville} ."])], x0, y + 15, t)
            y = self.phrases([g.choice(["Je déclare exacts ces renseignements fictifs.", "Déclaration fictive, sans valeur."])], x0, y, t)
            y = self.phrases(fin, x0, y, t)
            if r.random() < .7:
                self.signature(l // 2, min(y + 60, h - 60))
            return
        if c in ("formulaire", "declaration_perte") and bas - y > 620:
            Y = bas - 150
            X = x0 + g.choice([0, large // 2])
            self.ecrire(X, Y, "Signature", 24, couleur=self.gris)
            if g.random() < .6:
                self.d.rectangle((X, Y + 38, X + 330, bas), outline=self.gris, width=2)
            if r.random() < .7:
                self.signature(X + 40, Y + 90)
            bas = Y - 20
        self.style = g.choice(["dessous", "ligne", "ligne", "colonne", "deux_colonnes"])
        if self.style == "deux_colonnes" and large < 620 or self.style == "colonne" and large < 700:
            self.style = "dessous"
        n = len(lignes)
        pas = min(g.randint(80, 150), (bas - y) / (math.ceil(n / 2) * 1.35 if self.style == "deux_colonnes" else n))
        t = min(g.randint(26, 38), pas / (1.35 if self.style in ("ligne", "colonne") else 2.5), large / 14)
        self.champs(lignes, x, y, large, pas, max(t, 17))


def etiqueter(mots, verite):
    """Étiquette de chaque mot lu. Pour chaque valeur : la suite de mots voisins qui lui ressemble le plus, à sa place."""
    from app.texte import compact
    etiquettes = ["O"] * len(mots)
    for champ, v in verite.items():
        x1, y1, x2, y2 = v["bbox"]
        h, but, meilleur = y2 - y1, compact(v["valeur"]), (.55, None)
        for i in range(len(mots)):
            for j in range(i + 1, min(len(mots), i + 6) + 1):
                suite = mots[i:j]
                if any(m["ligne"] != suite[0]["ligne"] or m["texte"] == ":" for m in suite):
                    break
                a, b, haut, bas = suite[0]["bbox"][0], suite[-1]["bbox"][2], suite[0]["bbox"][1], suite[0]["bbox"][3]
                # La boîte d'une ligne inclinée est haute : la valeur doit être dedans, pas en son milieu
                if not haut - .4 * h < (y1 + y2) / 2 < bas + .4 * h or min(b, x2) - max(a, x1) < .4 * min(b - a, x2 - x1):
                    continue
                s = SequenceMatcher(None, compact("".join(m["texte"] for m in suite)), but).ratio()
                if s > meilleur[0]:
                    meilleur = (s, (i, j))
        if meilleur[1]:
            for k in range(*meilleur[1]):
                etiquettes[k] = champ
    return etiquettes


def lire(tache):
    """Fabrique un document, le photographie, le lit et l'étiquette."""
    from app.perception import extraire, image, mots, ocr
    jeu, classe, gabarit, i = tache
    cle = f"{GRAINE}-{jeu}-{classe}-{gabarit}-{i}"
    doc = Page(classe, gabarit, jeu, cle)
    doc.dessiner()
    jc.marquer(doc)
    r = random.Random("degradation-" + cle)
    niveau = i % 4 if jeu != "train" else r.choice([0, 1, 1, 2, 2, 3])
    im, M = jc.degrader(doc.im, niveau, r, 1300, True)
    im = image.ouvrir(image.jpeg(im))
    for v in doc.verite.values():
        x1, y1, x2, y2 = v["bbox"]
        p = cv2.perspectiveTransform(np.float32([[[x1, y1], [x2, y1], [x2, y2], [x1, y2]]]), M)[0]
        v["bbox"] = [*map(float, p.min(0)), *map(float, p.max(0))]
    lignes = ocr.lire(im)
    lus = [{"texte": m.texte, "score": round(m.score, 4), "ligne": n, "bbox": [m.x1, m.y1, m.x2, m.y2]} for n, x in enumerate(lignes) for m in mots.couper(x)]
    for m, e in zip(lus, etiqueter(lus, doc.verite)):
        m["etiquette"] = e
    prop = lambda b: [round(min(1, max(0, a / t)), 5) for a, t in zip(b, (im.width, im.height) * 2)]  # noqa: E731
    for m in [*lus, *doc.verite.values()]:
        m["bbox"] = prop(m["bbox"])
    regles = {CHAMPS[classe][c.nom]: {"valeur": c.valeur, "confiance": c.confiance, "bbox": c.bbox and [round(a, 5) for a in c.bbox]}
              for c in extraire.extraire(classe, lignes, im, "d") if c.nom in CHAMPS[classe]}
    nom = f"{jeu}/{classe}_g{gabarit}_{i}_n{niveau}.jpg"
    (SORTIE / nom).parent.mkdir(parents=True, exist_ok=True)
    petite = im.copy()
    petite.thumbnail((640, 640))  # le modèle voit 224 x 224 ; cette taille suffit pour regarder les erreurs
    petite.save(SORTIE / nom, quality=82)
    return {"fichier": nom, "jeu": jeu, "type": classe, "gabarit": gabarit, "document": f"{classe}-{gabarit}-{i}", "niveau": niveau, "police": doc.police,
            "nom": doc.nom, "prenom": doc.prenom, "libelles_nouveaux": doc.nouveaux, "mots": lus, "champs": doc.verite, "regles": regles}


def main():
    if SORTIE.exists():
        for f in SORTIE.rglob("*_g*_n*.jpg"):  # seulement nos propres images
            f.unlink()
    jeux = [SORTIE.name.split("_")[1]] if "_" in SORTIE.name else ["train", "val", "test"]
    taches = [(jeu, c, g, i) for jeu in jeux for c in TYPES for g in JEUX[jeu]["gabarits"] for i in range(JEUX[jeu]["docs"])]
    with ProcessPoolExecutor(4, initializer=jc._un_moteur_par_processus) as ex:
        docs = []
        for d in ex.map(lire, taches, chunksize=4):
            docs.append(d)
            if len(docs) % 200 == 0:
                print(len(docs), "/", len(taches), flush=True)
    archiver(docs)


def archiver(docs):
    (SORTIE / "documents.jsonl").write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in docs), encoding="utf-8")
    archive = SORTIE.with_suffix(".zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(SORTIE / "documents.jsonl", "documents.jsonl")
        for d in docs:
            z.write(SORTIE / d["fichier"], d["fichier"])
    print(len(docs), "documents,", round(archive.stat().st_size / 1e6), "Mo :", archive)


if __name__ == "__main__":
    main()
