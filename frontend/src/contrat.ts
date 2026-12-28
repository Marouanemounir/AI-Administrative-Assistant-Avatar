// Même contrat que backend/app/contrats.py
export type Expression = 'neutre' | 'souriante' | 'preoccupee' | 'interrogative'
export type Geste = 'repos' | 'saluer' | 'expliquer' | 'pointer'
export type Bbox = [number, number, number, number]
export type Bouche = 'aa' | 'ih' | 'ou' | 'ee' | 'oh'

export interface Cible { document_id: string; champ: string; bbox: Bbox }
export interface Demande { texte: string; expression: Expression; geste: Geste; cible?: Cible | null; reutilisable?: boolean }
export interface Viseme { t: number; forme: Bouche | 'ferme'; force: number }
export interface Comportement extends Demande {
  id: string
  audio_url: string
  voix: 'mistral' | 'piper'
  synchro: 'rhubarb' | 'volume'
  visemes: Viseme[]
  avertissement: string | null
  depense_usd: number | null
  plafond_usd: number
}

// --- Dossier ---

export type Demarche = 'passeport' | 'cnie' | 'permis'
export type Motif = 'premiere' | 'renouvellement' | 'perte' | 'majeur' | 'mineur'
export type Verdict = 'COMPLET' | 'INCOMPLET' | 'À VÉRIFIER'
export type TypeChoisi = 'cnie' | 'formulaire' | 'timbre' | 'photo_identite' | 'passeport' | 'declaration_perte' | 'acte_naissance' | 'certificat_residence' | 'certificat_medical' | 'permis' | 'autre'
export type TypeDocument = TypeChoisi | 'inconnu'
export interface Champ { id: string; nom: string; libelle: string; valeur: string | null; confiance: number; bbox: Bbox | null; valeur_lue: string | null; corrige: boolean }
export interface Document { id: string; type: TypeDocument; suggestions: TypeDocument[]; choisi: boolean; par_modele: boolean; libelle: string; confiance: number; lisible: boolean; message: string | null; largeur: number; hauteur: number; image_url: string; champs: Champ[] }
export interface Piece { id: string; libelle: string; origine: 'officielle' | 'projet'; etat: 'ok' | 'manquante' | 'a_corriger' | 'a_verifier'; document_id: string | null; bbox: Bbox; problemes: string[]; demandes: Demande[] }
export interface Controle { id: string; libelle: string; origine: 'officielle' | 'projet'; etat: 'ok' | 'echec' | 'incertain' | 'non_evalue'; champs: string[] }
export interface Citation { titre: string; texte: string; source: string; url: string; consulte_le: string }
export interface Appel { outil: string; etat: string; ok: boolean; ms: number }
export interface Dossier {
  id: string
  version: number
  demarche: Demarche
  titre: string
  nom: string
  motif: Motif | null
  motifs: Partial<Record<Motif, string>>
  types: Partial<Record<TypeChoisi, string>>
  etape: string
  verdict: Verdict | null
  pieces: Piece[]
  documents: Document[]
  controles: Controle[]
  brouillon: Record<string, string>
  titre_brouillon: string
  confirmations: string[]
  valide: boolean
  expire_dans_min: number
  source: Citation
  journal: Appel[]
}
export interface Tour { dossier: Dossier; phrases: Demande[]; citations: Citation[]; avertissement: string | null }

export interface Transcription { texte: string }
