import { describe, expect, it } from 'vitest'
import type { Bbox } from '../contrat'
import { cadrer } from './cadre'
import { Amorti, AVATAR_X, FLOTTEMENT, flotter, vueChamp, VUES } from './camera'

const PAGES = [{ l: 1240, h: 800 }, { l: 1240, h: 1600 }, { l: 1240, h: 1000 }, { l: 700, h: 900 }]
const ZONES: Bbox[] = [[0.05, 0.83, 0.23, 0.9], [0.04, 0.86, 0.5, 0.97], [0.7, 0.1, 0.95, 0.2], [0.05, 0.2, 0.95, 0.32], [0, 0, 1, 1]]

describe('caméra', () => {
  it.each(PAGES.flatMap((p) => ZONES.map((z) => [p, z] as const)))('se rapproche en gardant la feuille et l’avatar %o %o', (p, z) => {
    const c = cadrer(p, z)
    const v = vueChamp(c)
    expect(v.x - v.l / 2).toBeLessThanOrEqual(c.x - c.l / 2)
    expect(v.x + v.l / 2).toBeGreaterThanOrEqual(AVATAR_X + 0.25)
    expect(v.y + v.h / 2).toBeGreaterThanOrEqual(Math.max(1.66, c.y + c.h / 2))
    expect(v.y - v.h / 2).toBeLessThanOrEqual(c.y - c.h / 2)
    expect(v.l).toBeLessThanOrEqual(VUES.dossier.l)
  })

  it('flotte sans jamais dépasser sa limite', () => {
    for (let t = 0; t < 300; t += 0.1) {
      const [a, b] = flotter(t)
      expect(Math.abs(a)).toBeLessThanOrEqual(FLOTTEMENT.cote)
      expect(Math.abs(b)).toBeLessThanOrEqual(FLOTTEMENT.haut)
    }
  })

  it('arrive sans dépasser, à la même place quelle que soit la cadence', () => {
    const jouer = (ips: number) => {
      const a = new Amorti(0)
      let max = 0
      for (let i = 0; i < ips * 3; i++) max = Math.max(max, a.avancer(1, 4, 1 / ips))
      return [a.valeur, max]
    }
    const [lent, rapide] = [jouer(20), jouer(120)]
    expect(lent[0]).toBeCloseTo(rapide[0], 6)
    expect(Math.max(lent[1], rapide[1])).toBeLessThanOrEqual(1)
    expect(rapide[0]).toBeGreaterThan(0.99)
  })

  it('garde sa vitesse quand le but change en route', () => {
    const a = new Amorti(0)
    for (let i = 0; i < 20; i++) a.avancer(1, 4, 1 / 60)
    const [avant, v] = [a.valeur, a.vitesse]
    a.avancer(-1, 4, 1 / 600)
    expect(a.valeur - avant).toBeCloseTo(v / 600, 3)
  })
})
