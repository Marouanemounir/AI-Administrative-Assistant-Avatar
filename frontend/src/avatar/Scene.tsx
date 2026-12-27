import { VRMLoaderPlugin, VRMUtils, type VRM } from '@pixiv/three-vrm'
import { Canvas, useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import { useEffect, useMemo, useRef, useState } from 'react'
import { CanvasTexture, Group, MathUtils, PerspectiveCamera, SRGBColorSpace, Texture, TextureLoader, Vector3, type Mesh } from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import type { Bbox, Cible, Dossier, Expression, Geste } from '../contrat'
import { dessinerListe, LISTE } from '../document'
import type { Lecteur } from '../lecteur'
import { cadrer, doigt, FEUILLE, placer, versPage, type Cadre } from './cadre'
import { Pilote } from './Pilote'

const AVATAR_X = 0.36

export interface Etat { geste: Geste; expression: Expression; cible: Cible | null; numero: number }
export interface Page { id: string; url: string | null; l: number; h: number; zones: { id: string; bbox: Bbox }[] }
interface Props { etat: Etat; page: Page; dossier: Dossier | null; lecteur: Lecteur; onPret: () => void; onErreur: () => void; onChamp: (id: string) => void }

/** Le document et le champ montrés. « page » : tout le document, sans zone précise. */
const zoneDe = (page: Page, c: Cible | null): Bbox | null => (c && c.document_id === page.id && c.champ !== 'page' ? c.bbox : null)
/** La liste est déjà lisible en entier : on n'y zoome pas. */
const cadreDe = (page: Page, zone: Bbox | null) => cadrer(page, page.id === LISTE ? null : zone)

function Avatar({ etat, page, lecteur, onPret, onErreur }: Omit<Props, 'onChamp' | 'dossier'>) {
  const [vrm, setVrm] = useState<VRM | null>(null)
  const pilote = useRef<Pilote | null>(null)

  useEffect(() => {
    let vivant = true
    let charge: VRM | null = null
    const loader = new GLTFLoader()
    loader.register((p) => new VRMLoaderPlugin(p))
    loader.loadAsync('/avatar/exemple.vrm').then((g) => {
      const v = g.userData.vrm as VRM
      if (!vivant) return VRMUtils.deepDispose(v.scene)
      charge = v
      VRMUtils.rotateVRM0(v)
      v.scene.position.x = AVATAR_X
      pilote.current = new Pilote(v, matchMedia('(prefers-reduced-motion: reduce)').matches)
      if (import.meta.env.DEV) Object.assign(window, { __pilote: pilote.current })
      setVrm(v)
      onPret()
    }).catch(() => vivant && onErreur())
    return () => {
      vivant = false
      pilote.current = null
      if (charge) VRMUtils.deepDispose(charge.scene)
    }
  }, [onPret, onErreur])

  useEffect(() => {
    const p = pilote.current
    if (!p) return
    p.geste = etat.geste
    p.expression = etat.expression
    const zone = zoneDe(page, etat.cible)
    const d = zone && doigt(cadreDe(page, zone), zone)
    p.cible = d ? new Vector3(d.x, d.y, FEUILLE.z + 0.02) : null
    p.recommencer()
  }, [etat, page, vrm])

  useFrame(({ camera }, dt) => pilote.current?.update(dt, lecteur.bouche(), camera.position))
  return vrm && <primitive object={vrm.scene} />
}

/** Garde les images déjà vues : passer d'un document à l'autre est immédiat. */
function useTextureDe(page: Page, dossier: Dossier | null): Texture | null {
  const { gl } = useThree()
  const cache = useRef(new Map<string, Texture>())
  const [vue, setVue] = useState<{ cle: string; t: Texture } | null>(null)
  const cle = page.url ?? `${LISTE}${dossier?.id}${dossier?.version}`

  useEffect(() => {
    let vivant = true
    const pret = (t: Texture) => {
      if (!vivant) return t.dispose()
      t.colorSpace = SRGBColorSpace
      t.anisotropy = gl.capabilities.getMaxAnisotropy()
      cache.current.set(cle, t)
      setVue({ cle, t })
    }
    const deja = cache.current.get(cle)
    if (deja) setVue({ cle, t: deja })
    else if (page.url) new TextureLoader().loadAsync(page.url).then(pret).catch(() => null)
    // La police doit être prête avant de dessiner, sinon le texte change de forme
    else Promise.all([400, 600, 700].map((w) => document.fonts.load(`${w} 40px "Public Sans Variable"`))).catch(() => null).then(() => pret(new CanvasTexture(dessinerListe(dossier))))
    return () => { vivant = false }
  }, [cle, page.url, dossier, gl])

  // Les images d'un ancien document ne restent pas en mémoire
  useEffect(() => {
    const utiles = new Set([cle, ...(dossier?.documents ?? []).map((d) => d.image_url)])
    for (const [k, t] of cache.current) if (!utiles.has(k) && k !== vue?.cle) { t.dispose(); cache.current.delete(k) }
  }, [cle, dossier, vue])
  useEffect(() => {
    const c = cache.current
    return () => { for (const t of c.values()) t.dispose(); c.clear() }
  }, [])
  return vue?.cle === cle ? vue.t : null
}

function Feuille({ etat, page, dossier, onChamp }: Pick<Props, 'etat' | 'page' | 'dossier' | 'onChamp'>) {
  const texture = useTextureDe(page, dossier)
  const { gl } = useThree()
  const groupe = useRef<Group>(null)
  const surligneur = useRef<Mesh>(null)
  const zone = useMemo(() => zoneDe(page, etat.cible), [page, etat.cible])
  const but = useMemo(() => cadreDe(page, zone), [page, zone])
  const vu = useRef<Cadre>(but)
  const tire = useRef(0)

  useEffect(() => { vu.current = cadreDe(page, null) }, [page.id])
  useEffect(() => { tire.current = 0 }, [zone])
  useFrame((_, dt) => {
    // La feuille glisse vers l'avatar et s'agrandit autour du champ, en douceur
    const c = vu.current
    const k = matchMedia('(prefers-reduced-motion: reduce)').matches ? 1e3 : 7
    for (const n of ['x', 'y', 'u', 'v', 'cote'] as const) c[n] = MathUtils.damp(c[n], but[n], k, dt)
    c.l = but.l
    c.h = but.h
    groupe.current?.position.set(c.x, c.y, FEUILLE.z)
    texture?.repeat.set(c.cote, c.cote)
    texture?.offset.set(c.u, 1 - c.v - c.cote)
    const m = surligneur.current
    if (!m || !zone) return
    // Le trait de surligneur se tire de gauche à droite
    tire.current = MathUtils.damp(tire.current, 1, 5, dt)
    const p = placer(c, zone)
    m.scale.set(Math.max(0.001, p.l * tire.current), p.h, 1)
    m.position.set(p.x - (p.l * (1 - tire.current)) / 2, p.y, FEUILLE.z + 0.003)
  })

  const clic = (e: ThreeEvent<MouseEvent>) => {
    if (!e.uv) return
    const [x, y] = versPage(vu.current, e.uv.x, 1 - e.uv.y)
    const z = page.zones.find(({ bbox: [x1, y1, x2, y2] }) => x >= x1 && x <= x2 && y >= y1 && y <= y2)
    if (z) onChamp(z.id)
  }
  return (
    <group>
      <group ref={groupe}>
        <mesh position={[0.008, -0.01, -0.004]}>
          <planeGeometry args={[but.l, but.h]} />
          <meshBasicMaterial color="#8fb0ad" />
        </mesh>
        <mesh onClick={clic} onPointerOver={() => { gl.domElement.style.cursor = 'pointer' }} onPointerOut={() => { gl.domElement.style.cursor = '' }}>
          <planeGeometry args={[but.l, but.h]} />
          <meshBasicMaterial key={texture?.uuid ?? 'vide'} map={texture} color={texture ? '#ffffff' : '#fdfefd'} toneMapped={false} />
        </mesh>
      </group>
      {zone && (
        <mesh ref={surligneur}>
          <planeGeometry args={[1, 1]} />
          <meshBasicMaterial color="#ffd62e" transparent opacity={0.45} depthWrite={false} toneMapped={false} />
        </mesh>
      )}
    </group>
  )
}

/** Garde la feuille et l'avatar visibles, du téléphone au grand écran. */
function Cadrage() {
  const { camera, size } = useThree()
  useEffect(() => {
    const c = camera as PerspectiveCamera
    const [l, h] = [1.72, 0.98]
    const demi = Math.tan(MathUtils.degToRad(c.fov / 2))
    const z = Math.max(h / 2 / demi, l / 2 / (demi * (size.width / size.height)))
    c.position.set(-0.14, 1.22, z)
    c.lookAt(-0.14, 1.22, 0)
    c.updateProjectionMatrix()
  }, [camera, size])
  return null
}

export function Scene(props: Props) {
  return (
    <Canvas camera={{ fov: 24, near: 0.1, far: 20 }} dpr={[1, 2]} flat aria-label="Avatar d'accueil à côté du document">
      <color attach="background" args={['#b9d3cf']} />
      <ambientLight intensity={1.6} />
      <directionalLight position={[0.6, 2.2, 2.5]} intensity={1.7} />
      <Cadrage />
      <Feuille {...props} />
      <Avatar {...props} />
    </Canvas>
  )
}
