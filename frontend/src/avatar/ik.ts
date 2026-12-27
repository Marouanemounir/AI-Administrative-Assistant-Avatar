import { Quaternion, Vector3 } from 'three'

export interface Bras { coude: Vector3; main: Vector3; atteint: boolean }

/**
 * Cinématique inverse à deux os. La main touche la cible si elle est à portée,
 * sinon le bras se tend dans sa direction.
 */
export function plierBras(epaule: Vector3, cible: Vector3, haut: number, avant: number, pole: Vector3): Bras {
  const vers = cible.clone().sub(epaule)
  const distance = vers.length()
  const dir = distance > 1e-6 ? vers.divideScalar(distance) : new Vector3(0, -1, 0)
  const max = (haut + avant) * 0.985 // jamais tout à fait raide
  const min = Math.abs(haut - avant) + 0.12 * (haut + avant)
  const d = Math.min(Math.max(distance, min), max)
  const cos = Math.min(1, Math.max(-1, (haut * haut + d * d - avant * avant) / (2 * haut * d)))
  const cote = pole.clone().addScaledVector(dir, -pole.dot(dir))
  if (cote.lengthSq() < 1e-8) cote.set(0, 0, -1).addScaledVector(dir, dir.z)
  cote.normalize()
  const coude = epaule.clone().addScaledVector(dir, haut * cos).addScaledVector(cote, haut * Math.sqrt(1 - cos * cos))
  return { coude, main: epaule.clone().addScaledVector(dir, d), atteint: Math.abs(distance - d) < 1e-4 }
}

/** Rotation locale qui amène l'axe de repos d'un os sur une direction du monde. */
export function orienter(parentMonde: Quaternion, axeRepos: Vector3, directionMonde: Vector3): Quaternion {
  const locale = directionMonde.clone().normalize().applyQuaternion(parentMonde.clone().invert())
  return new Quaternion().setFromUnitVectors(axeRepos.clone().normalize(), locale)
}
