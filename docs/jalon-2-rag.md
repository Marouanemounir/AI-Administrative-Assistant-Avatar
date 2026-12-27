# Jalon J2 : RAG sur les fiches officielles

Branché le 27 décembre 2026. C'est maintenant un vrai RAG : une recherche choisit 5 passages, Mistral répond seulement avec eux, le code contrôle la réponse et affiche la source.

## Fiches

44 passages, 7 démarches, toutes sur le Portail national Idarati, consultées les 26 et 27 décembre 2026.

| Sujet | Fichier | Démarches |
|---|---|---|
| Passeport | `donnees/procedures/passeport.yaml` | Adulte |
| CNIE | `donnees/connaissances/cnie.yaml` | Au Maroc ; à l'étranger ; renouvellement à l'étranger |
| Permis | `donnees/connaissances/permis.yaml` | Obtention ; perte ou vol ; renouvellement |

- À cette date, l'avatar ne vérifiait que le dossier de passeport. Depuis, voir [CNIE](jalon-3-cnie.md) et [permis](jalon-3-permis.md).
- Nous avons traduit la version arabe, seule officielle. **Une personne qui lit l'arabe doit relire ces fiches avant la soutenance.**
- Certaines phrases sont coupées sur le portail : rien n'a été complété. Le renouvellement de la CNIE au Maroc et le montant des droits du permis versés aux impôts n'y sont pas écrits, l'avatar ne les donne donc pas.
- `service-public.ma` refuse la lecture automatique : il n'a pas été utilisé.

## Embedding

| | |
|---|---|
| Modèle | `intfloat/multilingual-e5-small` (Hugging Face), révision `614241f` |
| Licence, langues | MIT ; multilingue, dont français et arabe |
| Taille | 118 Mo, version ONNX int8, plus 17 Mo pour les jetons |
| Où | Sur le PC (i5-1135G7, sans GPU), environ 20 ms par question, gratuit, hors ligne |
| Int8 contre version complète (470 Mo) | Cosinus d'au moins 0,995 sur le réglage ; premier passage identique 17 fois sur 20 |

**Pas de ChromaDB, contrairement au plan.** 44 vecteurs tiennent en mémoire et une multiplication de matrices les compare tous. Une base vectorielle deviendrait utile avec des milliers de passages.

## Comparaison des recherches

Questions de `donnees/questions/rag.yaml`, écrites avant toute mesure. Lot `test` : 48 questions avec réponse, mesuré une fois.

| Recherche | recall@1 | recall@3 | recall@5 | MRR |
|---|---|---|---|---|
| Mots-clés (BM25) | 0,562 | 0,812 | 0,875 | 0,716 |
| **Sens (E5), choisi** | 0,583 | 0,958 | **1,000** | 0,759 |
| Hybride (fusion des rangs) | **0,646** | 0,958 | 0,979 | **0,788** |

Règle écrite avant le test : garder l'hybride seulement si son recall@5 est au moins égal à celui des deux autres, car Mistral reçoit 5 passages. Il rate une question de plus que le sens seul, donc le sens est choisi. **Cet écart d'une question n'est pas significatif** (intervalle à 95 % : −0,062 à 0). L'écart entre l'hybride et BM25 l'est (+0,021 à +0,208). L'hybride place mieux le bon passage en premier.

Sur le lot de réglage (15 questions), les trois recherches étaient à égalité (0,933).

## Réponse complète, avec Mistral

Lot `test`, 64 questions, mesuré une fois. Juste : la bonne intention et le bon passage cité en premier.

| | RAG + Mistral | Secours local, sans Mistral |
|---|---|---|
| Réponse dans une fiche | **46 / 48** | 7 / 48 |
| Question à refuser | 13 / 16 | **16 / 16** |
| Total | **59 / 64** | 23 / 64 |

Les cinq erreurs :
- « J'attends combien pour le double de mon permis perdu ? » : donne le prix, pas le délai.
- « Mon ancien passeport a disparu dans un cambriolage » : compris comme le motif « perte », ce qui se défend.
- Trois questions sans réponse reçoivent un passage vrai mais à côté, au lieu de « Je ne sais pas ».

À la relecture des 64 réponses, aucun prix ni délai n'est faux. **Un écart de citation :** pour un renouvellement à Montréal, l'avatar dit « au consulat ou à l'ambassade ». C'est écrit dans un autre passage officiel, mais pas dans celui qu'il cite.

Temps médian de Mistral : 1,7 s. Coût : environ 0,00014 $ par question, sans la voix.

## Corrections faites sur le lot de réglage

- L'avatar a failli dire « Permis.cout » : un texte de moins de quatre mots est maintenant remplacé par le passage.
- « J'ai égaré ma CNIE » devenait le motif « perte » du passeport : ce choix n'est plus proposé à Mistral pour une carte ou un permis.
- Sans Mistral, « J'ai perdu mon passeport » donnait la fiche du permis : le secours reste dans la démarche nommée.

## Rédaction par Groq

Depuis le 27 décembre 2026, la réponse est rédigée par **Groq** par défaut, pour garder le crédit Mistral à la voix. Les mesures ci-dessus ont été faites avec Mistral ; celles de Groq sont plus bas. La recherche, elle, ne change pas.

| | Groq (par défaut) | Mistral |
|---|---|---|
| Modèle | `openai/gpt-oss-120b`, poids ouverts | `mistral-small-2603` |
| Prix | Offre gratuite, sans carte bancaire | Environ 0,00014 $ par question |
| Limites relevées | 10 demandes par minute, 100 par jour, 8 000 jetons par minute, pour tout le compte | Notre plafond en dollars |
| Clé dans `.env` | `GROQ_API_KEY` | `MISTRAL_API_KEY` et `LLM_REDACTION=mistral` |

Même lot `test`, mêmes passages trouvés :

| | RAG + Groq | RAG + Mistral |
|---|---|---|
| Réponse dans une fiche | 42 / 48 | **46 / 48** |
| Question à refuser | **16 / 16** | 13 / 16 |
| Total | 58 / 64 | 59 / 64 |
| Temps médian | **0,8 s** | 1,7 s |

L'écart d'une question ne permet pas de dire que l'un est meilleur. Ils se trompent autrement : Groq dit plus souvent « Je ne sais pas » alors que la réponse existe, Mistral répond plus souvent à côté.

Les six erreurs de Groq :
- « Ma carte nationale sera prête quand ? » : compris comme une question sur le dossier de la personne.
- « On m'a dérobé ma carte nationale en Allemagne » : Groq a échoué à produire le format demandé (erreur 400), et le secours local n'a rien trouvé.
- « Peut-on passer le permis en candidat libre ? », « Mon ancien passeport a disparu dans un cambriolage », et « Et ça coûte combien ? » (question de suite) : pas de réponse, alors qu'une fiche la contient.
- « Et pour la carte nationale ? » (question de suite) : dit à quoi sert la carte, au lieu de répondre à la question précédente.

À la relecture des réponses, aucun prix ni délai n'est faux. Une réponse comptée juste est trop courte : pour un permis sans points, elle cite le reçu sans expliquer la démarche.

Une première tentative de mesure s'est arrêtée sur une erreur 400, avant tout résultat visible. Seul le script a été corrigé, puis la mesure a été refaite en deux fois, à cause de la limite du jour. Les consignes et les fiches n'ont pas changé entre-temps.

- Les vraies limites du compte sont sur https://console.groq.com/settings/limits.
- En panne ou à la limite, la recherche locale répond. L'application ne passe **jamais** seule de Groq à Mistral.
- Si une carte est ajoutée au compte Groq, les appels deviennent payants et notre compteur ne les voit pas.
- Groq dit ne pas garder les questions par défaut, sauf enquête sur une panne ou un abus : 30 jours au plus, aux États-Unis. L'option « Zero Data Retention » du compte l'évite. Nos questions partent toujours masquées.
- Mesurer : `ml\evaluer_dialogue.py rag_reglage`, puis `rag_test` (84 demandes au total, sur 100 par jour). Ne rien régler sur `rag_test`.

## Limites

- Nous avons écrit les questions et les fiches. Il faut des questions de personnes extérieures. Les deux lots ont servi : ne plus régler dessus.
- Sans Mistral, le secours répond peu.
- Les questions ont été testées en français, pas en arabe ni en darija.

Refaire : `backend\.venv\Scripts\python.exe ml\evaluer_recherche.py test` (gratuit), `ml\evaluer_dialogue.py rag_test` (payant, environ 0,01 $).
