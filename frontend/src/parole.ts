/** Détection de la parole, calculée dans la page : aucun son ne part tant que personne ne parle. */

export const TAUX = 16000 // ce que Whisper utilise
export const DUREE_MAX = 20 // secondes : une question, pas un discours
const AVANT = 0.4 // son gardé avant le début détecté : la première syllabe est souvent faible
const APRES = 0.3
const SILENCE_FIN = 1.1 // une courte hésitation ne coupe pas la phrase
const PAROLE_MIN = 0.25 // un clic ou une toux ne devient pas une question
const VARIATION_MIN = 0.2 // une voix monte et descend à chaque syllabe (0,5 à 0,7 mesuré), un ventilateur qui démarre reste constant
const PLANCHER = 0.01
const FOND_MAX = 0.03

export const volume = (s: Float32Array) => Math.sqrt(s.reduce((t, x) => t + x * x, 0) / (s.length || 1))

export class Detecteur {
  private avant: Float32Array[] = []
  private phrase: Float32Array[] = []
  private volumes: number[] = []
  private forts: number[] = []
  private enCours = false
  private muet = 0
  private parle = 0
  private suite = 0

  constructor(private readonly taux: number) {}

  get entend() { return this.enCours }

  /** Oublie la phrase commencée, mais garde le bruit de fond déjà mesuré. */
  oublier() {
    this.avant = []
    this.phrase = []
    this.forts = []
    this.enCours = false
    this.muet = this.parle = this.suite = 0
  }

  /** Reçoit le son petit à petit. Renvoie la phrase entière quand la personne se tait. */
  pousser(trame: Float32Array): Float32Array | null {
    const duree = trame.length / this.taux
    const v = volume(trame)
    // Le bruit de fond est le moment le plus calme des deux dernières secondes : il suit un ventilateur, pas une voix
    this.volumes.push(v)
    if (this.volumes.length * duree > 2) this.volumes.shift()
    const fond = Math.min(FOND_MAX, Math.min(...this.volumes))
    const fort = v > Math.max(PLANCHER, fond * (this.enCours ? 2 : 3))

    if (!this.enCours) {
      this.avant.push(trame)
      if (this.avant.length * duree > AVANT) this.avant.shift()
      this.suite = fort ? this.suite + duree : 0
      if (this.suite < 0.06) return null
      this.enCours = true
      this.phrase = this.avant
      this.avant = []
      this.parle = this.suite
      this.muet = this.suite = 0
      return null
    }
    this.phrase.push(trame)
    if (fort) { this.parle += duree; this.muet = 0; this.forts.push(v) } else this.muet += duree
    const total = this.phrase.length * duree
    if (this.muet < SILENCE_FIN && total < DUREE_MAX) return null

    const assez = this.parle >= PAROLE_MIN && variation(this.forts) >= VARIATION_MIN
    const trop = Math.max(0, Math.floor((this.muet - APRES) / duree))
    const son = joindre(trop ? this.phrase.slice(0, -trop) : this.phrase)
    this.oublier()
    return assez ? son : null
  }
}

/** Écart type divisé par la moyenne. */
function variation(v: number[]) {
  const m = v.reduce((t, x) => t + x, 0) / (v.length || 1)
  return m ? Math.sqrt(v.reduce((t, x) => t + (x - m) ** 2, 0) / v.length) / m : 0
}

function joindre(morceaux: Float32Array[]): Float32Array {
  const s = new Float32Array(morceaux.reduce((n, m) => n + m.length, 0))
  let i = 0
  for (const m of morceaux) { s.set(m, i); i += m.length }
  return s
}

/** WAV mono 16 bits à 16 kHz : 20 secondes font 640 Ko, sous la limite du serveur. */
export function versWav(son: Float32Array, taux: number): Blob {
  const pas = Math.max(1, taux / TAUX)
  const n = Math.floor(son.length / pas)
  const vue = new DataView(new ArrayBuffer(44 + n * 2))
  const mot = (o: number, t: string) => [...t].forEach((c, i) => vue.setUint8(o + i, c.charCodeAt(0)))
  const sortie = taux / pas
  mot(0, 'RIFF'); vue.setUint32(4, 36 + n * 2, true); mot(8, 'WAVEfmt ')
  vue.setUint32(16, 16, true); vue.setUint16(20, 1, true); vue.setUint16(22, 1, true)
  vue.setUint32(24, sortie, true); vue.setUint32(28, sortie * 2, true); vue.setUint16(32, 2, true); vue.setUint16(34, 16, true)
  mot(36, 'data'); vue.setUint32(40, n * 2, true)
  for (let i = 0; i < n; i++) {
    const [a, b] = [Math.floor(i * pas), Math.floor((i + 1) * pas)]
    let somme = 0
    for (let j = a; j < b; j++) somme += son[j]
    vue.setInt16(44 + i * 2, Math.max(-1, Math.min(1, somme / (b - a))) * 32767, true)
  }
  return new Blob([vue.buffer as ArrayBuffer], { type: 'audio/wav' })
}
