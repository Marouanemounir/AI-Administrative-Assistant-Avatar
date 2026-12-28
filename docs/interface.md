# Interface

## Idée

Un guichet, pas un chatbot. L'avatar se tient derrière un comptoir, devant une alcôve en arc, à côté du document qu'il montre. Le jaune du surligneur désigne toujours la même chose : ce qu'il faut regarder, ou la prochaine action.

| Couleur | Rôle |
|---|---|
| Encre `#0f343b` | Texte et action en cours |
| Bleu-vert `#14505a` | Voix de l'avatar |
| Surligneur `#ffd233` | Champ montré, action principale, voix de la personne |
| Papier `#fbfdfc` | Panneaux et documents |
| Vert, rouge, ocre | Reçu, manque ou à corriger, à vérifier. Toujours avec un signe et un mot |

Une seule police : Public Sans. Aucune bibliothèque ajoutée.

## Écran

- **Scène** (`avatar/`) : la caméra glisse de l'accueil au dossier, s'approche du champ montré et se cadre au-dessus de la barre.
- **Barre** (`Barre.tsx`) : ce que dit l'avatar, ce qu'il a compris, et une seule action principale. Le trait jaune ou bleu-vert suit le vrai volume de la voix.
- **Panneau** (`Accueil.tsx`, `Dossier.tsx`) : démarches, puis pièces, champs et validation.
- **Origine du type** (`origineDuType` dans `document.ts`) : sous chaque pièce, le type donné par le modèle et sa confiance, la plus basse des avis image et texte. L'écran dit aussi quand le modèle hésite, ou quand une personne a choisi. Rien n'est affiché si le modèle n'a pas servi (`par_modele`).
- Sous 900 px, la scène et la barre restent en haut et le dossier défile dessous.

## Mouvement

Le corps joue des captures de mouvement (`docs/animations.md`). Un geste interrompu repart de sa position et de sa vitesse, sans saut, quelle que soit la cadence d'images. Sans captures, des gestes calculés prennent le relais : leurs mains ont trois formes (`avatar/mains.ts`), et le pouce suit toujours les doigts, sinon une main à demi fermée fait un « pouce levé ».

## Décor

Un bureau de guichet : mur, alcôve, fenêtre, deux étagères de classeurs, plante, suspension et comptoir. Aucun emblème ni signe officiel.

- **Construit en code** (`avatar/bureau.ts`, placé par `avatar/Mobilier.tsx`) : aucun modèle téléchargé, donc aucune licence à citer. Tout le mobilier forme une seule pièce, dessinée d'un coup.
- **L'avatar reste le sujet** : fond calme derrière la tête, couleurs adoucies, et pas de jaune, réservé à ce qu'il faut regarder.
- **Rien devant la feuille** : le comptoir (`COMPTOIR`, 86 cm) s'arrête sous elle et sous les mains qui expliquent. Un test le vérifie.
- Sur grand écran, le décor continue 48 px sous le panneau et s'y efface. Cette valeur est dans `style.css` (`.scene`) et dans `Scene.tsx` (`sousPanneau`).

## Lumière et matières

Le but est un rendu naturel, pas spectaculaire. Tout est calculé, aucune image n'est téléchargée.

- **Lumières** (`avatar/Lumieres.tsx`) : fenêtre à gauche, lampe chaude à droite, fin contour derrière. Une petite pièce, dessinée une fois au chargement, sert seulement aux reflets.
- **Ombres** : la fenêtre seule en porte. Elles tombent sur le visage, le costume, et sur la feuille quand il montre un champ. Elles sont recalculées une image sur deux.
- **Matières** (`avatar/matieres.ts`) : reflet discret sur les yeux, léger duvet sur la peau et la laine, cheveux mats. Les couleurs et les textures ne changent jamais, pour garder le visage de la personne. Une matière au nom inconnu reste comme elle est.
- **Vitesse** : sur une carte Intel Iris Xe, 60 images par seconde en 1440 × 900. Une image coûte environ 12 ms, contre 8 avant. Sous 40 images par seconde pendant 3 secondes, la finesse baisse toute seule.

## Caméra

Le regard d'une personne en face du guichet (`avatar/camera.ts`, `Cadrage` dans `Scene.tsx`).

- **Zoom** : quand l'avatar montre un champ, elle s'approche en gardant la feuille entière et l'avatar à l'écran, puis repart. Un nouveau champ change le but en route, sans à-coup.
- **Souris** : elle tourne de 2° au plus. Elle pivote autour de l'avatar et de la feuille : ils restent en place, le bureau glisse derrière eux. Sans effet au doigt.
- **Flottement** : environ 0,3°. Sur 12 secondes, le texte de la feuille bouge d'un pixel, le mur de sept.
- Avec « moins d'animations », elle ne flotte pas, ne suit pas la souris et change de vue d'un coup.

L'angle change : tout objet transparent posé sur un autre doit avoir un `renderOrder`, sinon il peut disparaître. C'est arrivé au surligneur.

## Accessibilité

Tout marche au clavier. Les réglages du système « moins d'animations », « moins de transparence » et « plus de contraste » sont suivis. La suppression du dossier demande une confirmation.

## Voix

L'avatar parle avec une voix clonée chez Mistral (Voxtral TTS 3.1, clonage sans entraînement), à partir de 19 secondes lues par la personne elle-même, avec son accord.

- `voix/` contient l'enregistrement et l'identifiant de la voix. Ce dossier n'est jamais dans Git.
- `voix/identifiant.txt` passe avant `MISTRAL_VOIX`. Retirer ce fichier rend la voix choisie dans `.env`.
- Seules les phrases prononcées sont facturées, 13 $ par million de caractères. Aucun prix séparé pour le clonage n'est indiqué dans la documentation de Mistral.
- La voix se supprime sur le compte Mistral. Ses données sont effacées 1 jour après.
- Si Mistral ne répond pas, la voix locale Piper prend le relais. Elle est féminine et ne ressemble pas à la personne.
- L'accueil dit que c'est une voix de synthèse.

## Limites

- Beaucoup de navigateurs bloquent le son avant un premier clic. L'avatar salue alors en silence et parle dès ce clic.
- Essayé dans un seul navigateur (Chromium), en 1440 × 860, 1100 × 640 et 375 × 812. Pas encore sur un vrai téléphone.
- L'avatar personnel (`personnel.vrm`, créé avec Avaturn et Blender) reproduit un vrai visage : il reste hors de Git, avec redistribution interdite. Sans lui, l'application montre le modèle VRM d'exemple de pixiv.
- Son visage est réaliste, donc ses émotions sont plus fines : `Pilote.ts` les dose plus fort et y ajoute joues et sourcils. Le bord des cheveux est un peu crénelé de très près.
