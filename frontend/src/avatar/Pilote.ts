import type { VRM, VRMHumanBoneName } from '@pixiv/three-vrm'
import { Euler, MathUtils, Object3D, Quaternion, Vector3 } from 'three'
import type { Expression, Geste } from '../contrat'
import { orienter, plierBras } from './ik'
import { BOUCHES, type Poids } from './levres'

type Pose = Partial<Record<VRMHumanBoneName, [number, number, number]>>

const DOIGTS = ['Middle', 'Ring', 'Little'] as const
const PHALANGES = ['Proximal', 'Intermediate', 'Distal'] as const
const VISAGES: Record<Expression, Partial<Record<string, number>>> = {
  neutre: {},
  souriante: { happy: 0.55 },
  preoccupee: { sad: 0.4 },
  interrogative: { surprised: 0.18, relaxed: 0.2 },
}
const EMOTIONS = ['happy', 'sad', 'surprised', 'relaxed']
const PULPE = 0.022
const POLE = new Vector3(-0.25, -1, -0.35)

/** Bras le long du corps, coudes à peine pliés. Angles en radians, squelette normalisé en T. */
const REPOS: Pose = {
  leftUpperArm: [0, 0, -1.25], leftLowerArm: [0, -0.25, -0.1], leftHand: [0, 0, 0],
  rightUpperArm: [0, 0, 1.25], rightLowerArm: [0, 0.25, 0.1], rightHand: [0, 0, 0],
}

/**
 * Superpose quatre couches : vie (souffle, clignements), gestes, pointage, visage.
 * Chaque os rejoint sa cible en douceur, donc les gestes s'enchaînent sans saut.
 */
export class Pilote {
  geste: Geste = 'repos'
  expression: Expression = 'neutre'
  /** Point à désigner, en coordonnées de la scène. */
  cible: Vector3 | null = null
  readonly regard = new Object3D()
  readonly calme: boolean
  private t = 0
  private depuis = 0
  private clin = 2
  private precedent: Geste = 'repos'

  constructor(readonly vrm: VRM, calme = false) {
    this.calme = calme
    if (vrm.lookAt) vrm.lookAt.target = this.regard
    vrm.scene.traverse((o) => { o.frustumCulled = false })
  }

  private os(n: VRMHumanBoneName) { return this.vrm.humanoid.getNormalizedBoneNode(n) }

  private pose(): Pose {
    const p: Pose = { ...REPOS }
    const s = this.calme ? 0 : 1
    const souffle = Math.sin(this.t * 1.7) * 0.012 * s
    p.spine = [souffle, 0, 0]
    p.chest = [souffle, 0, 0]
    p.head = [Math.sin(this.t * 0.6) * 0.015 * s, Math.sin(this.t * 0.43) * 0.03 * s, 0]
    if (this.geste === 'saluer' && this.depuis < 2.4) {
      p.rightUpperArm = [0, 0, 0.75]
      p.rightLowerArm = [0, 0.35, -2.05 + Math.sin(this.depuis * 8) * 0.16 * s]
      p.head = [0.04, 0, 0.07]
    } else if (this.geste === 'expliquer') {
      const m = Math.sin(this.t * 2.1) * 0.08 * s
      p.rightUpperArm = [0, 0.25, 1.12]
      p.rightLowerArm = [-0.35, 1.45 + m, 0]
      p.leftUpperArm = [0, -0.25, -1.12]
      p.leftLowerArm = [-0.35, -1.45 - m, 0]
      p.head = [0, 0, 0.11]
    } else if (this.geste === 'pointer' && this.cible) {
      p.spine = [souffle, -0.12, 0]
      p.chest = [souffle, -0.1, 0]
      p.head = this.regardeChamp() ? [0.1, -0.5, 0] : [0.02, 0.12, 0]
    }
    return p
  }

  /** Il regarde d'abord le champ, puis la personne, puis revient au champ. */
  private regardeChamp() { return this.depuis % 3.4 < 1.9 }

  private vers(n: VRMHumanBoneName, q: Quaternion, k: number) { this.os(n)?.quaternion.slerp(q, k) }

  update(dt: number, bouche: Poids, camera: Vector3) {
    // Images lentes : plusieurs petits pas, sinon les cheveux s'envolent et les gestes prennent du retard
    const pas = Math.max(1, Math.ceil(Math.min(dt, 0.5) * 30))
    for (let i = 0; i < pas; i++) this.avancer(Math.min(dt, 0.5) / pas, bouche, camera)
  }

  private avancer(dt: number, bouche: Poids, camera: Vector3) {
    this.t += dt
    this.depuis += dt
    if (this.geste !== this.precedent) { this.precedent = this.geste; this.depuis = 0 }
    const pointe = this.geste === 'pointer' && this.cible !== null

    const pose = this.pose()
    for (const [n, a] of Object.entries(pose) as [VRMHumanBoneName, [number, number, number]][]) {
      if (pointe && n.startsWith('right')) continue
      this.vers(n, new Quaternion().setFromEuler(new Euler(...a)), 1 - Math.exp(-dt * (n === 'head' ? 6 : 8)))
    }
    if (pointe) this.pointer(this.cible!, 1 - Math.exp(-dt * 9))
    this.doigts(pointe, 1 - Math.exp(-dt * 9))

    this.regard.position.lerp(pointe && this.regardeChamp() ? this.cible! : camera, 1 - Math.exp(-dt * 10))
    this.visage(dt, bouche)
    this.vrm.update(dt)
  }

  recommencer() { this.depuis = 0 }

  private pointer(cible: Vector3, k: number) {
    const [haut, avant, main] = [this.os('rightUpperArm'), this.os('rightLowerArm'), this.os('rightHand')]
    if (!haut?.parent || !avant || !main) return
    haut.updateWorldMatrix(true, false)
    const epaule = haut.getWorldPosition(new Vector3())
    // Le poignet s'arrête avant le champ : le bout de l'index, dans le prolongement, arrive dessus
    const axe = this.poignetVersBout()
    const recul = axe.length()
    const vise = cible.clone().addScaledVector(cible.clone().sub(epaule).normalize(), -recul)
    const b = plierBras(epaule, vise, avant.position.length(), main.position.length(), POLE)
    const parent = haut.parent.getWorldQuaternion(new Quaternion())
    const qHaut = orienter(parent, avant.position, b.coude.clone().sub(epaule))
    const mondeHaut = parent.clone().multiply(qHaut)
    const qAvant = orienter(mondeHaut, main.position, b.main.clone().sub(b.coude))
    const qMain = orienter(mondeHaut.clone().multiply(qAvant), axe, cible.clone().sub(b.main))
    this.vers('rightUpperArm', qHaut, k)
    this.vers('rightLowerArm', qAvant, k)
    this.vers('rightHand', qMain, k)
  }

  /** Du poignet au bout de l'index tendu, dans le repère de la main au repos. */
  private poignetVersBout(): Vector3 {
    const os = (['rightIndexProximal', 'rightIndexIntermediate', 'rightIndexDistal'] as const).map((n) => this.os(n))
    if (os.some((o) => !o)) return new Vector3(-0.16, 0, 0)
    const v = os.reduce((s, o) => s.add(o!.position), new Vector3())
    return v.addScaledVector(os[2]!.position.clone().normalize(), PULPE) // le dernier os n'a pas d'enfant : on ajoute la phalange
  }

  /** Doigts à demi pliés au repos ; seul l'index reste tendu pour désigner. */
  private doigts(pointe: boolean, k: number) {
    const plie = (n: VRMHumanBoneName, z: number) => this.vers(n, new Quaternion().setFromEuler(new Euler(0, 0, z)), k)
    const leve = this.geste === 'saluer' && this.depuis < 2.4
    for (const ph of PHALANGES) {
      for (const d of DOIGTS) {
        plie(`right${d}${ph}`, pointe ? 1.35 : leve ? 0.04 : 0.28)
        plie(`left${d}${ph}`, -0.28)
      }
      plie(`rightIndex${ph}`, pointe ? 0 : leve ? 0.03 : 0.22)
      plie(`leftIndex${ph}`, -0.22)
    }
  }

  private visage(dt: number, bouche: Poids) {
    const e = this.vrm.expressionManager
    if (!e) return
    const glisse = (n: string, v: number, vitesse: number) => e.setValue(n, MathUtils.damp(e.getValue(n) ?? 0, v, vitesse, dt))
    for (const n of BOUCHES) glisse(n, bouche[n], 24)
    for (const n of EMOTIONS) glisse(n, VISAGES[this.expression][n] ?? 0, 5)
    this.clin -= dt
    if (this.clin < -0.16) this.clin = 2 + Math.random() * 3
    e.setValue('blink', this.clin < 0 ? Math.sin((-this.clin / 0.16) * Math.PI) : 0)
  }

  /** Mesures pour les tests : distance entre le bout de l'index et le champ (en mètres), et ouverture de la bouche. */
  mesures() {
    const monde = (n: VRMHumanBoneName) => this.vrm.humanoid.getRawBoneNode(n)?.getWorldPosition(new Vector3()) ?? null
    const [milieu, dernier] = [monde('rightIndexIntermediate'), monde('rightIndexDistal')]
    const bout = milieu && dernier ? dernier.clone().addScaledVector(dernier.clone().sub(milieu).normalize(), PULPE) : null
    return {
      geste: this.geste, distance: this.cible && bout ? bout.distanceTo(this.cible) : null,
      bouche: Object.fromEntries(BOUCHES.map((n) => [n, this.vrm.expressionManager?.getValue(n) ?? 0])),
      epaule: monde('rightUpperArm')?.toArray(), index: bout?.toArray(), tete: monde('head')?.toArray(),
    }
  }
}
