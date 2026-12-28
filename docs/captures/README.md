# Captures pour le rapport

Prises le 28 décembre 2026 dans l'application réelle, sans retouche. Tous les documents sont fictifs et marqués « SPÉCIMEN ». Taille : 1600 × 900 pixels, assez pour une page A4 en pleine largeur.

La colonne « Légende » peut être recopiée dans le rapport.

## Parcours du passeport

| Fichier | Légende |
|---|---|
| [01-accueil.png](01-accueil.png) | L'avatar salue et propose trois démarches |
| [02-pieces-a-fournir.png](02-pieces-a-fournir.png) | Après le choix du motif, l'avatar présente les pièces à fournir |
| [03-types-reconnus.png](03-types-reconnus.png) | Le modèle reconnaît le type de chaque document et affiche sa confiance |
| [04-champ-montre.png](04-champ-montre.png) | L'avatar montre du doigt la date de validité dépassée |
| [05-piece-manquante.png](05-piece-manquante.png) | L'avatar montre la pièce manquante, le timbre électronique |
| [06-champs-lus.png](06-champs-lus.png) | Champs lus sur la carte d'identité, que la personne peut corriger |
| [12-dossier-complet.png](12-dossier-complet.png) | Dossier complet : le formulaire est prérempli |
| [13-validation-humaine.png](13-validation-humaine.png) | La personne confirme trois points avant de valider |
| [14-dossier-valide.png](14-dossier-valide.png) | L'export est possible seulement après la validation |
| [15-controles-et-outils.png](15-controles-et-outils.png) | Contrôles appliqués et outils appelés par l'agent, avec leur durée |
| [16-pdf-exporte.png](16-pdf-exporte.png) | Le dossier exporté en PDF |

## Cas difficiles

| Fichier | Légende |
|---|---|
| [07-noms-differents.png](07-noms-differents.png) | Incohérence : le nom n'est pas le même sur deux documents |
| [08-modele-hesite.png](08-modele-hesite.png) | Le modèle n'est pas sûr : l'avatar demande le type à la personne |
| [09-photo-floue.png](09-photo-floue.png) | Photo floue : l'avatar demande une nouvelle photo et n'invente rien |

Pour la capture 08, le modèle hésite malgré « 90 % », parce que l'analyse de l'image et celle du texte ne donnent pas le même type. Il faut l'expliquer dans le rapport.

## Dialogue

| Fichier | Légende |
|---|---|
| [10-reponse-avec-source.png](10-reponse-avec-source.png) | Réponse à une question libre, avec le passage et la source officielle |
| [11-conversation-voix.png](11-conversation-voix.png) | Conversation à la voix : le micro s'ouvre quand l'avatar se tait |

## Autres écrans

| Fichier | Légende |
|---|---|
| [17-carte-identite.png](17-carte-identite.png) | Dossier de carte d'identité, personne majeure |
| [18-permis.png](18-permis.png) | Dossier de permis de conduire abîmé ou expiré |
| [19-mobile.png](19-mobile.png) | La même application sur un écran de téléphone (375 pixels de large) |
| [20-api.png](20-api.png) | Documentation automatique de l'API |

## Figures des modèles

| Fichier | Légende |
|---|---|
| [classification-v3-jeu.png](figures/classification-v3-jeu.png) | Un exemple de chacun des onze types du jeu de données |
| [classification-v3-confusion.png](figures/classification-v3-confusion.png) | Matrices de confusion, 440 images de test, image seule |
| [classification-v3-entrainement.png](figures/classification-v3-entrainement.png) | Entraînement d'EfficientNet-B0 et de ViT-B/16 |
| [classification-v3-degradations.png](figures/classification-v3-degradations.png) | Effet de la qualité de l'image |
| [classification-v3-erreurs.png](figures/classification-v3-erreurs.png) | Exemples d'erreurs du réseau d'image |
| [extraction-jeu.png](figures/extraction-jeu.png) | Documents d'entraînement, avec les champs à trouver encadrés |
| [extraction-entrainement.png](figures/extraction-entrainement.png) | Entraînement de LayoutLMv3 |
| [extraction-par-champ.png](figures/extraction-par-champ.png) | F1 par champ : LayoutLMv3 contre les règles simples |
| [extraction-erreurs.png](figures/extraction-erreurs.png) | Exemples d'erreurs de lecture |

Les figures `classification-v3` montrent **l'image seule**. L'application combine l'image et le texte : pour ses résultats, citer [le bilan de classification](../jalon-2-classification.md).

## Sorties des notebooks

Textes et tableaux affichés par Google Colab pendant l'entraînement, remis en page pour être lisibles sur papier. Aucun chiffre n'est changé. Les messages de téléchargement sont retirés.

| Fichier | Légende |
|---|---|
| [classification-v3-entrainement.png](notebooks/classification-v3-entrainement.png) | Entraînement d'EfficientNet-B0 et de ViT-B/16 sur GPU Tesla T4, 12 époques chacun |
| [classification-v3-resultats.png](notebooks/classification-v3-resultats.png) | Résultats sur les 440 images de test, par modèle, par qualité et par type |
| [classification-v3-erreurs.png](notebooks/classification-v3-erreurs.png) | Les 53 erreurs du réseau d'image, dont une seule avec une confiance de 0,9 ou plus |
| [extraction-entrainement.png](notebooks/extraction-entrainement.png) | Entraînement de LayoutLMv3 sur GPU Tesla T4, sans et avec l'image |
| [extraction-resultats.png](notebooks/extraction-resultats.png) | Résultats sur 200 documents de test, par méthode, par libellé et par type |

Notebooks exécutés complets : [classification, version 3](../../ml/resultats/classification_v3_execute_2026-12-27.ipynb) et [extraction](../../ml/resultats/extraction_execute_2026-12-27.ipynb).
