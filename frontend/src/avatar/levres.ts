import type { Bouche, Viseme } from '../contrat'

export const BOUCHES: Bouche[] = ['aa', 'ih', 'ou', 'ee', 'oh']
export type Poids = Record<Bouche, number>

/** Forme de bouche à l'instant t du son. */
export function boucheA(visemes: Viseme[], t: number): Poids {
  const p: Poids = { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 }
  let bas = 0
  let haut = visemes.length
  while (bas < haut) {
    const m = (bas + haut) >> 1
    if (visemes[m].t <= t) bas = m + 1
    else haut = m
  }
  const v = visemes[bas - 1]
  if (v && v.forme !== 'ferme') p[v.forme] = v.force
  return p
}
