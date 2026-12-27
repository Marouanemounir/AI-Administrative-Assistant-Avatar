"""Jeu de données synthétique pour classer les documents (jalon J2).

    backend/.venv/Scripts/python.exe ml/jeu_classification.py

La variable JEU choisit le jeu, écrit dans ml/donnees/<JEU>/ (images, index.csv, ocr.csv) :
    classification_v3  par défaut : 24 gabarits d'entraînement pour tous les types sauf la photo, et des lettres « autre ».
                       Écrit aussi classification_v3.zip et ses morceaux pour Colab. Le jeu « test » est le même qu'en v1.
    neuf3              jeu séparé pour mesurer le modèle v3, une seule fois. Aucune archive.
    classification_v2, neuf2  deuxième version (27/12/2026), pour la refaire à l'identique.
    classification, neuf  première version (26/12/2026), pour la refaire à l'identique.
Mises en page inventées, marquées SPÉCIMEN, sans emblème ni élément de sécurité. Identités fictives.

Séparation : chaque gabarit, chaque police et chaque nom n'appartient qu'à un seul jeu.
"""
import argparse
import csv
import math
import os
import random
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
cv2.setNumThreads(1)  # le travail est déjà réparti sur plusieurs processus

SORTIE = Path(__file__).resolve().parent / "donnees" / os.environ.get("JEU", "classification_v3")
CLASSES = ["acte_naissance", "autre", "certificat_medical", "certificat_residence", "cnie", "declaration_perte", "formulaire",
           "passeport", "permis", "photo_identite", "timbre"]
JEUX = {
    "train": {"gabarits": range(0, 6), "docs": 25, "polices": ["arial", "calibri", "times", "verdana"],
              "noms": ["EXEMPLE", "MODELE", "FICTIF", "TESTANI", "BENTEST", "EL ESSAI", "AIT DEMO", "SPECIMA"],
              "prenoms": ["Salma", "Élias", "Zoé", "Rayan", "Inès", "Hélène", "Omar", "Lina"], "ville": ["Villetest", "Bourg-Exemple", "Démoville"]},
    "val": {"gabarits": range(6, 8), "docs": 15, "polices": ["georgia", "tahoma"], "noms": ["ESSAYANI", "BENDEMO", "PROTOTYPE"],
            "prenoms": ["Adam", "Nour", "Yasmine"], "ville": ["Port-Essai", "Mont-Modèle"]},
    # Le même document de test existe aux quatre niveaux : on mesure l'effet de la dégradation seule
    "test": {"gabarits": range(8, 10), "docs": 5, "polices": ["trebuc", "cour"], "noms": ["FACTICE", "EL MAQUETTE", "ECHANTILLON"],
             "prenoms": ["Karim", "Sofia", "Ilyas"], "ville": ["Rive-Fictive", "Col-Témoin"]},
    "neuf": {"gabarits": range(10, 18), "docs": 2, "polices": ["Candara", "constan", "corbel", "segoeui"], "noms": ["INVENTE", "BENFAUX", "SIMULACRE", "EL COPIE"],
             "prenoms": ["Hiba", "Younes", "Clara", "Mehdi"], "ville": ["Val-Imaginaire", "Pont-Essai", "Baie-Modèle"]},
    "neuf2": {"gabarits": range(40, 48), "docs": 2, "polices": ["ebrima", "gadugi", "malgun", "pala"], "noms": ["IRREEL", "BENLEURRE", "FIGURANT", "EL PASTICHE"],
              "prenoms": ["Aya", "Hamza", "Louise", "Idriss"], "ville": ["Fort-Chimère", "Lac-Essai", "Plaine-Fictive"]},
    "neuf3": {"gabarits": range(60, 72), "docs": 2, "polices": ["BOOKOS", "GIL_____", "ROCK", "CALIST"], "noms": ["CHIMERE", "BENMIRAGE", "LEURRON", "EL FEINTE"],
              "prenoms": ["Meryem", "Anas", "Camille", "Tarik"], "ville": ["Cap-Imaginaire", "Oasis-Test", "Roche-Fictive"]},
}
# Types que le réseau v1 confondait : il n'avait vu qu'une seule forme de page pour chacun.
# Plus de gabarits, moins de copies de chacun : le nombre d'images par type reste presque le même.
VARIES = {"timbre", "passeport", "declaration_perte"}
GABARITS_VARIES = {"train": (range(20, 32), 9), "val": (range(32, 35), 6)}

# v3 : tous les types sauf la photo. Les gabarits 100 et plus sont dessinés par « variee3 ».
VARIES3 = {c: {"train": [*range(0, 6), *range(100, 118)], "val": [6, 7, *range(118, 122)]} for c in CLASSES if c != "photo_identite"}
VARIES3 |= {c: {"train": [*range(0, 6), *range(20, 32), *range(100, 106)], "val": [6, 7, 32, 33, 34, 118]} for c in VARIES}
DOCS3 = {"train": 7, "val": 5}


def plan():
    """Liste (jeu, classe, gabarit, numéro du document) du jeu demandé."""
    nom = SORTIE.name
    for jeu in [nom] if nom.startswith("neuf") else ["train", "val", "test"]:
        for c in CLASSES:
            gabarits, docs = JEUX[jeu]["gabarits"], JEUX[jeu]["docs"]
            if nom == "classification_v2" and c in VARIES and jeu in GABARITS_VARIES:
                gabarits, docs = [*gabarits, *GABARITS_VARIES[jeu][0]], GABARITS_VARIES[jeu][1]
            if nom == "classification_v3" and c in VARIES3 and jeu in DOCS3:
                gabarits, docs = VARIES3[c][jeu], DOCS3[jeu]
            yield from ((jeu, c, g, i) for g in gabarits for i in range(docs))


GRAS = {"arial": "arialbd", "calibri": "calibrib", "times": "timesbd", "verdana": "verdanab", "georgia": "georgiab", "tahoma": "tahomabd",
        "trebuc": "trebucbd", "cour": "courbd", "Candara": "Candarab", "constan": "constanb", "corbel": "corbelb", "segoeui": "segoeuib",
        "ebrima": "ebrimabd", "gadugi": "gadugib", "malgun": "malgunbd", "pala": "palab", "consola": "consolab", "framd": "framd",
        "BOOKOS": "BOOKOSB", "GIL_____": "GILB____", "ROCK": "ROCKB", "CALIST": "CALISTB"}
TITRES = {
    "cnie": ["Carte nationale d'identité", "Carte d'identité", "Carte nationale d'identité électronique"],
    "permis": ["Permis de conduire", "Permis de conduire, modèle", "Permis"],
    "passeport": ["Passeport", "Passeport biométrique", "Passeport, page d'identité"],
    "formulaire": ["Formulaire de demande", "Formulaire de demande de passeport", "Demande de document"],
    "timbre": ["Timbre électronique", "Reçu de timbre", "Timbre fiscal"],
    "acte_naissance": ["Extrait d'acte de naissance", "Acte de naissance", "Copie intégrale d'acte de naissance"],
    "certificat_residence": ["Certificat de résidence", "Attestation de résidence", "Certificat de domicile"],
    "certificat_medical": ["Certificat médical", "Certificat médical d'aptitude", "Attestation médicale"],
    "declaration_perte": ["Déclaration de perte", "Déclaration de perte ou de vol", "Déclaration de vol"],
}
# Titres jamais vus à l'entraînement, pour la moitié des gabarits des jeux neufs (14 à 17, 44 à 47)
TITRES_NEUFS = {
    "cnie": ["Carte d'identité nationale", "CNIE", "Carte nationale"],
    "permis": ["Permis de conduire national", "Autorisation de conduire", "Permis, carte du conducteur"],
    "passeport": ["Passeport ordinaire", "Document de voyage", "Passeport individuel"],
    "formulaire": ["Demande de passeport", "Fiche de renseignements", "Formulaire à remplir"],
    "timbre": ["Quittance de timbre", "Droit de timbre", "Reçu de paiement du timbre"],
    "acte_naissance": ["Extrait du registre des naissances", "Bulletin de naissance", "Extrait d'état civil"],
    "certificat_residence": ["Justificatif de résidence", "Certificat d'habitation", "Attestation de domicile"],
    "certificat_medical": ["Certificat du médecin", "Avis médical", "Certificat de santé"],
    "declaration_perte": ["Avis de perte", "Attestation de perte de passeport", "Déclaration de vol de passeport"],
}
# v3 : titres ajoutés à l'entraînement et à la validation, dont ceux des démarches du permis
TITRES_V3 = {c: [*TITRES[c], *TITRES_NEUFS[c]] for c in TITRES}
TITRES_V3["formulaire"] += ["Demande de duplicata de permis", "Demande de permis de conduire", "Formulaire de renouvellement", "Demande de carte d'identité"]
TITRES_V3["timbre"] = [*["Reçu de paiement des droits", "Quittance de paiement", "Reçu de paiement en ligne"], *TITRES_V3["timbre"]]  # six gabarits seulement : les nouveaux d'abord
TITRES_V3["declaration_perte"] += ["Déclaration de perte du permis", "Déclaration de vol de permis"]
# Titres du jeu neuf 3, absents de tout le reste, pour ses gabarits 66 à 71
TITRES_NEUF3 = {
    "cnie": ["Carte nationale électronique", "Carte d'identité du citoyen"],
    "permis": ["Carte de conducteur", "Titre de conduite"],
    "passeport": ["Livret de voyage", "Passeport électronique"],
    "formulaire": ["Dossier de demande", "Imprimé de demande"],
    "timbre": ["Reçu des droits de timbre", "Justificatif de paiement du timbre"],
    "acte_naissance": ["Copie d'acte de naissance", "Certificat de naissance"],
    "certificat_residence": ["Certificat de résidence habituelle", "Attestation de lieu de résidence"],
    "certificat_medical": ["Certificat d'aptitude médicale", "Certificat d'examen médical"],
    "declaration_perte": ["Constat de perte", "Déclaration de document perdu"],
}
# « autre » : les sujets du test ne sont jamais vus à l'entraînement
AUTRES = ["facture", "menu", "scolarite", "releve", "affiche", "paysage", "cv", "recette", "billet", "dessin",
          "attestation_travail", "courrier", "contrat", "invitation", "recu_achat", "carte_visite", "ordonnance", "emploi_du_temps"]
AUTRES_NEUF2 = ["quittance_loyer", "assurance", "certificat_travail", "bon_livraison", "bulletin_paie", "reclamation", "garantie", "carte_fidelite"]  # gabarits 40 à 47

# v3, dessinés par « variee3 ». Sujets différents dans chaque jeu : 18 à l'entraînement, 4 en validation, 12 dans le jeu neuf 3.
AUTRES3 = {
    "train": ["attestation_travail", "courrier", "contrat", "invitation", "ordonnance", "recu_achat", "carte_visite", "emploi_du_temps", "quittance_loyer",
              "assurance", "certificat_travail", "bon_livraison", "reclamation", "carte_fidelite", "carte_etudiant", "diplome", "devis", "avis_passage"],
    "val": ["bulletin_paie", "garantie", "carte_bibliotheque", "lettre_motivation"],
    "neuf3": ["abonnement_sport", "attestation_stage", "procuration", "releve_bancaire", "badge", "convocation", "resultat_analyse", "inscription_club",
              "ticket_parking", "autorisation_sortie", "bon_commande", "lettre_recommandation"],
}


def police(nom, taille, gras=False):
    return ImageFont.truetype((GRAS[nom] if gras else nom) + (".TTF" if nom.isupper() else ".ttf"), max(8, int(taille)))  # Pillow distingue la casse


class Doc:
    """Un gabarit fixe la mise en page, un document fixe les valeurs."""
    titre_choisi = None

    def __init__(self, classe, gabarit, jeu, graine):
        self.classe, self.gabarit = classe, gabarit
        g = self.g = random.Random(f"gabarit-{classe}-{gabarit}")
        r = self.r = random.Random(graine)
        c = JEUX[jeu]
        self.police = c["polices"][gabarit % len(c["polices"])]
        self.nom, self.prenom = r.choice(c["noms"]), r.choice(c["prenoms"])
        self.ville = r.choice(c["ville"])
        self.encre = g.choice(["#1c2b2e", "#20242c", "#2a2118", "#0f2f44"])
        self.gris = g.choice(["#4b5a5e", "#5a5a5a", "#5d5348"])
        self.accent = g.choice(["#2f6f73", "#7a4b1f", "#40518a", "#6d2f45", "#3e6b35", "#555555"])
        self.papier = g.choice(["#fbfbf7", "#ffffff", "#f3efe4", "#eaf1f0", "#f4eef2", "#eef0f7"])
        self.style = g.choice(["dessous", "ligne", "deux_colonnes", "cases"])
        self.bandeau = g.random() < .5
        self.centre = g.random() < .5
        self.cadre = g.random() < .4
        self.portrait_droite = g.random() < .5

    def date(self, a=1960, b=2030):
        return f"{self.r.randint(1, 28):02d}/{self.r.randint(1, 12):02d}/{self.r.randint(a, b)}"

    def numero(self):
        return f"{self.r.choice('XZ')}{self.r.choice('XZ')}{self.r.randint(0, 999999):06d}"

    def page(self, l, h):
        self.im = Image.new("RGB", (l, h), self.papier)
        self.d = ImageDraw.Draw(self.im)
        self.l, self.h = l, h
        if self.cadre:
            self.d.rectangle((18, 18, l - 18, h - 18), outline=self.accent, width=5)

    def ecrire(self, x, y, t, taille, gras=False, couleur=None, ancre="la"):
        self.d.text((x, y), t, font=police(self.police, taille, gras), fill=couleur or self.encre, anchor=ancre)

    def titre(self, taille):
        t = self.titre_choisi or (TITRES_NEUFS if self.gabarit in (14, 15, 16, 17, 44, 45, 46, 47) and self.classe != "autre" else TITRES)[self.classe][self.gabarit % 3]
        t = t.upper() if self.g.random() < .4 else t
        while police(self.police, taille, True).getlength(t) > self.l - 110:
            taille -= 2
        if self.bandeau:
            self.d.rectangle((0, 0, self.l, taille * 2.3), fill=self.accent)
        couleur = "#ffffff" if self.bandeau else self.encre
        x, a = (self.l / 2, "ma") if self.centre else (55, "la")
        self.ecrire(x, taille * .6, t, taille, True, couleur, a)
        return int(taille * 2.9)

    def visage(self, x, y, l, h):
        d = self.d
        d.rectangle((x, y, x + l, y + h), fill=self.r.choice(["#d7dedd", "#dfe6ee", "#e6e2da"]))
        gris = self.r.choice(["#a9b6b5", "#a5a9b5", "#b5aca0"])
        d.ellipse((x + .29 * l, y + .16 * h, x + .71 * l, y + .56 * h), fill=gris)
        d.pieslice((x + .1 * l, y + .6 * h, x + .9 * l, y + 1.4 * h), 180, 360, fill=gris)
        d.rectangle((x, y + h, x + l, y + 1.42 * h), fill=self.papier)

    def champs(self, lignes, x, y, l, pas, t):
        for i, (lib, val) in enumerate(lignes):
            X, Y = x, y + i * pas
            if self.style == "deux_colonnes":
                X, Y = x + (i % 2) * l / 2, y + (i // 2) * pas * 1.35
            if self.style == "ligne":
                self.ecrire(X, Y, lib + " :", t, couleur=self.gris)
                self.ecrire(X + police(self.police, t).getlength(lib + " :  "), Y, val, t * 1.05, True)
            else:
                self.ecrire(X, Y, lib, t * .75, couleur=self.gris)
                if self.style == "cases":
                    self.d.rectangle((X, Y + t * .95, X + min(l * .92, 620), Y + t * 2.3), outline=self.gris, width=2)
                self.ecrire(X + 8, Y + t * 1.02, val, t, True)

    def texte(self, phrases, x, y, t, interligne=1.7):
        f = police(self.police, t)
        for phrase in phrases:
            ligne = ""
            for mot in phrase.split():
                if f.getlength(f"{ligne} {mot}") > self.l - 2 * x:
                    self.ecrire(x, y, ligne, t)
                    y, ligne = y + t * interligne, ""
                ligne = f"{ligne} {mot}".strip()
            self.ecrire(x, y, ligne, t)
            y += t * interligne * 1.4
        return y

    def signature(self, x, y):
        pts = [(x + i * 6, y + math.sin(i * .6 + self.r.random()) * self.r.uniform(8, 34)) for i in range(40)]
        self.d.line(pts, fill=self.r.choice(["#1d2f86", "#22252b"]), width=4, joint="curve")

    # --- Classes ---

    def identite(self):
        return [("Nom", self.nom), ("Prénom", self.prenom), ("Date de naissance", self.date(1950, 2007))]

    def carte(self, lignes, l=1000, h=640):
        self.page(l, h)
        y = self.titre(46)
        p = 230
        px = l - p - 55 if self.portrait_droite else 55
        self.visage(px, y + 15, p, 290)
        self.champs(lignes, 55 if self.portrait_droite else p + 100, y + 10, l - p - 170, (h - y - 40) / len(lignes), 29)

    def cnie(self):
        self.carte([*self.identite(), ("N° CNIE", self.numero()), ("Valable jusqu'au", self.date(2024, 2036))])

    def permis(self):
        self.carte([*self.identite(), ("N° du permis", self.numero())])
        y = self.h - 105
        self.d.rectangle((30, y - 12, self.l - 30, self.h - 25), fill=self.papier)
        for i, c in enumerate(["A1", "A", "B", "C", "D", "E"]):
            x = 55 + i * (self.l - 110) / 6
            self.d.rectangle((x, y, x + (self.l - 110) / 6, y + 65), outline=self.accent, width=3)
            self.ecrire(x + 14, y + 16, c, 28, True)
            if self.r.random() < .5 or c == "B":
                self.ecrire(x + 62, y + 20, self.date(2010, 2026)[3:], 20)

    def passeport(self):
        self.page(1000, 1380)
        self.d.line((0, 690, 1000, 690), fill=self.gris, width=4)
        haut = self.titre(50)
        self.texte(["Page d'observations. Ce document fictif ne permet aucun voyage."], 55, haut + 40, 26)
        p, y = 250, 760
        px = self.l - p - 55 if self.portrait_droite else 55
        self.visage(px, y, p, 320)
        self.champs([("N° du passeport", self.numero()), *self.identite(), ("Expire le", self.date(2024, 2036))],
                    55 if self.portrait_droite else p + 100, y, self.l - p - 170, 112, 29)

    def formulaire(self):
        self.page(1000, 1400)
        y = self.titre(44)
        self.champs([*self.identite(), ("N° CNIE", self.numero()), ("Adresse", self.ville), ("Fait le", self.date(2025, 2026))], 55, y + 10, 890, 125, 30)
        y = 1010
        self.ecrire(55, y, "Motif de la demande", 25, couleur=self.gris)
        choix = self.r.randrange(3)
        for i, m in enumerate(["Première demande", "Renouvellement", "Perte ou vol"]):
            Y = y + 45 + i * 44
            self.d.rectangle((58, Y, 84, Y + 26), outline=self.encre, width=3)
            if i == choix:
                self.d.line((60, Y + 2, 82, Y + 24), fill=self.encre, width=5)
            self.ecrire(100, Y - 3, m, 25)
        self.ecrire(560, y, "Signature du demandeur", 25, couleur=self.gris)
        self.d.rectangle((560, y + 45, 940, y + 190), outline=self.gris, width=2)
        if self.r.random() < .7:
            self.signature(610, y + 115)

    def timbre(self):
        self.page(*self.g.choice([(1000, 520), (760, 900), (900, 640)]))
        y = self.titre(42)
        self.ecrire(55, y + 10, self.r.choice(["500,00 DH", "300,00 DH", "150,00 DH", "500 DH"]), 82, True, self.accent)
        for x in range(30, self.l - 30, 26):
            self.d.line((x, y + 125, x + 13, y + 125), fill=self.gris, width=3)
        self.champs([("Référence", f"TEST-{self.r.randint(0, 9999):04d}"), ("Payé le", self.date(2025, 2026))], 55, y + 150, self.l - 110, 95, 29)

    def lettre(self, phrases, entete=None, colonne=False):
        self.page(1000, 1400)
        y = self.titre(44) + 25
        if entete:
            y = self.texte(entete, 60, y, 23, 1.4) + 25
        if colonne:
            self.champs([*self.identite(), ("Lieu", self.ville)], 60, y, 880, 105, 28)
            y += 450
        y = self.texte(phrases, 60, y, 27)
        self.ecrire(560, min(y + 70, 1180), f"{self.ville}, le {self.date(2025, 2026)}", 24)
        if self.r.random() < .8:
            self.signature(620, min(y + 170, 1290))
        if self.g.random() < .6:  # cachet inventé, seulement le mot SPÉCIMEN
            x, Y = 130, min(y + 60, 1170)
            self.d.ellipse((x, Y, x + 190, Y + 190), outline=self.accent, width=5)
            self.ecrire(x + 95, Y + 95, "SPÉCIMEN", 25, True, self.accent, "mm")

    def acte_naissance(self):
        self.lettre([f"Le {self.date(1950, 2007)} est né(e) à {self.ville} l'enfant {self.prenom} {self.nom}.",
                     f"Père : {self.r.choice(['Karim', 'Omar', 'Adam'])} {self.nom}. Mère : {self.r.choice(['Lina', 'Nour', 'Sofia'])}.",
                     f"Acte fictif numéro {self.r.randint(1, 999)}, registre de l'année {self.r.randint(1950, 2007)}.", "Mentions marginales : aucune."],
                    colonne=self.g.random() < .6)

    def certificat_residence(self):
        self.lettre([f"Il est certifié que {self.prenom} {self.nom}, titulaire de la carte {self.numero()},",
                     f"demeure au {self.r.randint(1, 200)} rue de l'Exemple, à {self.ville}.", "Ce certificat fictif est remis à la demande de la personne."],
                    colonne=self.g.random() < .3)

    def certificat_medical(self):
        self.lettre([f"Je certifie avoir examiné {self.prenom} {self.nom} et constaté :", "Acuité visuelle : 10/10. Tension : normale.",
                     f"Aptitude : {self.r.choice(['apte', 'apte avec correction'])}.", "Certificat fictif, sans valeur médicale."],
                    entete=[f"Docteur {self.r.choice(['Fictif', 'Modèle'])}, médecine générale", f"Cabinet de l'Exemple, {self.ville}"])

    def declaration_perte(self):
        self.lettre([f"Je soussigné(e) {self.prenom} {self.nom} déclare {self.r.choice(['la perte', 'le vol'])} de mon passeport",
                     f"numéro {self.numero()}, le {self.date(2025, 2026)} à {self.ville}.", "Je déclare exacts ces renseignements fictifs."],
                    colonne=self.g.random() < .5)

    def photo_identite(self):
        r = self.r
        self.papier = r.choice(["#dfe9f3", "#f4f4f2", "#cfd3d4", "#d5e2ee"])
        self.cadre = False
        self.page(700, 900)
        d, peau = self.d, r.choice(["#c99a78", "#a87450", "#e0b896", "#8a5a3c", "#f0cdb0"])
        dx, k = r.randint(-25, 25), r.uniform(.88, 1.08)
        X, Y = (lambda x: 350 + dx + (x - 350) * k), (lambda y: 420 + (y - 420) * k)
        boite = lambda a, b, c, e: (X(a), Y(b), X(c), Y(e))  # noqa: E731
        poil = r.choice(["#2c211c", "#4a3524", "#1a1a1a", "#77706a", "#8a5a2b"])
        if self.gabarit % 2:
            d.rounded_rectangle(boite(165, 150, 535, 760), 150, fill=poil)
        d.ellipse((X(90), Y(660), X(610), Y(1250)), fill=r.choice(["#35505a", "#6b3d46", "#3f4a3a", "#2e3350", "#7a6a50"]))
        d.rectangle(boite(295, 580, 405, 720), fill=peau)
        d.ellipse(boite(195, 180, 505, 620), fill=peau)
        d.pieslice(boite(180, 140, 520, [560, 480, 430][self.gabarit % 3]), 180, 360, fill=poil)
        for x in (285, 415):
            d.ellipse(boite(x - 20, 385, x + 20, 409), fill="#2c211c")
            if self.gabarit % 5 == 2:
                d.ellipse(boite(x - 50, 355, x + 50, 440), outline="#222", width=6)
        d.arc(boite(290, 470, 410, 540), 20, 160, fill="#7a3f36", width=6)

    def autre(self):
        r, sujet = self.r, AUTRES_NEUF2[self.gabarit - 40] if self.gabarit >= 40 else AUTRES[self.gabarit]
        prix = lambda: f"{r.randint(10, 900)},{r.randint(0, 99):02d} DH"  # noqa: E731
        if sujet in ("paysage", "dessin"):
            self.papier, self.cadre = r.choice(["#bcd9ea", "#f2d9b8", "#d6e6cf"]), False
            self.page(*r.choice([(1000, 700), (760, 1000)]))
            for _ in range(r.randint(5, 14)):
                x, y, t = r.randint(0, self.l), r.randint(0, self.h), r.randint(50, 320)
                f = [self.d.ellipse, self.d.rectangle][sujet == "dessin" and r.random() < .6]
                f((x - t, y - t * .6, x + t, y + t * .6), fill=r.choice(["#4f7f52", "#d98f4e", "#7a94b8", "#e6c84f", "#a35d5d", "#f5f5f0"]))
            if sujet == "paysage":
                self.d.polygon([(0, self.h), (self.l * .35, self.h * .45), (self.l * .6, self.h * .75), (self.l * .85, self.h * .5), (self.l, self.h)], fill="#5b6f63")
            return
        # Ajoutées après la v1 : aucun tirage au hasard pour les gabarits 0 à 9, sinon leurs images changent
        lettres = {} if self.gabarit < 10 else {  # même allure que les certificats : le cas le plus piégeux
            "attestation_travail": ("Attestation de travail", [f"Nous attestons que {self.prenom} {self.nom} travaille chez Société Exemple", f"depuis le {self.date(2010, 2024)}.", "Attestation fictive remise à la demande de la personne."]),
            "courrier": ("Demande de rendez-vous", ["Madame, Monsieur,", f"Je souhaite un rendez-vous le {self.date(2026, 2027)} à {self.ville}.", f"Cordialement, {self.prenom} {self.nom}."]),
            "contrat": ("Contrat de location", [f"Entre Société Exemple et {self.prenom} {self.nom},", f"le logement situé à {self.ville} est loué {prix()} par mois.", "Contrat fictif, sans valeur."]),
            "invitation": ("Invitation", [f"{self.prenom} {self.nom} vous invite à une fête", f"le {self.date(2026, 2027)} à {self.ville}.", "Réponse souhaitée avant la fin du mois."]),
            "ordonnance": ("Ordonnance", [f"Pour {self.prenom} {self.nom}", "Sirop fictif : une cuillère matin et soir.", "Repos pendant trois jours."]),
        }
        if self.gabarit >= 40:
            lettres = {
                "assurance": ("Attestation d'assurance", [f"La compagnie Exemple assure {self.prenom} {self.nom}", f"jusqu'au {self.date(2026, 2028)}, à {self.ville}.", "Attestation fictive, sans garantie réelle."]),
                "certificat_travail": ("Certificat de travail", [f"Société Exemple certifie que {self.prenom} {self.nom} a travaillé", f"du {self.date(2010, 2018)} au {self.date(2019, 2025)}.", "La personne est libre de tout engagement."]),
                "reclamation": ("Lettre de réclamation", ["Madame, Monsieur,", f"Mon colis du {self.date(2025, 2026)} n'est pas arrivé à {self.ville}.", f"Merci de me répondre. {self.prenom} {self.nom}."]),
            }
        if sujet in lettres:
            TITRES["autre"] = [lettres[sujet][0]] * 3
            return self.lettre(lettres[sujet][1])
        contenu = {
            "facture": ("Facture d'électricité", [("Client", f"{self.nom} {self.prenom}"), ("Consommation", f"{r.randint(80, 600)} kWh"), ("À payer", prix())]),
            "menu": ("Menu du jour", [("Entrée", r.choice(["Salade", "Soupe"])), ("Plat", r.choice(["Tajine", "Couscous", "Poisson"])), ("Prix", prix())]),
            "scolarite": ("Attestation de scolarité", [("Étudiant", f"{self.nom} {self.prenom}"), ("Année", "2026-2027"), ("Filière", "Informatique")]),
            "releve": ("Relevé de notes", [("Nom", self.nom), *[(m, f"{r.randint(8, 19)}/20") for m in ("Mathématiques", "Réseaux", "Anglais")]]),
            "affiche": (r.choice(["Grand concert", "Fête du livre"]), [("Où", self.ville), ("Quand", self.date(2026, 2027)), ("Entrée", prix())]),
            "cv": ("Curriculum vitae", [("Nom", f"{self.prenom} {self.nom}"), ("Formation", "Master"), ("Expérience", f"{r.randint(1, 9)} ans"), ("Langues", "Français, anglais")]),
            "recette": ("Recette du gâteau", [("Farine", f"{r.randint(100, 400)} g"), ("Œufs", str(r.randint(2, 6))), ("Cuisson", f"{r.randint(20, 60)} min")]),
            "billet": ("Billet de train", [("Voyageur", self.nom), ("Trajet", f"{self.ville} - Gare-Test"), ("Départ", self.date(2026, 2027)), ("Prix", prix())]),
            "recu_achat": ("Reçu d'achat", [("Magasin", "Boutique Exemple"), ("Article", r.choice(["Cahier", "Lampe", "Sac"])), ("Total", prix())]),
            "carte_visite": ("Société Exemple", [("Contact", f"{self.prenom} {self.nom}"), ("Fonction", "Ingénieur"), ("Ville", self.ville)]),
            "emploi_du_temps": ("Emploi du temps", [("Lundi", "Réseaux"), ("Mardi", "Anglais"), ("Mercredi", "Projet"), ("Groupe", f"G{r.randint(1, 4)}")]),
        }.get(sujet)
        if self.gabarit >= 40:
            contenu = {
                "quittance_loyer": ("Quittance de loyer", [("Locataire", f"{self.nom} {self.prenom}"), ("Mois", self.date(2025, 2026)[3:]), ("Montant payé", prix())]),
                "bon_livraison": ("Bon de livraison", [("Client", self.nom), ("Référence", f"BL-{r.randint(0, 9999):04d}"), ("Livré le", self.date(2025, 2026)), ("Colis", str(r.randint(1, 9)))]),
                "bulletin_paie": ("Bulletin de paie", [("Salarié", f"{self.nom} {self.prenom}"), ("Période", self.date(2025, 2026)[3:]), ("Net à payer", prix())]),
                "garantie": ("Bon de garantie", [("Appareil", r.choice(["Radio", "Four", "Montre"])), ("Acheté le", self.date(2024, 2026)), ("Durée", "24 mois")]),
                "carte_fidelite": ("Carte de fidélité", [("Membre", f"{self.prenom} {self.nom}"), ("Numéro", self.numero()), ("Points", str(r.randint(10, 900)))]),
            }[sujet]
        self.page(*self.g.choice([(1000, 1400), (1000, 700), (800, 1000)]))
        TITRES["autre"] = [contenu[0]] * 3
        y = self.titre(46)
        self.champs(contenu[1], 55, y + 20, self.l - 110, min(150, (self.h - y - 60) / len(contenu[1])), 32)

    def variee(self):
        """Mise en page tirée au hasard par gabarit : format, place du titre et du portrait, tableau, texte, bandes.
        Un jeu neuf y ajoute deux formes jamais vues : bande sur le côté et titre en bas."""
        g, r, c, neuf = self.g, self.r, self.classe, self.gabarit >= 40
        formats = {"passeport": [(1000, 700), (1000, 620), (1000, 820), (760, 1000), (1000, 1000), (1400, 950)],
                   "declaration_perte": [(1000, 1400), (1000, 1100), (1000, 720), (1000, 900), (800, 1000), (1000, 1250)],
                   "timbre": [(1000, 620), (1000, 480), (700, 1000), (1000, 800), (560, 1000), (1000, 1000)]}[c]
        l, h = formats[self.gabarit % 6]
        l, h = int(l * g.uniform(.93, 1.07)), int(h * g.uniform(.93, 1.07))
        num = (g.choice(["N° du passeport", "Numéro du passeport", "Passeport n°"]), self.numero())
        lignes = {
            "passeport": [num, *self.identite(), (g.choice(["Expire le", "Date d'expiration", "Valable jusqu'au"]), self.date(2024, 2036)), ("Délivré à", self.ville), ("Nationalité", "Fictive")],
            "declaration_perte": [*self.identite(), num, (g.choice(["Déclaré le", "Date de déclaration", "Perdu le"]), self.date(2025, 2026)), ("Lieu", self.ville), ("Objet", r.choice(["Perte", "Vol"]))],
            "timbre": [(g.choice(["Montant", "Montant payé", "Somme"]), r.choice(["500,00 DH", "300,00 DH", "150,00 DH", "500 DH"])),
                       (g.choice(["Référence", "Référence du timbre", "Code"]), f"TEST-{r.randint(2025, 2026)}-{r.randint(0, 9999):04d}"),
                       (g.choice(["Payé le", "Date de paiement"]), self.date(2025, 2026)), ("Démarche", "Passeport"), ("Payé par", f"{self.prenom} {self.nom}")],
        }[c]
        garde = {"passeport": 4, "declaration_perte": 4, "timbre": 3}[c]
        lignes = lignes[:garde + g.randint(0, len(lignes) - garde)]
        if g.random() < .4:
            g.shuffle(lignes)
        self.page(l, h)
        x0, bas = g.randint(40, 90), h - 35
        forme = g.choice(["bande", "bas"]) if neuf else None
        if forme == "bande":
            self.bandeau, self.centre, large = False, False, 90
            self.d.rectangle((0, 0, large, h), fill=self.accent)
            x0 = 55
            page, self.l = self.im, l  # le titre commence à x = 55 : on dessine à part, puis on décale
            self.im = Image.new("RGB", (l - large, h), self.papier)
            self.d, self.l = ImageDraw.Draw(self.im), l - large
        l = self.l
        taille = g.randint(36, 60)
        if forme == "bas":
            self.bandeau = False
            y = 40
            haut = self.im.copy()
            self.titre(taille)
            titre = self.im.crop((0, 0, l, int(taille * 1.9)))
            self.im.paste(haut)
            self.im.paste(titre.crop((30, 12, l - 30, titre.height)), (30, h - titre.height - 20))
            bas = h - titre.height - 40
        else:
            y = self.titre(taille)
        if g.random() < .5 and forme != "bas":
            self.ecrire(x0, y - taille * .4, g.choice(["Document fictif", "Exemplaire de démonstration", "Modèle sans valeur"]), 22, couleur=self.gris)
            y += 25
        x, large = x0, l - 2 * x0
        if c == "passeport":
            p = int(min(l * .27, (bas - y) * .55))
            place = g.choice(["gauche", "droite", "haut"]) if h >= l else g.choice(["gauche", "droite"])
            self.visage({"gauche": x0, "droite": l - p - x0, "haut": x0}[place], y, p, int(p * 1.22))
            if place == "haut":
                y += int(p * 1.22) + 25
            else:
                x, large = x0 + (p + 45 if place == "gauche" else 0), large - p - 45
        if c == "declaration_perte":
            if bas - y > 640 and g.random() < .6:
                y = self.texte([f"Je déclare {r.choice(['la perte', 'le vol'])} de mon passeport et j'indique les renseignements suivants."], x0, y, 25) + 10
            if bas - y > 520:
                Y = bas - 130
                self.ecrire(x0 + g.choice([0, large // 2]), Y, "Signature", 22, couleur=self.gris)
                if r.random() < .7:
                    self.signature(x0 + large // 2 - 60, Y + 75)
                bas = Y - 15
        n = len(lignes)
        colonnes = self.style == "deux_colonnes" and large > 560
        pas = min(g.randint(85, 150), (bas - y) / (math.ceil(n / 2) * 1.35 if colonnes else n))
        t = min(g.randint(26, 40), pas / (1.35 if self.style == "ligne" else 2.4), large / 15)
        if self.style == "deux_colonnes" and not colonnes:
            self.style = "dessous"
        if self.style == "ligne" and large < 520:
            self.style = "dessous"
            t = min(t, pas / 2.4)
        if g.random() < .35 and not colonnes:  # tableau
            for i in range(n + 1):
                self.d.line((x - 12, y + i * pas - 8, x + large, y + i * pas - 8), fill=self.gris, width=2)
        self.champs(lignes, x, y, large, pas, t)
        if forme == "bande":
            page.paste(self.im, (90, 0))
            self.im = page

    def contenu3(self):
        """Titres possibles, champs et phrases d'un document pour « variee3 »."""
        g, r, c, S = self.g, self.r, self.classe, f"{self.prenom} {self.nom}"
        nom = (g.choice(["Nom", "Nom de famille"]), self.nom)
        prenom = (g.choice(["Prénom", "Prénoms"]), self.prenom)
        ne = (g.choice(["Date de naissance", "Né(e) le"]), self.date(1950, 2007))
        carte = (g.choice(["N° CNIE", "Numéro de la carte", "Carte n°"]), self.numero())
        recent, objet = self.date(2025, 2026), g.choice(["passeport", "permis", "carte"])
        adresse = f"{r.randint(1, 200)} rue de l'Exemple, {self.ville}"
        delivre = (g.choice(["Délivré le", "Date de délivrance", "Établi le"]), recent)
        prix = f"{r.randint(20, 900)},{r.choice(['00', '00', '50'])} DH"
        fictif = g.choice(["Document fictif, sans valeur.", "Fait à la demande de la personne.", "Exemplaire fictif remis à la personne."])
        if c == "autre":
            jeu = "neuf3" if self.gabarit < 100 else "train" if self.gabarit < 118 else "val"
            sujet = AUTRES3[jeu][self.gabarit - {"neuf3": 60, "train": 100, "val": 118}[jeu]]
            periode = f"du {self.date(2018, 2021)} au {self.date(2022, 2026)}"
            return {
                "attestation_travail": ("Attestation de travail", [nom, prenom, ("Fonction", "Technicien"), ("Depuis le", self.date(2010, 2024))], [f"Nous attestons que {S} travaille chez Société Exemple.", fictif]),
                "courrier": ("Demande de rendez-vous", [], ["Madame, Monsieur,", f"Je souhaite un rendez-vous le {recent} à {self.ville}.", f"Cordialement, {S}."]),
                "contrat": ("Contrat de location", [("Locataire", S), ("Adresse", adresse), ("Loyer", prix)], ["Le logement est loué pour une durée d'un an.", "Contrat fictif, sans valeur."]),
                "invitation": ("Invitation", [("Le", recent), ("À", self.ville)], [f"{S} vous invite à une fête.", "Réponse souhaitée avant la fin du mois."]),
                "ordonnance": ("Ordonnance", [("Patient", S), ("Date", recent)], ["Sirop fictif : une cuillère matin et soir.", "Repos pendant trois jours."]),
                "recu_achat": ("Reçu d'achat", [("Magasin", "Boutique Exemple"), ("Article", r.choice(["Cahier", "Lampe", "Sac"])), ("Total", prix), ("Payé le", recent)], []),
                "carte_visite": ("Société Exemple", [("Contact", S), ("Fonction", "Ingénieur"), ("Ville", self.ville)], []),
                "emploi_du_temps": ("Emploi du temps", [("Lundi", "Réseaux"), ("Mardi", "Anglais"), ("Mercredi", "Projet"), ("Jeudi", "Sport")], []),
                "quittance_loyer": ("Quittance de loyer", [("Locataire", S), ("Mois", recent[3:]), ("Montant payé", prix), ("Payé le", recent)], [f"Reçu la somme indiquée pour le logement de {self.ville}."]),
                "assurance": ("Attestation d'assurance", [nom, prenom, ("Contrat", self.numero()), ("Valable jusqu'au", self.date(2026, 2028))], ["La compagnie Exemple assure la personne nommée.", fictif]),
                "certificat_travail": ("Certificat de travail", [nom, prenom, ("Période", periode)], [f"Société Exemple certifie que {S} a travaillé dans ses services.", "La personne est libre de tout engagement."]),
                "bon_livraison": ("Bon de livraison", [("Client", self.nom), ("Référence", f"BL-{r.randint(0, 9999):04d}"), ("Livré le", recent), ("Colis", str(r.randint(1, 9)))], []),
                "reclamation": ("Lettre de réclamation", [], ["Madame, Monsieur,", f"Mon colis du {recent} n'est pas arrivé à {self.ville}.", f"Merci de me répondre. {S}."]),
                "carte_fidelite": ("Carte de fidélité", [("Membre", S), ("Numéro", self.numero()), ("Points", str(r.randint(10, 900)))], []),
                "carte_etudiant": ("Carte d'étudiant", [nom, prenom, ne, ("Filière", "Informatique")], []),
                "diplome": ("Diplôme de fin de formation", [nom, prenom, ne, ("Mention", r.choice(["Bien", "Assez bien"]))], [f"L'école Exemple certifie que {S} a réussi la formation.", fictif]),
                "devis": ("Devis de travaux", [("Client", S), ("Adresse", adresse), ("Montant", prix), ("Date", recent)], ["Devis valable trente jours."]),
                "avis_passage": ("Avis de passage", [("Destinataire", S), ("Passage le", recent), ("Référence", self.numero())], ["Votre colis vous attend au bureau de l'Exemple."]),
                "bulletin_paie": ("Bulletin de paie", [("Salarié", S), ("Période", recent[3:]), ("Net à payer", prix)], []),
                "garantie": ("Bon de garantie", [("Appareil", r.choice(["Radio", "Four", "Montre"])), ("Acheté le", recent), ("Durée", "24 mois")], ["La garantie couvre les pannes fictives."]),
                "carte_bibliotheque": ("Carte de bibliothèque", [nom, prenom, ("Numéro", self.numero()), ("Valable jusqu'au", self.date(2026, 2030))], []),
                "lettre_motivation": ("Lettre de motivation", [], ["Madame, Monsieur,", "Votre entreprise m'intéresse et je souhaite la rejoindre.", f"Je suis disponible dès le {recent}. {S}."]),
                "abonnement_sport": ("Abonnement de sport", [nom, prenom, ("Expire le", self.date(2026, 2028)), ("Salle", self.ville)], []),
                "attestation_stage": ("Attestation de stage", [nom, prenom, ("Période", periode)], [f"Société Exemple atteste que {S} a effectué un stage.", fictif]),
                "procuration": ("Procuration", [("Mandant", S), ("Fait le", recent)], [f"Je soussigné(e) {S} donne pouvoir à une autre personne", "pour retirer un colis à ma place."]),
                "releve_bancaire": ("Relevé de compte", [("Titulaire", S), ("Mois", recent[3:]), ("Solde", prix)], ["Banque Exemple, relevé fictif."]),
                "badge": ("Badge visiteur", [nom, prenom, ("Société", "Exemple"), ("Le", recent)], []),
                "convocation": ("Convocation à une réunion", [("Le", recent), ("Lieu", self.ville)], [f"{S} est prié(e) de se présenter à la réunion.", "Merci d'apporter ce courrier."]),
                "resultat_analyse": ("Résultats d'analyse", [("Patient", S), ("Prélevé le", recent), ("Glycémie", "0,90 g/L"), ("Fer", "normal")], ["Laboratoire Exemple, résultats fictifs."]),
                "inscription_club": ("Bulletin d'inscription au club", [nom, prenom, ne, ("Activité", r.choice(["Échecs", "Natation"]))], ["Je souhaite participer aux activités du club."]),
                "ticket_parking": ("Ticket de parking", [("Entrée le", recent), ("Payé", prix), ("Place", str(r.randint(1, 300)))], []),
                "autorisation_sortie": ("Autorisation de sortie scolaire", [("Élève", S), ("Le", recent)], ["J'autorise mon enfant à participer à la visite du musée."]),
                "bon_commande": ("Bon de commande", [("Client", S), ("Commande", self.numero()), ("Total", prix), ("Adresse", adresse)], []),
                "lettre_recommandation": ("Lettre de recommandation", [], ["Madame, Monsieur,", f"Je recommande {S}, qui a travaillé avec moi à {self.ville}.", "Son travail a toujours été sérieux."]),
            }[sujet]
        titres = TITRES_V3[c] if self.gabarit >= 100 else TITRES_NEUF3[c] if self.gabarit >= 66 else TITRES[c]
        # Chaque titre passe à son tour : pas de hasard sur ce que le réseau a vu
        titre = titres[self.gabarit % len(titres)]
        lignes, phrases = {
            "cnie": ([carte, nom, prenom, ne, ("Valable jusqu'au", self.date(2024, 2036)), ("Lieu de naissance", self.ville)], []),
            "permis": ([(g.choice(["N° du permis", "Numéro du permis", "Permis n°"]), self.numero()), nom, prenom, ne, delivre, ("Catégories", r.choice(["B", "A, B", "B, C"]))], []),
            "passeport": ([(g.choice(["N° du passeport", "Numéro du passeport"]), self.numero()), nom, prenom, ne, (g.choice(["Expire le", "Date d'expiration"]), self.date(2024, 2036)), ("Délivré à", self.ville)], []),
            "formulaire": ([nom, prenom, ne, carte, ("Motif", r.choice(["Première demande", "Renouvellement", "Perte ou vol"])), (g.choice(["Fait le", "Date de signature"]), recent), ("Adresse", adresse)], []),
            "timbre": ([(g.choice(["Montant", "Montant payé", "Somme"]), r.choice(["500,00 DH", "300,00 DH", "100 DH", "75,00 DH"])), (g.choice(["Référence", "Référence du reçu", "Code"]), f"TEST-{r.randint(2025, 2026)}-{r.randint(0, 9999):04d}"),
                        (g.choice(["Payé le", "Date de paiement"]), recent), ("Démarche", {"carte": "Carte d'identité"}.get(objet, objet.capitalize())), ("Payé par", S)], []),
            "acte_naissance": ([(g.choice(["N° de l'acte", "Acte n°"]), f"TEST-{r.randint(1, 999)}"), nom, prenom, ne, (g.choice(["Lieu de naissance", "Né(e) à"]), self.ville), ("Père", r.choice(["Karim", "Omar", "Adam"]))],
                               [f"Extrait fictif du registre de l'année {r.randint(1950, 2007)}.", "Mentions marginales : aucune."]),
            "certificat_residence": ([nom, prenom, (g.choice(["Adresse", "Demeurant au", "Domicile"]), adresse), delivre, carte],
                                     [f"Il est certifié que {S} habite à l'adresse indiquée.", fictif]),
            "certificat_medical": ([nom, prenom, (g.choice(["Aptitude", "Conclusion", "Avis"]), r.choice(["Apte", "Apte avec correction", "Inapte"])), delivre, ("Médecin", "Docteur Fictif")],
                                   [f"Je certifie avoir examiné {S}.", "Certificat fictif, sans valeur médicale."]),
            "declaration_perte": ([nom, prenom, (g.choice(["Document perdu", "N° du document"]), self.numero()), (g.choice(["Déclaré le", "Date de déclaration", "Perdu le"]), recent), ("Lieu", self.ville)],
                                  [f"Je déclare {r.choice(['la perte', 'le vol'])} de {'ma carte' if objet == 'carte' else 'mon ' + objet}.", "Ces renseignements fictifs sont exacts."]),
        }[c]
        garde = {"timbre": 3, "certificat_medical": 4, "certificat_residence": 4}.get(c, 4)
        return titre, lignes[:garde + g.randint(0, len(lignes) - garde)], phrases

    def variee3(self):
        """v3 : la même famille de mises en page pour tous les types, « autre » compris. La forme de la page ne trahit plus le type.
        Le jeu neuf 3 y ajoute deux formes jamais vues : titre en bas et bande sur le côté."""
        g, r, c = self.g, self.r, self.classe
        titre, lignes, phrases = self.contenu3()
        petit = c in ("cnie", "permis", "passeport", "timbre") or not phrases
        l, h = g.choice([(1000, 640), (1000, 700), (1000, 820), (1000, 1000), (760, 1000)] if petit and c != "formulaire" else
                        [(1000, 1400), (1000, 1250), (1000, 1100), (1000, 1000), (1000, 820), (820, 1100)])
        l, h = int(l * g.uniform(.94, 1.06)), int(h * g.uniform(.94, 1.06))
        forme = ("bas" if self.gabarit % 2 else "bande") if self.gabarit < 100 and self.gabarit % 3 == 2 else None
        self.page(l, h)
        self.titre_choisi, taille = titre, g.randint(38, 60)
        x0, bas = g.randint(40, 90), h - 40
        if forme == "bas":
            while police(self.police, taille, True).getlength(titre) > l - 110:
                taille -= 2
            self.ecrire(l / 2, h - 35, titre, taille, True, self.accent, "mb")
            y, bas = 45, h - taille - 70
        else:
            y = self.titre(taille)
        if g.random() < .5:
            self.ecrire(x0, y - 8, g.choice(["Document fictif", "Sans valeur", "Exemplaire de test", "Document fictif, sans valeur"]), g.randint(20, 27), couleur=self.gris)
            y += 38
        x, large = x0, l - 2 * x0
        if c in ("cnie", "permis", "passeport") or c == "autre" and titre.startswith(("Carte d'é", "Carte de b", "Badge", "Abonnement")):
            p = int(min(l * .27, (bas - y) * .5))
            place = g.choice(["gauche", "droite", "haut"]) if h >= l else g.choice(["gauche", "droite"])
            self.visage({"gauche": x0, "droite": l - p - x0, "haut": x0}[place], y, p, int(p * 1.22))
            if place == "haut":
                y += int(p * 1.22) + 25
            else:
                x, large = x0 + (p + 45 if place == "gauche" else 0), large - p - 45
        # Pied : signature et cachet, comme sur une lettre
        if (phrases or c == "formulaire") and bas - y > 560:
            Y = bas - 150
            a, b = (x0, x0 + large * .6) if g.random() < .5 else (x0 + large * .6, x0)
            if c == "formulaire" or g.random() < .5:
                self.ecrire(a, Y, g.choice(["Signature", "Signature du demandeur"] if c == "formulaire" else ["Signature", "Fait pour servir et valoir"]), 23, couleur=self.gris)
                if g.random() < .5:
                    self.d.rectangle((a, Y + 34, a + 270, bas), outline=self.gris, width=2)
            if r.random() < .8:
                self.signature(a + 20, Y + 85)
            if c != "formulaire" and g.random() < .6:
                self.d.ellipse((b, Y - 15, b + 160, Y + 145), outline=self.accent, width=5)
                self.ecrire(b + 80, Y + 65, "SPÉCIMEN", 22, True, self.accent, "mm")
            bas = Y - 25
        if c == "timbre" and g.random() < .4 and bas - y > 330:  # montant en gros
            self.ecrire(x, y, lignes[0][1], 80, True, self.accent)
            y, lignes = y + 115, lignes[1:]
        if g.random() < .4:
            g.shuffle(lignes)
        t_phrase = g.randint(24, 31)
        haut = t_phrase * 1.7 * 1.4 * sum(1 + int(police(self.police, t_phrase).getlength(p) / (l - 2 * x0) * 1.1) for p in phrases)
        if phrases and lignes and bas - y - haut < 62 * len(lignes):  # pas la place pour les deux
            phrases = []
        if phrases and (not lignes or g.random() < .5):
            y = self.texte(phrases, x0, y, t_phrase) + 12
        elif phrases:
            self.texte(phrases, x0, bas - haut, t_phrase)
            bas -= haut + 15
        n = len(lignes)
        if n:
            if self.style == "deux_colonnes" and large < 620 or self.style == "ligne" and large < 560:
                self.style = "dessous"
            colonnes = self.style == "deux_colonnes"
            pas = min(g.randint(80, 150), (bas - y) / (math.ceil(n / 2) * 1.35 if colonnes else n))
            t = min(g.randint(26, 40), pas / (1.35 if self.style == "ligne" else 2.4), large / 15)
            if colonnes or self.style == "ligne":  # une longue valeur ne doit pas déborder
                place_max = large / 2 - 20 if colonnes else large
                while t > 15 and max(police(self.police, t, True).getlength(v if colonnes else f"{k} :   {v}") for k, v in lignes) > place_max:
                    t -= 1
            if g.random() < .35 and not colonnes:
                for i in range(n + 1):
                    self.d.line((x - 12, y + i * pas - 8, x + large, y + i * pas - 8), fill=self.gris, width=2)
            self.champs(lignes, x, y, large, pas, t)
        if forme == "bande":
            page = Image.new("RGB", (l + 100, h), self.accent)
            page.paste(self.im, (100 if g.random() < .5 else 0, 0))
            self.im = page

    def rendre(self):
        if self.classe != "photo_identite" and (self.gabarit >= 100 or 60 <= self.gabarit < 72 and (self.gabarit % 3 or self.classe == "autre")):
            self.variee3()
            marquer(self)
            return self.im
        # Jeu neuf 2 : un gabarit sur deux garde la forme de la v1
        varie = self.classe in VARIES and (20 <= self.gabarit < 40 or 40 <= self.gabarit < 60 and self.gabarit % 2)
        self.variee() if varie else getattr(self, self.classe)()
        marquer(self)
        return self.im


def marquer(doc: Doc):
    l, h = doc.im.size
    cote = int(math.hypot(l, h))
    calque = Image.new("L", (cote, cote), 0)
    t = min(l, h) * doc.g.uniform(.17, .22)
    ImageDraw.Draw(calque).text((cote / 2, cote / 2), "SPÉCIMEN", font=police("arial", t, True), fill=30, anchor="mm")
    calque = calque.rotate(doc.g.uniform(15, 40))
    x, y = (cote - l) // 2, (cote - h) // 2
    doc.im.paste("#b22a3a", (0, 0), calque.crop((x, y, x + l, y + h)))


def degrader(im: Image.Image, niveau: int, r: random.Random, cote=800, avec_matrice=False):
    """0 : scan propre. 1 : bonne photo. 2 : photo moyenne. 3 : photo difficile, encore lisible par une personne.

    `avec_matrice` renvoie aussi le passage de l'image d'origine à la photo, pour suivre la position des champs.
    """
    a = np.asarray(im)
    k = cote / max(a.shape)
    a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    if niveau == 0:
        return (Image.fromarray(a), np.diag([k, k, 1.])) if avec_matrice else Image.fromarray(a)
    h, l = a.shape[:2]
    m = int(max(h, l) * r.uniform(.03, .05 + .05 * niveau))
    L, H = l + 2 * m, h + 2 * m
    base = r.randint(50, 200)  # table grise, beige, brune ou légèrement colorée
    fond = np.full((H, L, 3), [min(255, max(0, base + d + r.randint(-14, 14))) for d in r.choice([(0, 0, 0), (28, 8, -18), (40, 0, -30), (-15, 0, 15)])], np.uint8)
    veines = cv2.resize(np.random.default_rng(r.getrandbits(32)).integers(0, 26, (6, max(2, L // 9)), np.uint8), (L, H))
    fond = cv2.subtract(fond, cv2.merge([veines] * 3))
    angle, e = math.radians(r.uniform(-1, 1) * 3 * niveau), max(h, l) * .018 * niveau
    c, s = math.cos(angle), math.sin(angle)
    cible = [[(x * c - y * s) * .94 + L / 2 + r.uniform(-e, e), (x * s + y * c) * .94 + H / 2 + r.uniform(-e, e)]
             for x, y in ((-l / 2, -h / 2), (l / 2, -h / 2), (l / 2, h / 2), (-l / 2, h / 2))]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [l, 0], [l, h], [0, h]]), np.float32(cible))
    masque = cv2.warpPerspective(np.full((h, l), 255, np.uint8), M, (L, H))[..., None].astype(np.float32) / 255
    a = cv2.warpPerspective(a, M, (L, H)) * masque + fond * (1 - masque)
    # Ombre douce, orientée au hasard
    t = r.uniform(0, 2 * math.pi)
    Y, X = np.mgrid[0:H, 0:L].astype(np.float32)
    p = (X / L - .5) * math.cos(t) + (Y / H - .5) * math.sin(t)
    a = a * (1 - (.1 + .12 * niveau) / (1 + np.exp(-p * r.uniform(4, 25))))[..., None]
    a = (a * np.array([r.uniform(1 - .05 * niveau, 1) for _ in range(3)])).astype(np.float32)
    flou = r.uniform(0, .7 * niveau)
    a = cv2.GaussianBlur(a, (0, 0), flou) if flou > .2 else a
    a = a + np.random.default_rng(r.getrandbits(32)).standard_normal(a.shape, np.float32) * r.uniform(1, 4 * niveau)
    photo = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return (photo, M @ np.diag([k, k, 1.])) if avec_matrice else photo


def fabriquer(tache):
    jeu, classe, gabarit, i, graine = tache
    cle = f"{graine}-{jeu}-{classe}-{gabarit}-{i}"
    doc = Doc(classe, gabarit, jeu, cle)
    im, lignes = doc.rendre(), []
    r = random.Random("degradation-" + cle)
    niveaux = {"test": range(4), "neuf": (i, i + 2), "neuf2": (i, i + 2), "neuf3": (i, i + 2)}.get(jeu) or [r.choice([0, 1, 1, 2, 2, 3])]
    for niveau in niveaux:
        nom = f"{jeu}/{classe}/g{gabarit}_{i:02d}_n{niveau}.jpg"
        (SORTIE / nom).parent.mkdir(parents=True, exist_ok=True)
        degrader(im, niveau, r).save(SORTIE / nom, quality=[92, 85, 70, 50][niveau])
        lignes.append({"fichier": nom, "classe": classe, "jeu": jeu, "gabarit": gabarit, "document": f"{classe}-{gabarit}-{i}",
                       "nom": doc.nom, "police": doc.police, "niveau": niveau})
    return lignes


def _un_moteur_par_processus():
    from functools import lru_cache

    from rapidocr import RapidOCR

    from app.perception import ocr
    ocr._moteur = lru_cache(maxsize=1)(lambda: RapidOCR(params={"Global.log_level": "error", "EngineConfig.onnxruntime.intra_op_num_threads": 2}))


def lire_texte(nom):
    """Texte lu par le même OCR que l'application, pour la référence TF-IDF."""
    from app.perception import image, ocr
    return {"fichier": nom, "texte": " ".join(x.texte for x in ocr.lire(image.ouvrir((SORTIE / nom).read_bytes())))}


def textes_connus(fichiers):
    """Même image au bit près que dans une version précédente, donc même texte : inutile de la relire."""
    connus = {}
    precedents = {"classification_v2": ["classification"], "classification_v3": ["classification", "classification_v2"]}.get(SORTIE.name, [])
    for ancien in (SORTIE.parent / n for n in precedents):
        if not (ancien / "ocr.csv").exists():
            continue
        with (ancien / "ocr.csv").open(encoding="utf-8", newline="") as f:
            textes = {x["fichier"]: x["texte"] for x in csv.DictReader(f)}
        connus |= {f: textes[f] for f in fichiers if f in textes and (ancien / f).exists() and (ancien / f).read_bytes() == (SORTIE / f).read_bytes()}
    return connus


def ecrire_csv(nom, lignes):
    with (SORTIE / nom).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, lignes[0])
        w.writeheader()
        w.writerows(lignes)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--graine", type=int, default=2026)
    o = p.parse_args()
    if SORTIE.exists():
        for f in SORTIE.rglob("g*_n*.jpg"):  # seulement nos propres images
            f.unlink()
    taches = [(*t, o.graine) for t in plan()]
    with ProcessPoolExecutor(4) as ex:
        lignes = [x for r in ex.map(fabriquer, taches, chunksize=20) for x in r]
    ecrire_csv("index.csv", lignes)
    # Environ 1 s par image : 72 documents d'entraînement par type, toute la validation et tout le test
    par_gabarit = lambda c: 3 if SORTIE.name == "classification_v3" and c in VARIES3 else 4 if SORTIE.name == "classification_v2" and c in VARIES else 12  # noqa: E731
    a_lire = [x["fichier"] for x in lignes if x["jeu"] != "train" or int(x["document"].rsplit("-", 1)[1]) < par_gabarit(x["classe"])]
    connus = textes_connus(a_lire)
    reste = [f for f in a_lire if f not in connus]
    print(len(lignes), "images. Texte repris des versions précédentes :", len(connus), "; à lire :", len(reste), flush=True)
    with ProcessPoolExecutor(3, initializer=_un_moteur_par_processus) as ex:
        connus |= {x["fichier"]: x["texte"] for x in ex.map(lire_texte, reste, chunksize=8)}
    ecrire_csv("ocr.csv", [{"fichier": f, "texte": connus[f]} for f in a_lire])
    if SORTIE.name.startswith("neuf"):
        return
    with zipfile.ZipFile(SORTIE.with_suffix(".zip"), "w", zipfile.ZIP_STORED) as z:
        for x in [{"fichier": "index.csv"}, {"fichier": "ocr.csv"}, *lignes]:
            z.write(SORTIE / x["fichier"], x["fichier"])
    print(len(lignes), "images,", round(SORTIE.with_suffix(".zip").stat().st_size / 1e6), "Mo :", SORTIE.with_suffix(".zip"))
    decouper()


def decouper(taille=20_000_000):
    """L'extension Colab de VS Code refuse un fichier de plus de 70 Mo environ : on envoie un dossier de morceaux."""
    dossier = SORTIE.parent / SORTIE.name.replace("classification", "colab")
    dossier.mkdir(exist_ok=True)
    for f in dossier.glob("classification*.zip.*"):  # seulement nos anciens morceaux
        f.unlink()
    octets = SORTIE.with_suffix(".zip").read_bytes()
    n = -(-len(octets) // taille)
    for i in range(n):
        (dossier / f"{SORTIE.name}.zip.{i + 1:02d}-{n:02d}").write_bytes(octets[i * taille:(i + 1) * taille])
    print(n, "morceaux dans", dossier)


if __name__ == "__main__":
    main()
