"""Contrat entre l'agent, la voix et l'avatar. Toute modification concerne aussi frontend/src/contrat.ts."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

Expression = Literal["neutre", "souriante", "preoccupee", "interrogative"]
Geste = Literal["repos", "saluer", "expliquer", "pointer"]
Proportion = Annotated[float, Field(ge=0, le=1)]


class Cible(BaseModel):
    document_id: str = Field(max_length=60)
    champ: str = Field(max_length=60)
    # x1, y1, x2, y2 en proportion de la page, origine en haut à gauche
    bbox: tuple[Proportion, Proportion, Proportion, Proportion]

    @model_validator(mode="after")
    def ordre(self):
        x1, y1, x2, y2 = self.bbox
        if x1 >= x2 or y1 >= y2:
            raise ValueError("bbox attendue : x1 < x2 et y1 < y2")
        return self


class Demande(BaseModel):
    texte: str = Field(min_length=1, max_length=400)
    expression: Expression = "neutre"
    geste: Geste = "repos"
    cible: Cible | None = None
    # Phrase fixe, sans donnée personnelle : son audio peut être gardé pour ne pas le payer deux fois
    reutilisable: bool = False

    @model_validator(mode="after")
    def coherence(self):
        self.texte = self.texte.strip()
        if not self.texte:
            raise ValueError("le texte est vide")
        if self.geste == "pointer" and self.cible is None:
            raise ValueError("le geste « pointer » demande une cible")
        return self


class Viseme(BaseModel):
    t: float
    forme: Literal["aa", "ih", "ou", "ee", "oh", "ferme"]
    force: float


class Comportement(Demande):
    id: str
    audio_url: str
    voix: Literal["mistral", "piper"]
    # « volume » : Rhubarb n'a pas pu lire le son, le navigateur ouvre la bouche selon le volume
    synchro: Literal["rhubarb", "volume"]
    visemes: list[Viseme]
    avertissement: str | None = None
    depense_usd: float | None = None
    plafond_usd: float


# --- Dossier ---

TypeDocument = Literal["cnie", "formulaire", "timbre", "photo_identite", "passeport", "declaration_perte", "acte_naissance", "certificat_residence",
                       "certificat_medical", "permis", "autre", "inconnu"]  # inconnu : une personne doit dire le type
Demarche = Literal["passeport", "cnie", "permis"]
# Passeport et permis : la raison de la demande. CNIE : pour qui est la carte
Motif = Literal["premiere", "renouvellement", "perte", "majeur", "mineur"]
Verdict = Literal["COMPLET", "INCOMPLET", "À VÉRIFIER"]
Origine = Literal["officielle", "projet"]
Bbox = tuple[Proportion, Proportion, Proportion, Proportion]


class Champ(BaseModel):
    id: str  # « document.champ », utilisé pour corriger
    nom: str
    libelle: str
    valeur: str | None = None
    confiance: float = 0
    bbox: Bbox | None = None
    # Renseignée quand une personne a corrigé : la valeur lue par la machine reste visible
    valeur_lue: str | None = None
    corrige: bool = False


class Document(BaseModel):
    id: str
    type: TypeDocument
    libelle: str
    confiance: float
    lisible: bool = True
    # Types proposés quand l'image et le texte ne sont pas d'accord, le plus probable selon le texte d'abord
    suggestions: list[TypeDocument] = []
    choisi: bool = False  # le type a été donné par une personne
    par_modele: bool = False  # `confiance` est celle de notre modèle, pas du secours par les titres
    message: str | None = None
    largeur: int
    hauteur: int
    image_url: str = ""
    champs: list[Champ] = []


class Piece(BaseModel):
    id: str
    libelle: str
    origine: Origine
    etat: Literal["ok", "manquante", "a_corriger", "a_verifier"]
    document_id: str | None = None
    # Place sur la feuille « liste » : l'avatar y désigne une pièce absente
    bbox: Bbox
    problemes: list[str] = []
    demandes: list[Demande] = []


class Controle(BaseModel):
    id: str
    libelle: str
    origine: Origine
    etat: Literal["ok", "echec", "incertain", "non_evalue"]
    champs: list[str] = []


class Citation(BaseModel):
    titre: str
    texte: str
    source: str
    url: str
    consulte_le: str


class Appel(BaseModel):
    """Trace d'un outil, sans aucune valeur personnelle."""
    outil: str
    etat: str
    ok: bool
    ms: int


class DossierVue(BaseModel):
    id: str
    version: int
    demarche: Demarche
    titre: str
    nom: str  # « dossier de passeport »
    motif: Motif | None
    motifs: dict[Motif, str]
    types: dict[TypeDocument, str]  # types qu'une personne peut choisir
    etape: str
    verdict: Verdict | None
    pieces: list[Piece]
    documents: list[Document]
    controles: list[Controle]
    brouillon: dict[str, str]
    titre_brouillon: str
    confirmations: list[str]
    valide: bool
    expire_dans_min: int
    source: Citation
    journal: list[Appel]


class Tour(BaseModel):
    """Réponse de l'agent à une action : ce qui a changé et ce que dit l'avatar."""
    dossier: DossierVue
    phrases: list[Demande]
    citations: list[Citation] = []
    avertissement: str | None = None  # le LLM n'a pas répondu : la recherche locale a pris le relais


class NouveauDossier(BaseModel):
    demarche: Demarche = "passeport"


class ChoixMotif(BaseModel):
    motif: Motif


class Transcription(BaseModel):
    texte: str


class Question(BaseModel):
    texte: str = Field(min_length=1, max_length=300)
    document: str | None = Field(None, max_length=64)  # document affiché : « c'est le timbre » parle de celui-là


class Correction(BaseModel):
    valeur: str = Field(max_length=80)


class ChoixType(BaseModel):
    type: Literal["cnie", "formulaire", "timbre", "photo_identite", "passeport", "declaration_perte", "acte_naissance", "certificat_residence",
                  "certificat_medical", "permis", "autre"]


class Validation(BaseModel):
    version: int  # celle que la personne a sous les yeux
    confirmations: list[Literal[True]]
