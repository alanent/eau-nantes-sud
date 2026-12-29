// Les feux de la piste de Nantes-Atlantique, la nuit. Toujours dessinés, avec ou sans la circulation. La piste est celle de vols.js.
// Vrai : longueur, seuil 21 décalé, types de feux, couleurs, espacements, pentes (AIP France, AD 2 LFRS, 24 décembre 2026). Supposé : le nombre de feux par rangée de la rampe 03 et le pas de la zone de toucher (dessins types français),
// la place des feux des voies (le long des trajets de vols.js), l'allumage du crépuscule à l'aube. Non dessinés : les éclats du seuil 21, les feux clignotants des points d'attente.
// Chaque feu a deux couleurs : celle que voit un avion qui arrive par le sud (piste 03) et celle que voit un avion qui arrive par le nord (piste 21).
import * as THREE from "three";
import {VILLE} from "./carres.js";

const A0 = [-4399.8, 6853.4], AX = [.5105, -.8599], R = (s, l) => [A0[0] + AX[0] * s - AX[1] * l, A0[1] + AX[1] * s + AX[0] * l];      // s : mètres depuis le seuil 03 ; l : mètres à l'est de l'axe
const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; };

const LONG = 2850, SEUIL21 = LONG - 262, BORD = 23.5, BLANC = "#fff1d6", JAUNE = "#ffb429", ROUGE = "#ff1e14", VERT = "#19ff6a", BLEU = "#2a56ff";
const VOIES = [[[893, 0], [905, 60], [931, 184], [1351, 186], [1911, 163], [2049, 197], [2207, 170], [2556, 178], [2763, 182], [2860, 110], [2880, 35]], [[1840, 0], [1888, 53], [1911, 163]], [[931, 184], [203, 168], [114, 138], [40, 95], [20, 40]]];
/** Les feux : s, l, couleur vue par qui regarde vers le nord (« sud » : il vient du sud), couleur vue par qui regarde vers le sud (« nord »), pente du PAPI, genre. */
function feux() {
  const F = [], f = (s, l, sud, nord, k, pente) => F.push({s, l, sud, nord, k, pente}), axe = r => r <= 300 ? ROUGE : r <= 900 && Math.round(r / 15) % 2 ? ROUGE : BLANC;
  for (let s = 0; s <= LONG; s += 60) for (const c of [-BORD, BORD]) f(s, c, s < 2250 ? BLANC : JAUNE, s > SEUIL21 ? ROUGE : s > 603 ? BLANC : JAUNE, "bord");
  for (let s = 15; s < LONG; s += 15) f(s, 0, axe(LONG - s), axe(s), "axe");
  for (let l = -21; l <= 21; l += 3) { f(-1, l, VERT, ROUGE, "seuil"); f(SEUIL21, l, null, VERT, "seuil"); f(LONG + 1, l, ROUGE, null, "seuil"); }
  for (let s = 60; s <= 900; s += 60) for (const c of [-1, 1]) for (let i = 0; i < 3; i++) f(s, c * (9 + 1.5 * i), BLANC, null, "toucher");
  for (let d = 30; d <= 900; d += 30) { const n = d <= 300 ? 5 : d <= 600 ? 2 : 3; for (let i = 0; i < n; i++) f(-d, (i - (n - 1) / 2) * 1.1, BLANC, null, "rampe"); if (d <= 270) for (const c of [-1, 1]) for (let i = 0; i < 3; i++) f(-d, c * (9 + 1.5 * i), ROUGE, null, "rampe"); }
  for (const d of [150, 300, 450, 600, 750]) for (let l = 4; l <= 15; l += 2.7) for (const c of [-1, 1]) f(-d, c * l, BLANC, null, "rampe");
  for (let d = 60; d <= 420; d += 60) f(SEUIL21 + d, 0, null, BLANC, "rampe"); for (let l = 3; l <= 15; l += 3) for (const c of [-1, 1]) f(SEUIL21 + 300, c * l, null, BLANC, "rampe");
  for (let i = 0; i < 4; i++) { f(355, -(37.5 + 9 * i), BLANC, null, "papi", 3.5 - i / 3); f(SEUIL21 - 375, 37.5 + 9 * i, null, BLANC, "papi", 3.6 - i / 3); }      // le plus proche de la piste vire au rouge le premier
  const V = []; for (const v of VOIES) for (let i = 0; i < v.length - 1; i++) { const [a, b] = [v[i], v[i + 1]], n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 15)); for (let j = 0; j < n; j++) V.push([a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n, (b[0] - a[0]) / n / 15, (b[1] - a[1]) / n / 15, j]); }
  for (const [s, l, ds, dl, j] of V) { if (Math.abs(l) < 30) continue; f(s, l, VERT, VERT, "voie"); if (j % 4 === 2) for (const c of [-12.5, 12.5]) { const x = s - dl * c, y = l + ds * c; if (Math.abs(y) > 30 && !V.some(q => Math.hypot(q[0] - x, q[1] - y) < 10)) f(x, y, BLEU, BLEU, "voie"); } }
  return F;
}
const DITS = {bord: ["Feux de bord de piste", "Un feu tous les 60 m : blancs, puis jaunes sur les 603 derniers mètres. Vus du nord, rouges avant le seuil décalé."], axe: ["Feux d'axe de piste", "Un feu tous les 15 m : blancs, puis rouges et blancs à 900 m de la fin, puis rouges sur les 300 derniers mètres."], seuil: ["Feux de seuil et d'extrémité", "Verts pour l'avion qui arrive, rouges au bout de la piste."], toucher: ["Zone de toucher des roues", "Des rangées blanches sur les 900 premiers mètres, côté sud seulement."], rampe: ["Rampe d'approche", "Elle mène l'avion à la piste : 900 m au sud, 420 m au nord."], papi: ["PAPI, l'indicateur de pente", "Quatre feux. Deux blancs et deux rouges : l'avion est sur la bonne pente. Plus de rouges : il est trop bas."], voie: ["Feux de voie de circulation", "Verts au milieu, bleus sur les bords. Ici, leur place suit nos trajets d'avions : elle est approximative."]};

/** À ajouter à etat.ajouts une fois le relief lointain chargé. */
export function piste({etat, U, fiche, lignes, demande}) {
  const {sc, cam} = etat, F = feux(), S = [], N = [], T = [], P = new Float32Array(3 * F.length); for (const f of F) { S.push(...(f.sud ? lin(f.sud) : [0, 0, 0])); N.push(...(f.nord ? lin(f.nord) : [0, 0, 0])); T.push(f.pente || 0); }
  const g = new THREE.BufferGeometry(); for (const [k, v, n] of [["cSud", S, 3], ["cNord", N, 3], ["aPente", T, 1]]) g.setAttribute(k, new THREE.Float32BufferAttribute(v, n)); g.setAttribute("position", new THREE.BufferAttribute(P, 3));
  const m = new THREE.ShaderMaterial({uniforms: {uNuit: U.uNuit, uH: {value: 900}}, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    // aPente : un feu d'approche PAPI, blanc vu d'au-dessus de cet angle (degrés), rouge d'en dessous
    vertexShader: `attribute vec3 cSud, cNord; attribute float aPente; uniform float uNuit, uH; varying vec3 vC;
      void main() { vec4 q = modelViewMatrix * vec4(position, 1.); vec3 d = cameraPosition - position; float cote = dot(d.xz, vec2(${AX[0]}, ${AX[1]})) / max(length(d.xz), 1.); vC = mix(cSud, cNord, smoothstep(-.08, .08, cote));
        if (aPente > 0.) vC = length(vC) < .01 ? vec3(0.) : degrees(atan(d.y, length(d.xz))) > aPente ? vec3(1., .96, .88) : vec3(1., .05, .03);
        q.xyz *= .998; float t = 3. * uH / -q.z; gl_PointSize = clamp(t, 2., 26.); vC *= uNuit * min(1., pow(t / 2., .55)) * exp(q.z / 14000.); gl_Position = uNuit < .02 || length(vC) < .004 ? vec4(2., 2., 2., 1.) : projectionMatrix * q; }`,
    fragmentShader: "varying vec3 vC; void main() { float r = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vC * 1.6 * (exp(-7. * r * r) + .2 * max(0., 1. - r)), 1.); }"});
  const o = new THREE.Points(g, m); o.name = "feux_piste"; o.onBeforeRender = r => { m.uniforms.uH.value = r.getDrawingBufferSize(new THREE.Vector2()).y; }; o.frustumCulled = false; sc.add(o);
  let vague = -1; const v = new THREE.Vector3();
  return {nom: "piste", F, o,
    /** Les feux suivent le sol : à reposer quand le relief s'affine. */
    anime() { const M = VILLE.metropole; if (!M || vague === M.vague || U.uNuit.value < .02) return false; vague = M.vague; F.forEach((f, i) => { const [x, z] = R(f.s, f.l); P[3 * i] = x; P[3 * i + 1] = (M.altitude(x, z) ?? 24) + .6; P[3 * i + 2] = z; }); g.attributes.position.needsUpdate = true; demande(); return false; },
    clic(px, py) { if (etat.monde || vague < 0 || U.uNuit.value < .3) return false; let m = 14, q = null; F.forEach((f, i) => { v.fromArray(P, 3 * i).project(cam); if (v.z > 1) return; const d = Math.hypot((v.x + 1) / 2 * innerWidth - px, (1 - v.y) / 2 * innerHeight - py); if (d < m) { m = d; q = f; } }); if (!q || cam.position.distanceTo(v.set(...(([x, z]) => [x, 24, z])(R(q.s, q.l)))) > 9000) return false;
      fiche(DITS[q.k][0], lignes("Aéroport", "Nantes-Atlantique, piste 03/21"), DITS[q.k][1] + " Source : documentation aéronautique officielle (AIP France), décembre 2026. Nous les allumons du crépuscule à l'aube ; l'heure réelle n'est pas publiée."); return true; }};
}
