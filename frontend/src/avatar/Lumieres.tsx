import { useFrame, useThree } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import { BackSide, BoxGeometry, Color, Mesh, MeshBasicMaterial, Object3D, PlaneGeometry, PMREMGenerator, Scene, type WebGLRenderer } from 'three'

/**
 * La pièce que l'on voit seulement dans les reflets : une grande fenêtre à gauche, une lampe chaude à droite.
 * Dessinée une fois au chargement, sans image à télécharger.
 */
function piece(gl: WebGLRenderer) {
  const s = new Scene()
  const murs = new Mesh(new BoxGeometry(8, 5, 8), new MeshBasicMaterial({ color: '#5d7273', side: BackSide }))
  const sol = new Mesh(new PlaneGeometry(8, 8), new MeshBasicMaterial({ color: '#4a4640' }))
  sol.rotation.x = -Math.PI / 2
  sol.position.y = -2.4
  s.add(murs, sol)
  const panneau = (couleur: string, force: number, l: number, h: number, x: number, y: number, z: number) => {
    const p = new Mesh(new PlaneGeometry(l, h), new MeshBasicMaterial({ color: new Color(couleur).multiplyScalar(force) }))
    p.position.set(x, y, z)
    p.lookAt(0, 0, 0)
    s.add(p)
  }
  // Deux vantaux : dans l'œil, le reflet a la forme d'une fenêtre
  panneau('#f4f9ff', 9, 1.1, 2.4, -2.9, 1.3, 2.3)
  panneau('#f4f9ff', 9, 1.1, 2.4, -1.9, 1.3, 3.1)
  panneau('#ffd2a0', 5, 0.9, 0.9, 3, 0.9, 1.8)
  panneau('#dcecee', 2.5, 4, 1, 0, 2.3, 0)
  const pmrem = new PMREMGenerator(gl)
  const cible = pmrem.fromScene(s, 0.02)
  pmrem.dispose()
  s.traverse((o) => { if (o instanceof Mesh) { o.geometry.dispose(); o.material.dispose() } })
  return cible
}

/** Fenêtre à gauche (la seule qui porte une ombre), lampe chaude à droite, et un fin contour qui détache le costume du fond. */
export function Lumieres({ x }: { x: number }) {
  const { gl, scene } = useThree()
  const but = useMemo(() => new Object3D(), [])
  useEffect(() => {
    const cible = piece(gl)
    scene.environment = cible.texture
    scene.environmentIntensity = 0.7
    return () => { scene.environment = null; cible.dispose() }
  }, [gl, scene])
  // L'ombre coûte presque autant que l'image : une fois sur deux suffit, les gestes sont lents
  const image = useRef(0)
  useEffect(() => {
    gl.shadowMap.autoUpdate = false
    return () => { gl.shadowMap.autoUpdate = true }
  }, [gl])
  useFrame(() => { if (image.current++ % 2 === 0) gl.shadowMap.needsUpdate = true })
  return (
    <>
      <primitive object={but} position={[x, 1.15, 0]} />
      <ambientLight intensity={0.6} />
      <directionalLight
        target={but} position={[x - 1.1, 2.6, 2.5]} intensity={1.45} color="#fbfcff" castShadow
        shadow-mapSize={[1536, 1536]} shadow-radius={7} shadow-normalBias={0.006} shadow-bias={-0.0004}
      >
        <orthographicCamera attach="shadow-camera" args={[-0.95, 0.95, 0.85, -0.85, 0.5, 5]} />
      </directionalLight>
      <directionalLight target={but} position={[x + 1.9, 1.5, 1.4]} intensity={0.5} color="#ffd9b0" />
      <directionalLight target={but} position={[x + 1.2, 1.9, -1.5]} intensity={0.9} color="#e2f4f2" />
      <directionalLight target={but} position={[x - 1.4, 1.8, -1.4]} intensity={0.6} color="#e2f4f2" />
    </>
  )
}
