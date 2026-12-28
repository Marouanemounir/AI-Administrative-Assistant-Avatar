import type { Demarche } from './contrat'
import { Icone } from './Icone'

const DEMARCHES: [Demarche, string, string][] = [
  ['passeport', 'Passeport', 'Première demande, renouvellement, perte ou vol'],
  ['cnie', 'Carte d’identité', 'Personne majeure ou enfant mineur'],
  ['permis', 'Permis de conduire', 'Abîmé, expiré, perdu ou volé'],
]

export function Accueil({ voix, bloque, onChoisir }: { voix: boolean; bloque: boolean; onChoisir: (d: Demarche) => void }) {
  return (
    <div className="page accueil">
      <header>
        <h1>Votre dossier, vérifié avant le guichet</h1>
        <p>Déposez vos documents. L’avatar les lit, vous montre ce qui manque et prépare un dossier que vous validez.</p>
      </header>
      <section aria-labelledby="choix">
        <h2 id="choix">Quelle est votre démarche ?</h2>
        <ul className="demarches">
          {DEMARCHES.map(([k, nom, cas]) => (
            <li key={k}>
              <button className="demarche" disabled={bloque} onClick={() => onChoisir(k)}>
                <Icone nom={k as 'passeport' | 'cnie' | 'permis'} />
                <span><strong>{nom}</strong><small>{cas}</small></span>
                <Icone nom="suite" />
              </button>
            </li>
          ))}
        </ul>
        {voix && <p className="aide">Après ce choix, le micro s’ouvre et vous parlez directement. Votre navigateur vous demandera l’autorisation.</p>}
      </section>
      <p className="aide">Projet étudiant : utilisez seulement des documents fictifs. Des spécimens sont fournis dans le dossier donnees/specimens. L’avatar parle avec une voix de synthèse.</p>
    </div>
  )
}
