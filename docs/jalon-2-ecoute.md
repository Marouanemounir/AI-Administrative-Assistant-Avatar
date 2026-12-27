# Jalon J2 : l'écoute (micro)

La personne clique sur « Parler », pose sa question, puis clique sur « J'ai fini ». Le texte reconnu s'écrit dans le champ. Elle le relit, le corrige si besoin, et l'envoie avec Entrée.

## Chemin

```text
Micro du navigateur → /api/dossiers/{id}/ecoute → Whisper chez Groq → texte dans le champ → la personne envoie → RAG → voix de l'avatar
```

| Choix | Raison |
|---|---|
| `whisper-large-v3` chez Groq | Gratuit avec la clé déjà utilisée. Le crédit Mistral reste à la voix. Groq annonce moins d'erreurs qu'avec la version « turbo » |
| Un clic pour commencer, un clic pour finir, 20 secondes au plus | Le micro n'écoute jamais en permanence. Plus simple au clavier que de maintenir un bouton, comme prévu au départ |
| Le texte n'est pas envoyé tout seul | Un mot mal compris se corrige, un nom dit par erreur s'efface avant d'aller au LLM |
| Parler coupe la voix de l'avatar | Il ne s'enregistre pas lui-même |
| Vocabulaire donné au modèle | CNIE, timbre, caïdat, NARSA |

Écart au plan : Voxtral était prévu, avec faster-whisper en secours local. Le secours est aujourd'hui **le clavier**. Sans internet, le micro ne marche pas.

## Vie privée

- Un son **ne peut pas être masqué** comme une question écrite. L'écran prévient de ne donner aucune donnée personnelle.
- Le son reste en mémoire le temps de l'appel. L'application ne l'écrit pas sur le disque et ne le garde pas.
- Groq dit ne pas garder les sons par défaut, sauf enquête sur une panne ou un abus : 30 jours au plus. L'option « Zero Data Retention » du compte l'évite.

## Mesure

20 questions du lot `test` du RAG, lues par la voix locale Piper, puis les mêmes avec un bruit à 10 dB sous la voix. Mesuré une fois, le 27 décembre 2026, sans réglage ensuite.

| | Calme | Bruit |
|---|---|---|
| Mots faux | 6 / 202 (3,0 %) | 3 / 202 (1,5 %) |
| Le bon passage est encore trouvé | 19 / 20 | 19 / 20 |
| Temps médian | 1,3 s | 1,4 s |

Avec la question écrite, le bon passage est trouvé 20 fois sur 20. L'écart entre calme et bruit est trop petit pour conclure.

- « CNIE » est devenu « McKinney » une fois. C'est la raison de relire le texte avant l'envoi.
- « J'ai égaré mon permis, je fais quoi ? » a été coupé en deux questions une fois : ce seul changement de ponctuation a fait perdre le bon passage.
- « six ans » écrit « 6 ans » est compté comme faux, alors que le sens est le même.
- Sur trois silences, deux sont reconnus comme vides. Sur un bruit très faible, Whisper invente « Merci. ». Le navigateur arrête un son aussi faible avant l'envoi.

Essai avec un vrai micro : le 27 décembre 2026, une personne de l'équipe a utilisé le micro dans l'application, avec succès. Ce n'est pas une mesure.

**Limite importante : une voix de synthèse est plus facile qu'une vraie personne.** Ces chiffres sont un maximum. Il faut refaire la mesure avec des voix réelles, plusieurs accents et le micro de la soutenance.

## Limites gratuites

Environ 100 demandes par jour et 10 par minute pour l'écoute, comptées à part de la rédaction. À la limite ou en panne, un message demande d'écrire la question.

## Refaire

`backend\.venv\Scripts\python.exe ml\evaluer_ecoute.py` : environ 5 minutes, 43 demandes. Résultats dans `ml/resultats/ecoute.json`.
