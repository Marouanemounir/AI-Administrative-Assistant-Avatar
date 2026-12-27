# Jalon J1 : parcours passeport

Terminé le 26 décembre 2026. Critère du plan : « Dossier incomplet → l'avatar parle et montre la pièce manquante ». Vérifié dans le navigateur avec la voix Mistral, et par les tests automatiques.

## Ce qui marche

| Scénario du plan (section 11) | Résultat | Preuve |
|---|---|---|
| Dossier complet | COMPLET, brouillon, validation, export PDF et JSON | Test et navigateur |
| Timbre absent | L'avatar désigne la ligne du timbre | Test et navigateur |
| CNIE expirée | L'avatar montre la date | Test et navigateur |
| Noms différents | Les deux champs sont montrés | Test |
| Photo floue | Nouvelle photo demandée, rien d'inventé | Test et navigateur |
| Document hors sujet | Classe « autre », aucune extraction | Test |
| Question hors corpus | « Je ne sais pas », sans source | Test |
| Instruction cachée | Ignorée | Test |
| Export sans validation | Refusé (409) | Test et navigateur |
| Mistral indisponible | Voix locale ; l'agent n'utilise pas de LLM | Test |

## Mesures

Lecture, référence simple, avec `ml/evaluer.py`. Images synthétiques dégradées (rotation, ombre, flou, bruit, compression), deux gabarits. Chaque défaut corrigé a été suivi d'un jeu neuf.

| Jeu | Images | Type exact | Champs exacts | Faux mais sûrs | Défaut trouvé |
|---|---|---|---|---|---|
| Graine 7 | 84 | 82 | 261 / 276 | 0 | Une grande signature cachait le titre |
| Graine 11 | 56 | 54 | 174 / 184 | 0 | Filigrane mal lu, pris pour un titre |
| Graine 12 | 56 | 56 | 183 / 184 | **1** | Bord de table pris pour une signature |

Le dernier défaut était le plus grave : il pouvait donner un faux COMPLET. Après correction, sur 300 formulaires dégradés, l'encre de la signature donne :

| | Lue présente | Lue absente | On demande à la personne |
|---|---|---|---|
| Signature présente (150) | 147 | 0 | 3 |
| Signature absente (150) | **0** | 115 | 35 |

| Autre mesure | Résultat |
|---|---|
| Recherche BM25, 16 questions de la fiche | 14 bonnes réponses, 2 « je ne sais pas » de trop |
| Recherche BM25, 8 questions hors fiche | 8 refus |
| Pointage, 19 champs de 4 documents | Moins de 1 cm (signature : 0,02 cm après correction) |
| Lecture d'un document sur le PC de référence | Environ 1 s par document, jusqu'à 4 s pour le premier avant le préchauffage |

**Ces scores sont optimistes.** Les images et l'extracteur ont le même auteur, et les libellés sont connus d'avance. Les 24 questions ont servi à régler la recherche. Aucune photo réelle n'a été testée : l'écart reste à mesurer.

## Écarts avec le plan

| Plan | Fait | Raison |
|---|---|---|
| SQLite et fichiers temporaires | Mémoire vive seulement | Aucun document sur le disque. Un redémarrage du serveur efface tout |
| WebSocket | REST | Un aller-retour par action suffit sans micro. À revoir en J2 |
| PaddleOCR | Mêmes modèles, lancés par RapidOCR | Pas besoin d'installer PaddlePaddle |
| LLM dans l'agent | Compréhension guidée par le code | Prévu en J2. Il faut d'abord étendre `budget.py` au dialogue |

## Limites connues

- La photo d'identité est reconnue à ses proportions et à son fond clair. Le système ne vérifie pas qu'il y a un visage : c'est un point à confirmer par la personne.
- La signature est un tracé détecté, pas authentifié.
- Pas de PDF en entrée, ni de document tourné de 90°.
- La personne qui dépose et celle qui valide utilisent le même écran, sans compte.
- La fiche vient de la version arabe d'Idarati, traduite par nous. Elle doit être relue par quelqu'un qui lit l'arabe, et revérifiée avant la soutenance.

## Modèles employés

| Modèle | Licence | Taille | Langues | CPU |
|---|---|---|---|---|
| `PP-OCRv6_det_small`, détection du texte | Apache-2.0 | 10 Mo | Indépendant de la langue | Oui |
| `PP-OCRv6_rec_small`, lecture | Apache-2.0 | 21 Mo | Dont français et anglais. Arabe à vérifier | Oui |
| `ch_ppocr_mobile_v2.0_cls`, sens des lignes | Apache-2.0 | 0,6 Mo | Indépendant de la langue | Oui |

Ces modèles sont fournis avec le paquet `rapidocr` 3.10.1 ; licence lue dans son fichier `MODEL_LICENSES.md`. Ils ne sont **pas** entraînés par l'équipe : l'exigence de la professeure sera remplie en J2.

## Suite

1. Imprimer et photographier les spécimens, pour le test final.
2. J2 : entraîner EfficientNet et LayoutLMv3 sur Colab ou Kaggle, à comparer aux scores ci-dessus.
3. J2 : dialogue Mistral avec appel d'outils, après extension du plafond de dépense.
