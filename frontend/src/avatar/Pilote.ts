import type { VRM, VRMHumanBoneName } from '@pixiv/three-vrm'
import { Euler, MathUtils, Object3D, Quaternion, Vector3 } from 'three'
import type { Expression, Geste } from '../contrat'
import { orienter, plierBras } from './ik'
import { BOUCHES, type Poids } from './levres'
import { doigtsDe, type Main } from './mains'
import { Corps, type Mouvements, type Role } from './mouvements'
import { Ressort, Suivi, vitesseEntre } from './ressort'

/** Ce que fait l'avatar quand il ne parle pas. Décidé dans la page, hors du contrat avec le serveur. */
export type Attitude = 'ecoute' | 'pense' | null

type Pose = Partial<Record<VRMHumanBoneName, [number, number, number]>>

const VISAGES: Record<Expression, Partial<Record<string, number>>> = {
  neutre: {},
  souriante: { happy: 0.55 },
  preoccupee: { sad: 0.4 },
  interrogative: { surprised: 0.18, relaxed: 0.2 },
}
const ECOUTE = { relaxed: 0.3, happy: 0.12 }
/** Visage réaliste : ses mouvements sont fins, il faut les doser plus fort et y ajouter joues et sourcils. */
const REALISTE: Record<Expression, Partial<Record<string, number>>> = {
  neutre: { happy: 0.3 },
  souriante: { happy: 0.95, cheekRaiseLeft: 0.4, cheekRaiseRight: 0.4 },
  preoccupee: { sad: 0.8, browKnit: 0.25 },
  interrogative: { surprised: 0.55, browUpLeft: 0.4, happy: 0.25 },
}
const ECOUTE_REALISTE = { happy: 0.55, browUpLeft: 0.2, browUpRight: 0.2 }
const EMOTIONS = ['happy', 'sad', 'surprised', 'relaxed', 'browUpLeft', 'browUpRight', 'browKnit', 'cheekRaiseLeft', 'cheekRaiseRight']
const PULPE = 0.022
/** Rotation du poignet qui montre la paume : vers le haut pour expliquer, vers la personne pour saluer. */
const PAUME = -1.15
const [DEBUT, CALCUL] = [-2, -1]
const POLE = new Vector3(-0.25, -1, -0.35)

/** Bras le long du corps, coudes à peine pliés. Angles en radians, squelette normalisé en T. */
const REPOS: Pose = {
  leftUpperArm: [0, 0, -1.25], leftLowerArm: [0, -0.25, -0.1], leftHand: [0, 0, 0],
  rightUpperArm: [0, 0, 1.25], rightLowerArm: [0, 0.25, 0.1], rightHand: [0, 0, 0],
}

/** Os que le pointage prend à la capture : bassin posé, buste tourné vers la feuille, bras droit qui vise. */
const VISE = /^(hips|spine|chest|upperChest|neck|head|right(?!.*(Leg|Foot|Toes)).*)$/
const SALUT = 2.1

/** Un os : son ressort pour les poses calculées, son suivi pour les captures, et sa vitesse affichée. */
interface Os { ressort: Ressort; suivi: Suivi; avant: Quaternion; vitesse: Vector3; capture: number }

/**
 * Superpose quatre couches : corps (captures Mixamo, ou poses calculées si elles manquent), pointage, regard, visage.
 * Un geste s'enchaîne ou s'interrompt sans saut : chaque os part de sa place et de sa vitesse du moment.
 */
export class Pilote {
  geste: Geste = 'repos'
  expression: Expression = 'neutre'
  attitude: Attitude = null
  /** Point à désigner, en coordonnées de la scène. */
  cible: Vector3 | null = null
  readonly regard = new Object3D()
  readonly calme: boolean
  private t = 0
  private depuis = 0
  private clin = 2
  private precedent: Geste = 'repos'
  private readonly etats = new Map<VRMHumanBoneName, Os>()
  private corps: Corps | null = null
  /** Part de l'attitude de réflexion dans la pose de la tête, de 0 à 1. */
  private reflexion = 0
  private readonly bassin = { ecart: new Vector3(), depuis: 9, numero: DEBUT }
  /** Force de la voix, lissée : la tête et les mains l'accompagnent. */
  private elan = 0
  private ailleurs = new Vector3()
  private prochain = 1
  /** Épaules larges : les bras se rapprochent du corps, sinon les mains s’écartent trop du costume. */
  private readonly serre: number
  private readonly realiste: boolean

  constructor(readonly vrm: VRM, calme = false) {
    this.calme = calme
    if (vrm.lookAt) vrm.lookAt.target = this.regard
    vrm.scene.traverse((o) => { o.frustumCulled = false })
    vrm.scene.updateMatrixWorld(true)
    const [g, d] = (['leftUpperArm', 'rightUpperArm'] as const).map((n) => this.os(n)?.getWorldPosition(new Vector3()))
    this.serre = g && d && g.distanceTo(d) > 0.28 ? 0.1 : 0
    this.realiste = !!vrm.expressionManager?.getExpression('browUpLeft')
  }

  /** Les os gardent leur longueur d'origine : la scène, elle, est mise à l'échelle. */
  private get echelle() { return this.vrm.scene.scale.x }

  private os(n: VRMHumanBoneName) { return this.vrm.humanoid.getNormalizedBoneNode(n) }

  private pose(): Pose {
    const p: Pose = { ...REPOS }
    const r = this.serre
    p.leftUpperArm = [0, 0, -1.25 - r]
    p.rightUpperArm = [0, 0, 1.25 + r]
    const s = this.calme ? 0 : 1
    const souffle = Math.sin(this.t * 1.7) * 0.012 * s
    // Le poids passe lentement d'une jambe à l'autre, le dos compense
    const appui = Math.sin(this.t * 0.37) * 0.018 * s
    p.hips = [0, appui * 0.8, appui]
    p.spine = [souffle, 0, -appui * 0.7]
    p.chest = [souffle, 0, -appui * 0.5]
    p.leftShoulder = [0, 0, souffle * 1.5]
    p.rightShoulder = [0, 0, -souffle * 1.5]
    const accent = this.elan * 0.075 * s
    p.head = [Math.sin(this.t * 0.6) * 0.015 * s + accent, Math.sin(this.t * 0.43) * 0.03 * s, 0]
    if (this.geste === 'saluer' && this.depuis < 2.4) {
      p.rightUpperArm = [0, 0, 0.75]
      p.rightLowerArm = [0, 0.35, -2.05 + Math.sin(this.depuis * 8) * 0.16 * s]
      p.rightHand = [PAUME, 0, 0]
      p.head = [0.04 + accent, 0, 0.07]
    } else if (this.geste === 'expliquer') {
      // Les mains s'ouvrent l'une après l'autre, plus largement quand la voix monte
      const [m, n] = [Math.sin(this.t * 1.9) * 0.1 * s, Math.sin(this.t * 1.3 + 1.2) * 0.1 * s]
      const ouvre = this.elan * 0.16 * s
      p.rightUpperArm = [0, 0.25, 1.12 + r - ouvre * 0.4]
      p.rightLowerArm = [-0.35, 1.45 + r * 2 + m - ouvre, 0]
      p.leftUpperArm = [0, -0.25, -1.12 - r + ouvre * 0.4]
      p.leftLowerArm = [-0.35, -1.45 - r * 2 - n + ouvre, 0]
      // Paumes tournées vers le haut : le geste de quelqu'un qui explique
      p.rightHand = [PAUME, 0, 0]
      p.leftHand = [PAUME, 0, 0]
      p.head = [accent, Math.sin(this.t * 0.7) * 0.05 * s, 0.06 + Math.sin(this.t * 0.9) * 0.05 * s]
    } else if (this.geste === 'pointer' && this.cible) {
      p.spine = [souffle, -0.12, 0]
      p.chest = [souffle, -0.1, 0]
      p.head = this.regardeChamp() ? [0.1 + accent, -0.5, 0] : [0.02 + accent, 0.12, 0]
    } else if (this.attitude === 'ecoute') {
      // Un peu penché vers la personne, avec un petit oui de temps en temps
      const oui = Math.max(0, Math.sin(this.t * 1.15)) ** 14 * 0.11 * s
      p.spine = [0.035 + souffle, 0, -appui * 0.7]
      p.chest = [0.03 + souffle, 0, -appui * 0.5]
      p.head = [0.03 + oui, 0.03, 0.1]
    } else if (this.attitude === 'pense') {
      p.head = [-0.07, 0.2 + Math.sin(this.t * 0.8) * 0.03 * s, -0.06]
    }
    return p
  }

  /** Il regarde d'abord le champ, puis la personne, puis revient au champ. */
  private regardeChamp() { return this.depuis % 3.4 < 1.9 }

  private vers(n: VRMHumanBoneName, q: Quaternion, raideur: number, dt: number) {
    const os = this.os(n)
    if (!os) return
    const e = this.etat(n, os)
    if (e.capture !== CALCUL) { e.capture = CALCUL; e.ressort.vitesse.copy(e.vitesse) }
    e.ressort.avancer(os.quaternion, q, raideur, dt)
    this.noter(e, os, dt)
  }

  private etat(n: VRMHumanBoneName, os: Object3D): Os {
    let e = this.etats.get(n)
    if (!e) this.etats.set(n, e = { ressort: new Ressort(), suivi: new Suivi(), avant: os.quaternion.clone(), vitesse: new Vector3(), capture: DEBUT })
    return e
  }

  private noter(e: Os, os: Object3D, dt: number) {
    vitesseEntre(e.avant, os.quaternion, dt, e.vitesse)
    e.avant.copy(os.quaternion)
  }

  /** Sans captures, ou si le système demande moins d'animations, les poses calculées restent. */
  charger(m: Mouvements) { if (!this.calme && m.size) this.corps = new Corps(m) }

  private role(): Role {
    if (this.geste === 'saluer') return this.depuis < SALUT ? 'saluer' : this.elan > 0.02 ? 'parler' : 'repos'
    if (this.geste === 'expliquer') return 'parler'
    return 'repos'
  }

  /** Joue la capture sur tous les os que le pointage ne prend pas. */
  private capturer(corps: Corps, pointe: boolean, dt: number) {
    corps.avancer(this.role(), this.geste === 'repos' && this.attitude === 'ecoute', dt)
    // Il réfléchit sans geste : la tête tourne à peine et se lève un peu, les yeux font le reste
    this.reflexion = MathUtils.damp(this.reflexion, this.geste === 'repos' && this.attitude === 'pense' ? 1 : 0, 5, dt)
    const tete = new Quaternion().setFromEuler(new Euler(-0.05 * this.reflexion, 0.13 * this.reflexion, 0))
    const serre = new Quaternion().setFromEuler(new Euler(0, 0, -this.serre))
    const [q, avant] = [new Quaternion(), new Quaternion()]
    for (const n of corps.os()) {
      const os = this.os(n)
      if (!os || (pointe && VISE.test(n)) || !corps.rotation(n, q)) continue
      const retouche = n === 'head' ? tete : n === 'leftUpperArm' ? serre : n === 'rightUpperArm' ? serre.clone().invert() : null
      if (retouche) q.premultiply(retouche)
      const e = this.etat(n, os)
      if (e.capture !== corps.numero) {
        corps.rotation(n, avant, -dt)
        if (retouche) avant.premultiply(retouche)
        if (e.capture !== DEBUT) e.suivi.reprendre(os.quaternion, e.vitesse, avant, q, dt)
        e.capture = corps.numero
      }
      e.suivi.suivre(os.quaternion, q, 7, dt)
      this.noter(e, os, dt)
    }
    const h = this.os('hips')
    const repos = this.vrm.humanoid.normalizedRestPose.hips?.position
    if (!h || !repos) return
    const b = this.bassin
    const place = new Vector3(...repos)
    if (!pointe) place.add(corps.bassin(new Vector3()).multiplyScalar(repos[1]))
    const numero = pointe ? CALCUL : corps.numero
    if (b.numero !== numero) { if (b.numero !== DEBUT) b.ecart.copy(h.position).sub(place); b.numero = numero; b.depuis = 0 }
    b.depuis += dt
    h.position.copy(place).addScaledVector(b.ecart, (1 + 6 * b.depuis) * Math.exp(-6 * b.depuis))
  }

  update(dt: number, bouche: Poids, camera: Vector3) {
    if (dt <= 0) return
    // Images lentes : plusieurs petits pas, sinon les cheveux s'envolent et les gestes prennent du retard
    const pas = Math.max(1, Math.ceil(Math.min(dt, 0.5) * 30))
    for (let i = 0; i < pas; i++) this.avancer(Math.min(dt, 0.5) / pas, bouche, camera)
  }

  private avancer(dt: number, bouche: Poids, camera: Vector3) {
    this.t += dt
    this.depuis += dt
    if (this.geste !== this.precedent) { this.precedent = this.geste; this.depuis = 0 }
    this.elan = MathUtils.damp(this.elan, Math.max(...Object.values(bouche)), 7, dt)
    const pointe = this.geste === 'pointer' && this.cible !== null

    if (this.corps) this.capturer(this.corps, pointe, dt)
    const pose = this.pose()
    for (const [n, a] of Object.entries(pose) as [VRMHumanBoneName, [number, number, number]][]) {
      if (pointe && n.startsWith('right')) continue
      if (this.corps && !(pointe && VISE.test(n))) continue
      this.vers(n, new Quaternion().setFromEuler(new Euler(...a)), n === 'head' ? 9 : 11, dt)
    }
    if (pointe) this.pointer(this.cible!, dt)
    this.doigts(pointe, dt)

    this.regarder(dt, pointe && this.regardeChamp() ? this.cible! : camera, pointe)
    this.visage(dt, bouche)
    this.vrm.update(dt)
  }

  recommencer() { this.depuis = 0 }

  /** Les yeux ne fixent jamais tout à fait : petits sauts réguliers, et un regard en l'air pour réfléchir. */
  private regarder(dt: number, but: Vector3, pointe: boolean) {
    this.prochain -= dt
    if (this.prochain < 0) {
      this.prochain = 0.8 + Math.random() * 2
      const a = this.calme || pointe ? 0 : 0.14
      this.ailleurs.set((Math.random() - 0.5) * a, (Math.random() - 0.5) * a, 0)
    }
    const vise = but.clone().add(this.ailleurs)
    if (!pointe && this.attitude === 'pense') vise.add(new Vector3(0.9, 0.75, 0))
    this.regard.position.lerp(vise, 1 - Math.exp(-dt * 14))
  }

  private pointer(cible: Vector3, dt: number) {
    const [haut, avant, main] = [this.os('rightUpperArm'), this.os('rightLowerArm'), this.os('rightHand')]
    if (!haut?.parent || !avant || !main) return
    haut.updateWorldMatrix(true, false)
    const epaule = haut.getWorldPosition(new Vector3())
    // Le poignet s'arrête avant le champ : le bout de l'index, dans le prolongement, arrive dessus
    const axe = this.poignetVersBout()
    const k = this.echelle
    const recul = axe.length() * k
    const vise = cible.clone().addScaledVector(cible.clone().sub(epaule).normalize(), -recul)
    const b = plierBras(epaule, vise, avant.position.length() * k, main.position.length() * k, POLE)
    const parent = haut.parent.getWorldQuaternion(new Quaternion())
    const qHaut = orienter(parent, avant.position, b.coude.clone().sub(epaule))
    const mondeHaut = parent.clone().multiply(qHaut)
    const qAvant = orienter(mondeHaut, main.position, b.main.clone().sub(b.coude))
    const qMain = orienter(mondeHaut.clone().multiply(qAvant), axe, cible.clone().sub(b.main))
    this.vers('rightUpperArm', qHaut, 11, dt)
    this.vers('rightLowerArm', qAvant, 12, dt)
    this.vers('rightHand', qMain, 13, dt)
  }

  /** Du poignet au bout de l'index tendu, dans le repère de la main au repos. */
  private poignetVersBout(): Vector3 {
    const os = (['rightIndexProximal', 'rightIndexIntermediate', 'rightIndexDistal'] as const).map((n) => this.os(n))
    if (os.some((o) => !o)) return new Vector3(-0.16, 0, 0)
    const v = os.reduce((s, o) => s.add(o!.position), new Vector3())
    return v.addScaledVector(os[2]!.position.clone().normalize(), PULPE) // le dernier os n'a pas d'enfant : on ajoute la phalange
  }

  private doigts(pointe: boolean, dt: number) {
    const explique = this.geste === 'expliquer'
    const salue = this.geste === 'saluer' && this.depuis < 2.4
    const mains: ['left' | 'right', Main][] = [['left', explique ? 'ouverte' : 'detendue'], ['right', pointe ? 'index' : explique || salue ? 'ouverte' : 'detendue']]
    for (const [cote, main] of mains) {
      if (this.corps && !(pointe && cote === 'right')) continue
      for (const [n, a] of doigtsDe(cote, main)) this.vers(n, new Quaternion().setFromEuler(new Euler(...a)), 13, dt)
    }
  }

  private visage(dt: number, bouche: Poids) {
    const e = this.vrm.expressionManager
    if (!e) return
    const glisse = (n: string, v: number, vitesse: number) => e.setValue(n, MathUtils.damp(e.getValue(n) ?? 0, v, vitesse, dt))
    for (const n of BOUCHES) glisse(n, bouche[n], 24)
    const ecoute = this.geste === 'repos' && this.attitude === 'ecoute'
    const visage: Partial<Record<string, number>> = this.realiste ? (ecoute ? ECOUTE_REALISTE : REALISTE[this.expression]) : ecoute ? ECOUTE : VISAGES[this.expression]
    for (const n of EMOTIONS) glisse(n, visage[n] ?? 0, 5)
    this.clin -= dt
    if (this.clin < -0.16) this.clin = Math.random() < 0.18 ? 0.12 : 2 + Math.random() * 3 // parfois deux clignements de suite
    e.setValue('blink', this.clin < 0 ? Math.sin((-this.clin / 0.16) * Math.PI) : 0)
  }

  /** Mesures pour les tests : distance entre le bout de l'index et le champ (en mètres), et ouverture de la bouche. */
  mesures() {
    const monde = (n: VRMHumanBoneName) => this.vrm.humanoid.getRawBoneNode(n)?.getWorldPosition(new Vector3()) ?? null
    const [milieu, dernier] = [monde('rightIndexIntermediate'), monde('rightIndexDistal')]
    const bout = milieu && dernier ? dernier.clone().addScaledVector(dernier.clone().sub(milieu).normalize(), PULPE * this.echelle) : null
    return {
      geste: this.geste, distance: this.cible && bout ? bout.distanceTo(this.cible) : null,
      bouche: Object.fromEntries(BOUCHES.map((n) => [n, this.vrm.expressionManager?.getValue(n) ?? 0])),
      epaule: monde('rightUpperArm')?.toArray(), index: bout?.toArray(), tete: monde('head')?.toArray(),
    }
  }
}
