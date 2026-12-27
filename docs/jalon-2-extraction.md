# Jalon J2, étape 2 : extraire les champs avec LayoutLMv3

État au 27 décembre 2026 : jeu et notebook prêts, **modèle pas encore entraîné**. Aucun score du modèle n'est un résultat pour l'instant.

## Ce que fait le modèle

L'OCR lit des mots. LayoutLMv3 dit à quel champ appartient chaque mot, avec le texte, la position et l'image. L'application garde la valeur, sa confiance et sa position pour que l'avatar puisse la montrer.

La référence simple est l'extracteur actuel (`extraire.py`) : il cherche des libellés connus d'avance. Il échoue si le libellé change, ou si la valeur est dans une phrase (« Je soussigné(e) Salma EXEMPLE… »).

Le modèle ne décide jamais du dossier : les règles et la validation humaine restent les mêmes.

## Modèle de départ

| Élément | Valeur |
|---|---|
| Identifiant | [`microsoft/layoutlmv3-base`](https://huggingface.co/microsoft/layoutlmv3-base) |
| Licence | **CC BY-NC-SA 4.0** : usage non commercial, à citer dans le rapport |
| Taille | 125 millions de paramètres, 501 Mo |
| Langue indiquée | Anglais. C'est une limite : nos documents sont en français |
| Article | [arXiv 2204.08387](https://arxiv.org/abs/2204.08387) |
| CPU | Oui, par ONNX. Version réduite int8 : 127 Mo pour la version sans image |

## Jeu de données

`ml/jeu_extraction.py`, graine 2027. Tout est inventé et marqué « SPÉCIMEN ».

| Jeu | Gabarits par type | Documents | Champs remplis |
|---|---|---|---|
| Entraînement | 40 | 1 200 | 4 949 |
| Validation | 8 | 200 | 823 |
| Test | 10 | 200 | 824 |

- 5 types : CNIE, formulaire, timbre, passeport, déclaration de perte. 12 champs. La signature reste une mesure d'encre.
- Aucun gabarit, nom, prénom ni police commun à deux jeux.
- La moitié du test a des **libellés jamais vus** : « Patronyme », « Fin de validité », « Total réglé »…
- Des champs pièges ne sont pas à extraire : nom du père, date de délivrance, téléphone, frais…
- Environ 6 % des cases sont vides : le modèle doit savoir ne rien répondre.
- La moitié des gabarits de déclaration sont des phrases, sans libellés.
- Les mots viennent du même OCR que l'application, avec ses vraies fautes. Même découpage en mots des deux côtés : `backend/app/perception/mots.py`.

## Ce que le notebook mesure

`ml/extraction.ipynb` compare les règles, LayoutLMv3 sans image et LayoutLMv3 complet. Mesure principale : F1 des valeurs finales, fautes d'OCR comprises. Un « plafond OCR » donne le score d'un modèle parfait sur ces lectures.

Déjà mesuré sur la **validation** : règles 0,767, plafond OCR 0,982.

Aussi : intervalle à 95 % par gabarit, libellés connus ou nouveaux, résultats par type, champ et qualité, valeurs inventées, erreurs passées sans question (confiance ≥ 0,9) et cause de chaque erreur.

Les choix (époque, version avec ou sans image, température, réduction int8) se font sur la validation. Le test est mesuré une seule fois.

## Vérifications faites sur le PC

- Notebook exécuté en entier en version réduite, avec les vrais poids : entraînement, export ONNX, réduction, figures et archive.
- Mini-entraînement sur 100 documents pour vérifier que le modèle apprend : le F1 de validation part de 0 et dépasse 0,7, avec et sans image. **Ce chiffre ne se met pas dans le rapport.** L'essai a aussi affiché les scores de 29 des 200 documents de test ; aucun réglage n'a été changé ensuite.
- Export de la version avec image : mêmes réponses que le modèle d'origine, environ 0,28 s par document sur le PC (505 Mo), sans compter l'OCR. La version int8 perdait 4 points dans cet essai : la règle l'a refusée, comme prévu.
- Contrôle visuel des étiquettes. Deux défauts corrigés avant l'entraînement : noms sans étiquette sur les pages inclinées, valeurs sorties de la page.

## Entraîner

Donner le dossier `ml/paquet_ami/` à la personne qui entraîne. Les étapes sont dans `LISEZMOI.txt`. Elle renvoie `resultats_extraction.zip`, à mettre dans `ml/modeles/`, et le notebook exécuté.

Refaire le jeu : `backend\.venv\Scripts\python.exe ml\jeu_extraction.py` (environ 40 minutes).

## Ensuite

1. Lire les résultats, puis brancher le modèle seulement s'il bat les règles.
2. Vérifier qu'il ne casse pas les documents de la démonstration, où les règles sont déjà presque parfaites.
3. Mesurer sur les photos de spécimens imprimés.

## Limites à écrire dans le rapport

- Entraînement et test viennent du **même générateur**, sans texte arabe ni écriture manuscrite.
- Le motif est un texte. Des cases à cocher ne sont pas couvertes : à 224 pixels, le modèle ne voit pas une coche.
- La place des mots dans une ligne est estimée, pas mesurée.
- Une seule graine d'entraînement.
