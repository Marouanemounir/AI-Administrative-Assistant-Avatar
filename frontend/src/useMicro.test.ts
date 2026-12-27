import { describe, expect, it } from 'vitest'
import { messageMicro } from './useMicro'

const erreur = (name: string) => Object.assign(new Error('x'), { name })

describe('micro', () => {
  it.each([['NotAllowedError', 'bloqué'], ['NotFoundError', 'Aucun micro'], ['NotReadableError', 'autre application'], ['TypeError', 'navigateur']])('%s : dit quoi faire', (nom, attendu) => {
    expect(messageMicro(erreur(nom))).toContain(attendu)
    expect(messageMicro(erreur(nom))).toContain('crivez votre question')
  })
})
