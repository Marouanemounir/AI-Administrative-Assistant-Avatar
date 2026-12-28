// Convertit les fichiers Mixamo de `animations/` en un seul fichier lisible par l'avatar.
// Usage : npm run animations
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { Quaternion, Vector3 } from 'three'
import { FBXLoader } from 'three/addons/loaders/FBXLoader.js'

const DOSSIER = new URL('../../animations/', import.meta.url)
const SORTIE = new URL('../public/avatar/mouvements.json', import.meta.url)

/**
 * Nom dans l'application : le début, sans le chiffre, est le rôle joué.
 * Les gestes restent sobres : `ampleur` les réduit autour d'une pose, celle du repos (bras le long du corps)
 * ou la pose moyenne de la capture elle-même. `lenteur` allonge la durée,
 * `auRepos` laisse un côté le long du corps.
 */
const CAPTURES = {
  repos1: { fichier: 'Breathing Idle', ampleur: 0.55, autour: 'elle-même' },
  repos2: { fichier: 'Weight Shift', ampleur: 0.6, autour: 'elle-même' },
  parler1: { fichier: 'Talking (1)', ampleur: 0.52, autour: 'repos' },
  parler2: { fichier: 'Talking (2)', ampleur: 0.95, autour: 'repos' },
  parler3: { fichier: 'Talking (3)', ampleur: 0.62, autour: 'repos' },
  saluer1: { fichier: 'Waving', ampleur: 0.5, autour: 'elle-même', lenteur: 1.5, auRepos: 'left' },
  ecouter1: { fichier: 'Hard Head Nod', ampleur: 0.8, autour: 'repos' },
}

const OS = { Hips: 'hips', Spine: 'spine', Spine1: 'chest', Spine2: 'upperChest', Neck: 'neck', Head: 'head' }
for (const [c, cote] of [['Left', 'left'], ['Right', 'right']]) {
  Object.assign(OS, {
    [`${c}Shoulder`]: `${cote}Shoulder`, [`${c}Arm`]: `${cote}UpperArm`, [`${c}ForeArm`]: `${cote}LowerArm`, [`${c}Hand`]: `${cote}Hand`,
    [`${c}UpLeg`]: `${cote}UpperLeg`, [`${c}Leg`]: `${cote}LowerLeg`, [`${c}Foot`]: `${cote}Foot`, [`${c}ToeBase`]: `${cote}Toes`,
  })
  for (const [d, doigt] of [['Index', 'Index'], ['Middle', 'Middle'], ['Ring', 'Ring'], ['Pinky', 'Little']]) {
    ['Proximal', 'Intermediate', 'Distal'].forEach((ph, i) => { OS[`${c}Hand${d}${i + 1}`] = `${cote}${doigt}${ph}` })
  }
  ['Metacarpal', 'Proximal', 'Distal'].forEach((ph, i) => { OS[`${c}HandThumb${i + 1}`] = `${cote}Thumb${ph}` })
}

/** Le balancement du bassin est réduit : l'avatar est cadré de près. */
const BALANCEMENT = 0.4
/** Écart maximal du visage avec la personne, en radians, de côté et de haut en bas. */
const VISAGE = { repos: [0.1, 0.07], parler: [0.17, 0.12], saluer: [0.12, 0.08], ecouter: [0.05, 0.13] }
const CHAINE = ['hips', 'spine', 'chest', 'upperChest', 'neck', 'head']

/**
 * L'avatar parle à quelqu'un : son visage reste vers l'avant. Les mouvements de tête sont gardés,
 * mais recentrés et adoucis. La correction se partage entre le cou et la tête.
 */
function tournerVersLaPersonne(os, images, [coteMax, hautMax]) {
  const lire = (n, i) => new Quaternion().fromArray(os[n], i * 4)
  const monde = (i, fin) => CHAINE.slice(0, CHAINE.indexOf(fin) + 1).reduce((q, n) => q.multiply(lire(n, i)), new Quaternion())
  const face = (i) => new Vector3(0, 0, 1).applyQuaternion(monde(i, 'head'))
  const angles = Array.from({ length: images }, (_, i) => { const f = face(i); return [Math.atan2(f.x, f.z), Math.asin(f.y)] })
  const moyenne = [0, 1].map((k) => angles.reduce((s, a) => s + a[k], 0) / images)
  const doux = (x, max) => max * Math.tanh((0.7 * x) / max)
  const corriger = (n, i, but, part) => {
    const parent = monde(i, CHAINE[CHAINE.indexOf(n) - 1])
    const r = new Quaternion().slerp(new Quaternion().setFromUnitVectors(face(i), but), part)
    parent.clone().invert().multiply(r).multiply(parent).multiply(lire(n, i)).normalize().toArray(os[n], i * 4)
  }
  angles.forEach(([cote, haut], i) => {
    const [c, h] = [doux(cote - moyenne[0], coteMax), doux(haut - moyenne[1], hautMax)]
    const but = new Vector3(Math.sin(c) * Math.cos(h), Math.sin(h), Math.cos(c) * Math.cos(h))
    corriger('neck', i, but, 0.5)
    corriger('head', i, but, 1)
  })
}

const CADENCE = 30

/** Pose moyenne d'une capture, os par os. */
const poseMoyenne = (os) => Object.fromEntries(Object.entries(os).map(([n, v]) => {
  const s = [0, 0, 0, 0]
  v.forEach((x, i) => { s[i % 4] += x })
  return [n, new Quaternion(...s).normalize()]
}))
/** Rapproche chaque image d'une pose calme : même rythme, geste plus petit. */
function reduire(os, pose, ampleur) {
  const q = new Quaternion()
  for (const [n, v] of Object.entries(os)) for (let i = 0; i < v.length; i += 4) q.copy(pose[n]).slerp(new Quaternion().fromArray(v, i), ampleur).toArray(v, i)
}

const arrondi = (n) => Math.round(Math.max(-1, Math.min(1, n)) * 32767)
const base64 = (valeurs) => Buffer.from(Int16Array.from(valeurs, arrondi).buffer).toString('base64')

function lire(fichier) {
  const b = readFileSync(fichier)
  const rig = new FBXLoader().parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), '')
  const clip = rig.animations.find((a) => a.name === 'mixamo.com') ?? rig.animations[0]
  const noeud = (n) => rig.getObjectByName(`mixamorig${n}`)
  rig.updateMatrixWorld(true)
  // Le calcul part de la pose en T : bras à l'horizontale
  const [epaule, main] = ['LeftArm', 'LeftHand'].map((n) => noeud(n).getWorldPosition(new Vector3()))
  if (Math.abs(epaule.y - main.y) > 0.1 * epaule.distanceTo(main)) throw new Error('la pose de départ n’est pas en T')

  const os = {}
  // Mixamo n'écrit qu'une image pour un os immobile : toutes les pistes sont relues aux mêmes instants
  const images = Math.round(clip.duration * CADENCE) + 1
  const relire = (piste) => {
    const lecteur = piste.createInterpolant()
    return Array.from({ length: images }, (_, i) => [...lecteur.evaluate((clip.duration * i) / (images - 1))]).flat()
  }
  let hanches = null
  for (const piste of clip.tracks) {
    const [nom, propriete] = piste.name.split('.')
    const vrm = OS[nom.replace('mixamorig', '')]
    if (!vrm) continue
    const n = noeud(nom.replace('mixamorig', ''))
    if (propriete === 'quaternion') {
      const [inverse, parent] = [n.getWorldQuaternion(new Quaternion()).invert(), n.parent.getWorldQuaternion(new Quaternion())]
      const [q, avant, v] = [new Quaternion(), new Quaternion(), []]
      const valeurs = relire(piste)
      for (let i = 0; i < valeurs.length; i += 4) {
        q.fromArray(valeurs, i).premultiply(parent).multiply(inverse).normalize()
        if (q.dot(avant) < 0) q.set(-q.x, -q.y, -q.z, -q.w) // même sens d'une image à l'autre
        avant.copy(q)
        v.push(q.x, q.y, q.z, q.w)
      }
      os[vrm] = v
    } else if (vrm === 'hips' && propriete === 'position') {
      // Déplacement du bassin, en part de sa hauteur, centré : l'avatar reste à sa place
      const [h, repos, t] = [n.getWorldPosition(new Vector3()).y, n.position, relire(piste)]
      const nb = t.length / 3
      const moyenne = [0, 2].map((k) => t.reduce((s, x, i) => (i % 3 === k ? s + x : s), 0) / nb)
      hanches = t.map((x, i) => (x - (i % 3 === 1 ? repos.y : moyenne[i % 3 / 2])) / h * (i % 3 === 1 ? 1 : BALANCEMENT))
    }
  }
  if (!hanches || Object.keys(os).length < 20) throw new Error('squelette Mixamo non reconnu')
  for (const [n, v] of Object.entries(os)) if (v.length !== images * 4 || !v.every(Number.isFinite)) throw new Error(`piste incomplète : ${n}`)
  return { duree: clip.duration, images, os, hanches }
}

function convertir(nom, { ampleur, autour, lenteur = 1, auRepos }, brut, calme) {
  const { images, os, hanches } = brut
  reduire(os, autour === 'repos' ? calme : poseMoyenne(os), ampleur)
  if (auRepos) reduire(Object.fromEntries(Object.entries(os).filter(([n]) => n.startsWith(auRepos))), calme, 0.15)
  tournerVersLaPersonne(os, images, VISAGE[nom.replace(/\d+$/, '')])
  return { duree: brut.duree * lenteur, images, os: Object.fromEntries(Object.entries(os).map(([n, v]) => [n, base64(v)])), hanches: base64(hanches.map((x) => x * ampleur)) }
}

const sortie = {}
const chemin = (fichier) => new URL(`${encodeURIComponent(fichier)}.fbx`, DOSSIER)
const calme = poseMoyenne(lire(chemin(CAPTURES.repos1.fichier)).os)
for (const [nom, c] of Object.entries(CAPTURES)) {
  if (!existsSync(chemin(c.fichier))) { console.warn(`${nom} : « ${c.fichier}.fbx » absent, ignoré`); continue }
  sortie[nom] = convertir(nom, c, lire(chemin(c.fichier)), calme)
  console.log(`${nom} : ${c.fichier}, ${sortie[nom].duree.toFixed(1)} s, ${Object.keys(sortie[nom].os).length} os`)
}
const json = JSON.stringify(sortie)
writeFileSync(SORTIE, json)
console.log(`${Object.keys(sortie).length} mouvements, ${Math.round(json.length / 1000)} ko`)
