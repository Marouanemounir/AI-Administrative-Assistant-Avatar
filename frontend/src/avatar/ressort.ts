import { Quaternion, Vector3 } from 'three'

const ecart = new Quaternion()
const e = new Vector3()
const c = new Vector3()

/** Rotation la plus courte, en axe multiplié par angle. */
function vecteur(q: Quaternion, v: Vector3) {
  const s = q.w < 0 ? -1 : 1
  v.set(q.x * s, q.y * s, q.z * s)
  const sin = v.length()
  return sin < 1e-7 ? v.multiplyScalar(2) : v.multiplyScalar((2 * Math.atan2(sin, Math.abs(q.w))) / sin)
}

/**
 * Ressort sans rebond pour une rotation. Il garde sa vitesse quand la cible change :
 * un geste interrompu repart de là où il est, sans à-coup. Le calcul est exact, donc stable même à 10 images par seconde.
 */
export class Ressort {
  readonly vitesse = new Vector3()

  avancer(q: Quaternion, cible: Quaternion, raideur: number, dt: number) {
    vecteur(ecart.copy(q).multiply(cible.clone().invert()), e)
    c.copy(this.vitesse).addScaledVector(e, raideur)
    const f = Math.exp(-raideur * dt)
    e.addScaledVector(c, dt).multiplyScalar(f)
    this.vitesse.copy(c).multiplyScalar(f).addScaledVector(e, -raideur)
    const angle = e.length()
    q.copy(cible)
    if (angle > 1e-7) q.premultiply(ecart.setFromAxisAngle(e.divideScalar(angle), angle))
  }
}
