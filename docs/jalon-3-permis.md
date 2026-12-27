# Jalon J3 : dossier du permis de conduire

Fait le 27 décembre 2026. L'avatar vérifie maintenant les trois dossiers prévus au plan : passeport, CNIE et permis.

## Sources et périmètre

Deux pages Idarati, versions arabes, relues le 27 décembre 2026 : [permis abîmé ou expiré](https://www.idarati.ma/idarati-procedures/procedures/procedure/e043c7c8-9793-401e-bbcb-20d5c25ba96a) et [permis perdu ou volé](https://www.idarati.ma/idarati-procedures/procedures/procedure/31e7e316-4f36-4f60-a68a-8e2295dcb5c5). La fiche est notre traduction : une personne qui lit l'arabe doit la relire.

| Pièce officielle | Abîmé ou expiré | Perdu ou volé |
|---|---|---|
| Demande signée, carte d'identité ou passeport valable, certificat médical, reçu de paiement | oui | oui |
| Permis original | oui | |
| Photo sur fond bleu, déclaration de perte ou de vol | | oui |

Hors périmètre : premier permis (examen, auto-école), points perdus, résidents étrangers, Marocains de l'étranger, militaires. L'avatar répond aux questions sur le premier permis et les points, mais ne vérifie pas ces dossiers.

**Montant non écrit sur la page :** 100 DH pour l'Agence de la sécurité routière, plus des droits aux impôts sans montant. Le système vérifie donc seulement un minimum de 100 DH. La personne qui valide confirme que le reçu couvre le reste.

## Règles (`donnees/procedures/permis.yaml`)

- **Officielles :** signature, carte ou passeport valable, certificat médical de trois mois au plus, aptitude confirmée, montant minimal.
- **Projet :** motif écrit, dates possibles, mêmes nom, prénom, date de naissance et numéro de carte entre les documents.

« Trois mois » se compte de date à date : un certificat du 26 septembre est accepté jusqu'au 26 décembre. L'aptitude médicale n'est pas recopiée dans la fiche préremplie.

## Changement commun aux trois dossiers

Quand une pièce accepte deux documents (carte ou passeport), le dernier déposé compte. Une carte expirée peut donc être remplacée par un passeport valable. Pour le passeport, une déclaration déposée après l'ancien passeport le remplace de la même façon.

Le système ne sait pas à quelle démarche appartient un formulaire ou une déclaration. La personne qui valide doit donc le confirmer, y compris maintenant dans le dossier de passeport.

## Lecture des documents

60 images d'évaluation, `ml/generer.py --eval` puis `ml/evaluer.py A_permis` (et les autres noms) :

| Document | Champs exacts, type connu | Type reconnu sans aide |
|---|---|---|
| Permis | 48 / 48 | 0 / 12 |
| Certificat médical | 48 / 48 | 0 / 12 |
| Déclaration de perte du permis | 48 / 48 | 0 / 12 |
| Demande | 79 / 84 | 4 / 12 |
| Reçu de paiement | 36 / 36 | 8 / 12 |
| **Total** | **259 / 264** | **12 / 60** |

**Mise à jour, version 3 du modèle (27 décembre 2026)** : 20 types reconnus sans aide sur 60, au lieu de 12. Permis 6, demande 7, reçu 7, certificat médical et déclaration toujours 0. Voir [jalon-2-classification.md](jalon-2-classification.md).

- Aucun champ faux jugé sûr, aucun type faux accepté. Les 5 écarts sont des signatures que l'avatar fait confirmer.
- **Le type est souvent demandé à la personne.** Le modèle d'image confond ces documents avec d'autres : le permis avec la carte d'identité, le certificat médical avec le certificat de résidence. Les seuils n'ont pas été changés.
- **LayoutLMv3 n'a pas appris le permis ni le certificat médical.** Ils sont lus par les libellés seulement.
- Images et libellés ont le même auteur : ces scores ne disent rien de vrais documents.
- Les 108 images d'évaluation précédentes sont identiques, au bit près.

## Questions sur le permis

20 questions écrites avant la mesure, `donnees/questions/permis.yaml`. Rien n'a été réglé dessus.

| | Résultat |
|---|---|
| Bon passage parmi les 5 donnés au LLM | 17 / 17 |
| Recherche locale de secours, bonne réponse | 10 / 17 |
| Recherche locale de secours, refus corrects | 3 / 3 |

La recherche tient compte du motif choisi : « Combien ça coûte ? » donne le prix du duplicata après une perte. Les réponses de Groq pour le permis n'ont pas été mesurées, seulement essayées une fois.

## Essayer

Choisir « Permis de conduire », puis déposer depuis `donnees/specimens` :

| Motif | Documents | Résultat |
|---|---|---|
| Abîmé ou expiré | `demande_permis`, `cnie`, `certificat_medical`, `recu_permis`, `permis` | Complet |
| Perdu ou volé | `demande_permis_perte`, `cnie`, `certificat_medical`, `recu_permis`, `photo`, `declaration_perte_permis` | Complet |
| Les deux | `certificat_medical_ancien`, `certificat_medical_inapte` ou `recu_permis_faible` à la place | Montre la date, l'aptitude ou le montant |
| Abîmé ou expiré | `permis_autre_nom` à la place | Montre les deux noms |
