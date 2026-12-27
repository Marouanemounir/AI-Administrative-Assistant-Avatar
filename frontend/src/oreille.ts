import { Detecteur, versWav, volume } from './parole'

// Tourne dans le fil audio : seulement regrouper les échantillons
const MODULE = `class Prise extends AudioWorkletProcessor {
  constructor() { super(); this.b = new Float32Array(1024); this.n = 0 }
  process(entrees) {
    const c = entrees[0][0]
    if (c) for (let i = 0; i < c.length; i++) {
      this.b[this.n++] = c[i]
      if (this.n === this.b.length) { this.port.postMessage(this.b); this.b = new Float32Array(1024); this.n = 0 }
    }
    return true
  }
}
registerProcessor('prise', Prise)`

interface Suivi { onDebut: () => void; onAbandon: () => void; onPhrase: (son: Blob) => void; onFin: () => void }

/** Micro ouvert pendant toute la conversation. Hors du tour de la personne, le son est jeté aussitôt. */
export class Oreille {
  niveau = 0
  private active = false

  private constructor(private flux: MediaStream, private ctx: AudioContext, private detecteur: Detecteur) {}

  static async ouvrir(suivi: Suivi): Promise<Oreille> {
    const flux = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } })
    const ctx = new AudioContext()
    const adresse = URL.createObjectURL(new Blob([MODULE], { type: 'text/javascript' }))
    try {
      await ctx.audioWorklet.addModule(adresse)
    } catch (e) {
      flux.getTracks().forEach((t) => t.stop())
      void ctx.close()
      throw e
    } finally {
      URL.revokeObjectURL(adresse)
    }
    const o = new Oreille(flux, ctx, new Detecteur(ctx.sampleRate))
    const prise = new AudioWorkletNode(ctx, 'prise')
    const muet = new GainNode(ctx, { gain: 0 }) // relié à la sortie pour que le navigateur fasse tourner la prise, sans rien faire entendre
    ctx.createMediaStreamSource(flux).connect(prise).connect(muet).connect(ctx.destination)
    prise.port.onmessage = ({ data }: MessageEvent<Float32Array>) => {
      if (!o.active) return
      o.niveau = Math.max(volume(data), o.niveau * 0.85)
      const avant = o.detecteur.entend
      const phrase = o.detecteur.pousser(data)
      if (phrase) suivi.onPhrase(versWav(phrase, ctx.sampleRate))
      else if (!avant && o.detecteur.entend) suivi.onDebut()
      else if (avant && !o.detecteur.entend) suivi.onAbandon()
    }
    flux.getAudioTracks()[0]?.addEventListener('ended', suivi.onFin) // micro débranché ou autorisation retirée
    return o
  }

  ecouter(oui: boolean) {
    this.active = oui
    if (!oui) { this.detecteur.oublier(); this.niveau = 0 }
  }

  fermer() {
    this.ecouter(false)
    this.flux.getTracks().forEach((t) => t.stop()) // éteint le voyant du micro
    if (this.ctx.state !== 'closed') void this.ctx.close()
  }
}
