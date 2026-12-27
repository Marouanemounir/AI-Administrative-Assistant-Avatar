import { useEffect, useRef } from 'react'

export type Son = 'repos' | 'ecoute' | 'pense' | 'parle'
const COULEURS: Record<Son, string> = { repos: '#a9bfbd', ecoute: '#f4b900', pense: '#f4b900', parle: '#14505a' }

/** Trait de surligneur qui ondule avec la voix : jaune quand la personne parle, bleu-vert quand c'est l'avatar. */
export function Onde({ son, niveau }: { son: Son; niveau: () => number }) {
  const toile = useRef<HTMLCanvasElement>(null)
  const source = useRef(niveau)
  source.current = niveau

  useEffect(() => {
    const c = toile.current!
    const g = c.getContext('2d')!
    const calme = matchMedia('(prefers-reduced-motion: reduce)')
    let force = 0
    let image = 0
    let avant = performance.now()
    const dessiner = (t: number) => {
      const dt = Math.min(0.1, (t - avant) / 1000)
      avant = t
      const [l, h, r] = [c.clientWidth, c.clientHeight, Math.min(2, devicePixelRatio)]
      if (c.width !== Math.round(l * r) || c.height !== Math.round(h * r)) { c.width = Math.round(l * r); c.height = Math.round(h * r) }
      const but = Math.min(1, source.current() * 7)
      force += (but - force) * (1 - Math.exp(-dt * (but > force ? 18 : 6)))
      const s = calme.matches ? 0 : t / 1000
      g.setTransform(r, 0, 0, r, 0, 0)
      g.clearRect(0, 0, l, h)
      g.lineCap = g.lineJoin = 'round'
      g.strokeStyle = COULEURS[son]
      g.lineWidth = son === 'repos' ? 4 : 5 + force * 4
      const bord = 8
      let [debut, fin] = [bord, l - bord]
      if (son === 'pense') { // un court trait passe et repasse
        const p = calme.matches ? 0.5 : (1 - Math.cos(s * 2.4)) / 2
        const long = l * 0.22
        debut = bord + p * (l - 2 * bord - long)
        fin = debut + long
      }
      g.beginPath()
      for (let x = debut; x <= fin; x += 3) {
        const k = (x - bord) / (l - 2 * bord)
        const bosse = Math.sin(Math.PI * k) ** 1.5
        const onde = Math.sin(k * 19 - s * 7) * 0.6 + Math.sin(k * 33 + s * 9.5) * 0.4
        const vie = son === 'ecoute' ? 0.05 : 0
        g.lineTo(x, h / 2 + onde * bosse * (force + vie) * (h / 2 - 7))
      }
      g.stroke()
      image = requestAnimationFrame(dessiner)
    }
    image = requestAnimationFrame(dessiner)
    return () => cancelAnimationFrame(image)
  }, [son])
  return <canvas ref={toile} className="onde" aria-hidden="true" />
}
