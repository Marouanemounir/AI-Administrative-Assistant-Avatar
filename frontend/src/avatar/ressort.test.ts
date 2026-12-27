import { Quaternion, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { Ressort } from './ressort'

const tour = (a: number, axe = new Vector3(0.2, 1, 0.4).normalize()) => new Quaternion().setFromAxisAngle(axe, a)

describe('ressort', () => {
  it.each([1 / 120, 1 / 30, 1 / 8])('rejoint la cible sans la dépasser, pas de %f s', (dt) => {
    const [q, r, but] = [tour(0), new Ressort(), tour(1.4)]
    let avant = q.angleTo(but)
    for (let t = 0; t < 1.5; t += dt) {
      r.avancer(q, but, 9, dt)
      expect(q.angleTo(but)).toBeLessThanOrEqual(avant + 1e-6)
      avant = q.angleTo(but)
    }
    expect(avant).toBeLessThan(0.01)
  })
  it('donne le même mouvement quelle que soit la cadence', () => {
    const but = tour(1)
    const jouer = (n: number) => { const [q, r] = [tour(0), new Ressort()]; for (let i = 0; i < n; i++) r.avancer(q, but, 8, 0.3 / n); return q }
    expect(jouer(3).angleTo(jouer(60))).toBeLessThan(1e-3)
  })
  it('ne saute pas quand la cible change en route', () => {
    const [q, r] = [tour(0), new Ressort()]
    for (let i = 0; i < 8; i++) r.avancer(q, tour(1.2), 9, 1 / 60)
    const [vitesse, place] = [r.vitesse.clone(), q.clone()]
    r.avancer(q, tour(-1), 9, 1 / 240)
    expect(q.angleTo(place)).toBeLessThan(0.03)
    expect(r.vitesse.distanceTo(vitesse)).toBeLessThan(1.5)
  })
})
