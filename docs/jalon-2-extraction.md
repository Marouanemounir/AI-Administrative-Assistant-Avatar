# Jalon J2, étape 2 : extraire les champs avec LayoutLMv3

Entraîné le 27 décembre 2026 sur Google Colab (GPU T4), puis **branché dans l'application**.

## Résultats

F1 des valeurs finales, fautes de l'OCR comprises. Test : 200 documents, gabarits, noms et polices jamais vus.

| Méthode | F1 | Intervalle à 95 % | Libellés connus | Libellés jamais vus |
|---|---|---|---|---|
| Règles (référence) | 0,471 | 0,335 à 0,579 | 0,754 | 0,000 |
| **LayoutLMv3 sans image (choisi)** | **0,951** | 0,933 à 0,969 | 0,957 | 0,945 |
| LayoutLMv3 avec image | 0,941 | 0,921 à 0,963 | 0,969 | 0,911 |
| Fichier réduit int8, utilisé par l'application | 0,946 | 0,925 à 0,967 | | |
| Plafond OCR | 0,982 | 0,971 à 0,993 | 0,978 | 0,987 |

- **L'image n'apporte rien de démontré.** Sur la validation, l'écart est de 0,7 point (0,973 contre 0,965), sous la limite d'un point fixée d'avance : on garde la version la plus légère. Le texte et la position suffisent ici.
- La qualité de la photo change peu le score (0,939 à 0,962).
- Points faibles : prénom (0,884) et nom (0,914).
- **La confiance seule ne suffit pas** : le fichier réduit a 19 valeurs fausses avec une confiance de 0,9 ou plus, sur ce test.

## Dans l'application

`backend/app/perception/champs.py` combine le modèle et les libellés :

| Situation | Décision |
|---|---|
| Les deux donnent la même valeur | Confiance la plus haute |
| Une seule lecture, bien formée | Sa confiance |
| Les deux se contredisent | Valeur du modèle, **à confirmer** |
| Mauvais format, comme « 10/o9/2027 » | **À confirmer** |

La signature reste une mesure d'encre. Si les fichiers de `ml/modeles/extraction/` manquent, l'application revient aux libellés. `/api/sante` indique le mode. Dépendance ajoutée : `tokenizers` 0.23.3 (Apache-2.0).

**Mesure sur des jeux neufs**, une seule fois chacun, condition écrite avant : meilleur F1 et pas plus d'erreurs parmi les valeurs acceptées sans question.

| 160 documents, jeu `extraction_neuf2` | F1 | Acceptées sans question | Dont fausses |
|---|---|---|---|
| Libellés (avant) | 0,490 | 224 / 658 | 2,2 % |
| Modèle seul | 0,953 | 587 / 658 | 2,4 % |
| **Règle combinée** | **0,960** | **581 / 658** | **1,5 %** (9 valeurs) |

Avec des libellés connus : 1 valeur fausse sur 303. Avec des libellés jamais vus : 8 sur 278, surtout le prénom pris pour le nom. La personne doit donc toujours relire les noms.

**Histoire de cette règle, à dire dans le rapport.** Une première règle, plus sévère, a été mesurée sur `extraction_neuf` : F1 0,909 contre 0,404, 0,7 % de valeurs fausses contre 2,3 %. Elle posait trop de questions sur la démonstration. Cause : dans nos données d'entraînement, « Exemple » n'apparaît que dans des adresses, donc le modèle ne reconnaît pas toujours le nom EXEMPLE. Les autres noms essayés sont lus à 99 %. La règle a été changée sur la validation (F1 0,965), puis mesurée sur un second jeu neuf. Ces deux jeux ont servi : ne plus régler dessus.

Documents de la démonstration : 183 champs exacts sur 184, aucune valeur fausse acceptée, comme avant.

Refaire la mesure : `backend\.venv\Scripts\python.exe ml\mesurer_champs.py`. Notebook exécuté et figures : `ml/resultats/`.

## Ce que fait le modèle

L'OCR lit des mots. LayoutLMv3 dit à quel champ appartient chaque mot, avec le texte, la position et l'image. L'application garde la valeur, sa confiance et sa position pour que l'avatar puisse la montrer.

La référence simple est l'ancien extracteur (`extraire.py`) : il cherche des libellés connus d'avance. Il échoue si le libellé change, ou si la valeur est dans une phrase (« Je soussigné(e) Salma EXEMPLE… »).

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

1. Mesurer sur les photos de spécimens imprimés : c'est le seul test qui dira ce que vaut le modèle en vrai.
2. Au prochain entraînement, utiliser aussi « Exemple » comme nom, et plus de libellés différents pour nom et prénom.

## Limites à écrire dans le rapport

- Entraînement et test viennent du **même générateur**, sans texte arabe ni écriture manuscrite.
- Le motif est un texte. Des cases à cocher ne sont pas couvertes : à 224 pixels, le modèle ne voit pas une coche.
- La place des mots dans une ligne est estimée, pas mesurée.
- Une seule graine d'entraînement.
