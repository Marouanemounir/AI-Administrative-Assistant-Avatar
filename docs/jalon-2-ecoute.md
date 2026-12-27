# Jalon J2 : l'écoute (micro)

Il y a deux façons de répondre à l'avatar, au choix en bas de l'écran.

- **À la voix** (par défaut) : après le choix de la démarche, le micro s'ouvre. La personne parle, se tait, et sa phrase part toute seule. L'avatar répond, puis écoute de nouveau. Voir « Conversation sans clic ».
- **Au clavier** : la personne écrit, ou dicte avec le bouton du micro. Le texte dicté s'écrit dans le champ, elle le relit et l'envoie.

## Conversation sans clic

| Question | Réponse |
|---|---|
| Quand le micro écoute-t-il ? | Seulement quand c'est le tour de la personne. Pendant que l'avatar parle, qu'une action est en cours ou que l'onglet est caché, le son est jeté aussitôt |
| Qu'est-ce qui part en ligne ? | Seulement une phrase entière, quand une voix est détectée. La détection se fait dans la page (`frontend/src/parole.ts`), sans service |
| Comment sait-on que la phrase est finie ? | 1,1 seconde de silence, ou 20 secondes au plus |
| Et le bruit ? | Le seuil suit le bruit de la pièce. Un son trop court (0,25 s) ou trop constant est ignoré : une voix varie avec les syllabes (0,49 à 0,66 sur quatre phrases de synthèse), un souffle presque pas. Seuil : 0,2 |
| Comment l'arrêter ? | « Couper le micro » à tout moment. Il s'éteint seul après deux minutes de silence, ou trois phrases non comprises |
| Comment interrompre l'avatar ? | Bouton « Interrompre » ou touche Échap. La voix seule ne l'interrompt pas : avec des haut-parleurs, il s'interromprait lui-même |

**Compromis accepté** : à la voix, le texte n'est plus relu avant l'envoi. En échange, la phrase comprise reste affichée (« Vous … »), les questions sont toujours masquées avant le LLM, et une phrase dite ne peut ni valider le dossier, ni corriger un champ. Ces deux actions restent à l'écran.

Deux réponses courtes sont comprises sans LLM (`backend/app/agent/intentions.py`) : le motif (« Un renouvellement ») quand il n'est pas encore choisi, et le type d'un document que l'avatar montre avec un doute (« C'est le timbre »).

Essai du 27 décembre 2026, avec une voix de synthèse à la place du micro : quatre phrases sur quatre comprises, environ 0,7 s de transcription. Un premier essai a montré qu'un souffle soudain partait en ligne et que Whisper en faisait « Merci. ». Corrigé : au deuxième essai, deux souffles, aucun envoi. **Pas encore essayé avec une vraie voix dans ce mode.**

## Chemin

```text
Micro du navigateur → /api/dossiers/{id}/ecoute → Whisper chez Groq → texte envoyé (à la voix) ou relu dans le champ (au clavier) → RAG → voix de l'avatar
```

| Choix | Raison |
|---|---|
| `whisper-large-v3` chez Groq | Gratuit avec la clé déjà utilisée. Le crédit Mistral reste à la voix. Groq annonce moins d'erreurs qu'avec la version « turbo » |
| Au clavier, un clic pour commencer, un clic pour finir, 20 secondes au plus | Plus simple au clavier que de maintenir un bouton, comme prévu au départ |
| Au clavier, le texte dicté n'est pas envoyé tout seul | Un mot mal compris se corrige, un nom dit par erreur s'efface avant d'aller au LLM |
| L'avatar et la personne ne parlent jamais en même temps | Il ne s'enregistre pas lui-même |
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

- « CNIE » est devenu « McKinney » une fois. C'est la raison de relire le texte au clavier, et d'afficher la phrase comprise à la voix.
- « J'ai égaré mon permis, je fais quoi ? » a été coupé en deux questions une fois : ce seul changement de ponctuation a fait perdre le bon passage.
- « six ans » écrit « 6 ans » est compté comme faux, alors que le sens est le même.
- Sur trois silences, deux sont reconnus comme vides. Sur un bruit très faible, Whisper invente « Merci. ». Le navigateur arrête un son aussi faible avant l'envoi.

Essai avec un vrai micro : le 27 décembre 2026, une personne de l'équipe a utilisé le micro dans l'application, avec succès. Ce n'est pas une mesure.

**Limite importante : une voix de synthèse est plus facile qu'une vraie personne.** Ces chiffres sont un maximum. Il faut refaire la mesure avec des voix réelles, plusieurs accents et le micro de la soutenance.

## Limites gratuites

Environ 100 demandes par jour et 10 par minute pour l'écoute, comptées à part de la rédaction. À la limite ou en panne, un message demande d'écrire la question. À la voix, chaque phrase compte pour une demande.

## Refaire

`backend\.venv\Scripts\python.exe ml\evaluer_ecoute.py` : environ 5 minutes, 43 demandes. Résultats dans `ml/resultats/ecoute.json`.
