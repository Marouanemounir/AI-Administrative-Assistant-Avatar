import { VRMLoaderPlugin, VRMUtils, type VRM } from '@pixiv/three-vrm'
import { Canvas, useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import { useEffect, useMemo, useRef, useState } from 'react'
import { CanvasTexture, Group, MathUtils, PerspectiveCamera, SRGBColorSpace, Texture, TextureLoader, Vector3, type Mesh, type MeshBasicMaterial } from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import type { Bbox, Cible, Dossier, Expression, Geste } from '../contrat'
import { dessinerListe, LISTE } from '../document'
import type { Lecteur } from '../lecteur'
import { cadrer, doigt, FEUILLE, placer, versPage, type Cadre } from './cadre'
import { BORD, feuilleArrondie, fondNiche, moulure, niche, ombreDouce } from './decor'
import { Pilote, type Attitude } from './Pilote'

const AVATAR_X = 0.36

export interface Etat { geste: Geste; expression: Expression; cible: Cible | null; numero: number }
export interface Page { id: string; url: string | null; l: number; h: number; zones: { id: string; bbox: Bbox }[] }
interface Props { etat: Etat; page: Page; dossier: Dossier | null; lecteur: Lecteur; attitude: Attitude; bas: number; onProgres: (part: number) => void; onPret: () => void; onErreur: () => void; onChamp: (id: string) => void }

/** Le document et le champ montrés. « page » : tout le document, sans zone précise. */
const zoneDe = (page: Page, c: Cible | null): Bbox | null => (c && c.document_id === page.id && c.champ !== 'page' ? c.bbox : null)
/** La liste est déjà lisible en entier : on n'y zoome pas. */
const cadreDe = (page: Page, zone: Bbox | null) => cadrer(page, page.id === LISTE ? null : zone)

const calme = () => matchMedia('(prefers-reduced-motion: reduce)').matches

function Avatar({ etat, page, lecteur, attitude, onProgres, onPret, onErreur }: Omit<Props, 'onChamp' | 'dossier' | 'bas'>) {
  const [vrm, setVrm] = useState<VRM | null>(null)
  const pilote = useRef<Pilote | null>(null)

  useEffect(() => {
    let vivant = true
    let charge: VRM | null = null
    const loader = new GLTFLoader()
    loader.register((p) => new VRMLoaderPlugin(p))
    loader.loadAsync('/avatar/exemple.vrm', (e) => { if (vivant && e.lengthComputable) onProgres(e.loaded / e.total) }).then((g) => {
      const v = g.userData.vrm as VRM
      if (!vivant) return VRMUtils.deepDispose(v.scene)
      charge = v
      VRMUtils.rotateVRM0(v)
      v.scene.position.x = AVATAR_X
      pilote.current = new Pilote(v, calme())
      if (import.meta.env.DEV) Object.assign(window, { __pilote: pilote.current })
      setVrm(v)
      onPret()
    }).catch(() => vivant && onErreur())
    return () => {
      vivant = false
      pilote.current = null
      if (charge) VRMUtils.deepDispose(charge.scene)
    }
  }, [onProgres, onPret, onErreur])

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
  useEffect(() => { if (pilote.current) pilote.current.attitude = attitude }, [attitude, vrm])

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
  const papier = useRef<MeshBasicMaterial>(null)
  const ombre = useRef<MeshBasicMaterial>(null)
  const arrivee = useRef(0)
  const zone = useMemo(() => zoneDe(page, etat.cible), [page, etat.cible])
  const but = useMemo(() => cadreDe(page, zone), [page, zone])
  const vu = useRef<Cadre>(but)
  const tire = useRef(0)
  const forme = useMemo(() => feuilleArrondie(but.l, but.h), [but.l, but.h])
  const flou = useMemo(ombreDouce, [])
  useEffect(() => () => forme.dispose(), [forme])
  useEffect(() => () => flou.dispose(), [flou])

  useEffect(() => { vu.current = cadreDe(page, null) }, [page.id])
  useEffect(() => { tire.current = 0 }, [zone])
  useFrame((_, dt) => {
    // La feuille glisse vers l'avatar et s'agrandit autour du champ, en douceur
    const c = vu.current
    const k = calme() ? 1e3 : 7
    // À l'ouverture du dossier, la feuille arrive depuis la gauche
    arrivee.current = MathUtils.damp(arrivee.current, 1, calme() ? 1e3 : 4, dt)
    if (papier.current) papier.current.opacity = arrivee.current
    if (ombre.current) ombre.current.opacity = arrivee.current * 0.8
    for (const n of ['x', 'y', 'u', 'v', 'cote'] as const) c[n] = MathUtils.damp(c[n], but[n], k, dt)
    c.l = but.l
    c.h = but.h
    groupe.current?.position.set(c.x - (1 - arrivee.current) * 0.22, c.y, FEUILLE.z)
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
        <mesh position={[0.006, -0.024, -0.006]}>
          <planeGeometry args={[but.l / (1 - 2 * BORD), but.h / (1 - 2 * BORD)]} />
          <meshBasicMaterial ref={ombre} map={flou} transparent opacity={0} depthWrite={false} toneMapped={false} />
        </mesh>
        <mesh onClick={clic} onPointerOver={() => { gl.domElement.style.cursor = 'pointer' }} onPointerOut={() => { gl.domElement.style.cursor = '' }}>
          <primitive object={forme} attach="geometry" />
          <meshBasicMaterial ref={papier} key={texture?.uuid ?? 'vide'} map={texture} color={texture ? '#ffffff' : '#fdfefd'} transparent toneMapped={false} />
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

/** Niche derrière l'avatar. Fixe : la profondeur vient du mouvement de la caméra. */
function Niche() {
  const d = useMemo(() => ({ fond: niche(), bord: moulure(), peinture: fondNiche() }), [])
  useEffect(() => () => { d.fond.dispose(); d.bord.dispose(); d.peinture.dispose() }, [d])
  return (
    <group position={[AVATAR_X, 0, -0.34]}>
      <mesh geometry={d.fond}><meshBasicMaterial map={d.peinture} toneMapped={false} /></mesh>
      <mesh geometry={d.bord} position={[0, 0, 0.002]}><meshBasicMaterial color="#f3f8f6" toneMapped={false} /></mesh>
    </group>
  )
}

/** Ce qui doit rester visible, en mètres : l'avatar seul à l'accueil, puis la feuille à côté de lui. */
const VUES = { accueil: { x: AVATAR_X, y: 1.31, l: 0.84, h: 0.86 }, dossier: { x: -0.14, y: 1.22, l: 1.76, h: 0.98 } }

/** La caméra glisse d'une vue à l'autre. `bas` : pixels cachés par la barre du bas, que l'image évite. */
function Cadrage({ vue, bas }: { vue: keyof typeof VUES; bas: number }) {
  const { camera, size } = useThree()
  const c = useRef<{ x: number; y: number; z: number; bas: number } | null>(null)
  useFrame((_, dt) => {
    const p = camera as PerspectiveCamera
    const v = VUES[vue]
    const cache = Math.min(bas, size.height * 0.5)
    const demi = Math.tan(MathUtils.degToRad(p.fov / 2))
    // Mètres par pixel : la plus grande des deux contraintes, largeur ou hauteur libre
    const echelle = Math.max(v.h / (size.height - cache), v.l / size.width)
    const but = { x: v.x, y: v.y, z: (echelle * size.height) / 2 / demi, bas: cache }
    if (!c.current || calme()) c.current = but
    else for (const n of ['x', 'y', 'z', 'bas'] as const) c.current[n] = MathUtils.damp(c.current[n], but[n], 3.6, dt)
    p.position.set(c.current.x, c.current.y, c.current.z)
    p.rotation.set(0, 0, 0)
    p.setViewOffset(size.width, size.height, 0, c.current.bas / 2, size.width, size.height)
  })
  return null
}

export function Scene(props: Props) {
  return (
    <Canvas camera={{ fov: 24, near: 0.1, far: 20 }} dpr={[1, 2]} flat aria-label="Avatar d’accueil à côté du document">
      <ambientLight intensity={1.5} />
      <directionalLight position={[-0.8, 2.4, 2.4]} intensity={1.75} />
      <directionalLight position={[1.4, 1.8, -1.2]} intensity={0.9} color="#d9f0ec" />
      <Cadrage vue={props.dossier ? 'dossier' : 'accueil'} bas={props.bas} />
      <Niche />
      {props.dossier && <Feuille {...props} />}
      <Avatar {...props} />
    </Canvas>
  )
}
