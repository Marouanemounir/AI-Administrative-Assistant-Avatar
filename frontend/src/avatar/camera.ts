import type { Cadre } from './cadre'

/** Ce qui doit rester visible, en mètres : centre, largeur et hauteur. */
export interface Vue { x: number; y: number; l: number; h: number }

export const AVATAR_X = 0.36
export const VUES = {
  /** L'avatar seul, puis la feuille à côté de lui. */
  accueil: { x: AVATAR_X, y: 1.31, l: 0.84, h: 0.94 },
  dossier: { x: -0.14, y: 1.22, l: 1.76, h: 0.98 },
} satisfies Record<string, Vue>

/** Angles maximaux, en radians. Au-delà de 2°, le texte de la feuille se déforme et le regard se fatigue. */
export const SOURIS = { cote: 0.035, haut: 0.016 }
export const FLOTTEMENT = { cote: 0.0055, haut: 0.003 }

/** Quand il montre un champ : la feuille entière et l'avatar, sans le vide autour. Jamais plus large que la vue du dossier. */
export function vueChamp(c: Cadre): Vue {
  const [gauche, droite] = [c.x - c.l / 2 - 0.06, AVATAR_X + 0.31]
  const [bas, haut] = [Math.min(0.84, c.y - c.h / 2 - 0.05), Math.max(1.7, c.y + c.h / 2 + 0.04)]
  return { x: (gauche + droite) / 2, y: (bas + haut) / 2, l: Math.min(VUES.dossier.l, droite - gauche), h: Math.min(VUES.dossier.h, haut - bas) }
}

/** Petit mouvement de respiration. Trois rythmes sans rapport entre eux : on ne voit jamais la boucle. */
export const flotter = (t: number): [number, number] => [
  FLOTTEMENT.cote * (0.65 * Math.sin(t * 0.47) + 0.35 * Math.sin(t * 0.83 + 1.3)),
  FLOTTEMENT.haut * Math.sin(t * 0.61 + 0.5),
]

/** Valeur qui rejoint son but sans à-coup ni dépassement, et qui garde sa vitesse si le but change en route. */
export class Amorti {
  vitesse = 0
  constructor(public valeur: number) {}

  avancer(but: number, raideur: number, dt: number) {
    const ecart = this.valeur - but
    const k = this.vitesse + raideur * ecart
    const f = Math.exp(-raideur * dt)
    this.valeur = but + (ecart + k * dt) * f
    this.vitesse = (this.vitesse - raideur * k * dt) * f
    return this.valeur
  }

  poser(v: number) { this.valeur = v; this.vitesse = 0 }
}
