# Interface

## Idée

Un guichet, pas un chatbot. L'avatar se tient dans une niche en arc, à côté du document qu'il montre. Le jaune du surligneur désigne toujours la même chose : ce qu'il faut regarder, ou la prochaine action.

| Couleur | Rôle |
|---|---|
| Encre `#0f343b` | Texte et action en cours |
| Bleu-vert `#14505a` | Voix de l'avatar |
| Surligneur `#ffd233` | Champ montré, action principale, voix de la personne |
| Papier `#fbfdfc` | Panneaux et documents |
| Vert, rouge, ocre | Reçu, manque ou à corriger, à vérifier. Toujours avec un signe et un mot |

Une seule police : Public Sans. Aucune bibliothèque ajoutée.

## Écran

- **Scène** (`avatar/`) : la caméra glisse de l'accueil au dossier et se cadre au-dessus de la barre.
- **Barre** (`Barre.tsx`) : ce que dit l'avatar, ce qu'il a compris, et une seule action principale. Le trait jaune ou bleu-vert suit le vrai volume de la voix.
- **Panneau** (`Accueil.tsx`, `Dossier.tsx`) : démarches, puis pièces, champs et validation.
- Sous 900 px, la scène et la barre restent en haut et le dossier défile dessous.

## Mouvement

Chaque os suit sa cible avec un ressort sans rebond (`avatar/ressort.ts`). Un geste interrompu repart de sa position, sans saut, quelle que soit la cadence d'images. L'avatar a deux attitudes de plus : il écoute et il réfléchit.

## Accessibilité

Tout marche au clavier. Les réglages du système « moins d'animations », « moins de transparence » et « plus de contraste » sont suivis. La suppression du dossier demande une confirmation.

## Limites

- Beaucoup de navigateurs bloquent le son avant un premier clic. L'avatar salue alors en silence et parle dès ce clic.
- Essayé dans un seul navigateur (Chromium), en 1440 × 860, 1100 × 640 et 375 × 812. Pas encore sur un vrai téléphone.
- L'avatar est le modèle VRM d'exemple, pas une création de l'équipe.
