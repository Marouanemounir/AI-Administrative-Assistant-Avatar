import { Color, MeshPhysicalMaterial, MeshStandardMaterial, Texture } from 'three'
import { describe, expect, it } from 'vitest'
import { matiereDe, regler } from './matieres'

const matiere = (name: string) => Object.assign(new MeshStandardMaterial({ map: new Texture(), color: '#abcdef', alphaTest: 0.5 }), { name })

describe('matières de l’avatar', () => {
  it('reconnaît la peau, les yeux, les cheveux et le tissu', () => {
    expect(['avaturn_body_material', 'Iris_Left', 'avaturn_hair_0_material', 'avaturn_look_0_material', 'Langue'].map(matiereDe)).toEqual(['peau', 'yeux', 'cheveux', 'tissu', null])
  })
  it('garde toujours la couleur et la texture : le visage ne change pas', () => {
    for (const nom of ['avaturn_body_material', 'Iris_Left', 'avaturn_hair_0_material', 'avaturn_look_0_material']) {
      const m = matiere(nom)
      const r = regler(m)
      expect(r).toBeInstanceOf(MeshPhysicalMaterial)
      expect(r.map).toBe(m.map)
      expect(r.color.equals(new Color('#abcdef'))).toBe(true)
    }
  })
  it('laisse une matière inconnue comme elle est', () => {
    const m = matiere('Langue')
    expect(regler(m)).toBe(m)
  })
})
