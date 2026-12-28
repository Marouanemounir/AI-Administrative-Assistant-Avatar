import { Color } from 'three'
import { describe, expect, it } from 'vitest'
import { COMPTOIR, epaisseur, mobilier, mur } from './bureau'
import { FEUILLE } from './cadre'

describe('bureau', () => {
  const g = mobilier()
  const p = g.getAttribute('position')

  it('forme une seule pièce, légère et sans valeur invalide', () => {
    expect(p.count / 3).toBeLessThan(40_000)
    for (const geo of [g, mur(), epaisseur()]) expect(Array.from(geo.getAttribute('position').array).every(Number.isFinite)).toBe(true)
  })

  it('est le même à chaque visite', () => {
    expect(mobilier().getAttribute('position').array).toEqual(p.array)
  })

  it('ne met rien devant la feuille ni dans l’espace des bras', () => {
    // Entre la feuille et la caméra, rien ne dépasse le bas de la feuille, à part quelques papiers posés
    for (let i = 0; i < p.count; i++) {
      if (p.getZ(i) > FEUILLE.z) expect(p.getY(i)).toBeLessThan(COMPTOIR.y + 0.03)
    }
  })

  it('garde le jaune pour le surligneur', () => {
    const c = g.getAttribute('color')
    const t = { h: 0, s: 0, l: 0 }
    for (let i = 0; i < c.count; i += 3) {
      new Color(c.getX(i), c.getY(i), c.getZ(i)).getHSL(t)
      expect(t.h > 0.1 && t.h < 0.18 && t.s > 0.6 && t.l > 0.3).toBe(false)
    }
  })
})
