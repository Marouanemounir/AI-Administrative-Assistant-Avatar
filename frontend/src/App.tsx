import { useCallback, useEffect, useMemo, useRef, useState, type DragEvent } from 'react'
import { api, ErreurApi } from './api'
import { Scene, type Page } from './avatar/Scene'
import type { Champ, Citation, Demande, Document, Dossier, Tour } from './contrat'
import { LISTE, PAGE } from './document'
import { PanneauDossier } from './Dossier'
import { DUREE_MAX, useMicro } from './useMicro'
import { useVoix } from './useVoix'

const CLE = 'dossier' // seulement l'identifiant : les données restent sur le serveur

export function App() {
  const [avatar, setAvatar] = useState<'charge' | 'pret' | 'erreur'>('charge')
  const [dossier, setDossier] = useState<Dossier | null>(null)
  const [affiche, setAffiche] = useState(LISTE)
  const [travail, setTravail] = useState<string | null>(null)
  const [question, setQuestion] = useState('')
  const [citations, setCitations] = useState<Citation[]>([])
  const [avertissement, setAvertissement] = useState<string | null>(null)
  const [glisse, setGlisse] = useState(false)
  const dernieres = useRef<Demande[]>([])
  const v = useVoix(setAffiche)
  const { dire, couper, designer, setErreur, setSousTitre } = v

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

  const oublier = useCallback(() => {
    fermerMicro()
    sessionStorage.removeItem(CLE)
    couper()
    setDossier(null)
    setAffiche(LISTE)
    setCitations([])
    setAvertissement(null)
    setSousTitre('')
    dernieres.current = []
  }, [couper, fermerMicro, setSousTitre])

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
  }, [couper, dire, fermerMicro, oublier, setErreur])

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
  const parle = v.phase !== 'repos'
  return (
    <main onDragOver={(e) => { e.preventDefault(); if (dossier) setGlisse(true) }} onDragLeave={(e) => { if (!e.relatedTarget) setGlisse(false) }} onDrop={lache}>
      <div className="accueil">
        <div className="scene">
          <Scene etat={v.etat} page={page} dossier={dossier} lecteur={v.lecteur} onPret={pret} onErreur={echec} onChamp={toucher} />
          {avatar === 'charge' && <p className="attente">L’avatar arrive…</p>}
          {avatar === 'erreur' && <p className="attente" role="alert">L’avatar n’a pas pu être chargé. Lancez scripts/installer.ps1, puis rechargez la page.</p>}
          {glisse && <p className="lacher">Lâchez vos documents ici</p>}
        </div>
        <div className="sous-titre">
          <p aria-live="polite">{travail ?? v.sousTitre}</p>
          {!travail && citations.map((c) => (
            <details key={c.titre} className="source">
              <summary>Source : fiche « {c.titre} »</summary>
              <blockquote>{c.texte}</blockquote>
              <a href={c.url} target="_blank" rel="noreferrer">{c.source}, consulté le {new Date(c.consulte_le).toLocaleDateString('fr-FR')}</a>
            </details>
          ))}
          {!travail && avertissement && <p className="aide">{avertissement}</p>}
        </div>
        <form className="question" onSubmit={(e) => { e.preventDefault(); const t = question.trim(); if (t) { setQuestion(''); void agir('Je cherche…', () => api.demander(id, t)) } }}>
          <label>Votre question
            <input ref={champ} value={question} maxLength={300} disabled={!dossier} readOnly={micro.phase !== 'repos'} placeholder="Où en est mon dossier ?" onChange={(e) => setQuestion(e.target.value)} />
          </label>
          <button type="button" ref={micro.bouton} className={micro.phase === 'ecoute' ? 'micro ouvert' : 'micro'} disabled={!dossier || !!travail || micro.phase === 'ouvre' || micro.phase === 'transcrit'}
            onClick={() => { if (micro.phase === 'ecoute') micro.finir(); else { couper(); setErreur(null); void micro.commencer() } }}>
            {{ repos: 'Parler', ouvre: 'Micro…', ecoute: 'J’ai fini', transcrit: 'J’écris…' }[micro.phase]}
          </button>
          <button disabled={!dossier || !!travail || micro.phase !== 'repos' || !question.trim()}>Demander</button>
          <button type="button" disabled={!parle && !dernieres.current.length} onClick={() => (parle ? couper() : void dire(dernieres.current))}>
            {v.phase === 'prepare' ? 'Annuler la voix' : parle ? 'Couper la parole' : 'Réécouter'}
          </button>
          <p className="aide">Vos questions et votre voix peuvent être envoyées à un service d’IA en ligne (Groq ou Mistral) : ne donnez aucune donnée personnelle.</p>
          <p className="etat" role="status">{micro.phase === 'ecoute' ? `Je vous écoute. Encore ${DUREE_MAX - micro.secondes} s.` : v.phase === 'prepare' ? 'La voix se prépare…' : v.voix}</p>
        </form>
      </div>
      <aside aria-label="Dossier">
        {v.erreur && <p className="erreur" role="alert">{v.erreur}</p>}
        {dossier ? (
          <PanneauDossier d={dossier} occupe={!!travail} affiche={affiche}
            onMotif={(m) => void agir('Je prépare la liste…', () => api.motif(id, m))} onFichiers={(f) => void deposer(f)}
            onPiece={(p) => voirPiece(p.id)} onAfficher={(x) => { couper(); setAffiche(x) }} onChamp={voirChamp}
            onCorriger={(c, valeur) => void agir('Je vérifie…', () => api.corriger(id, c.id, valeur))}
            onType={(doc, type) => void agir('Je relis ce document…', () => api.identifier(id, doc.id, type))}
            onValider={() => void agir('Je prépare le fichier…', () => api.valider(id, dossier.version, dossier.confirmations.length))}
            onSupprimer={() => { void api.supprimer(id).then(oublier).catch((e: Error) => setErreur(e.message)) }} />
        ) : (
          <>
            <header><h1>Préparer un dossier administratif</h1></header>
            <p>Déposez vos documents. L’avatar les lit, vous montre ce qui manque et prépare un dossier que vous validez.</p>
            <section className="demarches">
              <h2>Quelle est votre démarche ?</h2>
              {([['passeport', 'Passeport'], ['cnie', 'Carte d’identité'], ['permis', 'Permis de conduire']] as const).map(([k, t]) => (
                <button key={k} className="grand" disabled={avatar === 'charge' || !!travail} onClick={() => void agir('J’arrive…', () => api.creer(k))}>{t}</button>
              ))}
            </section>
            <p className="aide">Projet étudiant : utilisez seulement des documents fictifs. Des spécimens sont fournis dans le dossier donnees/specimens.</p>
          </>
        )}
      </aside>
    </main>
  )
}
