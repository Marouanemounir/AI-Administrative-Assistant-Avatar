import type { VRM } from '@pixiv/three-vrm'
import { MeshPhysicalMaterial, MeshStandardMaterial, type Material, type Mesh } from 'three'

type Matiere = 'peau' | 'yeux' | 'cheveux' | 'tissu'

/** D'après les noms donnés par l'outil qui a créé l'avatar. Une matière inconnue reste comme elle est. */
export function matiereDe(nom: string): Matiere | null {
  if (/body|skin|bord libre/i.test(nom)) return 'peau'
  if (/iris|eye/i.test(nom)) return 'yeux'
  if (/hair/i.test(nom)) return 'cheveux'
  if (/look|cloth|outfit/i.test(nom)) return 'tissu'
  return null
}

/** Même matière, avec les réglages « physiques » en plus : vernis de l'œil, duvet de la peau et de la laine. */
function enrichir(m: MeshStandardMaterial): MeshPhysicalMaterial {
  const p = new MeshPhysicalMaterial()
  MeshStandardMaterial.prototype.copy.call(p, m)
  p.defines = { STANDARD: '', PHYSICAL: '' }
  return p
}

/** Couleurs et textures ne changent jamais : le visage doit rester celui de la personne. */
export function regler(m: MeshStandardMaterial): MeshStandardMaterial {
  const matiere = matiereDe(m.name)
  if (!matiere) return m
  const p = enrichir(m)
  if (matiere === 'cheveux') {
    // Les mèches sont des plans : un reflet net y dessinerait des cheveux gris
    p.metalness = 0
    p.roughness = 0.75
    p.specularIntensity = 0.35
    // Mèches un peu plus pleines, sinon la peau scintille à la racine
    if (p.alphaTest > 0) p.alphaTest = 0.22
  } else if (matiere === 'yeux') {
    // Un point de lumière net sur la cornée. Plus fort, le reflet de la fenêtre blanchirait la pupille
    p.roughness = 0.6
    p.specularIntensity = 0.25
    p.clearcoat = 0.2
    p.clearcoatRoughness = 0.04
  } else if (matiere === 'peau') {
    p.sheen = 0.12
    p.sheenColor.set('#ffb59a')
    p.sheenRoughness = 0.5
  } else {
    p.sheen = 0.4
    p.sheenColor.set('#aebcc6')
    p.sheenRoughness = 0.42
  }
  return p
}

/** Prépare l'avatar à la lumière : matières et ombres. Un personnage dessiné garde ses couleurs plates, il projette seulement son ombre. */
export function habiller(vrm: VRM) {
  const faits = new Map<Material, Material>()
  const faire = (m: Material) => {
    if (!(m instanceof MeshStandardMaterial)) return m
    if (!faits.has(m)) faits.set(m, regler(m))
    return faits.get(m)!
  }
  vrm.scene.traverse((o) => {
    const mesh = o as Mesh
    if (!mesh.isMesh) return
    const liste = [mesh.material].flat()
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(faire) : faire(mesh.material)
    // Les mèches transparentes feraient une ombre pleine. Les yeux, trop petits, prendraient une ombre sale.
    mesh.castShadow = liste.every((m) => !m.transparent)
    mesh.receiveShadow = liste.every((m) => m instanceof MeshStandardMaterial && matiereDe(m.name) !== 'yeux')
  })
}
