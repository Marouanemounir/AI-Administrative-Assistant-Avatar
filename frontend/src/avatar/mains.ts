import type { VRMHumanBoneName } from '@pixiv/three-vrm'

/** Forme de la main : détendue, ouverte (saluer, expliquer) ou index tendu. */
export type Main = 'detendue' | 'ouverte' | 'index'
type Angles = [number, number, number]

const PHALANGES = ['Proximal', 'Intermediate', 'Distal'] as const
/** Pli de chaque phalange : l'auriculaire se ferme toujours un peu plus que l'index. */
const PLIS: Record<Main, Record<'Index' | 'Middle' | 'Ring' | 'Little', number>> = {
  detendue: { Index: 0.2, Middle: 0.27, Ring: 0.32, Little: 0.36 },
  ouverte: { Index: 0.06, Middle: 0.11, Ring: 0.16, Little: 0.2 },
  index: { Index: 0, Middle: 1.35, Ring: 1.35, Little: 1.35 },
}
/**
 * Au repos du squelette, le pouce est écarté à 45° : sans pli, une main à demi fermée fait un « pouce levé ».
 * `oppose` le descend vers la paume, les autres angles le ramènent le long de l'index.
 */
const POUCES: Record<Main, { oppose: number; base: number; milieu: number; bout: number }> = {
  detendue: { oppose: 0.35, base: 0.3, milieu: 0.2, bout: 0.25 },
  ouverte: { oppose: 0.2, base: 0.22, milieu: 0.1, bout: 0.12 },
  index: { oppose: 0.75, base: 0.35, milieu: 0.45, bout: 0.6 },
}

/** Angles des quinze os d'une main, en radians. Les deux mains sont symétriques. */
export function doigtsDe(cote: 'left' | 'right', main: Main): [VRMHumanBoneName, Angles][] {
  const s = cote === 'left' ? 1 : -1
  const p = POUCES[main]
  return [
    ...Object.entries(PLIS[main]).flatMap(([d, z]) => PHALANGES.map((ph) => [`${cote}${d}${ph}`, [0, 0, -s * z]] as [VRMHumanBoneName, Angles])),
    [`${cote}ThumbMetacarpal`, [p.oppose, s * p.base, 0]],
    [`${cote}ThumbProximal`, [0, s * p.milieu, 0]],
    [`${cote}ThumbDistal`, [0, s * p.bout, 0]],
  ]
}
