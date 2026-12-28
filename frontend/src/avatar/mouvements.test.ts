import { Quaternion, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { Corps, lireMouvements } from './mouvements'
import { Suivi, vitesseEntre } from './ressort'

const axe = new Vector3(0, 0, 1)
const tour = (a: number) => new Quaternion().setFromAxisAngle(axe, a)
const code = (v: number[]) => btoa(String.fromCharCode(...new Uint8Array(Int16Array.from(v, (n) => Math.round(n * 32767)).buffer)))
/** Capture d'une seconde : l'os va de `a` à `b` puis revient. */
const capture = (a: number, b: number) => ({ duree: 1, images: 3, os: { head: code([a, b, a].flatMap((x) => tour(x).toArray())) }, hanches: code([0, 0, 0, 0.1, 0, 0, 0, 0, 0]) })
const M = lireMouvements({ repos1: capture(0, 0.4), repos2: capture(0.2, 0.6), parler1: capture(1, 1.4), ecouter1: capture(0, 0.1) })
const angle = (c: Corps, avance = 0) => { const q = new Quaternion(); c.rotation('head', q, avance); return 2 * Math.atan2(q.z, q.w) }

describe('captures', () => {
  it('lit les rotations et le bassin entre deux images', () => {
    const c = new Corps(M, () => 0)
    c.avancer('repos', false, 0)
    c.avancer('repos', false, 0.25)
    expect(angle(c)).toBeCloseTo(0.2, 3)
    expect(c.bassin(new Vector3()).x).toBeCloseTo(0.05, 3)
  })
  it('refuse une capture où il manque des images', () => {
    const courte = { ...capture(0, 1), os: { head: code(tour(0).toArray()) } }
    expect(() => lireMouvements({ repos1: courte })).toThrow('repos1')
  })
  it('change de capture à la fin, sans rejouer la même', () => {
    const c = new Corps(M, () => 0)
    c.avancer('repos', false, 0)
    const vus = [c.nom]
    for (let i = 0; i < 40; i++) { c.avancer('repos', false, 0.1); if (vus.at(-1) !== c.nom) vus.push(c.nom) }
    expect(vus.slice(0, 3)).toEqual(['repos1', 'repos2', 'repos1'])
  })
  it("fait un petit oui pendant l'écoute, jamais autrement", () => {
    const noms = (ecoute: boolean) => { const c = new Corps(M, () => 0); const s = new Set<string>(); for (let i = 0; i < 80; i++) { c.avancer('repos', ecoute, 0.1); s.add(c.nom) } return s }
    expect(noms(true).has('ecouter1')).toBe(true)
    expect(noms(false).has('ecouter1')).toBe(false)
  })
  it('garde la pose en cours si un rôle n’a pas de capture', () => {
    const c = new Corps(M, () => 0)
    c.avancer('repos', false, 0)
    c.avancer('saluer', false, 0.1)
    expect(c.nom).toBe('repos1')
  })
  it('passe d’une capture à l’autre sans saut de place ni de vitesse', () => {
    const c = new Corps(M, () => 0)
    c.avancer('repos', false, 0)
    const [q, cible, avant, s] = [new Quaternion(), new Quaternion(), new Quaternion(), new Suivi()]
    const dt = 1 / 60
    let [numero, vitesse, pireSaut, pireAcceleration] = [c.numero, new Vector3(), 0, 0]
    c.rotation('head', q)
    for (let i = 0; i < 90; i++) {
      c.avancer(i < 10 ? 'repos' : 'parler', false, dt)
      c.rotation('head', cible)
      if (c.numero !== numero) { const debut = new Quaternion(); c.rotation('head', debut, -dt); s.reprendre(q, vitesse, debut, cible, dt); numero = c.numero }
      avant.copy(q)
      s.suivre(q, cible, 7, dt)
      const v = vitesseEntre(avant, q, dt)
      if (i) { pireSaut = Math.max(pireSaut, avant.angleTo(q)); if (i < 14) pireAcceleration = Math.max(pireAcceleration, v.distanceTo(vitesse)) }
      vitesse = v
    }
    expect(pireSaut).toBeLessThan(0.08) // un passage sec ferait 0,9 radian d'un coup
    expect(pireAcceleration).toBeLessThan(1)
    expect(q.angleTo(cible)).toBeLessThan(0.02)
  })
})
