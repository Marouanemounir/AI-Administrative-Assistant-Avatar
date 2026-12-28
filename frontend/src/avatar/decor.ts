import { CanvasTexture, Path, Shape, ShapeGeometry, SRGBColorSpace, type BufferGeometry } from 'three'

/** Coordonnées d'image sur toute la forme, de 0 à 1 : ShapeGeometry donne sinon des positions. */
export function etaler<G extends BufferGeometry>(g: G): G {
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
export function tracerArc<P extends Path>(p: P, plus: number): P {
  const [r, j] = [ARC.rayon + plus, ARC.jambage + plus]
  const a = Math.asin(Math.sqrt(r * r - j * j) / r) // l'arc descend un peu sous son centre
  p.moveTo(j, ARC.bas).lineTo(j, ARC.centre - r * Math.sin(a))
  p.absarc(0, ARC.centre, r, -a, Math.PI + a)
  p.lineTo(-j, ARC.bas)
  return p
}
export const niche = () => etaler(new ShapeGeometry(tracerArc(new Shape(), 0), 64))
export const moulure = () => {
  const s = tracerArc(new Shape(), 0.022)
  s.holes.push(tracerArc(new Path(), 0))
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

/** Mur clair : la lumière vient de la fenêtre à gauche, et la suspension chauffe un peu la droite. Couvre toute la largeur du mur. */
export const fondMur = (l: number, h: number, fenetre: [number, number], lampe: [number, number]) => peindre(1024, 512, (g) => {
  const fond = g.createLinearGradient(0, 0, 0, 512)
  fond.addColorStop(0, '#dde8e4')
  fond.addColorStop(1, '#b7cdc8')
  g.fillStyle = fond
  g.fillRect(0, 0, 1024, 512)
  const halo = ([x, y]: [number, number], rayon: number, couleur: string, vide: string) => {
    const [px, py, r] = [x * 1024, (1 - y) * 512, (rayon / l) * 1024]
    g.save()
    g.translate(px, py)
    g.scale(1, (512 / h) * (l / 1024)) // le mur n'a pas les proportions de l'image
    const d = g.createRadialGradient(0, 0, 0, 0, 0, r)
    d.addColorStop(0, couleur)
    d.addColorStop(1, vide)
    g.fillStyle = d
    g.fillRect(-r, -r, 2 * r, 2 * r)
    g.restore()
  }
  halo(fenetre, 1.5, 'rgb(250 253 252 / .85)', 'rgb(250 253 252 / 0)')
  halo(lampe, 0.8, 'rgb(255 232 200 / .38)', 'rgb(255 226 180 / 0)')
})

/** Vue par la fenêtre : un ciel clair et des collines dans la brume. */
export const ciel = () => peindre(128, 192, (g) => {
  const c = g.createLinearGradient(0, 0, 0, 192)
  c.addColorStop(0, '#dcebf2')
  c.addColorStop(0.7, '#f8fbfa')
  c.addColorStop(1, '#e2ece6')
  g.fillStyle = c
  g.fillRect(0, 0, 128, 192)
  for (const [y, couleur] of [[150, '#d3e1de'], [166, '#bfd3cc']] as const) {
    g.fillStyle = couleur
    g.beginPath()
    g.moveTo(0, 192)
    for (let x = 0; x <= 128; x += 4) g.lineTo(x, y + Math.sin(x / 19 + y) * 6 + Math.sin(x / 8) * 1.5)
    g.lineTo(128, 192)
    g.fill()
  }
})

/** Halo chaud autour de l'ampoule. */
export const halo = () => peindre(128, 128, (g) => {
  const d = g.createRadialGradient(64, 64, 2, 64, 64, 64)
  d.addColorStop(0, 'rgb(255 226 184 / .4)')
  d.addColorStop(0.35, 'rgb(255 218 168 / .08)')
  d.addColorStop(1, 'rgb(255 218 168 / 0)')
  g.fillStyle = d
  g.fillRect(0, 0, 128, 128)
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
