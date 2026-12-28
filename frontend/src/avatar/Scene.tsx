import { VRMLoaderPlugin, VRMUtils, type VRM } from '@pixiv/three-vrm'
import { Canvas, useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import { useEffect, useMemo, useRef, useState } from 'react'
import { CanvasTexture, Group, MathUtils, NeutralToneMapping, PerspectiveCamera, SRGBColorSpace, Texture, TextureLoader, Vector3, type Mesh, type MeshBasicMaterial } from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import type { Bbox, Cible, Dossier, Expression, Geste } from '../contrat'
import { dessinerListe, LISTE } from '../document'
import type { Lecteur } from '../lecteur'
import { Bureau } from './Mobilier'
import { Amorti, AVATAR_X, flotter, SOURIS, vueChamp, VUES } from './camera'
import { cadrer, doigt, FEUILLE, placer, versPage, type Cadre } from './cadre'
import { BORD, feuilleArrondie, ombreDouce } from './decor'
import { Lumieres } from './Lumieres'
import { habiller } from './matieres'
import { lireMouvements } from './mouvements'
import { Pilote, type Attitude } from './Pilote'

/** Hauteur des yeux pour laquelle le décor, la feuille et la caméra sont réglées. */
const YEUX = 1.45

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
    const charger = (nom: string) => loader.loadAsync(`/avatar/${nom}.vrm`, (e) => { if (vivant && e.lengthComputable) onProgres(e.loaded / e.total) })
    // L'avatar personnel n'est pas dans Git : sans lui, le personnage d'exemple le remplace
    // Les captures Mixamo non plus : sans elles, les gestes calculés prennent le relais
    const captures = fetch('/avatar/mouvements.json').then((r) => r.json()).then(lireMouvements).catch(() => null)
    Promise.all([charger('personnel').catch(() => charger('exemple')), captures]).then(([g, mouvements]) => {
      const v = g.userData.vrm as VRM
      if (!vivant) return VRMUtils.deepDispose(v.scene)
      charge = v
      VRMUtils.rotateVRM0(v)
      // Chaque avatar a sa taille : les yeux arrivent toujours à la même hauteur
      v.scene.updateMatrixWorld(true)
      const yeux = v.humanoid.getRawBoneNode('leftEye')?.getWorldPosition(new Vector3()).y
      if (yeux) v.scene.scale.setScalar(YEUX / yeux)
      v.scene.position.x = AVATAR_X
      habiller(v)
      pilote.current = new Pilote(v, calme())
      if (mouvements) pilote.current.charger(mouvements)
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
        {/* L'ombre du bras sur le papier : on voit que le doigt touche presque la feuille */}
        <mesh position={[0, 0, 0.001]} renderOrder={1} receiveShadow raycast={() => null}>
          <primitive object={forme} attach="geometry" />
          <shadowMaterial color="#0a2d33" transparent opacity={0.2} toneMapped={false} />
        </mesh>
      </group>
      {/* Ordre fixé : sinon, selon l'angle de la caméra, la feuille se dessine par-dessus le surligneur */}
      {zone && (
        <mesh ref={surligneur} renderOrder={2}>
          <planeGeometry args={[1, 1]} />
          <meshBasicMaterial color="#ffd62e" transparent opacity={0.45} depthWrite={false} toneMapped={false} />
        </mesh>
      )}
    </group>
  )
}

/** Pixels de la scène qui passent sous le panneau, sur grand écran : le décor s'y efface. Même valeur que dans `.scene`. */
const sousPanneau = () => (matchMedia('(min-width: 901px)').matches ? 48 : 0)

/** Place de la souris dans la fenêtre, de -1 à 1. Un doigt sur un écran tactile ne compte pas. */
function useSouris() {
  const place = useRef({ x: 0, y: 0 })
  useEffect(() => {
    const bouger = (e: PointerEvent) => {
      if (e.pointerType === 'mouse') place.current = { x: (e.clientX / innerWidth) * 2 - 1, y: 1 - (e.clientY / innerHeight) * 2 }
    }
    const partir = () => { place.current = { x: 0, y: 0 } }
    addEventListener('pointermove', bouger, { passive: true })
    document.documentElement.addEventListener('pointerleave', partir)
    return () => {
      removeEventListener('pointermove', bouger)
      document.documentElement.removeEventListener('pointerleave', partir)
    }
  }, [])
  return place
}

/**
 * La caméra glisse d'une vue à l'autre et s'approche quand l'avatar montre un champ.
 * Elle tourne autour du centre de la vue : l'avatar et la feuille restent en place, le bureau glisse derrière eux.
 * `bas` : pixels cachés par la barre du bas, que l'image évite.
 */
function Cadrage({ dossier, page, etat, bas }: Pick<Props, 'dossier' | 'page' | 'etat' | 'bas'>) {
  const { camera, size } = useThree()
  const souris = useSouris()
  const t = useRef(0)
  const c = useRef<Record<'x' | 'y' | 'z' | 'bas' | 'cote' | 'haut', Amorti> | null>(null)
  const v = useMemo(() => {
    const zone = dossier && etat.geste === 'pointer' ? zoneDe(page, etat.cible) : null
    return zone ? vueChamp(cadreDe(page, zone)) : dossier ? VUES.dossier : VUES.accueil
  }, [dossier, page, etat])
  useFrame((_, dt) => {
    const p = camera as PerspectiveCamera
    const cache = Math.min(bas, size.height * 0.5)
    const droite = sousPanneau()
    const demi = Math.tan(MathUtils.degToRad(p.fov / 2))
    // Mètres par pixel : la plus grande des deux contraintes, largeur ou hauteur libre
    const echelle = Math.max(v.h / (size.height - cache), v.l / (size.width - droite))
    const fixe = calme()
    if (!fixe) t.current += Math.min(dt, 0.1)
    const [fx, fy] = fixe ? [0, 0] : flotter(t.current)
    const [sx, sy] = fixe ? [0, 0] : [souris.current.x * SOURIS.cote, souris.current.y * SOURIS.haut]
    const but = { x: v.x, y: v.y, z: (echelle * size.height) / 2 / demi, bas: cache, cote: sx, haut: sy }
    c.current ??= { x: new Amorti(but.x), y: new Amorti(but.y), z: new Amorti(but.z), bas: new Amorti(but.bas), cote: new Amorti(0), haut: new Amorti(0) }
    const m = c.current
    for (const n of ['x', 'y', 'z', 'bas', 'cote', 'haut'] as const) {
      if (fixe) m[n].poser(but[n])
      else m[n].avancer(but[n], n === 'cote' || n === 'haut' ? 3 : 3.4, dt)
    }
    const [a, b] = [m.cote.valeur + fx, m.haut.valeur + fy]
    p.position.set(m.x.valeur + m.z.valeur * Math.sin(a) * Math.cos(b), m.y.valeur + m.z.valeur * Math.sin(b), m.z.valeur * Math.cos(a) * Math.cos(b))
    p.lookAt(m.x.valeur, m.y.valeur, 0)
    p.setViewOffset(size.width, size.height, droite / 2, m.bas.valeur / 2, size.width, size.height)
  })
  return null
}

/** Prévient une seule fois si l'ordinateur ne suit pas : moins de 40 images par seconde pendant 3 secondes. */
function Fluidite({ onLent }: { onLent: () => void }) {
  const m = useRef({ temps: 0, images: 0, fini: false })
  useFrame((_, dt) => {
    const c = m.current
    if (c.fini || dt > 0.25) return // onglet caché ou chargement : la mesure ne veut rien dire
    c.temps += dt
    c.images += 1
    if (c.temps < 3) return
    if (c.images / c.temps < 40) { c.fini = true; onLent() }
    c.temps = c.images = 0
  })
  return null
}

export function Scene(props: Props) {
  const [lent, setLent] = useState(false)
  return (
    <Canvas camera={{ fov: 24, near: 0.1, far: 20 }} dpr={lent ? 1 : [1, 2]} shadows="percentage" gl={{ toneMapping: NeutralToneMapping }} aria-label="Avatar d’accueil à côté du document">
      <Fluidite onLent={() => setLent(true)} />
      <Lumieres x={AVATAR_X} />
      <Cadrage {...props} />
      <Bureau />
      {props.dossier && <Feuille {...props} />}
      <Avatar {...props} />
    </Canvas>
  )
}
