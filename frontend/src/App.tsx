import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type DragEvent } from 'react'
import { Accueil } from './Accueil'
import { api, ErreurApi } from './api'
import { Scene, type Page } from './avatar/Scene'
import { Barre, type Mode } from './Barre'
import type { Champ, Citation, Demande, Demarche, Document, Dossier, Tour } from './contrat'
import { LISTE, PAGE } from './document'
import { PanneauDossier } from './Dossier'
import { PRESENTATION } from './presentation'
import { useConversation } from './useConversation'
import { useMicro } from './useMicro'
import { useVoix } from './useVoix'

const CLE = 'dossier' // seulement l'identifiant : les données restent sur le serveur
const CLE_MODE = 'mode'

export function App() {
  const [avatar, setAvatar] = useState<'charge' | 'pret' | 'erreur'>('charge')
  const [dossier, setDossier] = useState<Dossier | null>(null)
  const [affiche, setAffiche] = useState(LISTE)
  const [travail, setTravail] = useState<string | null>(null)
  const [question, setQuestion] = useState('')
  const [citations, setCitations] = useState<Citation[]>([])
  const [avertissement, setAvertissement] = useState<string | null>(null)
  const [glisse, setGlisse] = useState(false)
  const [progres, setProgres] = useState(0)
  const [mode, setMode] = useState<Mode>(() => (localStorage.getItem(CLE_MODE) === 'texte' ? 'texte' : 'voix'))
  const [entendu, setEntendu] = useState<string | null>(null)
  const [sonBloque, setSonBloque] = useState(false)
  const [refus, setRefus] = useState<string | null>(null) // micro refusé ou coupé : reste affiché pendant que l'avatar parle
  const dernieres = useRef<Demande[]>([])
  const v = useVoix(setAffiche)
  const { dire, couper, designer, montrer, setErreur, setSousTitre, lecteur } = v

  const id = dossier?.id ?? ''
  const champ = useRef<HTMLInputElement>(null)
  const micro = useMicro(useCallback(async (son: Blob) => {
    try {
      setQuestion((await api.ecouter(id, son)).texte)
      champ.current?.focus() // relire, corriger, puis Entrée
    } catch (e) {
      setErreur(e instanceof Error ? e.message : 'Le micro ne marche pas. Écrivez votre question.')
    }
  }, [id, setErreur]), setErreur)
  const { annuler: fermerMicro } = micro

  // Conversation sans clic : la phrase comprise part tout de suite. Elle reste écrite à l'écran, pour voir ce qui a été entendu
  const poser = useRef<(texte: string) => void>(() => {})
  const conversation = useConversation(!travail && v.phase === 'repos', useCallback(async (son: Blob, encore: () => boolean) => {
    try {
      const { texte } = await api.ecouter(id, son)
      if (encore()) poser.current(texte)
      return true
    } catch (e) {
      if (e instanceof ErreurApi && e.code === 422) return false // rien compris : on continue d'écouter
      throw e
    }
  }, [id]), setRefus, setAvertissement)
  const { annuler: oublierPhrase, fermer: raccrocher, ouvrir } = conversation
  const decrocher = () => { setRefus(null); setErreur(null); setAvertissement(null); void ouvrir() }

  const oublier = useCallback(() => {
    fermerMicro()
    raccrocher()
    setRefus(null)
    setEntendu(null)
    sessionStorage.removeItem(CLE)
    couper()
    setDossier(null)
    setAffiche(LISTE)
    setCitations([])
    setAvertissement(null)
    setSousTitre('')
    dernieres.current = []
  }, [couper, fermerMicro, raccrocher, setSousTitre])

  // Après un rechargement de la page, on retrouve son dossier
  useEffect(() => {
    const id = sessionStorage.getItem(CLE)
    if (id) api.lire(id).then(setDossier).catch((e: Error) => {
      if (e instanceof ErreurApi && e.code === 404) sessionStorage.removeItem(CLE) // expiré
      else setErreur('Le serveur ne répond pas. Rechargez la page pour retrouver votre dossier.')
    })
  }, [setErreur])

  const agir = useCallback(async (message: string, action: () => Promise<Tour>) => {
    couper()
    fermerMicro()
    oublierPhrase()
    setEntendu(null)
    setErreur(null)
    setTravail(message)
    try {
      const t = await action()
      sessionStorage.setItem(CLE, t.dossier.id)
      setDossier(t.dossier)
      setCitations(t.citations)
      setAvertissement(t.avertissement)
      setAffiche((a) => (t.dossier.documents.some((d) => d.id === a) ? a : LISTE))
      dernieres.current = t.phrases
      void dire(t.phrases)
    } catch (e) {
      if (e instanceof ErreurApi && (e.code === 404 || e.code === 410)) oublier()
      setErreur(e instanceof Error ? e.message : 'L’action a échoué. Réessayez.')
    } finally {
      setTravail(null)
    }
  }, [couper, dire, fermerMicro, oublier, oublierPhrase, setErreur])

  poser.current = (texte) => { void agir('Je cherche…', () => api.demander(id, texte, affiche === LISTE ? undefined : affiche)); setEntendu(texte) }
  const choisir = (d: Demarche) => {
    if (mode === 'voix') decrocher() // pendant le clic : le navigateur peut demander l'autorisation
    void agir('J’arrive…', () => api.creer(d))
  }
  const changerMode = (m: Mode) => {
    setMode(m)
    localStorage.setItem(CLE_MODE, m)
    fermerMicro()
    setRefus(null)
    if (m === 'texte') raccrocher()
    else if (dossier) decrocher()
  }

  // L'avatar se présente dès qu'il est là. Beaucoup de navigateurs refusent le son avant un premier geste : il salue, puis parle à ce geste
  const presenter = useCallback(() => { setSonBloque(false); dernieres.current = PRESENTATION; void dire(PRESENTATION) }, [dire])
  const presente = useRef(false)
  useEffect(() => {
    if (avatar !== 'pret' || presente.current) return
    presente.current = true
    if (sessionStorage.getItem(CLE)) return
    void lecteur.debloque().then((ok) => {
      if (ok) return presenter()
      setSonBloque(true)
      setSousTitre('Bonjour et bienvenue ! Cliquez n’importe où pour m’entendre.')
      montrer({ geste: 'saluer', expression: 'souriante' })
    })
  }, [avatar, lecteur, montrer, presenter, setSousTitre])
  useEffect(() => {
    if (!sonBloque || dossier) return
    const geste = (e: Event) => { if (!(e.target as Element).closest?.('button, a, input, label')) presenter() }
    addEventListener('pointerup', geste)
    addEventListener('keyup', geste)
    return () => { removeEventListener('pointerup', geste); removeEventListener('keyup', geste) }
  }, [dossier, presenter, sonBloque])
  useEffect(() => {
    const echap = (e: KeyboardEvent) => { if (e.key === 'Escape') couper() }
    addEventListener('keydown', echap)
    return () => removeEventListener('keydown', echap)
  }, [couper])

  // La barre flotte sur la scène : l'image se cadre au-dessus d'elle
  const barre = useRef<HTMLElement>(null)
  const [bas, setBas] = useState(0)
  useLayoutEffect(() => {
    const b = barre.current
    if (!b) return
    const o = new ResizeObserver(() => setBas(getComputedStyle(b).position === 'absolute' ? b.offsetHeight + 24 : 0))
    o.observe(b)
    return () => o.disconnect()
  }, [])

  const deposer = useCallback((f: File[]) => agir(f.length > 1 ? `Lecture de ${f.length} documents…` : 'Lecture du document…', () => api.deposer(id, f)), [agir, id])
  const pret = useCallback(() => setAvatar('pret'), [])
  const echec = useCallback(() => setAvatar('erreur'), [])

  const doc = dossier?.documents.find((x) => x.id === affiche)
  const page = useMemo<Page>(() => (doc
    ? { id: doc.id, url: doc.image_url, l: doc.largeur, h: doc.hauteur, zones: doc.champs.flatMap((c) => (c.bbox ? [{ id: c.id, bbox: c.bbox }] : [])) }
    : { id: LISTE, url: null, ...PAGE, zones: (dossier?.pieces ?? []).map((p) => ({ id: p.id, bbox: p.bbox })) }), [doc, dossier])

  const voirChamp = useCallback((d: Document, c: Champ) => {
    if (c.bbox) designer({ document_id: d.id, champ: c.nom, bbox: c.bbox })
  }, [designer])
  const voirPiece = useCallback((pid: string) => {
    const p = dossier?.pieces.find((x) => x.id === pid)
    if (!p) return
    if (p.demandes.length) { dernieres.current = p.demandes; void dire(p.demandes) }
    else if (p.document_id) { couper(); setAffiche(p.document_id) }
  }, [couper, dire, dossier])
  const toucher = useCallback((zone: string) => {
    const c = doc?.champs.find((x) => x.id === zone)
    if (doc && c) voirChamp(doc, c)
    else if (!travail) voirPiece(zone)
  }, [doc, travail, voirChamp, voirPiece])

  const lache = (e: DragEvent) => {
    e.preventDefault()
    setGlisse(false)
    const f = [...e.dataTransfer.files]
    if (dossier && !travail && f.length) void deposer(f)
  }
  const envoyer = () => {
    const t = question.trim()
    if (!t) return champ.current?.focus()
    setQuestion('')
    poser.current(t)
  }
  const dicter = () => {
    if (micro.phase === 'ecoute') return micro.finir()
    couper()
    setErreur(null)
    void micro.commencer()
  }
  const { moment } = conversation
  const attitude = travail || v.phase === 'prepare' || moment === 'transcrit' ? 'pense' : moment === 'ecoute' || moment === 'entend' || micro.phase === 'ecoute' ? 'ecoute' : null
  const niveau = useCallback(() => Math.max(lecteur.niveau(), conversation.niveau()), [lecteur, conversation.niveau])

  return (
    <main className={avatar === 'charge' ? 'charge' : ''} onDragOver={(e) => { e.preventDefault(); if (dossier) setGlisse(true) }} onDragLeave={(e) => { if (!e.relatedTarget) setGlisse(false) }} onDrop={lache}>
      <div className="plateau">
        <div className="scene">
          <Scene etat={v.etat} page={page} dossier={dossier} lecteur={lecteur} attitude={attitude} bas={bas} onProgres={setProgres} onPret={pret} onErreur={echec} onChamp={toucher} />
        </div>
        {avatar === 'charge' && <div className="attente" role="status"><p>L’avatar arrive…</p><span className="jauge"><i style={{ transform: `scaleX(${progres})` }} /></span></div>}
        {avatar === 'erreur' && <p className="attente" role="alert">L’avatar n’a pas pu être chargé. Lancez scripts/installer.ps1, puis rechargez la page.</p>}
        <Barre ref={barre} mode={mode} onMode={changerMode} dossier={!!dossier} avatarPret={avatar !== 'charge'} sonBloque={sonBloque}
          phase={v.phase} travail={travail} moment={moment} niveau={niveau} sousTitre={v.sousTitre} entendu={entendu} citations={citations} avertissement={avertissement} erreur={v.erreur ?? refus}
          rejouable={dernieres.current.length > 0} question={question} onQuestion={setQuestion} onEnvoyer={envoyer} champ={champ} dictee={micro} onDicter={dicter}
          onOuvrir={decrocher} onFermer={raccrocher} onCouper={couper}
          onRejouer={() => (dossier ? void dire(dernieres.current) : presenter())} />
      </div>
      <aside className="panneau verre" aria-label="Dossier">
        {dossier ? (
          <PanneauDossier d={dossier} occupe={!!travail} affiche={affiche} voix={v.voix}
            onMotif={(m) => void agir('Je prépare la liste…', () => api.motif(id, m))} onFichiers={(f) => void deposer(f)}
            onPiece={(p) => voirPiece(p.id)} onAfficher={(x) => { couper(); setAffiche(x) }} onChamp={voirChamp}
            onCorriger={(c, valeur) => void agir('Je vérifie…', () => api.corriger(id, c.id, valeur))}
            onType={(doc, type) => void agir('Je relis ce document…', () => api.identifier(id, doc.id, type))}
            onValider={() => void agir('Je prépare le fichier…', () => api.valider(id, dossier.version, dossier.confirmations.length))}
            onSupprimer={() => { void api.supprimer(id).then(() => { oublier(); setSousTitre('Votre dossier est supprimé. Vous pouvez en commencer un autre.') }).catch((e: Error) => setErreur(e.message)) }} />
        ) : <Accueil voix={mode === 'voix'} bloque={avatar === 'charge' || !!travail} onChoisir={choisir} />}
      </aside>
      {glisse && <p className="lacher">Lâchez vos documents ici</p>}
    </main>
  )
}
