import { describe, expect, it } from 'vitest'
import { origineDuType } from './document'

const doc = { type: 'cnie', libelle: 'Carte d’identité', confiance: 0.973, choisi: false, par_modele: true } as const

describe('origine du type', () => {
  it('donne le type et la confiance du modèle, sans arrondir vers le haut', () => {
    expect(origineDuType(doc)).toBe('Reconnu par le modèle : Carte d’identité, 97\u00a0%')
    expect(origineDuType({ ...doc, confiance: 0.999 })).toContain('99\u00a0%')
  })
  it('dit que le modèle hésite, ou que le document est hors dossier', () => {
    expect(origineDuType({ ...doc, type: 'inconnu', confiance: 0.42 })).toBe('Le modèle hésite : 42\u00a0%')
    expect(origineDuType({ ...doc, type: 'autre', confiance: 0.87 })).toBe('Hors dossier selon le modèle : 87\u00a0%')
  })
  it('n’attribue pas au modèle un choix humain ni le secours par les titres', () => {
    expect(origineDuType({ ...doc, choisi: true, par_modele: false })).toBe('Type choisi à la main')
    expect(origineDuType({ ...doc, par_modele: false })).toBeNull()
  })
})
