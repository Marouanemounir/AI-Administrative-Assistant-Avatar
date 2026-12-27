import type { Bbox } from '../contrat'

/** Place maximale de la feuille, à la droite de l'avatar (à gauche de l'écran). En retrait : le bras passe devant. */
export const FEUILLE = { l: 0.86, h: 0.694, droite: -0.07, y: 1.2, z: -0.1 }
/** Au-delà, le bras de l'avatar n'arrive plus : la feuille se rapproche de lui, et monte si le champ est très bas. */
const PORTEE = -0.2
const PLUS_BAS = 1.0
const GLISSE_MAX = 0.6
const ZOOM_MAX = 2.4

export interface Cadre {
  /** Taille de la feuille et position de son centre. */
  l: number; h: number; x: number; y: number
  /** Partie visible de la page : coin haut gauche et côté, en proportion. */
  u: number; v: number; cote: number
}

const borner = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x))

/** Feuille entière, ou agrandie et rapprochée autour d'un champ. */
export function cadrer(page: { l: number; h: number }, bbox: Bbox | null): Cadre {
  const k = Math.min(FEUILLE.l / page.l, FEUILLE.h / page.h)
  const [l, h] = [page.l * k, page.h * k]
  const c: Cadre = { l, h, x: FEUILLE.droite - l / 2, y: FEUILLE.y, u: 0, v: 0, cote: 1 }
  if (!bbox) return c
  const [x1, y1, x2, y2] = bbox
  c.cote = 1 / borner(Math.min(0.62 / (x2 - x1), 0.5 / (y2 - y1)), 1, ZOOM_MAX)
  c.u = borner(x2 - 0.88 * c.cote, 0, 1 - c.cote)
  c.v = borner((y1 + y2) / 2 - c.cote / 2, 0, 1 - c.cote)
  const vise = doigt(c, bbox)
  c.x += borner(PORTEE - vise.x, 0, GLISSE_MAX)
  c.y += borner(PLUS_BAS - vise.y, 0, 0.3)
  return c
}

/** Rectangle de la page vers la scène. */
export function placer(c: Cadre, [x1, y1, x2, y2]: Bbox) {
  const [X, Y] = [(x: number) => c.x + ((x - c.u) / c.cote - 0.5) * c.l, (y: number) => c.y + (0.5 - (y - c.v) / c.cote) * c.h]
  return { x: (X(x1) + X(x2)) / 2, y: (Y(y1) + Y(y2)) / 2, l: X(x2) - X(x1), h: Y(y1) - Y(y2) }
}

/** L'index vise le bord droit du champ, pour ne pas cacher le texte. Un peu à l'intérieur sur une ligne large, dont la fin est vide. */
export function doigt(c: Cadre, bbox: Bbox) {
  const p = placer(c, bbox)
  return { x: p.x + p.l / 2 - (p.l > 0.4 ? 0.05 : 0), y: p.y }
}

/** Point touché sur la feuille vers la page. */
export const versPage = (c: Cadre, u: number, v: number): [number, number] => [c.u + u * c.cote, c.v + v * c.cote]
