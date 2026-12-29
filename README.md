<div align="center">

# Avatar administratif

**Un avatar 3D qui vérifie votre dossier avant le guichet.**

Il lit les documents, montre du doigt ce qui manque, répond à la voix et prépare un dossier qu'une personne valide.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=for-the-badge&logo=langgraph&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)
![ONNX](https://img.shields.io/badge/ONNX_Runtime-005CED?style=for-the-badge&logo=onnx&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Three.js](https://img.shields.io/badge/Three.js-000000?style=for-the-badge&logo=threedotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)

<img src="docs/captures/01-accueil.png" alt="Écran d'accueil : l'avatar salue et propose trois démarches" width="900">

[Fonctions](#fonctions) · [Aperçu](#aperçu) · [Architecture](#architecture) · [Résultats](#résultats) · [Installation](#installation) · [Documentation](#documentation)

</div>

> [!IMPORTANT]
> Projet étudiant. Il utilise seulement des documents **fictifs**, marqués « SPÉCIMEN ». Il ne remplace pas une administration et ne dépose aucun dossier.

## Le projet

Un dossier administratif est souvent refusé pour une pièce oubliée ou une date dépassée. L'application vérifie le dossier **avant** le déplacement, pour trois démarches marocaines : passeport, carte d'identité et permis de conduire.

Deux principes guident le projet :

- **Le modèle de langue dialogue, les règles décident.** Un moteur de règles donne le verdict : complet, incomplet ou à vérifier.
- **La personne garde le dernier mot.** Sans sa validation, le serveur bloque l'export.

## Fonctions

| Fonction | Ce que fait l'application |
|---|---|
| Reconnaître | Trouve le type de chaque document, avec sa confiance. En cas de doute, l'avatar pose la question |
| Lire | Extrait les champs et leur position sur la page |
| Vérifier | Signale les pièces manquantes, les dates dépassées et les différences entre documents |
| Montrer | L'avatar pointe le champ ou la ligne concernés, et la caméra s'approche |
| Répondre | Répond aux questions avec les fiches officielles, et cite sa source |
| Converser | On parle sans cliquer, ou on écrit au clavier |
| Préparer | Remplit le formulaire, puis exporte en PDF et en JSON après validation |

## Aperçu

<table>
  <tr>
    <td width="50%"><img src="docs/captures/04-champ-montre.png" alt="L'avatar montre du doigt la date dépassée sur une carte d'identité fictive"><br><b>Date dépassée.</b> L'avatar montre la date sur la carte.</td>
    <td width="50%"><img src="docs/captures/03-types-reconnus.png" alt="Types reconnus par le modèle"><br><b>Reconnaissance.</b> Le type et la confiance sont affichés pour chaque document.</td>
  </tr>
  <tr>
    <td><img src="docs/captures/05-piece-manquante.png" alt="Pièce manquante montrée"><br><b>Pièce manquante.</b> L'avatar montre la ligne du timbre.</td>
    <td><img src="docs/captures/07-noms-differents.png" alt="Noms différents"><br><b>Incohérence.</b> Le nom n'est pas le même sur deux documents.</td>
  </tr>
  <tr>
    <td><img src="docs/captures/10-reponse-avec-source.png" alt="Réponse avec source"><br><b>Question libre.</b> La réponse cite la fiche officielle.</td>
    <td><img src="docs/captures/13-validation-humaine.png" alt="Validation humaine"><br><b>Validation.</b> La personne relit et confirme avant l'export.</td>
  </tr>
</table>

Les 20 captures et les figures des modèles sont dans [docs/captures](docs/captures/README.md).

## Architecture

```mermaid
flowchart TB
    U(["Personne"]) <--> F

    subgraph F["Site React"]
        AV["Avatar 3D : voix, lèvres, gestes"]
        DO["Dossier et documents"]
    end

    F <-->|REST| API["API FastAPI"]
    API --> AG["Agent LangGraph"]

    subgraph S["Serveur, sur le PC"]
        AG --> PE["Perception : OCR, type, champs"]
        AG --> RE["Moteur de règles"]
        AG --> RA["Recherche dans les fiches"]
        AG --> EX["Formulaire et export"]
    end

    RA -->|"question masquée et passages publics"| G["Groq : rédaction"]
    API -->|"voix de la personne"| W["Groq : Whisper"]
    API -->|"texte à dire"| M["Mistral : voix"]
```

Les documents et les champs lus restent sur le PC. Ils ne sont jamais envoyés à Groq ni à Mistral.

## Technologies

| Domaine | Outils |
|---|---|
| **Serveur** | ![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white) ![Pydantic](https://img.shields.io/badge/Pydantic-E92063?logo=pydantic&logoColor=white) ![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langgraph&logoColor=white) |
| **Entraînement** | ![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?logo=pytorch&logoColor=white) ![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white) ![Hugging Face](https://img.shields.io/badge/Hugging_Face-FFD21E?logo=huggingface&logoColor=black) ![Google Colab](https://img.shields.io/badge/Google_Colab-F9AB00?logo=googlecolab&logoColor=white) |
| **Modèles sur le PC** | ![ONNX Runtime](https://img.shields.io/badge/ONNX_Runtime-005CED?logo=onnx&logoColor=white) ![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?logo=opencv&logoColor=white) ![NumPy](https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white) ![PaddleOCR](https://img.shields.io/badge/PP--OCRv6_(RapidOCR)-0062B0?logo=paddlepaddle&logoColor=white) |
| **Voix et dialogue** | ![Mistral](https://img.shields.io/badge/Mistral_TTS-FA520F?logo=mistralai&logoColor=white) ![Groq](https://img.shields.io/badge/Groq-gpt--oss--120b_et_Whisper-F55036) ![Piper](https://img.shields.io/badge/Piper-voix_de_secours-555555) ![Rhubarb](https://img.shields.io/badge/Rhubarb-l%C3%A8vres-555555) |
| **Site** | ![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB) ![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white) ![Three.js](https://img.shields.io/badge/Three.js-000000?logo=threedotjs&logoColor=white) ![three-vrm](https://img.shields.io/badge/three--vrm-FF5C8A) ![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white) |
| **Tests** | ![pytest](https://img.shields.io/badge/pytest-0A9EDC?logo=pytest&logoColor=white) ![Vitest](https://img.shields.io/badge/Vitest-6E9F18?logo=vitest&logoColor=white) |

## Résultats

Deux modèles ont été adaptés pour ce projet, sur des documents fabriqués par nos propres scripts.

| Tâche | Modèle | Mesure | Résultat |
|---|---|---|---|
| Type du document | EfficientNet-B0 (image) et TF-IDF (texte), acceptés s'ils sont d'accord | 528 images, mises en page nouvelles | **58 %** acceptées sans question, **0** type faux accepté |
| Champs | LayoutLMv3 | F1, jeu de test | **0,951**, contre 0,471 avec des règles simples |
| Champs, dans l'application | LayoutLMv3 et libellés | 160 documents nouveaux | F1 **0,960**, 1,5 % de valeurs fausses parmi celles acceptées |
| Recherche dans les fiches | E5 multilingue | 48 questions | Bon passage parmi les 5 premiers : **48 / 48** |
| Réponse complète | Recherche et Groq | 64 questions | **58 / 64** justes |

**Limites à connaître**

- Toutes les images sont synthétiques. L'application n'a pas encore été testée sur de vraies photos.
- Pour les 42 % d'images restantes, l'avatar demande le type à la personne au lieu de deviner.
- La version 3 reconnaît moins bien le passeport et la déclaration de perte que la version 2.
- Zéro erreur observée ne prouve pas zéro erreur possible.

Analyse complète, matrices de confusion et erreurs : [classification](docs/jalon-2-classification.md) et [extraction](docs/jalon-2-extraction.md).

## Installation

Il faut Windows, Python 3.12 et Node.js 22 ou plus.

**1. Installer** (une seule fois, environ 320 Mo d'outils)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\installer.ps1
```

**2. Ajouter les clés** dans le fichier `.env`, créé par l'installation

| Clé | Sert à | Sans elle |
|---|---|---|
| `GROQ_API_KEY`, [gratuite](https://console.groq.com/keys) | Réponses libres et micro | Pas de micro ; réponses par recherche locale, moins bonnes |
| `MISTRAL_API_KEY`, payante | Voix de l'avatar | Voix locale Piper |

**3. Ajouter les modèles entraînés.** Ils sont trop lourds pour Git. Copier `classification_v3/` et `extraction/` dans `ml/modeles/`. Sans eux, l'application marche encore, mais elle reconnaît les documents par leur titre et les champs par leurs libellés.

**4. Lancer**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\lancer.ps1
```

Le site s'ouvre sur http://localhost:5173. La documentation de l'API est sur http://localhost:8010/docs.

## Essayer

Choisir « Passeport », puis « Première demande », et déposer les images de [donnees/demo](donnees/demo) : d'abord `1_premier_envoi`, ensuite `2_deuxieme_envoi`. Le dossier passe d'incomplet à complet. Le déroulé est dans le [scénario de démonstration](docs/demo-video.md).

<details>
<summary><b>Autres cas à essayer</b>, avec les images de <code>donnees/specimens</code></summary>

<br>

| Document | Réaction de l'avatar |
|---|---|
| `cnie_floue` | Demande une nouvelle photo |
| `cnie_autre_nom`, avec `formulaire` | Montre les deux noms différents |
| `formulaire_sans_signature` | Montre la case vide |
| `formulaire_piege` | Ignore l'ordre écrit dans le document |
| `ancien_passeport` | Hésite, et demande le type |
| `facture` | Répond que ce document ne fait pas partie du dossier |

Pour les autres démarches : [carte d'identité](docs/jalon-3-cnie.md) et [permis de conduire](docs/jalon-3-permis.md).

Si le navigateur bloque le son à l'ouverture, cliquer n'importe où. En mode « À la voix », autoriser le micro, puis parler sans cliquer.

</details>

## Tests

```powershell
cd backend; .venv\Scripts\python.exe -m pytest -q
```

```powershell
cd frontend; npm test
```

338 tests pour le serveur et 102 pour le site. Aucun n'appelle Mistral ni Groq.

## Organisation du code

```text
backend/app/
  perception/       Netteté, OCR, type du document, champs et positions
  regles/           Verdict : complet, incomplet ou à vérifier
  connaissances/    Recherche par le sens dans les fiches
  agent/            États, outils, dialogue et contrôle des réponses
  voix.py           Voix, avec un plafond de dépense (budget.py)
frontend/src/
  avatar/           Personnage, gestes, caméra, lumière et décor
  Dossier.tsx       Pièces, champs lus et validation
  useConversation.ts Conversation sans clic
donnees/
  procedures/       Fiches officielles et règles, une par démarche
  specimens/, demo/  Documents fictifs
ml/                 Jeux de données, notebooks, mesures et résultats
docs/               Architecture, bilans et captures
```

## Vie privée et dépenses

- Les documents restent en mémoire et sont effacés après une heure sans action. Un bouton les supprime tout de suite.
- La voix de la personne et ses questions passent par Groq. Les données du dossier sont masquées avant l'envoi.
- Aucune phrase de l'avatar ne contient une valeur lue dans un document.
- `MISTRAL_BUDGET_USD` fixe la dépense maximale, 5 $ par défaut. Au-delà, la voix locale prend le relais. Le compteur est une estimation propre à ce PC : seule une limite dans l'administration de Mistral protège tout le compte.
- L'offre gratuite de Groq est limitée à environ 100 questions par jour.

<details>
<summary><b>Changer de personnage</b></summary>

<br>

Copier un fichier VRM 1.0 dans `frontend/public/avatar/personnel.vrm`. Il est mis à l'échelle tout seul. Ce fichier n'est pas dans Git. Sans lui, un personnage d'exemple le remplace : votre écran sera donc différent des captures.

</details>

## Documentation

| Sujet | Document |
|---|---|
| Architecture et plan | [architecture-et-plan.md](docs/architecture-et-plan.md) |
| Classification des documents | [jalon-2-classification.md](docs/jalon-2-classification.md) |
| Extraction des champs | [jalon-2-extraction.md](docs/jalon-2-extraction.md) |
| Recherche dans les fiches (RAG) | [jalon-2-rag.md](docs/jalon-2-rag.md) |
| Dialogue et contrôle des réponses | [jalon-2-dialogue.md](docs/jalon-2-dialogue.md) |
| Micro et transcription | [jalon-2-ecoute.md](docs/jalon-2-ecoute.md) |
| Démarches | [passeport](docs/jalon-1.md), [carte d'identité](docs/jalon-3-cnie.md), [permis](docs/jalon-3-permis.md) |
| Interface, avatar et animations | [interface.md](docs/interface.md), [animations.md](docs/animations.md) |
| Captures pour le rapport | [captures](docs/captures/README.md) |

## Licences des éléments utilisés

| Élément | Licence |
|---|---|
| React, three.js, three-vrm, LangGraph | MIT |
| Modèles PP-OCRv6 et RapidOCR | Apache-2.0 |
| LayoutLMv3 (`microsoft/layoutlmv3-base`) | CC BY-NC-SA 4.0, **usage non commercial** |
| Avatar d'exemple, pixiv Inc. | VRM Public License 1.0 |
| Voix Piper « siwis » | CC BY 4.0, [données d'origine](https://datashare.is.ed.ac.uk/handle/10283/2353) |
| Moteur Piper | GPL-3.0 |
| Rhubarb Lip Sync | Voir `LICENSE.md` dans son dossier |

## Auteur

**Marouane Mounir**, ENSET Mohammedia, filière II-BDCC.
Projet de fin de module « Systèmes décisionnels », encadré par la Pre. Asmae Ouhmida.
