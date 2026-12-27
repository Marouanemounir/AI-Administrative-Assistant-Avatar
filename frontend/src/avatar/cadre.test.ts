import { describe, expect, it } from 'vitest'
import type { Bbox } from '../contrat'
import { cadrer, doigt, FEUILLE, placer, versPage } from './cadre'

const PAGES = { paysage: { l: 1240, h: 800 }, portrait: { l: 1240, h: 1600 }, liste: { l: 1240, h: 1000 }, photo: { l: 700, h: 900 } }
const ZONES: Bbox[] = [[0.05, 0.83, 0.23, 0.9], [0.04, 0.86, 0.5, 0.97], [0.7, 0.1, 0.95, 0.2], [0.05, 0.2, 0.95, 0.32], [0, 0, 1, 1], [0.05, 0.02, 0.09, 0.04]]

describe('feuille', () => {
  it.each(Object.entries(PAGES))('garde %s entière et dans sa place', (_, p) => {
    const c = cadrer(p, null)
    expect(c.l / c.h).toBeCloseTo(p.l / p.h, 5)
    expect(c.l).toBeLessThanOrEqual(FEUILLE.l + 1e-9)
    expect(c.h).toBeLessThanOrEqual(FEUILLE.h + 1e-9)
    expect(c.x + c.l / 2).toBeCloseTo(FEUILLE.droite, 5)
  })
  it.each(Object.values(PAGES).flatMap((p) => ZONES.map((z) => [p, z] as const)))('montre tout le champ %o %o', (p, z) => {
    const c = cadrer(p, z)
    const r = placer(c, z)
    expect(r.x - r.l / 2).toBeGreaterThanOrEqual(c.x - c.l / 2 - 1e-6)
    expect(r.x + r.l / 2).toBeLessThanOrEqual(c.x + c.l / 2 + 1e-6)
    expect(r.y + r.h / 2).toBeLessThanOrEqual(c.y + c.h / 2 + 1e-6)
    expect(r.y - r.h / 2).toBeGreaterThanOrEqual(c.y - c.h / 2 - 1e-6)
    expect(c.u).toBeGreaterThanOrEqual(0)
    expect(c.u + c.cote).toBeLessThanOrEqual(1 + 1e-9)
    expect(doigt(c, z).x).toBeGreaterThan(-0.201)
    expect(doigt(c, z).y).toBeGreaterThan(0.999)
  })
  it('retrouve le point touché, même agrandi', () => {
    const z: Bbox = [0.05, 0.83, 0.23, 0.9]
    const c = cadrer(PAGES.paysage, z)
    const p = placer(c, z)
    const [x, y] = versPage(c, (p.x - c.x) / c.l + 0.5, 0.5 - (p.y - c.y) / c.h)
    expect(x).toBeCloseTo(0.14, 5)
    expect(y).toBeCloseTo(0.865, 5)
  })
})
