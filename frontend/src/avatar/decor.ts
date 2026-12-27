import { CanvasTexture, Path, Shape, ShapeGeometry, SRGBColorSpace, type BufferGeometry } from 'three'

/** Coordonnées d'image sur toute la forme, de 0 à 1 : ShapeGeometry donne sinon des positions. */
function etaler<G extends BufferGeometry>(g: G): G {
  g.computeBoundingBox()
  const { min, max } = g.boundingBox!
  const [p, uv] = [g.getAttribute('position'), g.getAttribute('uv')]
  for (let i = 0; i < p.count; i++) uv.setXY(i, (p.getX(i) - min.x) / (max.x - min.x), (p.getY(i) - min.y) / (max.y - min.y))
  return g
}

/** Feuille à coins arrondis, centrée. */
export function feuilleArrondie(l: number, h: number, r = 0.016) {
  const [x, y] = [l / 2, h / 2]
  const s = new Shape().moveTo(-x + r, -y).lineTo(x - r, -y)
  s.absarc(x - r, -y + r, r, -Math.PI / 2, 0).absarc(x - r, y - r, r, 0, Math.PI / 2)
  s.absarc(-x + r, y - r, r, Math.PI / 2, Math.PI).absarc(-x + r, -y + r, r, Math.PI, 1.5 * Math.PI)
  return etaler(new ShapeGeometry(s, 8))
}

const ARC = { rayon: 0.37, jambage: 0.325, centre: 1.37, bas: -0.6 }

/** Niche en arc outrepassé : un simple tracé géométrique, sans motif ni emblème. */
function tracer<P extends Path>(p: P, plus: number): P {
  const [r, j] = [ARC.rayon + plus, ARC.jambage + plus]
  const a = Math.asin(Math.sqrt(r * r - j * j) / r) // l'arc descend un peu sous son centre
  p.moveTo(j, ARC.bas).lineTo(j, ARC.centre - r * Math.sin(a))
  p.absarc(0, ARC.centre, r, -a, Math.PI + a)
  p.lineTo(-j, ARC.bas)
  return p
}
export const niche = () => etaler(new ShapeGeometry(tracer(new Shape(), 0), 64))
export const moulure = () => {
  const s = tracer(new Shape(), 0.022)
  s.holes.push(tracer(new Path(), 0))
  return new ShapeGeometry(s, 64)
}

function peindre(l: number, h: number, f: (g: CanvasRenderingContext2D) => void) {
  const c = document.createElement('canvas')
  c.width = l
  c.height = h
  f(c.getContext('2d')!)
  const t = new CanvasTexture(c)
  t.colorSpace = SRGBColorSpace
  return t
}

/** Fond de la niche : lumière venue d'en haut à gauche, plus sombre vers les bords. */
export const fondNiche = () => peindre(256, 768, (g) => {
  g.fillStyle = '#1d565d'
  g.fillRect(0, 0, 256, 768)
  const lueur = g.createRadialGradient(108, 180, 10, 128, 230, 260)
  lueur.addColorStop(0, '#4a8c8f')
  lueur.addColorStop(1, 'rgb(29 86 93 / 0)')
  g.fillStyle = lueur
  g.fillRect(0, 0, 256, 768)
  const ombre = g.createLinearGradient(0, 0, 256, 0)
  ombre.addColorStop(0, 'rgb(6 34 40 / .5)')
  ombre.addColorStop(0.2, 'rgb(6 34 40 / 0)')
  ombre.addColorStop(0.92, 'rgb(6 34 40 / 0)')
  ombre.addColorStop(1, 'rgb(6 34 40 / .2)')
  g.fillStyle = ombre
  g.fillRect(0, 0, 256, 768)
})

/** Ombre floue d'un rectangle. `BORD` est la part de l'image occupée par le flou. */
export const BORD = 0.14
export const ombreDouce = () => peindre(256, 256, (g) => {
  const b = 256 * BORD
  g.shadowColor = 'rgb(9 45 51 / .55)'
  g.shadowBlur = b
  g.shadowOffsetX = 512 // seule l'ombre tombe dans l'image
  g.fillRect(b - 512, b, 256 - 2 * b, 256 - 2 * b)
})
