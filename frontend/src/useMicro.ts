import { useCallback, useEffect, useRef, useState } from 'react'

export const DUREE_MAX = 20 // secondes : une question, pas un discours
const SILENCE = 0.01 // niveau sous lequel rien n'a été dit

/** Ce que la personne peut faire quand le micro ne s'ouvre pas. */
export function messageMicro(e: unknown): string {
  const nom = e instanceof Error ? e.name : ''
  if (nom === 'NotAllowedError') return 'Le micro est bloqué. Autorisez-le à gauche de l’adresse de la page, ou écrivez votre question.'
  if (nom === 'NotFoundError') return 'Aucun micro trouvé. Branchez-en un, ou écrivez votre question.'
  if (nom === 'NotReadableError') return 'Une autre application utilise le micro. Fermez-la, ou écrivez votre question.'
  return 'Ce navigateur ne peut pas utiliser le micro. Écrivez votre question.'
}

interface Prise { fermer: () => void; finir: () => void }

/** Enregistre une question entre deux clics. Le son n'est jamais gardé dans la page. */
export function useMicro(onSon: (son: Blob) => Promise<void>, onErreur: (message: string) => void) {
  const [phase, setPhase] = useState<'repos' | 'ouvre' | 'ecoute' | 'transcrit'>('repos')
  const [secondes, setSecondes] = useState(0)
  const bouton = useRef<HTMLButtonElement>(null)
  const prise = useRef<Prise | null>(null)
  const essai = useRef(0) // un essai annulé ne doit plus rien changer

  const annuler = useCallback(() => {
    essai.current++
    prise.current?.fermer()
    prise.current = null
    setPhase('repos')
  }, [])

  const commencer = useCallback(async () => {
    annuler()
    const n = essai.current
    setPhase('ouvre')
    let flux: MediaStream | undefined
    let ctx: AudioContext | undefined
    let minuteur = 0
    const fermer = () => {
      clearInterval(minuteur)
      flux?.getTracks().forEach((t) => t.stop()) // éteint le voyant du micro
      if (ctx && ctx.state !== 'closed') void ctx.close()
      ctx = undefined
      bouton.current?.style.removeProperty('--niveau')
    }
    try {
      flux = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
      if (n !== essai.current) return fermer()
      ctx = new AudioContext()
      const analyse = ctx.createAnalyser()
      ctx.createMediaStreamSource(flux).connect(analyse)
      const ondes = new Float32Array(analyse.fftSize)
      const enregistreur = new MediaRecorder(flux, { audioBitsPerSecond: 32000 })
      const morceaux: Blob[] = []
      let fort = 0
      const debut = performance.now()
      const finir = () => { if (enregistreur.state !== 'inactive') enregistreur.stop() }
      enregistreur.ondataavailable = (e) => morceaux.push(e.data)
      enregistreur.onstop = async () => {
        fermer()
        if (n !== essai.current) return
        prise.current = null
        if (fort < SILENCE) {
          setPhase('repos')
          return onErreur('Je n’ai rien entendu. Vérifiez le micro, puis réessayez.')
        }
        setPhase('transcrit')
        try {
          await onSon(new Blob(morceaux, { type: enregistreur.mimeType }))
        } finally {
          if (n === essai.current) setPhase('repos')
        }
      }
      minuteur = window.setInterval(() => {
        analyse.getFloatTimeDomainData(ondes)
        const niveau = Math.sqrt(ondes.reduce((s, x) => s + x * x, 0) / ondes.length)
        fort = Math.max(fort, niveau)
        bouton.current?.style.setProperty('--niveau', `${Math.min(100, niveau * 500)}%`)
        const s = (performance.now() - debut) / 1000
        setSecondes(Math.floor(s))
        if (s >= DUREE_MAX) finir()
      }, 80)
      setSecondes(0)
      enregistreur.start()
      prise.current = { fermer, finir }
      setPhase('ecoute')
    } catch (e) {
      fermer()
      if (n !== essai.current) return
      setPhase('repos')
      onErreur(messageMicro(e))
    }
  }, [annuler, onErreur, onSon])

  const finir = useCallback(() => prise.current?.finir(), [])
  useEffect(() => () => { essai.current++; prise.current?.fermer() }, [])
  return { phase, secondes, bouton, commencer, finir, annuler }
}
