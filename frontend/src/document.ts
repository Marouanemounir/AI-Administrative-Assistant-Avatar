import type { Document, Dossier } from './contrat'

export const LISTE = 'liste'
export const PAGE = { l: 1240, h: 1000 }
export const ETATS = { ok: 'Reçu', manquante: 'Manque', a_corriger: 'À corriger', a_verifier: 'À confirmer' } as const
const DEMARCHES = { passeport: 'Passeport, ', cnie: 'Carte d’identité, ', permis: '' } as const
const COULEURS = { ok: '#1f6b4a', manquante: '#a32135', a_corriger: '#a32135', a_verifier: '#7a5200' }

/** D'où vient le type du document. Rien si l'image est floue ou si le modèle entraîné n'a pas servi : on ne lui attribue pas l'avis des titres. */
export function origineDuType(d: Pick<Document, 'type' | 'libelle' | 'confiance' | 'choisi' | 'par_modele'>): string | null {
  if (d.choisi) return 'Type choisi à la main'
  if (!d.par_modele) return null
  const sur = `${Math.floor(d.confiance * 100)}\u00a0%`
  if (d.type === 'inconnu') return `Le modèle hésite : ${sur}`
  return d.type === 'autre' ? `Hors dossier selon le modèle : ${sur}` : `Reconnu par le modèle : ${d.libelle}, ${sur}`
}

/** Feuille « pièces du dossier ». Le serveur donne la place de chaque ligne : l'avatar peut désigner une pièce absente. */
export function dessinerListe(d: Dossier | null): HTMLCanvasElement {
  const c = document.createElement('canvas')
  c.width = PAGE.l
  c.height = PAGE.h
  const g = c.getContext('2d')!
  const police = (t: number, p = 400) => { g.font = `${p} ${t}px "Public Sans Variable", sans-serif` }
  g.fillStyle = '#fdfefd'
  g.fillRect(0, 0, PAGE.l, PAGE.h)
  g.fillStyle = '#0f343b'
  police(64, 700)
  g.letterSpacing = '-1.6px'
  g.fillText('Pièces du dossier', PAGE.l * 0.05, 106)
  g.letterSpacing = '0px'
  g.fillStyle = '#4b6367'
  police(34)
  g.fillText(d?.motif ? DEMARCHES[d.demarche] + (d.demarche === 'permis' ? d.motifs[d.motif] : d.motifs[d.motif]?.toLowerCase()) : d?.titre ?? '', PAGE.l * 0.05, 160)
  for (const p of d?.pieces ?? []) {
    const [x, y, X, Y] = [p.bbox[0] * PAGE.l, p.bbox[1] * PAGE.h, p.bbox[2] * PAGE.l, p.bbox[3] * PAGE.h]
    g.strokeStyle = '#d5e0df'
    g.lineWidth = 2
    g.beginPath(); g.moveTo(x, Y + 12); g.lineTo(X, Y + 12); g.stroke()
    const m = (y + Y) / 2
    // Même pastille que dans le panneau : un signe en plus de la couleur
    g.fillStyle = COULEURS[p.etat]
    g.beginPath(); g.arc(x + 32, m, 23, 0, 2 * Math.PI)
    g.globalAlpha = p.etat === 'manquante' ? 0.14 : 1
    g.fill()
    g.globalAlpha = 1
    signe(g, p.etat, x + 32, m)
    g.textAlign = 'left'
    g.fillStyle = '#0f343b'
    police(42, 600)
    g.fillText(p.libelle, x + 78, m + 15, 700)
    // Texte à gauche du bord : la main de l'avatar arrive par la droite
    g.fillStyle = COULEURS[p.etat]
    police(38, 700)
    g.fillText(ETATS[p.etat], x + 800, m + 14)
  }
  return c
}

function signe(g: CanvasRenderingContext2D, etat: keyof typeof ETATS, x: number, y: number) {
  g.strokeStyle = etat === 'manquante' ? COULEURS.manquante : '#ffffff'
  g.lineWidth = 5
  g.lineCap = g.lineJoin = 'round'
  g.beginPath()
  if (etat === 'ok') { g.moveTo(x - 10, y + 1); g.lineTo(x - 3, y + 8); g.lineTo(x + 11, y - 8) }
  else if (etat === 'manquante') { g.moveTo(x - 9, y); g.lineTo(x + 9, y) }
  else { g.moveTo(x, y - 11); g.lineTo(x, y + 3); g.moveTo(x, y + 11); g.lineTo(x, y + 11.5) }
  g.stroke()
}
