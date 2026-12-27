import { useCallback, useEffect, useRef, useState } from 'react'
import { Oreille } from './oreille'
import { messageMicro } from './useMicro'

const REPRISE = 300 // ms après la voix de l'avatar : la fin de sa phrase ne doit pas être entendue
const ECHECS_MAX = 3
const SANS_PAROLE = 120_000

export type Moment = 'fermee' | 'ouvre' | 'attend' | 'ecoute' | 'entend' | 'transcrit'

/**
 * Conversation sans clic : la personne parle, se tait, et sa phrase part.
 * `libre` : personne d'autre ne parle et aucune action n'est en cours.
 * `onPhrase` rend faux si rien n'a été compris. `encore` devient faux si la personne a fait autre chose entre-temps.
 */
export function useConversation(libre: boolean, onPhrase: (son: Blob, encore: () => boolean) => Promise<boolean>, onErreur: (message: string) => void, onInfo: (message: string) => void) {
  const [prise, setPrise] = useState<'fermee' | 'ouvre' | 'ouverte'>('fermee')
  const [phrase, setPhrase] = useState<'rien' | 'entend' | 'transcrit'>('rien')
  const [visible, setVisible] = useState(!document.hidden)
  const oreille = useRef<Oreille | null>(null)
  const essai = useRef(0) // change quand on ferme ou qu'on agit autrement : une réponse en retard est alors ignorée
  const ouverture = useRef(0)
  const echecs = useRef(0)
  const rappel = useRef(onPhrase)
  rappel.current = onPhrase

  const annuler = useCallback(() => { essai.current++; setPhrase('rien') }, [])
  const fermer = useCallback(() => {
    annuler()
    ouverture.current++
    oreille.current?.fermer()
    oreille.current = null
    setPrise('fermee')
  }, [annuler])

  const traiter = useCallback(async (son: Blob) => {
    const n = essai.current
    setPhrase('transcrit')
    try {
      const compris = await rappel.current(son, () => n === essai.current)
      if (compris) echecs.current = 0
      else if (n === essai.current && ++echecs.current >= ECHECS_MAX) {
        fermer()
        onErreur('Je n’arrive pas à vous comprendre. Rapprochez-vous du micro et reprenez, ou écrivez votre question.')
      }
    } catch (e) {
      if (n !== essai.current) return
      fermer()
      onErreur(e instanceof Error ? e.message : 'Le micro ne marche pas. Écrivez votre question.')
    } finally {
      if (n === essai.current) setPhrase('rien')
    }
  }, [fermer, onErreur])

  const ouvrir = useCallback(async () => {
    fermer()
    const n = ouverture.current
    echecs.current = 0
    setPrise('ouvre')
    try {
      const o = await Oreille.ouvrir({
        onDebut: () => setPhrase('entend'), onAbandon: () => setPhrase('rien'), onPhrase: (s) => void traiter(s),
        onFin: () => { if (oreille.current === o) { fermer(); onErreur('Le micro s’est arrêté. Rebranchez-le, puis reprenez la conversation.') } },
      })
      if (n !== ouverture.current) return o.fermer()
      oreille.current = o
      setPrise('ouverte')
    } catch (e) {
      if (n !== ouverture.current) return
      setPrise('fermee')
      onErreur(messageMicro(e))
    }
  }, [fermer, onErreur, traiter])

  const monTour = prise === 'ouverte' && libre && visible && phrase !== 'transcrit'
  useEffect(() => {
    if (!monTour) return
    const t = setTimeout(() => oreille.current?.ecouter(true), REPRISE)
    return () => {
      clearTimeout(t)
      oreille.current?.ecouter(false)
      setPhrase((p) => (p === 'entend' ? 'rien' : p))
    }
  }, [monTour])

  // Personne ne parle : on éteint le micro au lieu de le laisser ouvert
  useEffect(() => {
    if (!monTour || phrase !== 'rien') return
    const t = setTimeout(() => { fermer(); onInfo('J’ai éteint le micro après deux minutes de silence. Reprenez quand vous voulez.') }, SANS_PAROLE)
    return () => clearTimeout(t)
  }, [monTour, phrase, fermer, onInfo])

  useEffect(() => {
    const change = () => setVisible(!document.hidden)
    document.addEventListener('visibilitychange', change)
    return () => { document.removeEventListener('visibilitychange', change); essai.current++; ouverture.current++; oreille.current?.fermer(); oreille.current = null }
  }, [])

  const moment: Moment = prise !== 'ouverte' ? prise : phrase === 'transcrit' ? 'transcrit' : !monTour ? 'attend' : phrase === 'entend' ? 'entend' : 'ecoute'
  const niveau = useCallback(() => oreille.current?.niveau ?? 0, [])
  return { moment, ouvrir, fermer, annuler, niveau }
}
