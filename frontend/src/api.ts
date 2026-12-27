import type { Comportement, Demande, Demarche, Dossier, Motif, Tour, Transcription, TypeChoisi } from './contrat'

export class ErreurApi extends Error {
  constructor(message: string, readonly code: number) { super(message) }
}

async function appeler(url: string, options: RequestInit = {}): Promise<Response> {
  let r: Response
  try {
    r = await fetch(url, options)
  } catch (e) {
    if (options.signal?.aborted) throw e
    throw new ErreurApi("Le serveur ne répond pas. Vérifiez qu'il est lancé sur le port 8010.", 0)
  }
  if (r.ok) return r
  const detail = (await r.json().catch(() => null))?.detail
  throw new ErreurApi(typeof detail === 'string' ? detail : `Le serveur a refusé la demande (${r.status}).`, r.status)
}

const corps = (method: string, donnees: unknown, signal?: AbortSignal): RequestInit =>
  ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(donnees), signal })
const json = async <T,>(p: Promise<Response>): Promise<T> => (await p).json()

export const api = {
  parler: (d: Demande, signal: AbortSignal) => json<Comportement>(appeler('/api/parler', corps('POST', d, signal))),
  creer: (demarche: Demarche) => json<Tour>(appeler('/api/dossiers', corps('POST', { demarche }))),
  lire: (id: string) => json<Dossier>(appeler(`/api/dossiers/${id}`)),
  supprimer: (id: string) => appeler(`/api/dossiers/${id}`, { method: 'DELETE' }),
  motif: (id: string, motif: Motif) => json<Tour>(appeler(`/api/dossiers/${id}/motif`, corps('POST', { motif }))),
  deposer: (id: string, fichiers: File[]) => {
    const f = new FormData()
    for (const x of fichiers) f.append('fichiers', x)
    return json<Tour>(appeler(`/api/dossiers/${id}/documents`, { method: 'POST', body: f }))
  },
  identifier: (id: string, doc: string, type: TypeChoisi) => json<Tour>(appeler(`/api/dossiers/${id}/documents/${doc}`, corps('PATCH', { type }))),
  corriger: (id: string, champ: string, valeur: string) => json<Tour>(appeler(`/api/dossiers/${id}/champs/${encodeURIComponent(champ)}`, corps('PATCH', { valeur }))),
  demander: (id: string, texte: string, document?: string) => json<Tour>(appeler(`/api/dossiers/${id}/questions`, corps('POST', { texte, document }))),
  ecouter: (id: string, son: Blob) => {
    const f = new FormData()
    f.append('son', son, 'question')
    return json<Transcription>(appeler(`/api/dossiers/${id}/ecoute`, { method: 'POST', body: f }))
  },
  valider: (id: string, version: number, points: number) =>
    json<Tour>(appeler(`/api/dossiers/${id}/validation`, corps('POST', { version, confirmations: Array(points).fill(true) }))),
  export: (id: string, format: 'pdf' | 'json') => `/api/dossiers/${id}/export?format=${format}`,
}
