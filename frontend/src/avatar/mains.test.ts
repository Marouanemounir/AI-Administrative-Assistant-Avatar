import { Euler, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { doigtsDe, type Main } from './mains'

const MAINS: Main[] = ['detendue', 'ouverte', 'index']
const angles = (cote: 'left' | 'right', main: Main) => new Map(doigtsDe(cote, main).map(([n, a]) => [n.replace(cote, ''), a]))

describe('mains', () => {
  it.each(MAINS)('%s : les deux mains sont symétriques et complètes', (main) => {
    const [g, d] = [angles('left', main), angles('right', main)]
    expect(g.size).toBe(15)
    for (const [n, [x, y, z]] of g) {
      const [a, b, c] = d.get(n)!
      expect([a, b + y, c + z]).toEqual([x, 0, 0])
    }
  })
  it.each(MAINS)('%s : le pouce quitte ses 45° et se rapproche des doigts', (main) => {
    // Pouce gauche au repos du squelette : à mi-chemin entre l'avant et le bout des doigts (+x)
    const libre = new Vector3(1, 0, 1).normalize()
    const plie = libre.clone().applyEuler(new Euler(...angles('left', main).get('ThumbMetacarpal')!))
    expect(plie.x).toBeGreaterThan(libre.x)
    expect(plie.y).toBeLessThan(-0.1)
  })
  it("tend l'index et ferme les autres doigts pour désigner", () => {
    const m = angles('right', 'index')
    expect(m.get('IndexProximal')![2]).toBeCloseTo(0)
    expect(m.get('MiddleProximal')![2]).toBeGreaterThan(1)
  })
})
