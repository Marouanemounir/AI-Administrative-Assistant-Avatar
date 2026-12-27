import type { ReactNode, Ref } from 'react'
import type { Citation } from './contrat'
import { Icone, type NomIcone } from './Icone'
import { Onde, type Son } from './Onde'
import { DUREE_MAX } from './parole'
import type { Moment } from './useConversation'
import type { useMicro } from './useMicro'

export type Mode = 'voix' | 'texte'

interface Props {
  ref: Ref<HTMLElement>
  mode: Mode; onMode: (m: Mode) => void
  dossier: boolean
  avatarPret: boolean
  /** Le navigateur a refusé le son avant un premier clic. */
  sonBloque: boolean
  phase: 'repos' | 'prepare' | 'parle'
  travail: string | null
  moment: Moment
  niveau: () => number
  sousTitre: string
  entendu: string | null
  citations: Citation[]
  avertissement: string | null
  erreur: string | null
  rejouable: boolean
  question: string; onQuestion: (q: string) => void; onEnvoyer: () => void
  champ: Ref<HTMLInputElement>
  dictee: ReturnType<typeof useMicro>; onDicter: () => void
  onOuvrir: () => void; onFermer: () => void; onCouper: () => void; onRejouer: () => void
}

const MOMENTS: Record<Moment, string> = {
  fermee: 'Micro éteint', ouvre: 'Autorisez le micro dans votre navigateur…', attend: 'Un instant…',
  ecoute: 'Je vous écoute, parlez', entend: 'Je vous entends…', transcrit: 'Je comprends votre phrase…',
}

/** Ce que dit l'avatar, et la façon de lui répondre : à la voix, ou au clavier. */
export function Barre(p: Props) {
  const occupe = !!p.travail || p.phase === 'prepare' || p.moment === 'transcrit'
  const parle = p.phase !== 'repos'
  const son: Son = p.phase === 'parle' ? 'parle' : occupe ? 'pense' : p.moment === 'ecoute' || p.moment === 'entend' || p.dictee.phase === 'ecoute' ? 'ecoute' : 'repos'
  const etat = p.travail ?? (p.phase === 'prepare' ? 'La voix se prépare…' : p.phase === 'parle' ? 'L’avatar parle'
    : !p.dossier ? (p.sonBloque ? 'Le navigateur attend un clic pour le son' : 'Choisissez une démarche') : MOMENTS[p.moment])

  let action: [NomIcone, string, () => void] | null
  if (parle) action = ['stop', 'Interrompre', p.onCouper]
  else if (!p.dossier) action = ['son', 'Écouter la présentation', p.onRejouer]
  else if (p.moment === 'fermee') action = ['micro', 'Parler à l’avatar', p.onOuvrir]
  else action = ['micro_coupe', 'Couper le micro', p.onFermer]

  return (
    <section className="barre verre" ref={p.ref} aria-label="Conversation avec l’avatar">
      {p.erreur && <p className="erreur" role="alert">{p.erreur}</p>}
      <div className="echange">
        {p.entendu && <p className="vous"><span>Vous</span> {p.entendu}</p>}
        <p className="sous-titre" aria-live="polite">{p.sousTitre || (!p.avatarPret ? 'L’avatar arrive…' : p.dossier ? 'Votre dossier est ouvert. Que voulez-vous faire ?' : '')}</p>
        {!p.travail && p.citations.map((c) => (
          <details key={c.titre} className="source">
            <summary>Source : fiche « {c.titre} »</summary>
            <blockquote>{c.texte}</blockquote>
            <a href={c.url} target="_blank" rel="noreferrer">{c.source}, consulté le {new Date(c.consulte_le).toLocaleDateString('fr-FR')}</a>
          </details>
        ))}
        {!p.travail && p.avertissement && <p className="aide">{p.avertissement}</p>}
      </div>

      {p.mode === 'voix' ? (
        <div className="commandes">
          <button className={`action ${son}`} disabled={!p.avatarPret || (!!p.travail && !parle)} onClick={action[2]}><Icone nom={action[0]} />{action[1]}</button>
          <div className="signal">
            <Onde son={son} niveau={p.niveau} />
            <p role="status">{etat}</p>
          </div>
          {p.dossier && <BoutonIcone nom="rejouer" titre="Réécouter la dernière réponse" bloque={parle || occupe || !p.rejouable} onClick={p.onRejouer} />}
        </div>
      ) : (
        <form className="commandes" onSubmit={(e) => { e.preventDefault(); p.onEnvoyer() }}>
          <div className="saisie">
            <input ref={p.champ} name="question" aria-label="Votre question" autoComplete="off" value={p.question} maxLength={300} disabled={!p.dossier} readOnly={p.dictee.phase !== 'repos'}
              placeholder={p.dossier ? 'Où en est mon dossier ?' : 'Choisissez d’abord une démarche'} onChange={(e) => p.onQuestion(e.target.value)} />
            <button type="button" ref={p.dictee.bouton} className={p.dictee.phase === 'ecoute' ? 'rond ouvert' : 'rond'} disabled={!p.dossier || !!p.travail || p.dictee.phase === 'ouvre' || p.dictee.phase === 'transcrit'}
              aria-label={p.dictee.phase === 'ecoute' ? 'J’ai fini de dicter' : 'Dicter la question'} title={p.dictee.phase === 'ecoute' ? 'J’ai fini de dicter' : 'Dicter la question'} onClick={p.onDicter}>
              <Icone nom={p.dictee.phase === 'ecoute' ? 'stop' : 'micro'} />
            </button>
            <button className="rond envoyer" aria-label="Envoyer la question" title="Envoyer la question" disabled={!p.dossier || !!p.travail || p.dictee.phase !== 'repos'}><Icone nom="envoyer" /></button>
          </div>
          {parle ? <BoutonIcone nom="stop" titre="Interrompre l’avatar" onClick={p.onCouper} /> : <BoutonIcone nom="rejouer" titre="Réécouter la dernière réponse" bloque={!p.rejouable || occupe} onClick={p.onRejouer} />}
          <p className="etat" role="status">{p.dictee.phase === 'ecoute' ? `Je vous écoute. Encore ${DUREE_MAX - p.dictee.secondes} s.` : p.dictee.phase === 'transcrit' ? 'J’écris votre question…' : occupe ? etat : ''}</p>
        </form>
      )}

      <div className="pied">
        <Bascule valeur={p.mode} onChange={p.onMode} />
        <p className="aide">{p.mode === 'voix' ? 'Vos phrases sont transcrites en ligne par Groq' : 'Vos questions sont traitées en ligne'}. Ne donnez aucune donnée personnelle.</p>
      </div>
    </section>
  )
}

function BoutonIcone({ nom, titre, bloque, onClick }: { nom: NomIcone; titre: string; bloque?: boolean; onClick: () => void }) {
  return <button type="button" className="rond seul" aria-label={titre} title={titre} disabled={bloque} onClick={onClick}><Icone nom={nom} /></button>
}

function Bascule({ valeur, onChange }: { valeur: Mode; onChange: (m: Mode) => void }): ReactNode {
  return (
    <fieldset className="segments">
      <legend className="cache">Comment répondre</legend>
      {([['voix', 'À la voix'], ['texte', 'Au clavier']] as const).map(([k, t]) => (
        <label key={k}><input type="radio" name="mode" checked={valeur === k} onChange={() => onChange(k)} /><span>{t}</span></label>
      ))}
    </fieldset>
  )
}
