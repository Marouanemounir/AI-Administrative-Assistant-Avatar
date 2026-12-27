import { Quaternion, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { orienter, plierBras } from './ik'
import { boucheA } from './levres'

const E = new Vector3(0.2, 1.3, 0)
const POLE = new Vector3(0, -1, -0.3)

describe('bras', () => {
  it.each([[-0.1, 1.2, 0.15], [0.0, 1.5, 0.1], [-2, 1, 0.1], [0.2, 1.3, 0.01]])('garde la longueur des os vers %f %f %f', (x, y, z) => {
    const c = new Vector3(x, y, z)
    const b = plierBras(E, c, 0.24, 0.22, POLE)
    expect(b.coude.distanceTo(E)).toBeCloseTo(0.24, 5)
    expect(b.main.distanceTo(b.coude)).toBeCloseTo(0.22, 5)
    if (b.atteint) expect(b.main.distanceTo(c)).toBeLessThan(1e-4)
  })
  it('vise la cible quand elle est trop loin', () => {
    const c = new Vector3(-2, 1, 0.1)
    const b = plierBras(E, c, 0.24, 0.22, POLE)
    expect(b.atteint).toBe(false)
    expect(b.main.clone().sub(E).angleTo(c.clone().sub(E))).toBeLessThan(1e-4)
  })
  it('oriente un os quel que soit son parent', () => {
    const parent = new Quaternion().setFromAxisAngle(new Vector3(1, 2, 3).normalize(), 1.1)
    const dir = new Vector3(-1, 0.4, 0.2).normalize()
    const q = orienter(parent, new Vector3(-1, 0, 0), dir)
    expect(new Vector3(-1, 0, 0).applyQuaternion(q).applyQuaternion(parent).distanceTo(dir)).toBeLessThan(1e-6)
  })
})

describe('lèvres', () => {
  const v = [{ t: 0, forme: 'ferme', force: 0 }, { t: 0.1, forme: 'aa', force: 1 }, { t: 0.3, forme: 'ou', force: 0.9 }, { t: 0.5, forme: 'ferme', force: 0 }] as const
  it('suit le temps du son', () => {
    expect(boucheA([...v], 0.05).aa).toBe(0)
    expect(boucheA([...v], 0.1).aa).toBe(1)
    expect(boucheA([...v], 0.4)).toMatchObject({ aa: 0, ou: 0.9 })
  })
  it('ferme la bouche avant, après et sans visème', () => {
    for (const p of [boucheA([...v], -1), boucheA([...v], 9), boucheA([], 1)]) expect(Object.values(p).every((x) => x === 0)).toBe(true)
  })
})
