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

const IMMOBILE = new Quaternion()
const inverse = new Quaternion()

/** Vitesse de rotation entre deux poses séparées de `dt` secondes. */
export function vitesseEntre(avant: Quaternion, apres: Quaternion, dt: number, v = new Vector3()) {
  vecteur(ecart.copy(apres).multiply(inverse.copy(avant).invert()), v)
  return v.divideScalar(dt)
}

/**
 * Suit une capture à la lettre. Au changement de capture, l'écart avec la pose affichée
 * s'efface avec le même ressort, vitesse comprise : pas de saut et pas de temps d'arrêt.
 */
export class Suivi {
  private readonly decalage = new Quaternion()
  private readonly ressort = new Ressort()

  /** `q` et `vitesse` : pose affichée à l'image d'avant. `avant` et `cible` : la nouvelle capture à l'image d'avant et maintenant. */
  reprendre(q: Quaternion, vitesse: Vector3, avant: Quaternion, cible: Quaternion, dt: number) {
    this.decalage.copy(q).multiply(inverse.copy(avant).invert())
    this.ressort.vitesse.copy(vitesse).sub(vitesseEntre(avant, cible, dt))
  }
  suivre(q: Quaternion, cible: Quaternion, raideur: number, dt: number) {
    this.ressort.avancer(this.decalage, IMMOBILE, raideur, dt)
    q.copy(this.decalage).multiply(cible)
  }
}
