import { useReducedMotion } from "framer-motion";
import { useEffect, useRef } from "react";
import * as THREE from "three";

export interface ThreeMorphSceneProps {
  className?: string;
  intensity?: "hero" | "auth" | "compact";
}

function createGlowParticleTexture(): THREE.CanvasTexture | null {
  if (typeof document === "undefined") return null;
  const canvas = document.createElement("canvas");
  canvas.width = 64;
  canvas.height = 64;
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;
  const grad = ctx.createRadialGradient(32, 32, 2, 32, 32, 32);
  grad.addColorStop(0, "rgba(255, 244, 208, 1)");
  grad.addColorStop(0.35, "rgba(214, 169, 79, 0.85)");
  grad.addColorStop(1, "rgba(214, 169, 79, 0)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 64, 64);
  const texture = new THREE.CanvasTexture(canvas);
  texture.needsUpdate = true;
  return texture;
}

function buildStudioEnvMap(renderer: THREE.WebGLRenderer): {
  envMap: THREE.Texture;
  dispose: () => void;
} {
  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();

  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0x050505);

  const panels: Array<{
    pos: [number, number, number];
    scale: [number, number, number];
    color: number;
    intensity: number;
  }> = [
    { pos: [4, 5, 4], scale: [6, 4, 0.2], color: 0xfff0c2, intensity: 4.2 },
    { pos: [-5, 3, 2], scale: [5, 5, 0.2], color: 0xd6a94f, intensity: 2.8 },
    { pos: [0, -5, 3], scale: [7, 3, 0.2], color: 0x9c7028, intensity: 2.0 },
    { pos: [0, 6, -4], scale: [8, 2, 0.2], color: 0xffffff, intensity: 3.4 },
  ];

  const geos: THREE.BufferGeometry[] = [];
  const mats: THREE.Material[] = [];

  for (const p of panels) {
    const geo = new THREE.BoxGeometry(1, 1, 1);
    const mat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(p.color).multiplyScalar(p.intensity),
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(...p.pos);
    mesh.scale.set(...p.scale);
    mesh.lookAt(0, 0, 0);
    envScene.add(mesh);
    geos.push(geo);
    mats.push(mat);
  }

  const target = pmrem.fromScene(envScene, 0.035);
  return {
    envMap: target.texture,
    dispose: () => {
      geos.forEach((g) => g.dispose());
      mats.forEach((m) => m.dispose());
      target.dispose();
      pmrem.dispose();
    },
  };
}

/**
 * Studio-lit metallic gold 3D PRIME EVOLVES emblem with gyroscopic orbital
 * rings, faceted core, bokeh gold particles, mouse parallax, and offscreen pause.
 */
export function ThreeMorphScene({
  className = "",
  intensity = "hero",
}: ThreeMorphSceneProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const prefersReducedMotion = useReducedMotion();

  useEffect(() => {
    const container = containerRef.current;
    if (!container || typeof window === "undefined") return;

    let renderer: THREE.WebGLRenderer | null = null;
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: "high-performance",
      });
    } catch {
      return;
    }

    const isCompactViewport = window.innerWidth < 768;
    const width = container.clientWidth || 560;
    const height = container.clientHeight || 440;

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isCompactViewport ? 1.5 : 2));
    renderer.setSize(width, height);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.25;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const { envMap, dispose: disposeEnv } = buildStudioEnvMap(renderer);
    scene.environment = envMap;

    const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100);
    camera.position.set(0, 0.15, intensity === "compact" ? 6.4 : 6.0);

    const rootGroup = new THREE.Group();
    scene.add(rootGroup);

    // 1. Faceted Metallic Gold Core
    const coreGeo = new THREE.OctahedronGeometry(0.92, 1);
    const coreMat = new THREE.MeshPhysicalMaterial({
      color: 0xd6a94f,
      metalness: 0.94,
      roughness: 0.14,
      clearcoat: 0.7,
      clearcoatRoughness: 0.12,
      envMapIntensity: 1.85,
      flatShading: true,
    });
    const coreMesh = new THREE.Mesh(coreGeo, coreMat);
    rootGroup.add(coreMesh);

    // 2. Precision Gold Wireframe Lattice
    const latticeGeo = new THREE.IcosahedronGeometry(1.18, 1);
    const latticeMat = new THREE.MeshBasicMaterial({
      color: 0xf5d68b,
      wireframe: true,
      transparent: true,
      opacity: 0.24,
    });
    const latticeMesh = new THREE.Mesh(latticeGeo, latticeMat);
    rootGroup.add(latticeMesh);

    // 3. Dual Gyroscopic Brushed-Gold Orbital Rings + Satellite Nodes
    const ringMatPrimary = new THREE.MeshStandardMaterial({
      color: 0xf5d68b,
      metalness: 0.95,
      roughness: 0.16,
      envMapIntensity: 1.9,
    });
    const ringMatSecondary = new THREE.MeshStandardMaterial({
      color: 0x9c7028,
      metalness: 0.9,
      roughness: 0.22,
      envMapIntensity: 1.5,
    });

    const ring1Geo = new THREE.TorusGeometry(1.58, 0.032, 16, 110);
    const ring1 = new THREE.Mesh(ring1Geo, ringMatPrimary);
    ring1.rotation.set(Math.PI / 3.1, Math.PI / 7, 0);
    rootGroup.add(ring1);

    const ring2Geo = new THREE.TorusGeometry(1.96, 0.02, 16, 120);
    const ring2 = new THREE.Mesh(ring2Geo, ringMatSecondary);
    ring2.rotation.set(-Math.PI / 2.6, -Math.PI / 5, Math.PI / 6);
    rootGroup.add(ring2);

    const ring3Geo = new THREE.TorusGeometry(2.34, 0.009, 12, 120);
    const ring3Mat = new THREE.MeshBasicMaterial({
      color: 0xd6a94f,
      transparent: true,
      opacity: 0.28,
    });
    const ring3 = new THREE.Mesh(ring3Geo, ring3Mat);
    ring3.rotation.set(Math.PI / 2.2, 0.18, 0);
    rootGroup.add(ring3);

    // Orbiting metallic gold nodes attached to rings
    const nodeGeo = new THREE.SphereGeometry(0.068, 16, 16);
    const node1 = new THREE.Mesh(nodeGeo, ringMatPrimary);
    node1.position.set(1.58, 0, 0);
    ring1.add(node1);

    const node2 = new THREE.Mesh(nodeGeo, ringMatPrimary);
    node2.position.set(-1.96, 0, 0);
    ring2.add(node2);

    // 4. Depth-Graded Gold Bokeh Particle Field
    const baseCount = intensity === "hero" ? 170 : intensity === "auth" ? 110 : 65;
    const particleCount = isCompactViewport ? Math.floor(baseCount * 0.45) : baseCount;
    const pPositions = new Float32Array(particleCount * 3);
    const pColors = new Float32Array(particleCount * 3);
    const champagne = new THREE.Color(0xf5d68b);
    const warmGold = new THREE.Color(0xd6a94f);

    for (let i = 0; i < particleCount; i++) {
      const r = 1.9 + Math.random() * 2.1;
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      pPositions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      pPositions[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
      pPositions[i * 3 + 2] = r * Math.cos(phi);

      const c = i % 3 === 0 ? champagne : warmGold;
      pColors[i * 3] = c.r;
      pColors[i * 3 + 1] = c.g;
      pColors[i * 3 + 2] = c.b;
    }

    const particlesGeo = new THREE.BufferGeometry();
    particlesGeo.setAttribute("position", new THREE.BufferAttribute(pPositions, 3));
    particlesGeo.setAttribute("color", new THREE.BufferAttribute(pColors, 3));
    const glowTex = createGlowParticleTexture();
    const particlesMat = new THREE.PointsMaterial({
      size: intensity === "compact" ? 0.085 : 0.11,
      map: glowTex ?? undefined,
      vertexColors: true,
      transparent: true,
      opacity: 0.78,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const particles = new THREE.Points(particlesGeo, particlesMat);
    rootGroup.add(particles);

    // 5. Key & Rim Studio Lights
    const ambient = new THREE.AmbientLight(0xffeec8, 0.35);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(0xfff1c7, 2.4);
    keyLight.position.set(4, 5, 5);
    scene.add(keyLight);

    const rimLight = new THREE.PointLight(0xd6a94f, 3.2, 16);
    rimLight.position.set(-4, -2.5, 3);
    scene.add(rimLight);

    let pointerX = 0;
    let pointerY = 0;
    const onPointerMove = (e: PointerEvent) => {
      if (isCompactViewport) return;
      const rect = container.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      pointerX = THREE.MathUtils.clamp(((e.clientX - rect.left) / rect.width - 0.5) * 2, -1, 1);
      pointerY = THREE.MathUtils.clamp(((e.clientY - rect.top) / rect.height - 0.5) * 2, -1, 1);
    };
    window.addEventListener("pointermove", onPointerMove, { passive: true });

    const onResize = () => {
      if (!renderer || !container) return;
      const w = container.clientWidth || 560;
      const h = container.clientHeight || 440;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener("resize", onResize);

    let isVisible = true;
    let isTabActive = typeof document !== "undefined" ? !document.hidden : true;
    let rafId = 0;
    const startTime = performance.now();

    const renderFrame = () => {
      if (!renderer) return;
      const elapsed = (performance.now() - startTime) * 0.001;

      if (!prefersReducedMotion) {
        const pulse = 1 + Math.sin(elapsed * 1.4) * 0.035;
        coreMesh.scale.setScalar(pulse);
        coreMesh.rotation.y = elapsed * 0.36;
        coreMesh.rotation.x = Math.sin(elapsed * 0.45) * 0.22;

        latticeMesh.rotation.y = -elapsed * 0.22;
        latticeMesh.rotation.z = elapsed * 0.14;

        ring1.rotation.z = elapsed * 0.42;
        ring2.rotation.z = -elapsed * 0.31;
        ring3.rotation.z = elapsed * 0.12;
        particles.rotation.y = elapsed * 0.06;

        rootGroup.position.y = Math.sin(elapsed * 1.1) * 0.09;
        rootGroup.rotation.y += (pointerX * 0.32 - rootGroup.rotation.y) * 0.05;
        rootGroup.rotation.x += (pointerY * 0.2 - rootGroup.rotation.x) * 0.05;
      }

      renderer.render(scene, camera);
    };

    const tick = () => {
      if (!isVisible || !isTabActive || prefersReducedMotion) {
        rafId = 0;
        return;
      }
      renderFrame();
      rafId = window.requestAnimationFrame(tick);
    };

    const startLoop = () => {
      renderFrame();
      if (!prefersReducedMotion && isVisible && isTabActive && !rafId) {
        rafId = window.requestAnimationFrame(tick);
      }
    };

    const observer =
      typeof IntersectionObserver !== "undefined"
        ? new IntersectionObserver(
            (entries) => {
              isVisible = entries[0]?.isIntersecting ?? true;
              if (isVisible) startLoop();
            },
            { threshold: 0.05 }
          )
        : null;
    observer?.observe(container);

    const onVisibilityChange = () => {
      isTabActive = !document.hidden;
      if (isTabActive) startLoop();
    };
    document.addEventListener("visibilitychange", onVisibilityChange);

    startLoop();

    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
      observer?.disconnect();
      document.removeEventListener("visibilitychange", onVisibilityChange);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("resize", onResize);

      coreGeo.dispose();
      coreMat.dispose();
      latticeGeo.dispose();
      latticeMat.dispose();
      ring1Geo.dispose();
      ring2Geo.dispose();
      ring3Geo.dispose();
      ringMatPrimary.dispose();
      ringMatSecondary.dispose();
      ring3Mat.dispose();
      nodeGeo.dispose();
      particlesGeo.dispose();
      particlesMat.dispose();
      glowTex?.dispose();
      disposeEnv();
      renderer?.dispose();
    };
  }, [intensity, prefersReducedMotion]);

  return (
    <div
      ref={containerRef}
      aria-hidden="true"
      className={`pointer-events-none select-none ${className}`}
    />
  );
}

export default ThreeMorphScene;
