import { describe, expect, it } from 'vitest'
import { Detecteur, versWav } from './parole'

const TAUX = 48000
const N = 1024
let graine = 1
const hasard = () => { graine = (graine * 16807) % 2147483647; return (graine / 2147483647) * 2 - 1 }
/** Son de `s` secondes : une note qui monte et descend quatre fois par seconde, comme des syllabes, plus un bruit de fond. */
const son = (s: number, force: number, bruit = 0.001) => Array.from({ length: Math.round((s * TAUX) / N) }, (_, k) =>
  Float32Array.from({ length: N }, (_, i) => force * (1 + 0.8 * Math.sin(((k * N + i) / TAUX) * 8 * Math.PI)) * Math.sin((k * N + i) * 0.03) + bruit * hasard()))
const ecouter = (d: Detecteur, ...parties: Float32Array[][]) => parties.flat().map((t) => d.pousser(t)).filter((x) => x !== null)

describe('détecteur de parole', () => {
  it('rend une phrase quand la personne se tait, avec un peu de son avant', () => {
    const r = ecouter(new Detecteur(TAUX), son(1, 0), son(1.5, 0.2), son(1.5, 0))
    expect(r).toHaveLength(1)
    expect(r[0].length / TAUX).toBeGreaterThan(1.8)
    expect(r[0].length / TAUX).toBeLessThan(2.4)
  })
  it('ne coupe pas la phrase sur une hésitation', () => {
    expect(ecouter(new Detecteur(TAUX), son(1, 0), son(0.6, 0.2), son(0.8, 0), son(0.6, 0.2), son(1.5, 0))).toHaveLength(1)
  })
  it('ignore le silence, un clic et une voix lointaine', () => {
    for (const s of [son(5, 0), [...son(1, 0), ...son(0.1, 0.4), ...son(2, 0)], son(5, 0.006)]) expect(ecouter(new Detecteur(TAUX), s)).toHaveLength(0)
  })
  it('entend une voix au-dessus d’un ventilateur, sans prendre le ventilateur pour une voix', () => {
    expect(ecouter(new Detecteur(TAUX), son(6, 0, 0.03))).toHaveLength(0)
    expect(ecouter(new Detecteur(TAUX), son(2, 0, 0.03), son(1.2, 0.25, 0.03), son(2, 0, 0.03))).toHaveLength(1)
  })
  it('ne prend pas pour une voix un souffle qui démarre d’un coup', () => {
    for (const force of [0.02, 0.1, 0.4]) expect(ecouter(new Detecteur(TAUX), son(2, 0), son(4, 0, force), son(2, 0))).toHaveLength(0)
  })
  it('s’arrête à vingt secondes, et sépare deux phrases', () => {
    const long = son(1, 0.2).concat(son(0.2, 0))
    const r = ecouter(new Detecteur(TAUX), son(1, 0), ...Array.from({ length: 18 }, () => long))
    expect(r[0].length / TAUX).toBeLessThanOrEqual(20.1)
    expect(ecouter(new Detecteur(TAUX), son(1, 0), son(1, 0.2), son(1.5, 0), son(1, 0.2), son(1.5, 0))).toHaveLength(2)
  })
  it('oublie une phrase commencée', () => {
    const d = new Detecteur(TAUX)
    ecouter(d, son(1, 0), son(1, 0.2))
    expect(d.entend).toBe(true)
    d.oublier()
    expect(ecouter(d, son(2, 0))).toHaveLength(0)
  })
})

describe('wav', () => {
  it.each([48000, 44100, 16000])('écrit du 16 kHz depuis %i Hz', async (taux) => {
    const b = versWav(new Float32Array(taux).fill(0.5), taux)
    const v = new DataView(await b.arrayBuffer())
    expect(String.fromCharCode(...[0, 1, 2, 3, 8, 9, 10, 11].map((i) => v.getUint8(i)))).toBe('RIFFWAVE')
    expect(v.getUint32(24, true)).toBe(16000)
    expect(v.getUint32(40, true)).toBeGreaterThan(31990)
    expect(v.getInt16(1000, true)).toBeCloseTo(16383, -1)
  })
})
