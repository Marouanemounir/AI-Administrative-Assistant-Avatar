# Jalon J2, étape 1 : classer les documents

Version 1 entraînée le 26 décembre 2026, versions 2 et 3 le 27 décembre, sur Google Colab (GPU T4). **L'application utilise la version 3**, plus bas. Les premières sections décrivent la version 1.

## Résultats

Test : 440 images synthétiques, soit 110 documents en 4 qualités, sur des gabarits jamais vus.

| Modèle | Macro-F1 validation | Macro-F1 test | Intervalle à 95 % | ECE brut | ECE après température | Temps par image, CPU de Colab |
|---|---|---|---|---|---|---|
| TF-IDF sur l'OCR | 0,997 | **0,954** | 0,915 à 0,983 | | 0,076 | OCR en plus, environ 1 s sur notre PC |
| EfficientNet-B0 (choisi) | 0,991 | 0,903 | 0,854 à 0,942 | 0,035 | 0,083 | 50 ms |
| ViT-B/16 | 0,823 | 0,892 | 0,854 à 0,927 | 0,053 | 0,058 | 1 151 ms |

La référence par le texte a le meilleur score. Les intervalles se recouvrent, donc l'écart n'est pas démontré, mais **rien ne montre que nos réseaux font mieux**.

| Qualité de l'image | TF-IDF | EfficientNet-B0 | ViT-B/16 |
|---|---|---|---|
| Scan propre | 0,952 | 0,898 | 0,909 |
| Bonne photo | 0,962 | 0,906 | 0,884 |
| Photo moyenne | 0,952 | 0,902 | 0,895 |
| Photo difficile | 0,952 | 0,903 | 0,876 |

La qualité change peu les scores. La difficulté vient du gabarit nouveau, pas du flou.

### Analyse des erreurs d'EfficientNet-B0

- Sept types sur onze sont parfaits : CNIE, passeport, permis, formulaire, photo d'identité, timbre et « autre ».
- Les 43 erreurs concernent les **quatre documents en forme de lettre** : déclaration de perte, acte de naissance, certificat de résidence, certificat médical. Ils ont la même mise en page, et seul le texte les distingue.
- 42 erreurs sur 43 viennent du gabarit 9. Les 20 déclarations de perte de ce gabarit sont toutes lues « certificat de résidence », même en scan propre.
- **32 erreurs ont une confiance de 0,9 ou plus.** La confiance du réseau ne suffit donc pas pour décider de poser une question.
- La température (0,32) a été réglée sur une validation presque parfaite. Elle rend le réseau trop sûr de lui et aggrave l'ECE du test. C'est un échec de la calibration, à rapporter tel quel.
- Le F1 de validation varie de 0,88 à 0,99 après la quatrième époque. Avec deux gabarits de validation, choisir la meilleure époque dépend en partie du hasard.

## Combinaison image + texte

Règle : un type est accepté seulement si l'image et le texte donnent le **même type**, avec une confiance d'au moins 0,5 chacun. Sinon l'avatar demande à la personne. La température n'est pas utilisée, car elle rendait le réseau trop sûr de lui.

La règle et les seuils ont été figés sur les anciennes données (validation et premier test). Ils ont ensuite été mesurés **une seule fois** sur un jeu neuf : 352 images, 176 documents, 8 nouveaux gabarits par type, nouvelles polices et nouveaux noms, titres jamais vus pour la moitié. Le type « autre » contient des lettres jamais vues (attestation de travail, contrat, courrier, invitation, ordonnance).

| Méthode, jeu neuf | Images acceptées | Erreurs acceptées |
|---|---|---|
| Image seule (macro-F1 0,821) | 100 % | 63 |
| Texte seul (macro-F1 0,959) | 100 % | 14 |
| Image, confiance ≥ 0,9 | 78,1 % | 27 |
| Texte, confiance ≥ 0,9 | 73,0 % | 0 |
| **Accord image + texte, seuils 0,5** | **75,3 %** | **0** |

À dire honnêtement :

- Zéro erreur observée ne veut pas dire zéro erreur possible : le jeu est petit et vient du même générateur.
- **L'image apporte peu quand le texte est lisible.** Le texte seul avec un seuil de 0,8 accepte 79,3 % des images sans erreur, donc un peu plus que la combinaison. Ce seuil a été vu après coup : ce n'est pas une preuve, mais c'est un signal. L'apport visible de l'image est une sécurité : au seuil 0,5, le texte prend trois fois une attestation de travail pour un certificat de résidence, et l'image n'est pas d'accord.
- Le système demande une confirmation pour une image sur quatre, surtout pour « autre » (94 %), le certificat de résidence (66 %) et l'acte de naissance (62 %).
- L'image seule a baissé de 0,903 à 0,821 sur ce jeu plus difficile. Elle prend 22 des 32 images « autre » pour une pièce administrative, car l'entraînement ne contenait aucune lettre « autre ».

Refaire la mesure : `ml/combiner.py mesurer`. Résultats par image : `ml/resultats/combinaison_neuf.csv`. Ce jeu a maintenant servi : ne plus s'en servir pour choisir un réglage.

Notebook exécuté et figures : `ml/resultats/`.

## Lancer l'entraînement

1. Fabriquer le jeu, si `ml/donnees/classification.zip` n'existe pas (environ 30 minutes, surtout pour l'OCR), avec `$env:JEU = 'classification'` :
   `backend\.venv\Scripts\python.exe ml\jeu_classification.py`
2. Dans VS Code, avec l'extension Google Colab, ouvrir `ml/classification.ipynb`, puis `Select Kernel > Colab > New Colab Server > GPU > T4`.
3. Clic droit sur le **dossier** `ml/donnees/colab`, puis `Upload to Colab`. Attendre la fin de l'envoi (7 morceaux, 122 Mo). Le fichier entier est refusé par Colab : « 400 Bad Request ».
4. Cliquer sur `Run All`.
5. À la fin, télécharger `resultats.zip` depuis le panneau Colab **avant** de fermer le serveur, qui efface tout. Mettre le fichier ONNX dans `ml/modeles/`, qui n'est pas suivi par Git.

Dans le navigateur : déposer l'archive dans un dossier `projet-e` de Google Drive, puis ouvrir le notebook dans Colab. Les résultats restent dans ce dossier.

Sur Kaggle : ajouter l'archive comme jeu de données **privé**. Les résultats vont dans `/kaggle/working/resultats`.

## Le jeu de données

11 types : acte de naissance, certificat médical, certificat de résidence, CNIE, déclaration de perte, formulaire, passeport, permis, photo d'identité, timbre, et « autre ». Tout est inventé et marqué « SPÉCIMEN ».

| Jeu | Gabarits par type | Documents par gabarit | Images | Usage |
|---|---|---|---|---|
| Entraînement | 6 | 25 | 1 650 | Apprendre |
| Validation | 2 | 15 | 330 | Choisir l'époque, le modèle, la température |
| Test | 2 | 5, chacun en 4 qualités | 440 | Une seule mesure finale |

- Aucun gabarit, aucune police et aucun nom de famille n'est commun à deux jeux. Le notebook le vérifie et s'arrête sinon.
- Les sujets « autre » du test (billet de train, dessin) ne sont jamais vus pendant l'entraînement.
- Quatre qualités : scan propre, bonne photo, photo moyenne, photo difficile. Elles servent à l'étude des dégradations.
- Graine 2026. Une même graine redonne les mêmes images sur un PC qui a les mêmes polices Windows.

## Les modèles

| Modèle | Rôle | Taille | Licence | CPU |
|---|---|---|---|---|
| TF-IDF + régression logistique | Référence, sur le texte de l'OCR | Petit | scikit-learn, BSD-3 | Oui, mais il faut d'abord l'OCR |
| `torchvision` EfficientNet-B0, `IMAGENET1K_V1` | CNN adapté | 20 Mo | Voir ci-dessous | Oui |
| `torchvision` ViT-B/16, `IMAGENET1K_V1` | Transformer adapté | 330 Mo | Voir ci-dessous | Oui, plus lent |

Le code de torchvision est sous BSD-3. Les poids ont été entraînés sur ImageNet, dont les images sont réservées à la recherche et à l'enseignement : notre usage est scolaire, à citer dans le rapport. Ces modèles ne lisent pas de langue.

Choix fixés dans le notebook : images de 384 px, 12 époques, tout le réseau est entraîné, graine 1. Le réseau est choisi sur la validation. À moins d'un point d'écart, on garde EfficientNet, plus léger.

Essai technique du 26 décembre 2026 : le notebook a tourné en entier sur le PC (CPU, 33 images d'entraînement, 1 époque, texte OCR factice). Cet essai vérifie le code, pas la qualité des modèles. Après export, EfficientNet demande environ 90 ms par image et ViT 1,7 s, mesurés pendant qu'un autre calcul tournait.

Déjà mesuré sur le jeu final : la référence TF-IDF obtient 0,997 de macro-F1 sur la **validation**, avec 6 ou 12 documents par gabarit.

## Dans l'application

Branché le 26 décembre 2026, dans `backend/app/perception/modele.py`.

- Image et texte d'accord, chacun à 0,5 ou plus : le type est accepté.
- Sinon, le document est « à identifier » : l'avatar pose la question, la personne choisit le type, puis le document est relu avec ce type. Aucun type n'est coché d'avance.
- La personne peut aussi corriger un type accepté. Chaque type choisi à la main est à confirmer avant la validation et apparaît dans l'export JSON.
- Tant qu'un document n'est pas identifié, le dossier ne peut pas être COMPLET.
- Si les fichiers du modèle manquent, l'application revient aux titres (`classer.py`). `/api/sante` indique le mode utilisé : « image et texte » ou « titres ».

Fichiers nécessaires dans `ml/modeles/classification_v3/`, hors de Git : `classification_efficientnet_b0.onnx`, `rapport.json`, `texte.npz`. Le dernier vient de `ml/combiner.py exporter`, avec `VERSION=3`. Le serveur refait le calcul du texte avec numpy, sans scikit-learn : écart maximal de 1e-15 avec la version mesurée, sur 352 textes. Pour partager le modèle, donner ce dossier aux autres membres.

### Mesure sur les documents de la démonstration (version 1)

56 images dégradées, le jeu présent dans `ml/donnees/eval` (graine 12), mesurées avec `ml/evaluer.py` :

| | Résultat |
|---|---|
| Type accepté et juste | 31 / 56 |
| Question posée à la personne | 25 / 56 |
| Type faux accepté | 0 |
| Champs exacts, après réponse de la personne | 183 / 184 |

Le réseau d'image se trompe sur **tous** les timbres (vus « autre »), tous les passeports (vus « CNIE ») et toutes les déclarations de perte (vues « autre »), souvent avec une confiance de 0,9 ou plus. Il n'a jamais vu ces mises en page. Le texte seul a le bon type 56 fois sur 56, comme la règle des titres. Ces documents ont servi à mettre au point les titres : ce n'est pas un test neutre pour eux.

Conclusion à dire dans le rapport : la règle est sûre, mais trop prudente. Le réseau reconnaît surtout des mises en page déjà vues. Ne pas régler la règle sur ces 56 images : il faut réentraîner, puis mesurer sur un jeu neuf.

## Version 2, entraînée le 27 décembre 2026, remplacée par la version 3

### Résultats

**Jeu neuf `neuf2`**, 352 images, mesuré une seule fois. Règle figée (accord, 0,5 et 0,5). Condition écrite avant la mesure : la version 2 remplace la version 1 si elle accepte plus de documents sans accepter plus d'erreurs.

| Même jeu neuf | Version 1 | Version 2 |
|---|---|---|
| **Documents acceptés sans question** | 72,4 % | **80,7 %** |
| **Types faux acceptés** | 0 | **0** |
| Image seule, macro-F1 | 0,792 | 0,861 |
| Image seule, erreurs | 75 | 47 |
| Texte seul, macro-F1 | 0,971 | 0,958 |

| Type, part acceptée | Version 1 | Version 2 |
|---|---|---|
| Déclaration de perte | 47 % | 78 % |
| Passeport | 50 % | 75 % |
| Timbre | 50 % | 62 % |
| Certificat de résidence | 62 % | 100 % |
| Autre | 12 % | **0 %** |

**Test de 440 images** (déjà regardé en version 1, donc pas neutre) : EfficientNet-B0 passe de 0,903 à 0,918, intervalle 0,876 à 0,954. ViT-B/16 baisse de 0,892 à 0,780. TF-IDF reste à 0,954. L'écart d'EfficientNet est petit devant l'intervalle : ce test seul ne prouve pas un progrès.

**56 documents de démonstration** (pas neutres) : 38 acceptés au lieu de 31, 18 questions, 0 type faux, 183 champs exacts sur 184.

À dire honnêtement :

- Le gain vient bien des données : réseaux, réglages, graine et règle n'ont pas changé. Mais il n'y a qu'une seule graine d'entraînement.
- **« Autre » est devenu plus faible** : l'image ne le reconnaît que dans 34 % des cas (53 % avant). L'avatar demande donc toujours. Le risque reste nul ici, mais c'est une question de plus. À corriger avec des lettres « autre » à l'entraînement.
- Le texte seul bat encore l'image seule.
- `neuf2` a servi : ne plus l'utiliser pour choisir un réglage.

Résultats par image : `ml/resultats/combinaison_neuf2.csv`. Modèle : `ml/modeles/classification_v2/`.

### Pourquoi et comment

**Cause de l'échec.** Dans la version 1, le passeport était toujours une double page verticale, la déclaration toujours une lettre et le timbre avait toujours un très gros prix. Le réseau a retenu la forme de la page au lieu du titre.

**Correction.** Seules les données changent. Réseaux, réglages, graine et règle de décision restent les mêmes, pour que l'écart vienne des données.

| | Version 1 | Version 2 |
|---|---|---|
| Gabarits d'entraînement pour timbre, passeport, déclaration | 6 | 18 |
| Images d'entraînement pour chacun de ces types | 150 | 162 |
| Gabarits de validation pour ces types | 2 | 5 |
| Les 8 autres types | | Images identiques |
| Test de 440 images | | Images identiques |

Les nouveaux gabarits changent le format, la place du titre et du portrait, l'ordre et le nom des champs, les tableaux et les bandes de couleur.

**Lancer l'entraînement :**

1. Ouvrir `ml/classification_v2.ipynb`, puis `Select Kernel > Colab > New Colab Server > GPU > T4`.
2. Clic droit sur le dossier `ml/donnees/colab_v2`, puis `Upload to Colab`. Attendre la fin de l'envoi.
3. Cliquer sur `Run All`.
4. Télécharger `resultats_v2.zip` **avant** de fermer le serveur, et le mettre dans `ml/modeles/`.

Refaire le jeu : mettre `$env:JEU = 'classification_v2'`, puis `backend\.venv\Scripts\python.exe ml\jeu_classification.py`. Pour le jeu neuf, `$env:JEU = 'neuf2'`. Mesure finale : `VERSION=2`, puis `ml/combiner.py mesurer`.

## Version 3, entraînée et branchée le 27 décembre 2026

### Résultats

**Jeu neuf `neuf3`**, 528 images, mesuré une seule fois, avec la règle et la condition écrites plus bas avant l'entraînement.

| Même jeu neuf | Version 2 | Version 3 |
|---|---|---|
| **Documents acceptés sans question** | 271 / 528 (51,3 %) | **308 / 528 (58,3 %)** |
| **Types faux acceptés** | 0 | **0** |
| Image seule, macro-F1 | 0,518 | 0,652 |
| Texte seul, macro-F1 | 0,969 | 0,983 |

Écart : +7,0 points, intervalle à 95 % de +0,6 à +13,3 (tirage par gabarit). La condition est remplie, donc la version 3 est branchée. Le gain est réel mais modeste.

| Type, acceptés sur 48 | Version 2 | Version 3 |
|---|---|---|
| Acte de naissance | 16 | 35 |
| Certificat de résidence | 14 | 32 |
| Autre | 1 | 14 |
| Formulaire | 26 | 38 |
| Carte d'identité | 23 | 27 |
| Timbre ou reçu | 39 | 43 |
| Certificat médical | 15 | 18 |
| Permis | 16 | 17 |
| Photo d'identité | 48 | 48 |
| **Passeport** | 39 | **26** |
| **Déclaration de perte** | 34 | **10** |

**Documents de l'application** (pas neutres, aucun type faux accepté dans les deux cas) :

| Reconnus sans question | Version 2 | Version 3 |
|---|---|---|
| Spécimens | 14 / 32 | 18 / 32 |
| Évaluation, documents du dossier passeport | 57 / 84 | **45 / 84** |
| Évaluation, documents ajoutés pour la CNIE et le permis | 12 / 84 | 30 / 84 |

À dire honnêtement :

- **La version 3 n'est pas meilleure partout.** L'image confond maintenant le passeport avec la carte d'identité et le permis, et la déclaration de perte avec les certificats. Pour ces deux types, l'avatar demande plus souvent.
- Sur l'évaluation, l'acte de naissance, le certificat médical, la déclaration de perte et l'ancien passeport ne sont jamais reconnus sans question.
- Sur l'ancien test de 440 images, EfficientNet-B0 baisse de 0,918 à 0,872, et ViT-B/16 obtient 0,806. Des gabarits plus variés rendent la tâche plus difficile pour l'image. Le texte seul (0,952) bat toujours l'image seule.
- L'erreur d'entraînement finit à 0,34, celle de validation à 0,88 : le réseau retient encore trop les gabarits vus.
- Une seule graine d'entraînement. `neuf3` a servi : ne plus l'utiliser pour choisir un réglage.

Résultats par image : `ml/resultats/combinaison_neuf3.csv` et `combinaison_neuf3_v2.csv`. Pour revenir à la version 2, changer `DOSSIER` dans `backend/app/perception/modele.py`.

### Pourquoi et comment

**Pourquoi.** Sur les documents ajoutés pour la CNIE et le permis, le type n'est reconnu sans aide que pour 12 images sur 84. L'image se trompe : elle prend le permis pour une carte d'identité, et les lettres « autre » pour des pièces administratives.

**Correction.** Seules les données changent, comme pour la version 2.

| | Version 2 | Version 3 |
|---|---|---|
| Types avec des mises en page variées | 3 | 10 (tous sauf la photo d'identité) |
| Gabarits d'entraînement pour ces types | 18 | 24 |
| Images d'entraînement par type | 150 ou 162 | 168 (photo d'identité : 150) |
| Lettres « autre » à l'entraînement | aucune | attestation de travail, contrat, courrier, etc. |
| Titres du formulaire, du reçu et de la déclaration | passeport | passeport, permis et carte d'identité |
| Test de 440 images | | Images identiques |

Tous les types partagent la même famille de mises en page, « autre » compris. La forme de la page ne suffit donc plus pour deviner le type.

**Jeu neuf `neuf3`**, à mesurer une seule fois : 12 gabarits par type, nouvelles polices, nouveaux noms, titres jamais vus pour la moitié, sujets « autre » jamais vus, et deux formes de page jamais vues (titre en bas, bande sur le côté).

**Condition écrite avant l'entraînement :** la version 3 remplace la version 2 si, sur `neuf3`, elle accepte plus de documents sans accepter plus de types faux. La règle ne change pas (accord image et texte, 0,5 et 0,5).

À dire honnêtement : `neuf3` sort du même générateur que l'entraînement de la version 3, ce qui l'avantage. Les documents de démonstration de `ml/donnees/eval` donnent un autre avis, mais ils ont servi à trouver le problème et ne sont pas neutres.

**Lancer l'entraînement :**

1. Ouvrir `ml/classification_v3.ipynb`, puis `Select Kernel > Colab > New Colab Server > GPU > T4`.
2. Clic droit sur le dossier `ml/donnees/colab_v3`, puis `Upload to Colab`. Attendre la fin de l'envoi.
3. Cliquer sur `Run All`.
4. Télécharger `resultats_v3.zip` **avant** de fermer le serveur, et le mettre dans `ml/modeles/`.

Refaire les jeux : `backend\.venv\Scripts\python.exe ml\jeu_classification.py`, puis la même commande avec `$env:JEU = 'neuf3'`. Mesure : `ml/combiner.py mesurer` avec `VERSION=3`, puis avec `VERSION=2` et `NEUF=neuf3` pour comparer sur les mêmes images.

## Limites à écrire dans le rapport

- Entraînement et test viennent du **même générateur**. Un bon score ici ne prouve rien sur de vraies photos : c'est le test photographié qui comptera.
- Seulement deux gabarits de test par type. L'intervalle à 95 % ne couvre pas un gabarit très différent.
- Les titres sont communs aux trois jeux, car un vrai titre ne change pas. La référence par le texte est donc très avantagée et peut battre les réseaux. Il faut le dire si c'est le cas.
- La référence apprend sur le texte de la moitié des documents d'entraînement, pour limiter le temps d'OCR. Le notebook mesure si plus de texte change son score.
- Une seule graine d'entraînement. Pour un résultat plus solide, relancer avec `GRAINE = 2` et `3`.

## Reste à faire après l'entraînement

1. Améliorer la déclaration de perte et le passeport, qui ont reculé avec la version 3.
2. Essayer une règle qui s'appuie plus sur le texte, à régler sur la validation et à mesurer sur un nouveau jeu neuf.
3. Relancer avec d'autres graines d'entraînement.
4. Photographier les spécimens et lancer une seule fois la section 8.
