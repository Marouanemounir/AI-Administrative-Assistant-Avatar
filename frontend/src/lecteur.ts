import { boucheA, type Poids } from './avatar/levres'
import type { Comportement } from './contrat'

/** Joue la voix. L'animation lit l'horloge du son : pas de minuteur séparé, donc pas de décalage. */
export class Lecteur {
  private ctx?: AudioContext
  private source?: AudioBufferSourceNode
  private analyse?: AnalyserNode
  private debut = 0
  private enCours?: Comportement
  private fin?: () => void

  /** À appeler pendant un clic : le navigateur bloque le son sinon. */
  async activer() {
    this.ctx ??= new AudioContext()
    if (this.ctx.state === 'suspended') await this.ctx.resume()
  }

  async charger(url: string, signal: AbortSignal): Promise<AudioBuffer> {
    const r = await fetch(url, { signal })
    if (!r.ok) throw new Error("Le son n'a pas pu être chargé. Relancez la phrase.")
    return this.ctx!.decodeAudioData(await r.arrayBuffer())
  }

  jouer(c: Comportement, son: AudioBuffer): Promise<void> {
    this.couper()
    const ctx = this.ctx!
    const source = ctx.createBufferSource()
    source.buffer = son
    this.analyse = ctx.createAnalyser()
    this.analyse.fftSize = 512
    source.connect(this.analyse).connect(ctx.destination)
    this.debut = ctx.currentTime
    this.enCours = c
    this.source = source
    source.start()
    return new Promise((ok) => {
      this.fin = ok
      source.onended = () => { if (this.source === source) this.couper() }
    })
  }

  couper() {
    const [source, fin] = [this.source, this.fin]
    this.source = this.fin = this.enCours = undefined
    if (source) { source.onended = null; source.stop(); source.disconnect() }
    fin?.()
  }

  /** Temps réellement entendu : on retire le délai de la carte son. */
  temps(): number {
    return this.ctx && this.enCours ? this.ctx.currentTime - this.debut - (this.ctx.outputLatency || 0) : -1
  }

  bouche(): Poids {
    const c = this.enCours
    if (c?.synchro === 'volume' && this.analyse) {
      const d = new Float32Array(this.analyse.fftSize)
      this.analyse.getFloatTimeDomainData(d)
      const rms = Math.sqrt(d.reduce((s, x) => s + x * x, 0) / d.length)
      return { aa: Math.min(0.9, rms * 6), ih: 0, ou: 0, ee: 0, oh: 0 }
    }
    // Légère avance : la bouche se forme avant d'être entendue
    return boucheA(c?.visemes ?? [], this.temps() + 0.04)
  }
}
