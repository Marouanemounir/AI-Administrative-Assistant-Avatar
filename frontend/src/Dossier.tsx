import { useEffect, useState } from 'react'
import { api } from './api'
import type { Champ, Document, Dossier, Motif, Piece, TypeChoisi } from './contrat'
import { ETATS, LISTE } from './document'

const VERDICTS = { COMPLET: ['Complet', 'ok'], INCOMPLET: ['Incomplet', 'non'], 'À VÉRIFIER': ['À vérifier', 'doute'] } as const
const SEUIL = 0.9 // même valeur que backend/app/regles

interface Props {
  d: Dossier
  occupe: boolean
  affiche: string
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
  return (
    <>
      <header>
        <h1>{d.nom[0].toUpperCase() + d.nom.slice(1)}</h1>
        {d.verdict && <p className={`verdict ${VERDICTS[d.verdict][1]}`} role="status">{d.valide ? 'Complet et validé' : VERDICTS[d.verdict][0]}</p>}
      </header>

      <fieldset className="motifs" disabled={p.occupe}>
        <legend>{d.demarche === 'cnie' ? 'Pour qui est la carte ?' : 'Votre demande'}</legend>
        {(Object.keys(d.motifs) as Motif[]).map((m) => (
          <label key={m}><input type="radio" name="motif" checked={d.motif === m} onChange={() => p.onMotif(m)} />{d.motifs[m]}</label>
        ))}
      </fieldset>

      <section>
        <h2>Pièces</h2>
        <ul className="pieces">
          {d.pieces.map((x) => (
            <li key={x.id}>
              <button className="piece" disabled={p.occupe} aria-pressed={!!x.document_id && x.document_id === p.affiche} onClick={() => p.onPiece(x)}>
                <span>{x.libelle}</span>
                <strong className={x.etat}>{ETATS[x.etat]}</strong>
                {x.etat !== 'manquante' && x.problemes.map((t) => <small key={t}>{t}</small>)}
              </button>
            </li>
          ))}
          {d.documents.filter((x) => x.type === 'autre' || x.type === 'inconnu').map((x) => (
            <li key={x.id}>
              <button className="piece" aria-pressed={x.id === p.affiche} onClick={() => p.onAfficher(x.id)}>
                <span>{x.libelle}</span><strong className={x.type === 'inconnu' ? 'a_verifier' : 'a_corriger'}>{x.type === 'inconnu' ? 'À identifier' : 'Ignoré'}</strong><small>{x.message}</small>
              </button>
            </li>
          ))}
        </ul>
        <label className={`depot ${p.occupe ? 'inactif' : ''}`}>
          Ajouter des documents
          <input type="file" accept="image/jpeg,image/png" multiple disabled={p.occupe}
            onChange={(e) => { const f = [...(e.target.files ?? [])]; e.target.value = ''; if (f.length) p.onFichiers(f) }} />
        </label>
        <p className="aide">Images JPG ou PNG, plusieurs à la fois. Vous pouvez aussi les glisser sur la page.</p>
        {p.affiche !== LISTE && <button className="lien" onClick={() => p.onAfficher(LISTE)}>Revenir à la liste des pièces</button>}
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
        <button className="lien" onClick={p.onSupprimer}>Supprimer mes données</button>
        <details>
          <summary>Contrôles et outils utilisés</summary>
          <ul>{d.controles.map((c) => <li key={c.id}>{c.libelle} ({c.origine === 'officielle' ? 'exigence officielle' : 'contrôle du projet'}) : {{ ok: 'conforme', echec: 'non conforme', incertain: 'à confirmer', non_evalue: 'pas encore vérifiable' }[c.etat]}</li>)}</ul>
          <ol>{d.journal.map((a, i) => <li key={i}>{a.outil}, {a.ms} ms{a.ok ? '' : ', échec'}</li>)}</ol>
          <p>Source : <a href={d.source.url} target="_blank" rel="noreferrer">{d.source.source}</a>, consulté le {new Date(d.source.consulte_le).toLocaleDateString('fr-FR')}.</p>
        </details>
      </footer>
    </>
  )
}

/** Sans choix fait d'avance : la personne regarde le document, puis répond. */
function ChoixType({ doc, types, occupe, onType }: { doc: Document; types: Dossier['types']; occupe: boolean; onType: (t: TypeChoisi) => void }) {
  const [t, setT] = useState<TypeChoisi | ''>('')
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
  if (doc.type === 'inconnu') return <section><h2>Quel est ce document ?</h2>{choix}</section>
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
        {c.nom === 'signature' ? <span>Tracé peu visible</span> : <input value={v} maxLength={80} onFocus={onVoir} onChange={(e) => setV(e.target.value)} />}
      </label>
      {(doute || v !== c.valeur) && <button disabled={occupe || (c.nom !== 'signature' && !v.trim())}>{c.nom === 'signature' ? 'C’est signé' : v !== (c.valeur ?? '') ? 'Corriger' : 'Confirmer'}</button>}
      {c.corrige && <small>Saisi à la main. Lu par la machine : {c.valeur_lue || 'rien'}.</small>}
    </form>
  )
}

function Validation({ d, occupe, onValider }: { d: Dossier; occupe: boolean; onValider: () => void }) {
  const [coches, setCoches] = useState<boolean[]>(d.confirmations.map(() => false))
  useEffect(() => { document.getElementById('validation')?.scrollIntoView({ block: 'nearest' }) }, [])
  return (
    <section id="validation">
      <h2>{d.titre_brouillon}</h2>
      <dl>{Object.entries(d.brouillon).map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      {d.valide ? (
        <p className="telecharger">
          <a href={api.export(d.id, 'pdf')} download>Télécharger le PDF</a>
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
