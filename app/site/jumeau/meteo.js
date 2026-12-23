// La météo : les temps qu'on peut choisir, et la pluie ou la neige qui tombe. Le temps réel et prévu est dans direct.js.
import * as THREE from "three";
import {clip} from "./outils.js";

/** nuages 0 à 1, pluie et neige en mm/h, vent en km/h, dir = d'où vient le vent (degrés), vis = visibilité en mètres. */
export const TEMPS = {
  soleil: {nom: "Grand soleil", nuages: .1, pluie: 0, neige: 0, vent: 10, dir: 270, vis: 30000},
  nuages: {nom: "Couvert", nuages: .95, pluie: 0, neige: 0, vent: 18, dir: 250, vis: 16000},
  pluie: {nom: "Pluie", nuages: 1, pluie: 4, neige: 0, vent: 32, dir: 230, vis: 5000},
  brume: {nom: "Brouillard", nuages: .8, pluie: 0, neige: 0, vent: 3, dir: 90, vis: 420},
  neige: {nom: "Neige", nuages: 1, pluie: 0, neige: 2, vent: 10, dir: 20, vis: 2500}
};
// ------------------------------------------------------------------ gouttes et flocons : un nuage de traits qui suit la caméra
const B = [46, 34, 46];
export function precipitations(scene, n) {
  const g = new THREE.BufferGeometry(), p = new Float32Array(6 * n), b = new Float32Array(2 * n); for (let i = 0; i < n; i++) { const r = [Math.random(), Math.random(), Math.random()]; p.set(r, 6 * i); p.set(r, 6 * i + 3); b[2 * i + 1] = 1; } g.setAttribute("position", new THREE.BufferAttribute(p, 3)); g.setAttribute("bout", new THREE.BufferAttribute(b, 1));
  const u = {uT: {value: 0}, uV: {value: new THREE.Vector3(0, -8, 0)}, uB: {value: new THREE.Vector3(...B)}, uL: {value: .6}, uC: {value: new THREE.Color(1, 1, 1)}, uA: {value: .3}, uF: {value: 0}};
  const m = new THREE.ShaderMaterial({uniforms: u, transparent: true, depthWrite: false,
    vertexShader: `attribute float bout; uniform float uT, uL, uF; uniform vec3 uV, uB; varying float vA; void main() { vec3 r = position; float k = .8 + .4 * fract(r.x * 37. + r.z * 11.); vec3 q = r * uB + uV * uT * k; q.xz += uF * .7 * sin(uT * 1.3 + r.xz * 40.); q = mod(q - cameraPosition + uB * .5, uB) - uB * .5; vA = 1. - smoothstep(.55, 1., length(q.xz) / (uB.x * .5)); vA *= smoothstep(.4, 2., length(q)); q += cameraPosition + bout * normalize(uV) * uL; gl_Position = projectionMatrix * viewMatrix * vec4(q, 1.); gl_PointSize = clamp(70. / max(gl_Position.w, .5), 1.5, 9.) * uF; }`,
    fragmentShader: `uniform vec3 uC; uniform float uA, uF; varying float vA; void main() { float a = uA * vA; if (uF > .5) a *= 1. - smoothstep(.2, .5, length(gl_PointCoord - .5)); gl_FragColor = vec4(uC, a); }`});
  const pluie = new THREE.LineSegments(g, m), flocons = new THREE.Points(g, m); for (const o of [pluie, flocons]) { o.frustumCulled = false; o.visible = false; o.renderOrder = 9; scene.add(o); }
  return {regle(M, jour) { const ne = M.neige > 0, q = ne ? M.neige : M.pluie, a = (M.dir + 180) * Math.PI / 180, v = M.vent / 3.6 * .6; pluie.visible = !ne && M.pluie > 0; flocons.visible = ne; g.setDrawRange(0, 2 * Math.round(n * clip(.18 + q / 6, 0, 1))); u.uV.value.set(Math.sin(a) * v, ne ? -1.3 : -8.5, -Math.cos(a) * v); u.uL.value = ne ? 0 : .5; u.uF.value = ne ? 1 : 0; u.uA.value = ne ? .85 : .26; u.uC.value.setRGB(.80, .86, .92).multiplyScalar(.12 + .78 * jour); },
    avance(dt) { if (pluie.visible || flocons.visible) u.uT.value += dt; }, actif: () => pluie.visible || flocons.visible, objets: [pluie, flocons]};
}
