import { useEffect, useMemo } from 'react'
import { AdditiveBlending } from 'three'
import { ALCOVE, ampoule, epaisseur, FENETRE, LAMPE, mobilier, MUR, mur } from './bureau'
import { ciel, fondMur, fondNiche, halo, moulure, niche } from './decor'

/** Le mur va de -4,5 à 5 m en largeur et de -0,5 à 3,4 m en hauteur. */
const surMur = (x: number, y: number): [number, number] => [(x + 4.5) / 9.5, (y + 0.5) / 3.9]

/** Le bureau autour de l'avatar. Sans emblème ni signe officiel. Rien ne bouge : la profondeur vient de la caméra. */
export function Bureau() {
  const d = useMemo(() => ({
    mur: mur(), fond: niche(), arc: epaisseur(), bord: moulure(), meubles: mobilier(), ampoule: ampoule(),
    peinture: fondMur(9.5, 3.9, surMur(FENETRE.x, FENETRE.y), surMur(1.1, 1.75)), niche: fondNiche(), ciel: ciel(), halo: halo(),
  }), [])
  useEffect(() => () => { for (const o of Object.values(d)) o.dispose() }, [d])
  const { x, echelle, fond } = ALCOVE
  return (
    <group>
      <mesh geometry={d.mur} position={[0, 0, MUR]}><meshBasicMaterial map={d.peinture} toneMapped={false} /></mesh>
      <group position={[x, ALCOVE.y, MUR]} scale={[echelle, echelle, echelle]}>
        <mesh geometry={d.fond} position={[0, 0, fond / echelle]}><meshBasicMaterial map={d.niche} toneMapped={false} /></mesh>
        <mesh geometry={d.arc}><meshLambertMaterial color="#7fa9a7" side={2} /></mesh>
        <mesh geometry={d.bord} position={[0, 0, 0.004]}><meshBasicMaterial color="#f3f8f6" toneMapped={false} /></mesh>
      </group>
      <mesh position={[FENETRE.x, FENETRE.y, MUR + 0.006]}>
        <planeGeometry args={[FENETRE.l, FENETRE.h]} />
        <meshBasicMaterial map={d.ciel} toneMapped={false} />
      </mesh>
      <mesh geometry={d.meubles}><meshLambertMaterial vertexColors side={2} /></mesh>
      <mesh geometry={d.ampoule} position={[LAMPE[0], LAMPE[1] + 0.02, LAMPE[2]]}><meshBasicMaterial color="#fff0d2" toneMapped={false} /></mesh>
      <mesh position={[LAMPE[0], LAMPE[1], LAMPE[2] + 0.12]}>
        <planeGeometry args={[0.75, 0.75]} />
        <meshBasicMaterial map={d.halo} transparent blending={AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  )
}
