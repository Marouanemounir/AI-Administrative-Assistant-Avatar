import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'
import type { Etat } from './avatar/Scene'
import type { Cible, Demande } from './contrat'
import { Lecteur } from './lecteur'

const REPOS: Etat = { geste: 'repos', expression: 'neutre', cible: null, numero: 0 }
const dollars = (v: number | null) => (v === null ? 'inconnue' : `${v.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} $`)

/** Dit une suite de phrases : son, lèvres, geste et document montré avancent ensemble. */
export function useVoix(onDocument: (id: string) => void) {
  const lecteur = useRef<Lecteur>(null!)
  lecteur.current ??= new Lecteur()
  const arret = useRef<AbortController | null>(null)
  const [etat, setEtat] = useState<Etat>(REPOS)
  const [phase, setPhase] = useState<'repos' | 'prepare' | 'parle'>('repos')
  const [sousTitre, setSousTitre] = useState('')
  const [voix, setVoix] = useState<string | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)

  const couper = useCallback(() => {
    arret.current?.abort()
    arret.current = null
    lecteur.current.couper()
    setPhase('repos')
    setEtat((e) => ({ ...REPOS, numero: e.numero + 1 }))
  }, [])

  const montrer = useCallback((d: Pick<Demande, 'geste' | 'expression' | 'cible'>) => {
    if (d.cible) onDocument(d.cible.document_id)
    setEtat((e) => ({ geste: d.geste, expression: d.expression, cible: d.cible ?? null, numero: e.numero + 1 }))
  }, [onDocument])

  /** Désigne un champ sans parler. */
  const designer = useCallback((cible: Cible) => {
    couper()
    montrer({ geste: 'pointer', expression: 'neutre', cible })
  }, [couper, montrer])

  const dire = useCallback(async (phrases: Demande[]) => {
    couper()
    if (!phrases.length) return
    const c = new AbortController()
    arret.current = c
    setErreur(null)
    setPhase('prepare')
    try {
      await lecteur.current.activer()
      const preparer = async (d: Demande) => {
        const r = await api.parler(d, c.signal)
        return { r, son: await lecteur.current.charger(r.audio_url, c.signal) }
      }
      let suivante = preparer(phrases[0])
      for (let i = 0; i < phrases.length; i++) {
        const { r, son } = await suivante
        if (c.signal.aborted) return
        // La phrase suivante se prépare pendant que celle-ci est dite
        if (i + 1 < phrases.length) { suivante = preparer(phrases[i + 1]); suivante.catch(() => null) }
        setVoix(r.voix === 'mistral' ? `Voix Mistral. Dépense estimée : ${dollars(r.depense_usd)} sur ${dollars(r.plafond_usd)}.` : r.avertissement)
        setPhase('parle')
        setSousTitre(r.texte)
        montrer(r)
        await lecteur.current.jouer(r, son)
        if (c.signal.aborted) return
      }
      // La dernière phrase reste affichée : on peut la relire
      couper()
    } catch (e) {
      if (c.signal.aborted) return
      couper()
      // Sans voix, la réponse reste lisible et le champ reste montré
      setSousTitre(phrases.map((p) => p.texte).join(' '))
      const p = phrases.find((x) => x.geste === 'pointer')
      if (p) montrer(p)
      setErreur(e instanceof Error ? e.message : 'La phrase n’a pas pu être dite.')
    }
  }, [couper, montrer])

  useEffect(() => () => { arret.current?.abort(); lecteur.current.couper() }, [])
  return { lecteur: lecteur.current, etat, phase, sousTitre, setSousTitre, voix, erreur, setErreur, dire, couper, designer, montrer }
}
