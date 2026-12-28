# Animations de l'avatar

Le corps joue de vraies captures de mouvement, prises sur [Mixamo](https://www.mixamo.com). Les lèvres, le regard, les clignements, le visage et le doigt qui montre un champ restent calculés par l'application.

## Fichiers utilisés

| Rôle | Fichiers dans `animations/` | Quand |
|---|---|---|
| Repos | Breathing Idle, Weight Shift | Il attend ou il écoute |
| Parler | Talking (1), (2), (3) | Il explique, avec un geste différent à chaque fois |
| Saluer | Waving | Les 2 premières secondes de l'accueil |
| Écouter | Hard Head Nod | Un petit oui, toutes les 5 à 9 secondes d'écoute |

Pour réfléchir, il ne joue aucune capture : il reste droit, tourne à peine la tête et lève les yeux. `Thinking` (main au menton, main sur la hanche) et `Talking` (main sur la hanche) ne sont plus utilisés : trop théâtraux pour ce personnage.

Pour changer un mouvement : déposer le fichier (FBX Binary, Without Skin, 30 images par seconde), modifier la table au début de `frontend/scripts/animations.mjs`, puis lancer `npm run animations` dans `frontend`.

## Fonctionnement

- **Conversion** (`scripts/animations.mjs`) : 7 fichiers deviennent `frontend/public/avatar/mouvements.json` (0,7 Mo), utilisable par tout avatar VRM 1.0. Le visage est recentré vers la personne et le balancement du bassin réduit à 40 %.
- **Sobriété** : `ampleur`, dans la même table, réduit chaque geste (1 = capture d'origine). Pour un geste encore trop large, baisser ce nombre.
- **Lecture** (`avatar/mouvements.ts`) : choisit la capture et n'en rejoue jamais deux fois la même de suite quand il y en a plusieurs.
- **Passages** (`Suivi` dans `avatar/ressort.ts`) : au changement, l'écart avec la pose affichée s'efface en douceur, vitesse comprise. Aucun saut, même si un geste est interrompu.
- **Pointage** : il prend le bassin, le buste, la tête et le bras droit. Écart mesuré entre le doigt et six points de la zone où la feuille se place : 3,3 mm au plus.
- **Secours** : sans `mouvements.json`, ou si le système demande moins d'animations, les gestes calculés de `Pilote.ts` restent.

## Droits

Selon le forum d'Adobe, l'usage est libre de droits, mais les fichiers bruts ne doivent pas être redistribués. `animations/` et `mouvements.json` restent donc hors de Git. Page officielle à relire avant une mise en ligne publique.
