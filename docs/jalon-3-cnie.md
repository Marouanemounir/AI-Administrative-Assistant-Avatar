# Jalon J3 : dossier de carte nationale d'identité

Fait le 27 décembre 2026. L'avatar vérifie maintenant deux dossiers : passeport et CNIE. Le permis a suivi, voir [jalon-3-permis.md](jalon-3-permis.md).

## Source et périmètre

[Page Idarati de la CNIE](https://www.idarati.ma/idarati-procedures/procedures/procedure/eb22a3f6-95fb-423f-8964-39c6bcedc13c), version arabe, relue le 27 décembre 2026. Elle demande un extrait d'acte de naissance, un certificat de résidence, une photo et le timbre (75 DH, 50 DH avant 12 ans). Pour un mineur, elle ajoute la carte du représentant légal.

**Ce que la page ne dit pas, et que nous n'inventons pas :** les pièces d'un renouvellement ou d'une perte au Maroc, l'âge maximal du certificat de résidence, la durée de validité de la carte. L'avatar demande donc seulement si la carte est pour une personne majeure ou un enfant mineur. Hors périmètre : demande à l'étranger, nationalité acquise, documents de changement de situation familiale.

La fiche est notre traduction. Une personne qui lit l'arabe doit la relire.

## Règles (`donnees/procedures/cnie.yaml`)

| Règle | Origine |
|---|---|
| Pièces présentes, carte du représentant légal pour un mineur | officielle |
| Timbre d'au moins 75 DH, ou 50 DH avant 12 ans selon la date de l'acte | officielle |
| Majeur ou mineur, d'accord avec la date de naissance | projet |
| Même nom et même prénom sur l'acte et le certificat | projet |
| Date du certificat pas dans le futur, carte du représentant valable | projet |

Le système ne peut pas prouver que la carte déposée est celle du représentant légal : la personne qui valide doit le confirmer.

## Une fiche par démarche

Les phrases, pièces, règles, champs préremplis et mots de la consigne du LLM sont dans la fiche YAML. Le code ne contient plus de texte propre au passeport, sauf les tournures reconnues (`intentions.py`) et les mots de recherche (`connaissances/`). La consigne envoyée au LLM pour le passeport est identique, au caractère près, à celle qui a été mesurée.

Un document utile à une autre démarche est signalé et ses champs ne sont pas gardés.

## Lecture des deux nouveaux documents

24 images d'évaluation, `ml/generer.py --eval` puis `ml/evaluer.py A_acte` (et `A_cert`, `B_acte`, `B_cert`) :

| | Acte de naissance | Certificat de résidence |
|---|---|---|
| Champs exacts, une fois le type connu | 60 / 60 | 47 / 48 |
| Faux mais jugés sûrs | 0 | 0 |
| **Type reconnu sans aide** | **0 / 12** | **0 / 12** |
| Type faux accepté | 0 | 0 |

- **Le type est demandé à la personne sur ces 24 images.** Le modèle d'image les prend pour une déclaration de perte ou autre chose, celui de texte a raison. Ils ne sont pas d'accord, donc l'avatar demande, avec le bon type proposé. Nos spécimens n'ont pas la mise en page des images d'entraînement. Les seuils n'ont pas été changés pour cacher ce résultat.
- **LayoutLMv3 n'a pas appris ces deux types.** Leurs champs sont lus par les libellés seulement. Les images et les libellés ont le même auteur : ces scores ne disent rien de vrais documents.
- Le champ manqué est une adresse non lue : l'avatar la demande. Lors d'un tirage précédent, une adresse avait été lue « I'Exemple » au lieu de « l'Exemple » et jugée sûre : la personne qui valide doit donc relire l'adresse.
- Les 84 images d'évaluation du passeport sont identiques à celles d'avant, au bit près.
- La mise en page des spécimens a été changée une fois après une première mesure (phrase, signature et cachet ajoutés). Le type restait demandé avant comme après.

**Mise à jour, version 3 du modèle (27 décembre 2026)** : certificat de résidence reconnu sans aide 10 fois sur 12, acte de naissance toujours 0 sur 12. Voir [jalon-2-classification.md](jalon-2-classification.md).

Pour améliorer : ajouter ces champs au prochain entraînement de LayoutLMv3.

## Questions sur la CNIE

20 questions, `donnees/questions/cnie.yaml` :

| | Résultat |
|---|---|
| Bon passage parmi les 5 donnés au LLM | 16 / 16 |
| Recherche locale de secours, bonne réponse | 12 / 16 |
| Recherche locale de secours, refus corrects | 3 / 4 |

La recherche locale donnait le prix à l'étranger à « Combien ça coûte ? ». Elle ne propose maintenant une fiche « à l'étranger » que si la question en parle. Correction faite après un essai sur cette même question : le lot n'est donc pas neutre. Erreur restante : « Combien de temps la carte est-elle valable ? » reçoit le délai de délivrance. Les réponses rédigées par Groq n'ont pas été mesurées pour la CNIE, seulement essayées une fois.

## Essayer

Choisir « Carte d'identité », puis déposer depuis `donnees/specimens` :

| Pour | Documents | Résultat |
|---|---|---|
| Personne majeure | `acte_naissance`, `certificat_residence`, `photo`, `timbre_cnie` | Complet |
| Personne majeure | `certificat_residence_autre_nom` et `timbre_cnie_enfant` à la place | Montre les deux noms et le montant |
| Enfant mineur | `acte_naissance_enfant`, `certificat_residence_enfant`, `photo`, `timbre_cnie_enfant`, `cnie_parent` | Complet |
