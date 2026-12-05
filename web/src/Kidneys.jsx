import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useInView, useReducedMotion } from "motion/react";
import { useMemo, useRef } from "react";
import * as THREE from "three";
import { mergeVertices } from "three/addons/utils/BufferGeometryUtils.js";

/** A sphere pushed into the shape of a kidney, with the hollow side facing left. */
function kidneyShape() {
  const ball = new THREE.IcosahedronGeometry(1, 40);
  ball.deleteAttribute("uv");
  ball.deleteAttribute("normal");
  const shape = mergeVertices(ball);
  const points = shape.attributes.position;
  for (let i = 0; i < points.count; i++) {
    const [x, y, z] = [points.getX(i), points.getY(i), points.getZ(i)];
    const hollow = Math.exp(-(y * y) / 0.14) * THREE.MathUtils.smoothstep(-x, 0, 1);
    points.setXYZ(i, x * 0.64 + hollow * 0.34 - y * y * 0.24 + 0.1, y * 1.12, z * 0.5 * (1 - hollow * 0.3));
  }
  shape.computeVertexNormals();
  return shape;
}

const vertexShader = `
  varying vec3 vPoint; varying vec3 vNormal2; varying vec3 vWorld;
  void main() {
    vPoint = position; vNormal2 = normal;
    vWorld = (modelMatrix * vec4(position, 1.0)).xyz;
    gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
  }`;

// Looks like glass: see-through in the middle, bright at the edges, with fine wrinkles.
const fragmentShader = `
  uniform mat4 modelMatrix; uniform vec3 cursor; uniform float strength;
  varying vec3 vPoint; varying vec3 vNormal2; varying vec3 vWorld;
  float wrinkle(vec3 p) {
    return sin(p.x * 5.0 + 1.8 * sin(p.y * 3.4 + p.z * 2.0))
         + sin(p.y * 5.4 + 1.6 * sin(p.z * 4.0 + p.x * 3.1))
         + sin(p.z * 5.8 + 1.5 * sin(p.x * 3.6 + p.y * 4.2));
  }
  void main() {
    vec2 e = vec2(0.02, 0.0);
    vec3 slope = vec3(wrinkle(vPoint + e.xyy) - wrinkle(vPoint - e.xyy),
                      wrinkle(vPoint + e.yxy) - wrinkle(vPoint - e.yxy),
                      wrinkle(vPoint + e.yyx) - wrinkle(vPoint - e.yyx)) / 0.04;
    vec3 n = normalize(mat3(modelMatrix) * (normalize(vNormal2) - 0.045 * slope));
    if (!gl_FrontFacing) n = -n;
    vec3 view = normalize(cameraPosition - vWorld);
    float edge = pow(1.0 - max(dot(n, view), 0.0), 2.0);
    float shine = pow(max(dot(n, normalize(vec3(-0.5, 0.9, 0.8) + view)), 0.0), 70.0)
                + 0.5 * pow(max(dot(n, normalize(vec3(0.9, -0.2, 0.7) + view)), 0.0), 40.0);
    float veins = smoothstep(0.2, 0.0, abs(wrinkle(vPoint)));
    float near = exp(-3.0 * dot(vWorld - cursor, vWorld - cursor));
    vec3 tint = mix(vec3(0.17, 0.43, 0.72), vec3(0.50, 0.86, 0.62), smoothstep(-0.8, 0.8, vPoint.y));
    vec3 colour = tint * (0.75 + 0.4 * edge) + edge * 0.5 + shine * 0.9 + veins * 0.22 + near * vec3(0.3, 0.45, 0.35);
    gl_FragColor = vec4(colour, strength * clamp(0.42 + edge * 0.55 + shine + veins * 0.15 + near * 0.15, 0.0, 1.0));
  }`;

const tube = (points, radius) =>
  new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p))), 40, radius, 10);

function Kidney({ shape, tubes, cursor, ...place }) {
  const glass = { vertexShader, fragmentShader, transparent: true, depthWrite: false };
  const back = useMemo(() => ({ cursor, strength: { value: 0.6 } }), [cursor]);
  const front = useMemo(() => ({ cursor, strength: { value: 0.85 } }), [cursor]);
  return (
    <group {...place}>
      <mesh geometry={shape} renderOrder={0}><shaderMaterial {...glass} uniforms={back} side={THREE.BackSide} /></mesh>
      {tubes.map((geometry, i) => (
        <mesh key={i} geometry={geometry} renderOrder={1}><meshStandardMaterial color="#e9fff5" emissive="#bfe9e0" emissiveIntensity={0.45} transparent opacity={0.7} roughness={0.3} /></mesh>
      ))}
      <mesh geometry={shape} renderOrder={3}><shaderMaterial {...glass} uniforms={front} /></mesh>
    </group>
  );
}

/** A glowing spot to click. */
function Spot({ spot, chosen, onChoose, still }) {
  const glow = useRef(null);
  useFrame(({ clock }) => {
    const pulse = still ? 0 : Math.sin(clock.elapsedTime * 3) * 0.12;
    glow.current.scale.setScalar(chosen ? 1.5 + pulse : 0.95);
  });
  return (
    <group position={spot.place}>
      <mesh renderOrder={4}>
        <icosahedronGeometry args={[0.095, spot.rough ? 0 : 3]} />
        <meshStandardMaterial color={spot.colour} emissive={spot.colour} emissiveIntensity={0.55} flatShading={spot.rough} depthTest={false} transparent />
      </mesh>
      <mesh ref={glow} renderOrder={4}>
        <sphereGeometry args={[0.16, 24, 24]} />
        <meshBasicMaterial color={spot.colour} transparent opacity={0.28} depthTest={false} />
      </mesh>
      <mesh
        visible={false}
        onClick={(event) => event.delta < 6 && onChoose()}
        onPointerOver={() => (document.body.style.cursor = "pointer")}
        onPointerOut={() => (document.body.style.cursor = "")}
      >
        <sphereGeometry args={[0.28]} />
      </mesh>
    </group>
  );
}

function Scene({ spots, chosen, onChoose, drag, still }) {
  const turn = useRef(null);
  const fit = useThree(({ viewport }) => Math.min(1, viewport.width / 3.9)); // smaller on phones
  const cursor = useMemo(() => ({ value: new THREE.Vector3(9, 9, 9) }), []);
  const shape = useMemo(kidneyShape, []);
  const tubes = useMemo(() => [
    ...[[0.02, 0.68], [0.28, 0.34], [0.34, 0], [0.28, -0.34], [0.02, -0.68]].map(([x, y]) => tube([[-0.36, 0, 0], [-0.1, y * 0.4, 0], [x, y, 0]], 0.04)),
    tube([[-0.3, 0, 0], [-0.55, -0.2, 0], [-0.64, -0.9, 0], [-0.4, -2.6, 0], [-0.3, -4.5, 0]], 0.055),
  ], []);

  useFrame(({ clock, pointer, viewport }, seconds) => {
    const sway = still ? 0 : Math.sin(clock.elapsedTime * 0.5) * 0.22;
    turn.current.rotation.y = THREE.MathUtils.damp(turn.current.rotation.y, drag.current.y + sway + pointer.x * 0.15, 5, seconds);
    turn.current.rotation.x = THREE.MathUtils.damp(turn.current.rotation.x, drag.current.x - pointer.y * 0.1, 5, seconds);
    cursor.value.set((pointer.x * viewport.width) / 2, (pointer.y * viewport.height) / 2, 0.4);
  });

  return (
    <>
      <ambientLight intensity={1.6} />
      <directionalLight position={[-2, 4, 4]} intensity={2} />
      <group ref={turn} scale={fit} position={[0, 0.28, 0]}>
        <Kidney shape={shape} tubes={tubes} cursor={cursor} position={[-0.95, 0, 0]} rotation={[0, Math.PI, 0.16]} />
        <Kidney shape={shape} tubes={tubes} cursor={cursor} position={[0.95, 0, 0]} rotation={[0, 0, 0.16]} />
        {spots.map((spot, i) => <Spot key={spot.answer} spot={spot} chosen={i === chosen} onChoose={() => onChoose(i)} still={still} />)}
      </group>
    </>
  );
}

export default function Kidneys({ spots, chosen, onChoose }) {
  const box = useRef(null);
  const drag = useRef({ x: 0, y: 0 });
  const still = useReducedMotion();
  const onScreen = useInView(box, { initial: true });

  function move(event) {
    if (!event.buttons) return;
    drag.current.y += event.movementX * 0.008;
    drag.current.x = THREE.MathUtils.clamp(drag.current.x + event.movementY * 0.005, -0.6, 0.6);
  }

  /** After a drag, stop at the front or the back, where both kidneys can be seen. */
  function settle() {
    drag.current = { x: 0, y: Math.round(drag.current.y / Math.PI) * Math.PI };
  }

  return (
    <div ref={box} onPointerMove={move} onPointerUp={settle} onPointerLeave={settle} onPointerCancel={settle} className="absolute inset-0 cursor-grab mask-b-from-70% touch-pan-y active:cursor-grabbing" role="img" aria-label="Two glass kidneys with three glowing spots">
      <Canvas camera={{ position: [0, 0, 5.5], fov: 34 }} dpr={[1, 1.75]} frameloop={onScreen ? "always" : "never"}>
        <Scene spots={spots} chosen={chosen} onChoose={onChoose} drag={drag} still={still} />
      </Canvas>
    </div>
  );
}
