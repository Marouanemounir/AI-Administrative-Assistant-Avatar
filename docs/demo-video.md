# Vidéo de démonstration : 4 minutes

Une seule histoire : Salma EXEMPLE (personne fictive) demande son premier passeport. Sa carte est expirée et le timbre manque. L'avatar le voit, le montre, elle corrige, puis elle valide elle-même.

## Documents

Dans `donnees/demo/`. Leurs noms ne disent rien du contenu : le type vient de la lecture de l'image.

| Envoi | Fichier | Contenu | Type donné par le modèle | Confiance |
|---|---|---|---|---|
| 1 | `image_1.jpg` | Carte d'identité expirée | Carte d'identité | 97 % |
| 1 | `image_2.jpg` | Formulaire, première demande | Formulaire | 98 % |
| 1 | `image_3.jpg` | Photo | Photo d'identité | 92 % |
| 2 | `image_4.jpg` | Carte d'identité valable | Carte d'identité | 97 % |
| 2 | `image_5.jpg` | Timbre de 500 DH | Timbre électronique | 92 % |

Mesuré le 28 décembre 2026 dans l'application, sans aucun choix à la main. Le modèle donne toujours la même réponse pour la même image. La confiance est la plus basse des deux avis, image et texte. L'écran l'affiche sous chaque pièce : « Reconnu par le modèle : Carte d'identité, 97 % ».

**Ces images sont choisies parce que le modèle en est sûr.** Elles montrent le fonctionnement, pas la performance : pour la performance, citer les chiffres de la dernière scène. Le timbre vient du jeu de test de la version 3 ; son modèle de page n'a pas servi à l'entraînement. L'aspect « photo » est simulé.

À éviter dans la vidéo, car l'avatar demanderait le type : `timbre.jpg`, `ancien_passeport.jpg`, `declaration_perte.jpg`, `permis.jpg`, les actes de naissance et les certificats médicaux de `donnees/specimens/`.

## Avant de filmer

1. Lancer l'application, ouvrir http://localhost:5173 dans Chrome, en plein écran (F11).
2. Si un dossier est ouvert : « Supprimer mes données ».
3. Choisir « À la voix » et autoriser le micro. Pièce calme, casque conseillé.
4. Faire une répétition complète : les premières réponses sont plus lentes.
5. Filmer l'écran avec le son du PC **et** le micro (OBS Studio, par exemple).

**Attention : en mode « À la voix », le micro écoute dès que l'avatar se tait.** Si vous commentez à ce moment, il vous répondra. Dites donc seulement les deux phrases des scènes 3 et 4, passez « Au clavier » à la fin de la scène 4, et ajoutez vos commentaires (« Voix off ») au montage.

## Scénario

### 1. Le problème (0:00 à 0:15)

- **Écran** : une image de titre avec le nom du projet, le module et votre nom.
- **Voix off** : « Un dossier administratif est souvent refusé pour une pièce oubliée ou une date dépassée. J'ai créé un avatar qui vérifie le dossier avant le guichet. Tous les documents de cette vidéo sont fictifs. »

### 2. L'accueil (0:15 à 0:40)

- **Action** : recharger la page. Si l'avatar demande un clic, cliquer dans le décor.
- **L'avatar** salue et présente l'application (environ 15 s). Bouger un peu la souris pour montrer la profondeur.
- **Voix off** : rien, on écoute l'avatar.

### 3. La démarche, à la voix (0:40 à 1:05)

- **Action** : cliquer sur « Passeport ». L'avatar demande le motif.
- **Vous dites** : « C'est une première demande. »
- **L'avatar** montre la liste des pièces à fournir.

### 4. Une question (1:05 à 1:25)

- **Vous dites** : « Combien coûte le passeport ? »
- **L'avatar** répond cinq cents dirhams. La source s'affiche dans la barre.
- **Action** : passer « Au clavier ».
- **Voix off** : « Il répond seulement avec les fiches officielles, et cite sa source. »

### 5. Le modèle reconnaît les documents (1:25 à 2:20)

- **Action** : « Ajouter des documents », dossier `1_premier_envoi`. **Laisser les noms visibles 2 secondes**, Ctrl+A, Ouvrir.
- **Voix off**, pendant le choix et la lecture : « J'envoie trois images sans dire ce qu'elles sont. Leurs noms ne donnent aucun indice. »
- **L'avatar** : « Votre dossier est incomplet. » Il montre du doigt la date dépassée, la caméra s'approche, puis il montre la ligne du timbre (environ 15 s).
- **Action** : passer la souris sur les lignes « Reconnu par le modèle », à droite, et y rester 3 secondes. Puis cliquer sur « Carte d'identité valable » pour montrer les champs lus.
- **Voix off** : « C'est mon modèle de Deep Learning qui a trouvé le type de chaque document, avec sa confiance. Un réseau EfficientNet regarde l'image, un second modèle lit le texte. Le type est accepté seulement si les deux sont d'accord. Ensuite, LayoutLMv3 aide à lire les champs, et des règles fixes vérifient le dossier. »

### 6. La correction (2:20 à 2:45)

- **Action** : ajouter les deux images de `2_deuxieme_envoi`.
- **Voix off** : « J'envoie une carte valable et le timbre. Ils sont reconnus aussi, et chacun va à sa place. »
- **L'avatar** : « Votre dossier est complet. J'ai prérempli le formulaire. »

### 7. La validation humaine (2:45 à 3:15)

- **Action** : montrer le formulaire prérempli, cocher les trois points, « Valider le dossier », « Télécharger le PDF », puis l'ouvrir 3 secondes.
- **Voix off** : « L'avatar prépare, mais il ne décide pas. Une personne relit, confirme et valide. Sans cela, l'export est bloqué. »

### 8. Les résultats (3:15 à 3:45)

- **Écran** : une image avec ces chiffres.

| Mesure de la classification, version 3 | Résultat |
|---|---|
| Images de test, mises en page jamais vues | 528 |
| Acceptées sans question | 308, soit 58 % |
| Types faux parmi les acceptées | 0 |

- **Voix off** : « Sur 528 images de test, le modèle en accepte 58 % tout seul, sans aucune erreur de type. Pour les autres, il demande à la personne au lieu de deviner. La limite : ces images sont fabriquées. Il reste à tester de vraies photos. »

### 9. La fin (3:45 à 4:00)

- **Écran** : l'avatar, puis le titre.
- **Voix off** : « Un avatar qui parle, montre et explique, un modèle entraîné pour ce projet, et une personne qui garde la décision. Merci. »

## Si quelque chose se passe mal

| Problème | Solution |
|---|---|
| Le micro comprend mal | Dire « Première demande », ou cliquer sur le bouton. Pour la question, l'écrire |
| L'avatar répond « Je ne sais pas » à la question sur le prix (vu 1 fois sur 11) | Poser la question de nouveau, et couper au montage |
| La réponse est lente (scène 4, jusqu'à 10 s) | Couper l'attente au montage |
| Vous dépassez 4 minutes | Dans la scène 5, ne pas ouvrir la carte. Dans la scène 7, ne pas ouvrir le PDF |
| Vous recommencez | « Supprimer mes données », puis reprendre à la scène 2 |

Chaque prise utilise une ou deux des 100 demandes gratuites de Groq par jour. Les phrases fixes de l'avatar sont déjà en réserve ; seule la réponse à la question coûte de nouveau, environ 0,001 $.
