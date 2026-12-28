# Avatar administratif (projet E)

Un avatar 3D aide à préparer un dossier de passeport, de carte d'identité ou de permis de conduire. Il lit des documents fictifs, vérifie le dossier, montre du doigt ce qui manque et prépare un PDF qu'une personne valide.

- [Architecture et plan](docs/architecture-et-plan.md)
- [Jalon J1 : mesures, écarts et limites](docs/jalon-1.md)

## Installer (une seule fois)

Il faut Windows, Python 3.12 et Node.js 22 ou plus.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\installer.ps1
```

Ouvrir ensuite `.env` et coller la clé après `MISTRAL_API_KEY=`. Sans clé, la voix locale Piper est utilisée.

## Lancer

```powershell
powershell -ExecutionPolicy Bypass -File scripts\lancer.ps1
```

Le site s'ouvre sur http://localhost:5173. La documentation de l'API est sur http://localhost:8010/docs.

## Essayer

Les documents fictifs sont dans `donnees/specimens`. Cliquer sur « Passeport », choisir « Renouvellement », puis déposer :

| Documents | Ce que fait l'avatar |
|---|---|
| `formulaire`, `cnie_expiree`, `photo`, `ancien_passeport` | Montre la date expirée, puis la ligne du timbre manquant |
| Ensuite `cnie` et `timbre` | Annonce un dossier complet. On relit, on confirme, on valide, on télécharge |
| `cnie_floue` | Demande une nouvelle photo |
| `cnie_autre_nom` | Montre les deux noms différents |
| `formulaire_sans_signature` | Montre la case vide |
| `formulaire_piege` | Ignore l'ordre écrit dans le document |
| `facture` | Répond que ce document ne fait pas partie du dossier |

Spécimens à déposer pour les autres dossiers : [carte d'identité](docs/jalon-3-cnie.md), [permis de conduire](docs/jalon-3-permis.md).

On peut aussi demander « Où en est mon dossier ? » ou poser une question libre, comme « Je vis à Lyon, j'ai le droit de demander ? ». La réponse montre sa source. 

L'avatar se présente à voix haute à l'ouverture. Si le navigateur bloque le son avant un premier clic, cliquer n'importe où. Après le choix de la démarche, autoriser le micro : il suffit de parler, sans cliquer. « Au clavier » permet d'écrire ou de dicter puis relire.

## Clé Groq, pour les réponses et le micro

Les réponses libres sont rédigées par Groq, et le micro utilise Whisper chez Groq. Créer une clé gratuite sur https://console.groq.com/keys, puis l'écrire dans `.env` : `GROQ_API_KEY=...`. Limite gratuite : environ 100 questions par jour. Sans clé, le micro ne marche pas et l'avatar répond avec la recherche locale, moins bonne. `LLM_REDACTION=mistral` revient à Mistral, payant.

## Dépense Mistral

- `MISTRAL_BUDGET_USD` dans `.env` fixe le plafond (5 $ par défaut). Il couvre la voix et le dialogue. Au-delà, la voix locale et la recherche dans la fiche prennent le relais.
- Les phrases fixes sont payées une fois, puis relues depuis `.local/voix`. La voix des réponses libres est payée à chaque fois et jamais gardée. Aucune phrase ne contient une donnée du dossier.
- Le compteur `.local/depenses.json` est une estimation propre à **ce PC et à cette application**. Si quatre personnes partagent la clé, chacune a son compteur. Seule une limite dans l'administration Mistral protège tout le compte.

## Fonctionnement

| Étape | Fichier |
|---|---|
| Contrats partagés | `backend/app/contrats.py`, `frontend/src/contrat.ts` |
| Fiche officielle, règles et passages | `donnees/procedures/passeport.yaml`, `cnie.yaml`, `permis.yaml` |
| Netteté, OCR, type, champs et positions | `backend/app/perception/` |
| Verdict | `backend/app/regles/` |
| Fiches CNIE et permis | `donnees/connaissances/` |
| Recherche par le sens, avec source | `backend/app/connaissances/`, voir [docs/jalon-2-rag.md](docs/jalon-2-rag.md) |
| Agent, états et outils | `backend/app/agent/` |
| Dialogue (Groq ou Mistral), masquage et contrôle des réponses | `backend/app/agent/dialogue.py`, voir [docs/jalon-2-dialogue.md](docs/jalon-2-dialogue.md) |
| Dossiers en mémoire et suppression | `backend/app/dossiers.py` |
| Routes, validation, export | `backend/app/routes.py`, `backend/app/export.py` |
| Conversation sans clic | `frontend/src/useConversation.ts`, `parole.ts`, `oreille.ts` |
| Micro et transcription | `frontend/src/useMicro.ts`, `backend/app/ecoute.py`, voir [docs/jalon-2-ecoute.md](docs/jalon-2-ecoute.md) |
| Voix, plafond de dépense, lèvres | `backend/app/voix.py`, `budget.py`, `levres.py` |
| Feuille : zoom et place | `frontend/src/avatar/cadre.ts` |
| Décor, lumière, matières, caméra | `frontend/src/avatar/bureau.ts`, `Lumieres.tsx`, `matieres.ts`, `camera.ts` |
| Gestes, regard, visage, pointage | `frontend/src/avatar/Pilote.ts` |
| Spécimens et mesures | `ml/generer.py`, `ml/evaluer.py` |

Pour changer de personnage, copier un VRM 1.0 dans `frontend/public/avatar/personnel.vrm`. Il est mis à l'échelle tout seul. Ce fichier montre un vrai visage : il n'est pas dans Git. Sans lui, le personnage d'exemple le remplace.

## Tester

```powershell
cd backend; .venv\Scripts\python.exe -m pytest -q
```

```powershell
cd frontend; npm test
```

Les tests n'appellent jamais Mistral ni Groq.

## Licences

| Élément | Licence |
|---|---|
| Avatar d'exemple, pixiv Inc. | VRM Public License 1.0, redistribution permise, crédit non exigé |
| three-vrm, three.js, React, LangGraph | MIT |
| Modèles PP-OCRv6 et RapidOCR | Apache-2.0 |
| Voix Piper « siwis » | CC BY 4.0, [données d'origine](https://datashare.is.ed.ac.uk/handle/10283/2353) |
| Moteur Piper | GPL-3.0 |
| Rhubarb Lip Sync | Voir `LICENSE.md` dans son dossier |

Entraînement du modèle de classification (J2) : [docs/jalon-2-classification.md](docs/jalon-2-classification.md). Il est branché dans l'application ; sans les fichiers de `ml/modeles/classification_v3/`, le type est deviné par le titre.
Extraction des champs avec LayoutLMv3 (J2) : `ml/extraction.ipynb`, voir [docs/jalon-2-extraction.md](docs/jalon-2-extraction.md). Sans les fichiers de `ml/modeles/extraction/`, les champs sont lus par leurs libellés. Modèle de départ `microsoft/layoutlmv3-base`, licence CC BY-NC-SA 4.0 : usage non commercial.
