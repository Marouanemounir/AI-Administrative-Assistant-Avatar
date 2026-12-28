import { BufferAttribute, BufferGeometry, Color, CylinderGeometry, Euler, LatheGeometry, Matrix4, Path, PlaneGeometry, Quaternion, Shape, ShapeGeometry, SphereGeometry, TorusGeometry, Vector2, Vector3 } from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { etaler, tracerArc } from './decor'

type Trio = [number, number, number]

/** Mur du fond, alcôve derrière l'avatar, et dessus du comptoir. En mètres. */
export const MUR = -1.4
export const ALCOVE = { x: 0.39, y: -0.56, echelle: 1.5, fond: -0.24 }
/** Sous le bas de la feuille et des mains qui expliquent : le comptoir ne cache jamais ce que l'avatar montre. */
export const COMPTOIR = { y: 0.86, avant: 0.74, arriere: 0.44 }
export const FENETRE = { x: -1.16, y: 1.5, l: 0.78, h: 1.12 }
export const LAMPE: Trio = [0.88, 1.74, -0.55]

const BOIS = '#b49a7b'
const BOIS_SOMBRE = '#9a8267'
/** Pas de jaune : il est réservé à ce qu'il faut regarder. */
const CLASSEURS = ['#3f6a6e', '#5b8586', '#8aa9a5', '#d8d7ce', '#3a545a', '#a07565', '#c3cfc9', '#647d8b']

/** Part de lumière reçue en un point : les creux des étagères sont plus sombres. */
type Ombrage = (x: number, y: number, z: number) => number

/** Assemble des pièces peintes en une seule géométrie : un seul dessin pour tout le mobilier. */
class Atelier {
  private readonly pieces: BufferGeometry[] = []

  poser(g: BufferGeometry, couleur: string, p: Trio, r: Trio = [0, 0, 0], ombrage?: Ombrage) {
    const f = g.index ? g.toNonIndexed() : g
    if (f !== g) g.dispose()
    f.deleteAttribute('uv')
    f.applyMatrix4(new Matrix4().compose(new Vector3(...p), new Quaternion().setFromEuler(new Euler(...r)), new Vector3(1, 1, 1)))
    const c = new Color(couleur)
    const s = f.getAttribute('position')
    const teintes = new Float32Array(s.count * 3)
    for (let i = 0; i < s.count; i++) {
      const k = ombrage?.(s.getX(i), s.getY(i), s.getZ(i)) ?? 1
      teintes.set([c.r * k, c.g * k, c.b * k], i * 3)
    }
    f.setAttribute('color', new BufferAttribute(teintes, 3))
    f.clearGroups()
    this.pieces.push(f)
  }

  boite(l: number, h: number, e: number, couleur: string, p: Trio, r?: Trio, arrondi = 0.004, ombrage?: Ombrage) {
    this.poser(new RoundedBoxGeometry(l, h, e, 1, Math.min(arrondi, l / 2.1, h / 2.1, e / 2.1)), couleur, p, r, ombrage)
  }

  finir(): BufferGeometry {
    const g = mergeGeometries(this.pieces)
    this.pieces.forEach((p) => p.dispose())
    return g
  }
}

/** Toujours le même tirage : le bureau ne change pas d'une visite à l'autre. */
const tirage = (graine: number) => () => {
  graine = (graine * 16807) % 2147483647
  return graine / 2147483647
}

function etagere(a: Atelier, x: number, l: number, planches: number[], graine: number) {
  const [hasard, prof] = [tirage(graine), 0.27]
  const z = MUR + prof / 2
  const haut = planches[planches.length - 1] + 0.36
  for (const c of [-1, 1]) a.boite(0.022, haut, prof, BOIS, [x + (c * l) / 2, haut / 2, z])
  a.boite(l + 0.022, 0.022, prof, BOIS, [x, haut, z])
  planches.forEach((y, etage) => {
    const plafond = planches[etage + 1] ?? haut
    // Sombre au fond et sous la planche du dessus, clair sur le devant
    const creux: Ombrage = (_, py, pz) => (0.45 + 0.55 * Math.min(1, Math.max(0, (pz - MUR) / prof))) * (1 - 0.35 * Math.max(0, 1 - (plafond - py) / 0.16))
    a.boite(l, plafond - y, 0.012, BOIS_SOMBRE, [x, (y + plafond) / 2, MUR + 0.006], undefined, undefined, (_, py) => 0.62 - 0.3 * ((py - y) / (plafond - y)))
    a.boite(l, 0.022, prof, BOIS, [x, y, z], undefined, undefined, (_, py, pz) => (py < y ? 0.6 : 1) * (0.5 + (0.5 * (pz - MUR)) / prof))
    const fin = x + l / 2 - 0.02
    let bord = x - l / 2 + 0.02
    while (bord < fin - 0.075) {
      // Quelques vides et une boîte d'archives : une étagère pleine partout fait un motif
      if (hasard() < 0.1) { bord += 0.05; continue }
      if (etage % 2 === 1 && bord > fin - 0.2 && fin - bord > 0.13) {
        const b = fin - bord - 0.01
        a.boite(b, 0.15, 0.21, '#c2baaa', [bord + b / 2, y + 0.087, z + 0.01], undefined, undefined, creux)
        a.boite(0.055, 0.03, 0.002, '#f2f0e8', [bord + b / 2, y + 0.1, z + 0.116])
        break
      }
      const [e, h] = [0.044 + hasard() * 0.022, 0.262 + hasard() * 0.026]
      const penche = hasard() < 0.12 ? -0.09 : 0
      const cx = bord + e / 2 + (penche ? 0.014 : 0)
      const cy = y + 0.011 + h / 2
      const avant = z + 0.022 + hasard() * 0.012
      a.boite(e, h, 0.21, CLASSEURS[Math.floor(hasard() * CLASSEURS.length)], [cx, cy, avant], [0, 0, penche], 0.006, creux)
      a.boite(e * 0.66, 0.082, 0.002, '#e9e8e1', [cx - penche * 0.05, cy + 0.045, avant + 0.1055], [0, 0, penche], 0.001, creux)
      a.poser(new TorusGeometry(0.0095, 0.0022, 5, 14), '#b9c0bd', [cx + penche * 0.08, cy - 0.085, avant + 0.106], [0, 0, 0])
      bord += e + 0.004 + (penche ? 0.026 : 0)
    }
  })
}

/** Une feuille ovale, pliée le long de sa nervure et qui retombe. */
function feuille(l: number, large: number) {
  const g = new PlaneGeometry(1, 1, 4, 7)
  const p = g.getAttribute('position')
  for (let i = 0; i < p.count; i++) {
    const [u, t] = [p.getX(i) * 2, p.getY(i) + 0.5]
    const w = Math.sin(Math.PI * t ** 0.8) * (1 - t * 0.25) * large * 0.5
    p.setXYZ(i, u * w, t * l - t * t * l * 0.12, -t * t * l * 0.42 + Math.abs(u) * w * 0.32)
  }
  g.computeVertexNormals()
  return g
}

function plante(a: Atelier, [x, y, z]: Trio) {
  const hasard = tirage(77)
  a.poser(new LatheGeometry([[0, 0], [0.075, 0], [0.105, 0.17], [0.112, 0.175], [0.112, 0.19], [0.098, 0.19], [0.095, 0.17], [0, 0.165]].map(([r, h]) => new Vector2(r, h)), 28), '#e8ece7', [x, y, z])
  a.poser(new CylinderGeometry(0.094, 0.094, 0.01, 20), '#4b3c30', [x, y + 0.168, z])
  for (let t = 0; t < 4; t++) {
    const [angle, h] = [t * 1.7 + 0.4, 0.34 + hasard() * 0.24]
    const penche = 0.1 + hasard() * 0.12
    const dir = new Vector3(Math.sin(angle) * Math.sin(penche), Math.cos(penche), Math.cos(angle) * Math.sin(penche))
    const pied = new Vector3(x + Math.sin(angle) * 0.03, y + 0.17, z + Math.cos(angle) * 0.03)
    const q = new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), dir)
    const e = new Euler().setFromQuaternion(q)
    a.poser(new CylinderGeometry(0.0035, 0.006, h, 6), '#66724f', pied.clone().addScaledVector(dir, h / 2).toArray(), [e.x, e.y, e.z])
    for (let i = 0; i < 6; i++) {
      const o = pied.clone().addScaledVector(dir, h * (0.32 + (0.68 * i) / 5))
      const taille = 0.15 + hasard() * 0.05 - i * 0.008
      const r = new Euler().setFromQuaternion(new Quaternion().setFromEuler(new Euler(0, angle + i * 2.4, 0)).multiply(new Quaternion().setFromEuler(new Euler(1.05 - i * 0.13, 0, 0))))
      a.poser(feuille(taille, taille * 0.52), ['#4a7358', '#5a8468', '#3f654e'][i % 3], o.toArray(), [r.x, r.y, r.z])
    }
  }
}

function lampe(a: Atelier, [x, y, z]: Trio) {
  a.poser(new CylinderGeometry(0.0025, 0.0025, 1.4, 6), '#27454b', [x, y + 0.82, z])
  a.poser(new CylinderGeometry(0.016, 0.02, 0.04, 16), '#c9b48c', [x, y + 0.125, z])
  a.poser(new LatheGeometry([[0.018, 0.115], [0.05, 0.104], [0.088, 0.068], [0.108, 0.02], [0.112, 0], [0.108, 0], [0.103, 0.02], [0.084, 0.064], [0.048, 0.099], [0.018, 0.11]].map(([r, h]) => new Vector2(r, h)), 36), '#1f4b52', [x, y, z])
}

function comptoir(a: Atelier) {
  const { y, avant, arriere } = COMPTOIR
  const z = (avant + arriere) / 2
  a.boite(8, 0.034, avant - arriere, BOIS, [0, y - 0.017, z], undefined, 0.008)
  a.boite(8, 0.9, 0.03, '#2b626a', [0, y - 0.484, avant - 0.035])
  // Une pile de papiers et un stylo, bas et sur le côté : rien ne passe devant la feuille
  for (let i = 0; i < 5; i++) a.boite(0.21, 0.003, 0.15, i % 2 ? '#f7f8f4' : '#eceee8', [-0.55 + (i % 3) * 0.003, y + 0.002 + i * 0.003, z + 0.02], [0, 0.12 + (i % 2) * 0.03, 0], 0.001)
  a.poser(new CylinderGeometry(0.0032, 0.0032, 0.13, 8), '#1d3f46', [-0.53, y + 0.019, z + 0.03], [0, 0.5, Math.PI / 2])
}

function fenetre(a: Atelier) {
  const { x, y, l, h } = FENETRE
  const [c, z] = ['#f4f7f4', MUR + 0.02]
  for (const s of [-1, 1]) {
    a.boite(0.045, h + 0.045, 0.05, c, [x + (s * l) / 2, y, z])
    a.boite(l + 0.045, 0.045, 0.05, c, [x, y + (s * h) / 2, z])
  }
  a.boite(0.05, h, 0.045, c, [x, y, z])
  for (const t of [-1, 1]) a.boite(l, 0.018, 0.03, c, [x, y + (t * h) / 6, z])
  a.boite(l + 0.14, 0.03, 0.13, c, [x, y - h / 2 - 0.03, MUR + 0.06])
}

/** Tout le mobilier, en une seule pièce. */
export function mobilier(): BufferGeometry {
  const a = new Atelier()
  etagere(a, -0.44, 0.5, [0.42, 0.8, 1.18, 1.56, 1.94], 41)
  etagere(a, 1.66, 0.86, [0.42, 0.8, 1.18, 1.56, 1.94], 1234)
  fenetre(a)
  // Meuble bas sous la plante
  a.boite(0.46, 0.72, 0.36, '#dfe6e1', [1.02, 0.36, MUR + 0.55], undefined, 0.008)
  a.boite(0.49, 0.022, 0.39, BOIS, [1.02, 0.73, MUR + 0.55])
  plante(a, [1.0, 0.741, MUR + 0.55])
  lampe(a, LAMPE)
  comptoir(a)
  return a.finir()
}

/** Mur percé par l'alcôve, puis l'épaisseur de l'arche. */
export function mur() {
  const { x, y, echelle } = ALCOVE
  const s = new Shape().moveTo(-4.5, -0.5).lineTo(5, -0.5).lineTo(5, 3.4).lineTo(-4.5, 3.4)
  const arc = tracerArc(new Path(), 0).getPoints(48).map((p) => new Vector2(x + p.x * echelle, Math.max(-0.45, y + p.y * echelle)))
  s.holes.push(new Path(arc))
  return etaler(new ShapeGeometry(s))
}
export function epaisseur() {
  const pts = tracerArc(new Shape(), 0).getPoints(64)
  const pos: number[] = []
  for (let i = 1; i < pts.length; i++) {
    const [p, q, f] = [pts[i - 1], pts[i], ALCOVE.fond / ALCOVE.echelle]
    pos.push(p.x, p.y, 0, q.x, q.y, 0, p.x, p.y, f, q.x, q.y, 0, q.x, q.y, f, p.x, p.y, f)
  }
  const g = new BufferGeometry().setAttribute('position', new BufferAttribute(new Float32Array(pos), 3))
  g.computeVertexNormals()
  return g
}
export const ampoule = () => new SphereGeometry(0.032, 20, 14)
