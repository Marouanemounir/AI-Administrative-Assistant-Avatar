import { useEffect, useRef, useState } from 'react'
import { api } from './api'
import type { Champ, Document, Dossier, Motif, Piece, TypeChoisi } from './contrat'
import { ETATS, LISTE, origineDuType } from './document'
import { Icone } from './Icone'

const VERDICTS = { COMPLET: ['Complet', 'ok'], INCOMPLET: ['Incomplet', 'non'], 'À VÉRIFIER': ['À vérifier', 'doute'] } as const
const SEUIL = 0.9 // même valeur que backend/app/regles

interface Props {
  d: Dossier
  occupe: boolean
  affiche: string
  /** Voix utilisée et dépense estimée. */
  voix: string | null
  onMotif: (m: Motif) => void
  onFichiers: (f: File[]) => void
  onPiece: (p: Piece) => void
  onAfficher: (id: string) => void
  onChamp: (d: Document, c: Champ) => void
  onCorriger: (c: Champ, valeur: string) => void
  onType: (d: Document, t: TypeChoisi) => void
  onValider: () => void
  onSupprimer: () => void
}

export function PanneauDossier(p: Props) {
  const { d } = p
  const doc = d.documents.find((x) => x.id === p.affiche)
  const recues = d.pieces.filter((x) => x.etat === 'ok').length
  const fenetre = useRef<HTMLDialogElement>(null)
  return (
    <div className="page">
      <header>
        <h1>{d.nom[0].toUpperCase() + d.nom.slice(1)}</h1>
        {d.verdict && <p className={`verdict ${VERDICTS[d.verdict][1]}`} role="status">{d.valide ? 'Complet et validé' : VERDICTS[d.verdict][0]}</p>}
        {d.motif && (
          <div className="avancee">
            <span className="traits" aria-hidden="true">{d.pieces.map((x) => <i key={x.id} className={x.etat} />)}</span>
            <p>{recues} {recues > 1 ? 'pièces reçues' : 'pièce reçue'} sur {d.pieces.length}</p>
          </div>
        )}
      </header>

      <fieldset className="motifs" disabled={p.occupe}>
        <legend>{d.demarche === 'cnie' ? 'Pour qui est la carte ?' : 'Votre demande'}</legend>
        {(Object.keys(d.motifs) as Motif[]).map((m) => (
          <label key={m}><input type="radio" name="motif" checked={d.motif === m} onChange={() => p.onMotif(m)} /><span>{d.motifs[m]}</span></label>
        ))}
      </fieldset>

      <section>
        <h2>Pièces</h2>
        <ul className="pieces">
          {d.pieces.map((x) => (
            <li key={x.id}>
              <button className={`piece ${x.etat}`} disabled={p.occupe} aria-pressed={!!x.document_id && x.document_id === p.affiche} onClick={() => p.onPiece(x)}>
                <Icone nom={x.etat} />
                <span>{x.libelle}</span>
                <strong>{ETATS[x.etat]}</strong>
                <Origine doc={d.documents.find((y) => y.id === x.document_id)} />
                {x.etat !== 'manquante' && x.problemes.map((t) => <small key={t}>{t}</small>)}
              </button>
            </li>
          ))}
          {d.documents.filter((x) => x.type === 'autre' || x.type === 'inconnu').map((x) => (
            <li key={x.id}>
              <button className={`piece ${x.type === 'inconnu' ? 'a_verifier' : 'a_corriger'}`} aria-pressed={x.id === p.affiche} onClick={() => p.onAfficher(x.id)}>
                <Icone nom={x.type === 'inconnu' ? 'a_verifier' : 'a_corriger'} />
                <span>{x.libelle}</span><strong>{x.type === 'inconnu' ? 'À identifier' : 'Ignoré'}</strong><Origine doc={x} /><small>{x.message}</small>
              </button>
            </li>
          ))}
        </ul>
        <label className={`depot ${p.occupe ? 'inactif' : ''}`}>
          <Icone nom="ajouter" />
          <span><strong>Ajouter des documents</strong><small>JPG ou PNG, plusieurs à la fois. Vous pouvez aussi les glisser sur la page.</small></span>
          <input type="file" name="documents" accept="image/jpeg,image/png" multiple disabled={p.occupe}
            onChange={(e) => { const f = [...(e.target.files ?? [])]; e.target.value = ''; if (f.length) p.onFichiers(f) }} />
        </label>
        {p.affiche !== LISTE && <button className="lien" onClick={() => p.onAfficher(LISTE)}><Icone nom="retour" />Revenir à la liste des pièces</button>}
      </section>

      {doc?.lisible && <ChoixType key={`${doc.id}${doc.type}`} doc={doc} types={d.types} occupe={p.occupe} onType={(t) => p.onType(doc, t)} />}

      {doc && doc.champs.length > 0 && (
        <section>
          <h2>{doc.libelle} : ce qui a été lu</h2>
          {doc.champs.map((c) => <LigneChamp key={`${c.id}${c.valeur}${c.corrige}`} c={c} occupe={p.occupe} onVoir={() => p.onChamp(doc, c)} onEnregistrer={(v) => p.onCorriger(c, v)} />)}
        </section>
      )}

      {(d.etape === 'validation' || d.valide) && <Validation key={d.version} d={d} occupe={p.occupe} onValider={p.onValider} />}

      <footer>
        <p>Documents fictifs uniquement. Ils restent en mémoire et sont effacés après une heure sans action.</p>
        <button className="lien" onClick={() => fenetre.current?.showModal()}>Supprimer mes données</button>
        <dialog ref={fenetre} aria-labelledby="supprimer">
          <h2 id="supprimer">Supprimer ce dossier ?</h2>
          <p>Les documents et les corrections sont effacés tout de suite. Vous ne pourrez pas les retrouver.</p>
          <form method="dialog">
            <button>Garder le dossier</button>
            <button className="danger" onClick={p.onSupprimer}>Supprimer le dossier</button>
          </form>
        </dialog>
        <details>
          <summary>Contrôles et outils utilisés</summary>
          <ul>{d.controles.map((c) => <li key={c.id}>{c.libelle} ({c.origine === 'officielle' ? 'exigence officielle' : 'contrôle du projet'}) : {{ ok: 'conforme', echec: 'non conforme', incertain: 'à confirmer', non_evalue: 'pas encore vérifiable' }[c.etat]}</li>)}</ul>
          <ol>{d.journal.map((a, i) => <li key={i}>{a.outil}, {a.ms} ms{a.ok ? '' : ', échec'}</li>)}</ol>
          <p>Source : <a href={d.source.url} target="_blank" rel="noreferrer">{d.source.source}</a>, consulté le {new Date(d.source.consulte_le).toLocaleDateString('fr-FR')}.</p>
          {p.voix && <p>{p.voix}</p>}
        </details>
      </footer>
    </div>
  )
}

function Origine({ doc }: { doc?: Document }) {
  const texte = doc && origineDuType(doc)
  return texte ? <small className="origine">{texte}</small> : null
}

/** Sans choix fait d'avance : la personne regarde le document, puis répond. */
/** Amène à l'écran la partie du panneau qui attend une réponse. Ne renvoie rien : scrollIntoView donne une promesse, que React prendrait pour un nettoyage. */
function amener(id: string) {
  document.getElementById(id)?.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}

function ChoixType({ doc, types, occupe, onType }: { doc: Document; types: Dossier['types']; occupe: boolean; onType: (t: TypeChoisi) => void }) {
  const [t, setT] = useState<TypeChoisi | ''>('')
  useEffect(() => { if (doc.type === 'inconnu') amener('choix-type') }, [doc.id, doc.type])
  const tous = Object.keys(types) as TypeChoisi[]
  const proposes = tous.filter((x) => doc.suggestions.includes(x)).sort((a, b) => doc.suggestions.indexOf(a) - doc.suggestions.indexOf(b))
  const options = (l: TypeChoisi[]) => l.map((x) => <option key={x} value={x}>{types[x]}</option>)
  const choix = (
    <form className={`champ ${doc.type === 'inconnu' ? 'doute' : ''}`} onSubmit={(e) => { e.preventDefault(); if (t) onType(t) }}>
      <label>Type du document
        <select value={t} onChange={(e) => setT(e.target.value as TypeChoisi | '')}>
          <option value="" disabled>Choisir…</option>
          {proposes.length > 0 && <optgroup label="Proposés">{options(proposes)}</optgroup>}
          <optgroup label={proposes.length ? 'Autres types' : 'Types'}>{options(tous.filter((x) => !proposes.includes(x) && x !== doc.type))}</optgroup>
        </select>
      </label>
      <button disabled={occupe || !t}>Enregistrer</button>
    </form>
  )
  if (doc.type === 'inconnu') return <section id="choix-type"><h2>Quel est ce document ?</h2>{choix}</section>
  return <details><summary>{doc.choisi ? 'Type choisi à la main. Le changer' : 'Ce n’est pas le bon type ?'}</summary>{choix}</details>
}

function LigneChamp({ c, occupe, onVoir, onEnregistrer }: { c: Champ; occupe: boolean; onVoir: () => void; onEnregistrer: (v: string) => void }) {
  const [v, setV] = useState(c.valeur ?? '')
  const doute = c.valeur === null || c.confiance < SEUIL
  if (c.nom === 'signature' && !doute) {
    return <button className="champ signature" onClick={onVoir}><span>{c.libelle}</span><strong className={c.valeur ? 'ok' : 'a_corriger'}>{c.valeur ? 'Présente' : 'Absente'}</strong></button>
  }
  return (
    <form className={`champ ${doute ? 'doute' : ''}`} onSubmit={(e) => { e.preventDefault(); onEnregistrer(c.nom === 'signature' ? 'oui' : v) }}>
      <label>{c.libelle}
        {c.nom === 'signature' ? <span>Tracé peu visible</span> : <input name={c.nom} autoComplete="off" spellCheck={false} value={v} maxLength={80} onFocus={onVoir} onChange={(e) => setV(e.target.value)} />}
      </label>
      {(doute || v !== c.valeur) && <button disabled={occupe || (c.nom !== 'signature' && !v.trim())}>{c.nom === 'signature' ? 'C’est signé' : v !== (c.valeur ?? '') ? 'Corriger' : 'Confirmer'}</button>}
      {c.corrige && <small>Saisi à la main. Lu par la machine : {c.valeur_lue || 'rien'}.</small>}
    </form>
  )
}

function Validation({ d, occupe, onValider }: { d: Dossier; occupe: boolean; onValider: () => void }) {
  const [coches, setCoches] = useState<boolean[]>(d.confirmations.map(() => false))
  useEffect(() => amener('validation'), [])
  return (
    <section id="validation">
      <h2>{d.titre_brouillon}</h2>
      <dl>{Object.entries(d.brouillon).map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      {d.valide ? (
        <p className="telecharger">
          <a href={api.export(d.id, 'pdf')} download><Icone nom="telecharger" />Télécharger le PDF</a>
          <a href={api.export(d.id, 'json')} download>Télécharger le JSON</a>
        </p>
      ) : (
        <form onSubmit={(e) => { e.preventDefault(); onValider() }}>
          <p className="aide">La machine ne peut pas vérifier ces points. Confirmez-les vous-même.</p>
          {d.confirmations.map((t, i) => (
            <label key={t} className="coche"><input type="checkbox" checked={coches[i]} onChange={(e) => setCoches(coches.map((x, j) => (j === i ? e.target.checked : x)))} />{t}</label>
          ))}
          <button className="grand" disabled={occupe || !coches.every(Boolean)}>Valider le dossier</button>
        </form>
      )}
    </section>
  )
}
