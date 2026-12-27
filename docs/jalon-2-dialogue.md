# Jalon J2 : dialogue avec sources

**Étape suivante faite :** Mistral reçoit maintenant les passages trouvés par la recherche dans toutes les fiches, voir [jalon-2-rag.md](jalon-2-rag.md). Les mesures ci-dessous datent d'avant, avec la seule fiche du passeport.

Branché le 27 décembre 2026. Modèle : `mistral-small-2603`, nom fixé dans le code. Tarif relevé : 0,15 $ par million de jetons envoyés, 0,60 $ par million reçus.

## Fonctionnement

1. Une tournure évidente (« Renouvellement », « Où en est mon dossier ? ») est reconnue par le code, sans appel.
2. Sinon Mistral choisit une intention dans une liste fermée : question, motif, statut, politesse. Pour une question, il choisit aussi un ou deux passages de la fiche et rédige une réponse courte.
3. Le code contrôle la réponse avant qu'elle soit dite (`backend/app/agent/dialogue.py`) :

| Réponse de Mistral | Ce que dit l'avatar |
|---|---|
| Aucun passage valable cité | « Je ne sais pas » |
| Nombre, restriction ou négation absents du passage (« trois jours », « seul », « obligatoire ») | Le passage, mot pour mot |
| Moins de la moitié des mots viennent du passage ou de la question | Le passage, mot pour mot |
| Le reste | Le texte de Mistral, avec sa source |

Mistral ne décide jamais du verdict, de la validation ni de l'export. Il ne peut pas non plus changer un motif déjà choisi. Sans clé, en panne ou au plafond, la recherche locale (BM25) répond et l'interface le dit.

**Données envoyées :** la question masquée, le motif, cinq passages publics et trois échanges au plus. Le code masque les numéros, les dates, les adresses e-mail et toute valeur lue dans le dossier. **Limite :** un nom tapé qui n'est dans aucun document déposé n'est pas reconnu. L'interface demande donc de ne rien écrire de personnel.

**Dépense :** `budget.py` compte la voix et le dialogue ensemble. Le coût maximal est réservé avant l'appel, puis remplacé par le coût réel.

## Mesures

Questions de `donnees/questions/dialogue.yaml`, écrites avant les appels. Une question est juste si l'intention et le passage sont bons.

| Lot | Mistral et contrôles | Recherche locale (avant) |
|---|---|---|
| `test`, 34 questions | 27 | 14 |
| **`test2`, 26 questions, version finale** | **22** | 13 |
| dont réponse présente dans la fiche | 10 / 12 | 4 / 12 |
| dont question à refuser | 7 / 9 | 9 / 9 |
| dont motif, statut, politesse | 5 / 5 | 0 / 5 |

**Histoire, à dire dans le rapport.** Condition fixée avant : battre la recherche locale et ne rien inventer. Sur `test`, elle n'était pas remplie : à « Je peux envoyer quelqu'un à ma place ? », Mistral a répondu « Seul un citoyen marocain majeur peut déposer le dossier ». Le contrôle des restrictions et négations a été ajouté, puis mesuré une seule fois sur `test2` : aucune information inventée. Les deux lots ont servi, ne plus régler dessus.

Temps médian de Mistral : 1,5 s (maximum 10 s). Coût : environ 0,0001 $ par question, plus la voix, environ 0,001 $ pour cent caractères.

## Limites

- La recherche locale refuse mieux les questions hors fiche, surtout parce qu'elle répond peu.
- Sur `test2`, les deux refus manqués ne disent rien de faux : un passage vrai mais à côté de la question, et l'état réel du dossier.
- Des questions sont prises pour un motif ou un statut : « Je n'ai plus l'ancien passeport, je fais quoi ? ».
- 60 questions écrites par nous, une seule fiche. Il faut faire poser des questions à des personnes extérieures.

Refaire une mesure (payant, moins de 0,01 $) : `backend\.venv\Scripts\python.exe ml\evaluer_dialogue.py test2`
