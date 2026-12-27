import type { Demande } from './contrat'

/** Dite une fois quand l'avatar arrive. Phrases fixes : leur son est gardé, donc payé une seule fois. */
export const PRESENTATION: Demande[] = [
  { texte: 'Bonjour et bienvenue ! Je suis votre assistante pour les dossiers administratifs.', expression: 'souriante', geste: 'saluer', reutilisable: true },
  { texte: 'Je lis vos documents, je vous montre du doigt ce qui manque, puis je prépare un dossier que vous validez vous-même.', expression: 'neutre', geste: 'expliquer', reutilisable: true },
  { texte: 'Passeport, carte d’identité ou permis de conduire : quelle est votre démarche ?', expression: 'interrogative', geste: 'expliquer', reutilisable: true },
]
