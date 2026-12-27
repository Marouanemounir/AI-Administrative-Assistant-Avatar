import type { Dossier } from './contrat'

export const LISTE = 'liste'
export const PAGE = { l: 1240, h: 1000 }
export const ETATS = { ok: 'Reçu', manquante: 'Manque', a_corriger: 'À corriger', a_verifier: 'À confirmer' } as const
const DEMARCHES = { passeport: 'Passeport, ', cnie: 'Carte d’identité, ', permis: '' } as const
const COULEURS = { ok: '#1f6b4a', manquante: '#a32135', a_corriger: '#a32135', a_verifier: '#7a5200' }

/** Feuille « pièces du dossier ». Le serveur donne la place de chaque ligne : l'avatar peut désigner une pièce absente. */
export function dessinerListe(d: Dossier | null): HTMLCanvasElement {
  const c = document.createElement('canvas')
  c.width = PAGE.l
  c.height = PAGE.h
  const g = c.getContext('2d')!
  const police = (t: number, p = 400) => { g.font = `${p} ${t}px "Public Sans Variable", sans-serif` }
  g.fillStyle = '#fdfefd'
  g.fillRect(0, 0, PAGE.l, PAGE.h)
  g.fillStyle = '#143a40'
  police(62, 700)
  g.fillText('Pièces du dossier', PAGE.l * 0.05, 104)
  g.fillStyle = '#4b6367'
  police(34)
  g.fillText(d?.motif ? DEMARCHES[d.demarche] + (d.demarche === 'permis' ? d.motifs[d.motif] : d.motifs[d.motif]?.toLowerCase()) : d?.titre ?? 'Choisissez votre démarche', PAGE.l * 0.05, 158)
  for (const p of d?.pieces ?? []) {
    const [x, y, X, Y] = [p.bbox[0] * PAGE.l, p.bbox[1] * PAGE.h, p.bbox[2] * PAGE.l, p.bbox[3] * PAGE.h]
    g.strokeStyle = '#9fb3b3'
    g.lineWidth = 2
    g.beginPath(); g.moveTo(x, Y + 12); g.lineTo(X, Y + 12); g.stroke()
    const m = (y + Y) / 2
    g.textAlign = 'left'
    g.fillStyle = '#143a40'
    police(42, 600)
    g.fillText(p.libelle, x + 14, m + 15, 760)
    // Texte à gauche du bord : la main de l'avatar arrive par la droite
    g.fillStyle = COULEURS[p.etat]
    police(38, 700)
    g.fillText(ETATS[p.etat], x + 800, m + 14)
  }
  return c
}
