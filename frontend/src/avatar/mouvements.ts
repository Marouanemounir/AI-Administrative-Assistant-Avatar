import type { VRMHumanBoneName } from '@pixiv/three-vrm'
import { Quaternion, Vector3 } from 'three'

/** Ce que joue le corps. Chaque rôle a une ou plusieurs captures : repos1, repos2, parler1… */
export type Role = 'repos' | 'parler' | 'saluer' | 'ecouter'
export interface Mouvement { duree: number; images: number; os: Map<VRMHumanBoneName, Float32Array>; hanches: Float32Array }
export type Mouvements = Map<string, Mouvement>
type Brut = Record<string, { duree: number; images: number; os: Record<string, string>; hanches: string }>

function nombres(base64: string): Float32Array {
  const octets = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0))
  return Float32Array.from(new Int16Array(octets.buffer), (n) => n / 32767)
}

/** Lit le fichier produit par `npm run animations`. */
export function lireMouvements(brut: Brut): Mouvements {
  return new Map(Object.entries(brut).map(([nom, m]) => {
    const os = new Map(Object.entries(m.os).map(([n, v]) => [n as VRMHumanBoneName, nombres(v)]))
    const hanches = nombres(m.hanches)
    if (hanches.length !== m.images * 3 || [...os.values()].some((v) => v.length !== m.images * 4)) throw new Error(`Capture incomplète : ${nom}`)
    return [nom, { duree: m.duree, images: m.images, hanches, os }]
  }))
}

const suivante = new Quaternion()

/** Choisit et fait avancer la capture en cours. Il ne touche pas à l'avatar. */
export class Corps {
  nom = ''
  t = 0
  /** Augmente à chaque changement de capture : l'avatar sait qu'il doit adoucir le passage. */
  numero = 0
  private role: Role | null = null
  private avantOui = 3

  constructor(readonly mouvements: Mouvements, private readonly alea: () => number = Math.random) {}

  private get actuel() { return this.mouvements.get(this.nom)! }

  private lancer(role: Role, debut = 0) {
    const noms = [...this.mouvements.keys()].filter((n) => n.replace(/\d+$/, '') === role)
    const choix = noms.length > 1 ? noms.filter((n) => n !== this.nom) : noms
    const nom = choix[Math.floor(this.alea() * choix.length)]
    if (!nom) return
    if (nom !== this.nom) { this.nom = nom; this.numero++ }
    this.t = debut % this.actuel.duree
  }

  /** `ecoute` : au repos, un petit oui de la tête de temps en temps. */
  avancer(role: Role, ecoute: boolean, dt: number) {
    if (role !== this.role) {
      this.role = role
      this.avantOui = 2 + this.alea() * 2
      return this.lancer(role, dt)
    }
    this.t += dt
    const reste = this.t - this.actuel.duree
    if (reste >= 0) return this.lancer(role, reste)
    if (!ecoute || this.nom.startsWith('ecouter')) return
    this.avantOui -= dt
    if (this.avantOui < 0) { this.avantOui = 5 + this.alea() * 4; this.lancer('ecouter', dt) }
  }

  os() { return this.actuel?.os.keys() ?? [] }

  private place(t: number): [number, number, number] {
    const { duree, images } = this.actuel
    const x = (((t + duree) % duree) / duree) * (images - 1)
    const i = Math.min(Math.floor(x), images - 2)
    return [i, i + 1, x - i]
  }

  /** Rotation d'un os, `avance` secondes plus tard ou plus tôt. Faux si la capture ne le connaît pas. */
  rotation(os: VRMHumanBoneName, q: Quaternion, avance = 0): boolean {
    const v = this.actuel?.os.get(os)
    if (!v) return false
    const [a, b, k] = this.place(this.t + avance)
    q.fromArray(v, a * 4).slerp(suivante.fromArray(v, b * 4), k).normalize()
    return true
  }

  /** Déplacement du bassin, en part de sa hauteur. */
  bassin(p: Vector3): Vector3 {
    const { hanches: h } = this.actuel
    const [a, b, k] = this.place(this.t)
    return p.set(h[a * 3], h[a * 3 + 1], h[a * 3 + 2]).lerp(new Vector3(h[b * 3], h[b * 3 + 1], h[b * 3 + 2]), k)
  }
}
