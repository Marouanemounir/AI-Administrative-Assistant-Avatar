const TRACES = {
  micro: 'M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3ZM6 11a6 6 0 0 0 12 0M12 17v4',
  micro_coupe: 'M9 9v2a3 3 0 0 0 4.6 2.5M15 10V6a3 3 0 0 0-5.7-1.3M6 11a6 6 0 0 0 9.3 5M18 11a6 6 0 0 1-.4 2.1M12 17v4M4 4l16 16',
  stop: 'M8 8h8v8H8z',
  son: 'M4 10v4h3l5 4V6L7 10H4ZM15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11',
  rejouer: 'M5 12a7 7 0 1 0 2.2-5.1M5 4v4h4',
  envoyer: 'M12 19V5M6 11l6-6 6 6',
  ajouter: 'M12 5v14M5 12h14',
  ok: 'M5 12.5l4.5 4.5L19 7.5',
  manquante: 'M7 12h10',
  a_corriger: 'M12 6.5v7M12 17.2v.3',
  a_verifier: 'M9 9.2a3 3 0 1 1 4.3 2.7c-.9.5-1.3 1-1.3 2M12 17.2v.3',
  retour: 'M14.5 6 8.5 12l6 6',
  suite: 'M9.5 6l6 6-6 6',
  telecharger: 'M12 4v11M7 10.5l5 5 5-5M5 20h14',
  passeport: 'M6 3.5h11a1.5 1.5 0 0 1 1.5 1.5v14a1.5 1.5 0 0 1-1.5 1.5H6zM8.5 3.5v17M13.5 8a2.6 2.6 0 1 0 0 5.200 2.600 2.600 0 1 0 0-5.200ZM11.500 16.500h4',
  cnie: 'M3.500 6h17v12h-17zM8 9.300a1.700 1.700 0 1 0 0 3.400 1.700 1.700 0 1 0 0-3.400ZM5.700 15.500c.5-1.300 4.100-1.300 4.600 0M13 10h5M13 13h5',
  permis: 'M3.500 7.500h17v9h-17zM6 14.500v-2l1.300-2.700h4l1.300 2.700v2zM15 10.500h3M15 13.500h3',
} as const

export type NomIcone = keyof typeof TRACES

/** Icône décorative : le bouton ou le texte à côté porte toujours le sens. */
export const Icone = ({ nom }: { nom: NomIcone }) => (
  <svg className="icone" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" focusable="false"><path d={TRACES[nom]} /></svg>
)
