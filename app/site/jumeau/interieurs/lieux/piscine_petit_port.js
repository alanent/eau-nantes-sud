// Piscine du Petit Port, à Nantes : la grande salle des bassins, au bord de l'eau et face au parc.
// Repère : x vers l'ouest, v vers le sud (la grande façade de verre), y depuis la plage. L'origine est au nord de la salle : E = 1170 − x, N = 4096 − v.
// Mesuré (LiDAR) : le contour arrondi du toit haut et sa pente légère, le toit bas du nord et de l'est, l'auvent mince devant la façade sud.
// Tiré de la grande photo par le calcul (perspective calée sur les poteaux de la façade et sur le contour mesuré, écart de 3 pixels) : poteaux tous les 5,40 m, plafond à 5,30 m, bois à partir de 2,45 m,
//   rives des bassins, îlot des trois jets, couloirs, altitude de la plage (environ 6 m au-dessus de la rue). Précision : un mètre.
// Vu : treillis de bois blond, lames blanches pendues dans les fentes du plafond, garde-corps de verre, margelles beiges à grille blanche, carreaux bleus, plantes, chaises blanches, toboggan crème (photo plus ancienne).
// Supposé : la forme du bassin du toboggan et la fin de sa piste, la partie ouest du mur nord, les portes ; les photos ne montrent ni l'accueil ni les vestiaires, on arrive donc droit au bord de l'eau.
import * as THREE from "three";
import {LUM, Marche, matiere} from "../moteur.js";
import {garde, hasard, jour, lieuDe, nappe, salle, teinte, volee} from "./outils.js";

const HA = [0, 1, 0], BAS = [0, -1, 0], PI = Math.PI;
const PLAGE = 0xdcdfdb, BLANC = 0xf4f6f4, BEIGE = 0xd3c9b4, MARINE = 0x1f3358, BLEU = 0x2c4a86, INOX = 0xc4cacd, GRIS = 0x9aa1a4, SOMBRE = 0x2b3136, BOIS = 0xe3a75a, CREME = 0xe9e2c9, ROUGE = 0xc23038, FEUILLE = 0x3f6b35;

// ------------------------------------------------ lignes et surfaces libres
/** Courbe lissée par des points [x, v] ; un point tous les « pas » mètres environ. */
function trace(P, ferme = false, pas = .9) {
  const n = P.length, L = [], q = i => ferme ? P[(i + n) % n] : P[Math.max(0, Math.min(n - 1, i))];
  for (let i = 0; i < (ferme ? n : n - 1); i++) { const [a, b, c, d] = [q(i - 1), q(i), q(i + 1), q(i + 2)], k = Math.max(1, Math.round(Math.hypot(c[0] - b[0], c[1] - b[1]) / pas)); for (let j = 0; j < k; j++) { const s = j / k; L.push([0, 1].map(m => .5 * (2 * b[m] + (c[m] - a[m]) * s + (2 * a[m] - 5 * b[m] + 4 * c[m] - d[m]) * s * s + (3 * b[m] - a[m] - 3 * c[m] + d[m]) * s ** 3))); } }
  if (!ferme) L.push(P[n - 1]); return L;
}
/** Points régulièrement espacés le long d'une ligne : [x, v, angle]. */
function semis(L, pas, debut = 0) { const S = []; let r = debut; for (let i = 0; i + 1 < L.length; i++) { const [a, b] = [L[i], L[i + 1]], l = Math.hypot(b[0] - a[0], b[1] - a[1]), g = Math.atan2(b[1] - a[1], b[0] - a[0]); for (; r <= l; r += pas) S.push([a[0] + (b[0] - a[0]) * r / l, a[1] + (b[1] - a[1]) * r / l, g]); r -= l; } return S; }
const aire = L => L.reduce((s, [x, v], i) => { const [a, b] = L[(i + 1) % L.length]; return s + x * b - a * v; }, 0) / 2;
/** Une ligne décalée de d vers sa droite (vers le dehors d'un contour fermé qui tourne dans le sens direct). */
const decale = (L, d, ferme = true) => L.map(([x, v], i) => { const n = L.length, a = ferme ? L[(i + n - 1) % n] : L[Math.max(0, i - 1)], b = ferme ? L[(i + 1) % n] : L[Math.min(n - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [x + (b[1] - a[1]) / l * d, v - (b[0] - a[0]) / l * d]; });
const direct = L => aire(L) < 0 ? L.slice().reverse() : L;
/** Surface plate ou peu courbe d'un contour percé de trous, coupée en triangles de moins de « maxi » mètres pour que la lumière s'y lise. */
function etendue(t, nom, contour, trous, y, c, vers = HA, maxi = 3) {
  const V = L => L.map(p => new THREE.Vector2(...p)), tout = [...contour, ...trous.flat()], P = [], m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], long = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) > maxi, h = typeof y === "function" ? y : () => y;
  const coupe = (a, b, d) => { const E = [long(a, b), long(b, d), long(d, a)], k = E[0] + E[1] + E[2]; if (!k) { P.push(a, b, d); return; } if (k === 3) { const x = m(a, b), w = m(b, d), z = m(d, a); coupe(a, x, z); coupe(x, b, w); coupe(z, w, d); coupe(x, w, z); return; } if (k === 1) { while (!long(a, b)) [a, b, d] = [b, d, a]; const x = m(a, b); coupe(a, x, d); coupe(x, b, d); return; } while (long(d, a)) [a, b, d] = [b, d, a]; const x = m(a, b), w = m(b, d); coupe(x, b, w); coupe(a, x, w); coupe(a, w, d); };
  for (const f of THREE.ShapeUtils.triangulateShape(V(contour), trous.map(V))) coupe(...f.map(i => tout[i])); t.tri(nom, P.map(([x, v]) => [x, h(x, v), v]), c, P.map(() => vers));
}
/** Bande entre deux lignes de même nombre de points. */
function bande(t, nom, A, B, ya, yb, c, vers, ferme = true) { const P = [], N = [], n = A.length; for (let i = 0; i < (ferme ? n : n - 1); i++) { const j = (i + 1) % n, a = [A[i][0], ya, A[i][1]], b = [A[j][0], ya, A[j][1]], d = [B[j][0], yb, B[j][1]], e = [B[i][0], yb, B[i][1]]; P.push(a, b, d, a, d, e); const k = typeof vers === "function" ? vers(i, j) : vers; for (let z = 0; z < 6; z++) N.push(k); } t.tri(nom, P, c, N); }

// ------------------------------------------------ les mesures
const NORD = trace([[-34, 20], [-34, 12], [-32.7, 9.8], [-30, 6.9], [-26.8, 4.9], [-23.8, 3.8], [-18, 3.2], [-12, 2.7], [-6, 2.4], [0, 2.1], [6, 1.7], [12, 1.4], [22.6, 1]]);
const SUD = trace([[23.4, 45.4], [18, 45.5], [15, 45], [12, 44.4], [9, 43.2], [6, 41.9], [0, 39.8], [-6, 37.5], [-12, 35.1], [-18, 32.9], [-24, 30.4], [-27, 28.7], [-30, 26.5], [-32.7, 23.4], [-34, 20]]);
const CONTOUR = [...NORD, ...SUD.slice(0, -1)], HP = 5.3, HB = 3.55, HO = 2.45;                                        // salle ; plafond au bord, haut du bois au nord, bas du bois à l'ouest
/** Le v d'une ligne à l'abscisse x. */
const auV = (L, x) => { for (let i = 0; i + 1 < L.length; i++) { const [a, b] = [L[i], L[i + 1]]; if ((a[0] - x) * (b[0] - x) <= 0 && a[0] !== b[0]) return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); } return x < 0 ? 20 : L === SUD ? 45.4 : 1; };
/** Le plafond : bombé d'un mètre au milieu, comme le toit mesuré, et à hauteur des vitres au bord. */
const plafondA = (x, v) => { const a = auV(NORD, x), b = auV(SUD, x), k = Math.max(0, 1 - ((2 * v - a - b) / (b - a || 1)) ** 2); return HP + 1.05 * k * Math.min(1, Math.max(0, (x + 34) / 32)); };
const ouest = v => 22.6 + .8 * (v - 1) / 44.4;                                                                        // le mur ouest, un peu de biais
/** Le grand bassin : à l'est l'eau de loisirs, au sud les couloirs ; une seule nappe d'eau. */
const LUDIQUE = direct([...trace([[-6, 23], [-5.5, 20.5], [-4.4, 17], [-3.2, 13], [-2.35, 10.2], [-1.3, 8.2], [.3, 6.4], [2.5, 5.05], [5, 4.45], [7.6, 4.8], [8.9, 6.1], [8.4, 7.7], [7.4, 9.3], [6.6, 10.7], [5.8, 12.2], [5.1, 13.6], [4.3, 14.8], [3.9, 16], [4.7, 17.3], [6.7, 18.2], [9.5, 19.2], [14, 20.3], [19.4, 20.6]], false, .4), [19.4, 34.4], [-6, 34.4]]);
const PETIT = direct(trace([[11, 7.6], [9.8, 9.4], [8.9, 11], [8.1, 12.8], [7.8, 14.5], [8.9, 15.8], [11.4, 16.8], [15, 17.8], [18.2, 17.5], [19.3, 15], [19, 10], [17, 7.2], [13.4, 6.4]], true, .7));
const GLISSE = direct(trace([[-10.6, 9.2], [-13.6, 7.8], [-16.6, 9], [-17.4, 13], [-17.4, 19], [-16.2, 24], [-13, 25.6], [-10.6, 24], [-9.8, 19], [-9.9, 13]], true, .8));
const BASSINS = [LUDIQUE, PETIT, GLISSE], EAU = -.045, POTEAUX = semis(decale(SUD, -.75, false), 5.43, 2.1).slice(0, 12);
const ILOT = direct(trace([[-2.2, 20.2], [0, 20.1], [2.2, 20.45], [4.4, 21], [4.5, 21.9], [2.2, 21.5], [0, 21.2], [-2.2, 21.25]], true, .6)), JETS = [[-1.1, 20.75], [.85, 20.75], [2.75, 21.1]];
const PF = {x0: -27.2, x1: -24.6, v0: 18.6, v1: 21.6, h: 2.6}, PISTE = trace([[-25.4, 18.9], [-24.9, 16.6], [-23.2, 14], [-21, 11.9], [-19, 10.4], [-17, 10.1], [-15.4, 10.6]], false, .5), haute = s => 2.75 - 2.5 * s ** .85;
const FENTES = [[[-7.5, 28.5], [-6.6, 24], [-5.9, 16], [-5.4, 4]], [[-7, 27], [0, 28.8], [6, 31], [14, 37], [22, 42.6]], [[22.1, 3], [22.7, 40]]].map(P => trace(P, false, 1.05));
const CLOTURE = [trace([[9.7, 7.4], [8.6, 9.3], [7.75, 10.9], [6.95, 12.6], [6.5, 14.2]]), trace([[7, 16.7], [10.4, 18], [14.6, 19.05], [19.2, 19], [20.2, 15], [19.9, 10], [18.6, 7.2]])];
const CHAISES = [[21.95, 16.5, PI / 2], [-7, 24.6, .5], [-19, 30.2, 2.6]], BACS = [[-13, 32.6], [-8.6, 34.2], [-3.6, 36.2], [2.2, 38.2], [7.4, 40.2], [16.5, 42.8]];

export default l => {
  const M = new Marche(), g = salle(-34.3, 23.6, 1, 45.6, 0, 6.6, {lueur: 2.5});
  const E = semis(SUD, 8, 4); for (const [x, v, a] of E) jour(g, [x, 2.65, v], [4 * Math.cos(a), 0, 4 * Math.sin(a)], [0, 2.6, 0], [-Math.sin(a), 0, Math.cos(a)], .8, 2, 2);
  for (const [x, v, a] of semis(NORD, 9, 4)) jour(g, [x, 4.4, v], [4.4 * Math.cos(a), 0, 4.4 * Math.sin(a)], [0, .85, 0], [-Math.sin(a), 0, Math.cos(a)], .7, 2, 1);
  for (const [x, v] of [[-26, 14], [-14, 10], [-14, 22], [-1, 12], [-1, 26], [12, 12], [12, 26], [18, 36]]) g.lampes.push({p: [x, 4.7, v], f: 9, veille: true});

  // ------------------------------------------------ où l'on marche : la plage, l'îlot est trop étroit, la plateforme du toboggan par son escalier
  M.forme([CONTOUR, ...BASSINS.map(B => decale(B, .1))], 0); const cloison = (L, h, e = .05) => { for (let i = 0; i + 1 < L.length; i++) garde(M, ...L[i], ...L[i + 1], 0, h, e); };
  for (const C of CLOTURE) cloison(C, 1.1); for (const [x, v] of POTEAUX) M.bloc(x, v, .24, .24, 0, 0, 5); for (const [x, v] of CHAISES) M.bloc(x, v, .45, .45, 0, 0, 2); for (const [x, v] of BACS) M.bloc(x, v, .3, .3, 0, 0, 1);
  cloison([[-8.3, 15], [-8.3, 23.4]], 2, .35); cloison([[-18.9, 9.6], [-18.9, 24]], .6, .45); cloison(PISTE, 3, .5); M.bloc(21.9, 8, .3, 1.5, 0, 0, .5);
  M.zone(PF.x0 + .3, PF.v0 + .5, PF.x1 - .3, PF.v1 + .1, PF.h); volee(null, M, -26.7, -25.1, PF.v1 + 4.2, PF.v1, 0, PF.h); for (const x of [-26.75, -25.05]) garde(M, x, PF.v1, x, PF.v1 + 4.1, 0, 3.4); for (const [x, v] of [[PF.x0, PF.v0], [PF.x1, PF.v0], [PF.x0, PF.v1], [PF.x1, PF.v1]]) M.bloc(x, v, .08, .08, 0, 0, 2.6);

  return lieuDe(l, {M, L: [g], top: 6.6, rayon: 45, debuts: [[1.5, 3, 0]], vues: ["h"], sonde: () => [0, 43], boite: {x0: -36, x1: 25, v0: .5, v1: 47.5},
    mots: [[-3, 5.5, 19.6, 22.4, -.1, 2.6, "L'îlot des trois jets", "Trois cols de cygne en métal font tomber un rideau d'eau. Le bord de l'îlot est habillé de carreaux bleu foncé."],
      [-6, 19.4, 22.4, 34.5, -1, .5, "Les couloirs de nage", "Des lignes rouges, bleues et blanches séparent les nageurs. Ici l'eau des couloirs et celle des loisirs se touchent. Leur nombre et leur longueur sont estimés sur les photos."],
      [6.4, 20.3, 6, 19.5, -1, 1.5, "Le petit bassin", "Un bassin à part, entouré d'un garde-corps de verre. Le ballon bleu est repris d'une photo."],
      [-28, -15, 8.5, 26, .1, 4.4, "Le toboggan", "Il figure sur une photo plus ancienne : piste crème, plateforme et escalier, au milieu des plantes. Sa fin et la forme de son bassin sont supposées."],
      [-35, 25, 26, 48, 0, 5.4, "La façade de verre", "Elle suit la courbe du bâtiment et regarde le parc. Un auvent mince passe devant, à l'extérieur : il apparaît aussi sur le relevé laser."],
      [21.5, 25, 0, 46, 0, 5.4, "Le mur de bois", "Un treillis de bois blond couvre le haut du mur. Les portes et les fenêtres du bas sont simplifiées."],
      [-36, 25, 0, 46, 4.3, 7, "Le plafond", "Des panneaux blancs un peu bombés, séparés par des fentes où pendent des lames blanches."],
      [-36, 25, 0, 47, -1, 7, "Piscine du Petit Port", "La salle des bassins, simplifiée d'après quatre photos et le relevé laser du toit. On arrive directement au bord de l'eau : l'accueil et les vestiaires ne sont pas montrés."]],
    dessine(t, vitres) { propres(t); t.piece = g; const r = hasard(44300); sols(t); eau(t); facade(t, vitres); bois(t); plafond(t); jets(t); toboggan(t); objets(t, r); }});
};

// ------------------------------------------------ matières du lieu : trois images calculées, et l'eau
const IMAGES = {
  treillis: ["bois", 128, .48, (x, y) => { const u = (x / .12) % 1, w = (y / .12) % 1, c = u < .3 || w < .3, k = w < .3 ? 1 : .9; return c ? k : .52; }],
  panneau: ["laque", 256, 2.4, (x, y) => { const f = Math.min(x % 1.2, 1.2 - x % 1.2, y % .6, .6 - y % .6); return f < .012 ? .8 : 1; }],
  grille: ["carrelage", 128, .4, (x, y) => (x / .025) % 1 < .42 && (y / .1) % 1 < .75 ? .68 : 1]}, CACHE = {};
function propre(nom) {
  if (CACHE[nom]) return CACHE[nom]; if (nom === "eau") return CACHE.eau = new THREE.ShaderMaterial({vertexShader: EAU_V, fragmentShader: EAU_F, uniforms: {uCiel: LUM.uCiel, uVeille: LUM.uVeille, uMini: LUM.uMini}});
  const [mere, n, m, f] = IMAGES[nom], d = new Uint8Array(4 * n * n); for (let i = 0; i < n * n; i++) { const c = 255 * f((i % n + .5) / n * m, ((i / n | 0) + .5) / n * m); d.set([c, c, c, 255], 4 * i); }
  const x = new THREE.DataTexture(d, n, n), a = matiere(mere), b = a.clone(); x.colorSpace = THREE.SRGBColorSpace; x.wrapS = x.wrapT = THREE.RepeatWrapping; x.magFilter = THREE.LinearFilter; x.minFilter = THREE.LinearMipmapLinearFilter; x.generateMipmaps = true; x.anisotropy = 8; x.repeat.setScalar(1 / m); x.needsUpdate = true; b.map = x; b.onBeforeCompile = a.onBeforeCompile; b.customProgramCacheKey = a.customProgramCacheKey; return CACHE[nom] = b;
}
/** Au moment de faire les maillages, donne leurs matières à ces surfaces-là. */
function propres(t) { const maille = t.maille.bind(t); t.maille = () => { const e = maille(); for (const o of e.l) if (o.name === "eau" || IMAGES[o.name]) { o.material = propre(o.name); if (o.name === "eau") o.castShadow = o.receiveShadow = false; } return e; }; }
const EAU_V = "varying vec3 vP; varying vec3 vC; void main() { vP = position; vC = (inverse(modelMatrix) * vec4(cameraPosition, 1.)).xyz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }";
const EAU_F = `varying vec3 vP; varying vec3 vC; uniform vec3 uCiel, uVeille, uMini;
float h2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float br(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1., 0.)), f.x), mix(h2(i + vec2(0., 1.)), h2(i + vec2(1., 1.)), f.x), f.y); }
float vague(vec2 q) { vec2 w = q + .9 * vec2(br(q * .7), br(q * .7 + 9.)); return .55 * br(w * 1.3) + .3 * br(w * 2.9 + 4.) + .15 * br(w * 6.5); }
void main() {
  vec3 I = normalize(vP - vC); float d = length(vP - vC), e = .06 + .012 * d; vec2 q = vec2(vP.x, -vP.z);
  float calme = q.y > 21.5 && q.x > -6.2 ? .35 : 1., a = vague(q), k = calme * .20 / (1. + .05 * d);
  vec3 n = normalize(vec3(-(vague(q + vec2(e, 0.)) - a) / e * k, 1., (vague(q + vec2(0., e)) - a) / e * k)), R = reflect(I, n); R.y = max(R.y, .02);
  float veines = pow(1. - abs(2. * vague(q * 1.15 + 3.) - 1.), 9.), c = max(-I.y, .02);
  vec3 lum = uCiel * .17 + uVeille * .16 + uMini, fond = mix(vec3(.015, .33, .44), vec3(.06, .50, .58), a);
  float bandes = q.y > 22. && q.x > -6. ? smoothstep(.2, .1, abs(fract((q.y - 22.) / 2.5) - .5) * 2.5) * step(-4., q.x) * step(q.x, 17.4) : 0.; fond = mix(fond, vec3(.01, .06, .14), bandes * .5 * smoothstep(.05, .5, c));
  fond += vec3(.26, .40, .40) * veines * calme * smoothstep(0., .5, c);
  // ce que l'eau renvoie : le plafond blanc, ou la façade claire au sud et à l'est
  vec3 p = vP + R * (5.4 / R.y); float sud = min(39.8 + .385 * p.x, 45.5), dehors = max(smoothstep(-9., 9., -p.z - sud), smoothstep(-26., -38., p.x) * smoothstep(12., 24., -p.z)), nord = smoothstep(4., 1., -p.z);
  vec3 plaf = vec3(.42, .50, .52) * (uCiel * .12 + uVeille * .16 + uMini), ciel = mix(vec3(.46, .62, .60), vec3(.80, .94, .97), smoothstep(.02, .3, R.y)) * uCiel * .26, mur = mix(plaf, vec3(.50, .36, .18) * lum, .45);
  float fr = clamp(.03 + .97 * pow(1. - max(dot(-I, n), 0.), 4.2), 0., .85); gl_FragColor = vec4(mix(fond * lum, mix(mix(plaf, mur, nord * (1. - dehors) * smoothstep(.02, .3, R.y)), ciel, dehors), fr), 1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// ------------------------------------------------ plage, margelles, eau
function sols(t) {
  const RIVE = BASSINS.map(B => decale(B, .82)); etendue(t, "carrelage", decale(CONTOUR, .3), RIVE, 0, PLAGE, HA, 2.4);
  for (const B of BASSINS) { const D = [0, .05, .27, .64, .8, .82].map(d => decale(B, d)); bande(t, "laque", D[0], D[1], .002, .002, MARINE, HA); bande(t, "carrelage", D[1], D[2], .002, .002, BLANC, HA); bande(t, "grille", D[2], D[3], .002, .002, 0xe9ece9, HA); bande(t, "carrelage", D[3], D[4], .002, .002, BEIGE, HA); bande(t, "laque", D[4], D[5], .002, .002, MARINE, HA); bande(t, "laque", D[0], D[0], EAU - .3, .002, MARINE, (i, j) => { const a = B[i], b = B[j], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, 0, (b[0] - a[0]) / l]; }); }
}
function eau(t) {
  for (const B of BASSINS) etendue(t, "eau", B, [], EAU, BLANC, HA, 60);
  // lignes d'eau : flotteurs en chapelet ; rouges près du bord est, bleus et blancs ensuite, rouges à l'ouest
  for (let k = 0; k < 6; k++) { const v = 22.3 + 2.42 * k - (k === 5 ? .25 : 0), n = 170, q = t.de("laque"); let o = -1; for (let i = 0; i <= n; i++) { const x = -5.8 + 25.1 * i / n, gros = (i >> 1) % 2 ? .07 : .055, m = Math.floor(i / 2), c = teinte(x < 1.5 ? (m % 2 ? ROUGE : BLANC) : x > 14 ? (m % 3 ? ROUGE : BLEU) : m % 2 ? BLEU : BLANC), d = q.n; for (let j = 0; j <= 6; j++) { const a = j / 6 * 2 * PI, C = Math.cos(a), S = Math.sin(a); t.som(q, x, EAU + .015 + gros * S, v + gros * C, 0, S, C, i, j, c); } if (o >= 0) for (let j = 0; j < 6; j++) q.I.push(o + j, d + j + 1, o + j + 1, o + j, d + j, d + j + 1); o = d; } }
}

// ------------------------------------------------ la façade de verre, l'auvent et le garde-corps du dehors
function facade(t, vitres) {
  const L = semis(SUD, 1.06), D = decale(SUD, 1.7, false), n = SUD.length; vitres.h = [];
  for (let i = 0; i + 1 < n; i++) { const [a, b] = [D[i], D[i + 1]], l = Math.hypot(b[0] - a[0], b[1] - a[1]); vitres.h.push([[a[0], -.4, a[1]], [b[0] - a[0], 0, b[1] - a[1]], [0, HP + .8, 0], [-(b[1] - a[1]) / l, 0, (b[0] - a[0]) / l]]); }
  bande(t, "beton", decale(SUD, .1, false), D, -.02, -.02, 0xb9bbb6, HA, false); bande(t, "laque", decale(SUD, -.1, false), D, HP + .02, HP + .02, BLANC, BAS, false);
  for (const [A, B] of [[SUD[0], D[0]], [D[n - 1], SUD[n - 1]]]) t.pan("beton", [A[0], -.4, A[1]], [B[0] - A[0], 0, B[1] - A[1]], [0, HP + .9, 0], [A[0] > 0 ? -1 : .3, 0, A[0] > 0 ? 0 : 1], 0xc4c8c7, 2);
  for (const [y, e] of [[3.86, .3]]) { const A = decale(SUD, 1.25, false), B = decale(SUD, 1.62, false); bande(t, "laque", A, B, y, y, 0xdfe4e2, BAS, false); bande(t, "laque", A, A, y, y + e, 0xe6eae8, i => { const b = SUD[i + 1] || SUD[i], a = SUD[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, 0, (b[0] - a[0]) / l]; }, false); }
  const G = decale(SUD, 1.15, false); for (const y of [.12, 1.05]) t.tube("laque", G.map(([x, v]) => [x, y, v]), .022, BLANC, 5); for (const [x, v] of semis(G, .14)) t.pan("laque", [x - .008, .12, v], [.016, 0, 0], [0, .93, 0], [0, 0, -1], BLANC);
  // montants tous les 1,06 m, traverse au-dessus des portes, seuil et tête
  L.forEach(([x, v, a], i) => { t.dans(x, 0, v, a); t.boite("laque", -.03, 0, -.02, .06, HP, .14, 0xdfe3e1, "bh"); if (i + 1 < L.length) { const b = Math.hypot(L[i + 1][0] - x, L[i + 1][1] - v) + .02; t.boite("laque", 0, 2.17, -.01, b, .08, .11, 0xdfe3e1, ""); t.boite("laque", 0, 0, -.01, b, .07, .11, 0xcfd4d2, "b"); t.boite("laque", 0, HP - .1, -.01, b, .1, .12, 0xdfe3e1, "h"); if (i % 5 === 1 || i % 5 === 2) { for (const s of [.05, b - .11]) t.boite("laque", s, .07, .03, .06, 2.1, .07, BLANC, "b"); t.boite("laque", .05, 2.08, .03, b - .1, .08, .07, BLANC, ""); t.boite("metal", i % 5 === 1 ? b - .18 : .12, .95, .1, .03, .3, .04, INOX, ""); } } t.fin(); });
  for (const [x, v] of POTEAUX) { t.tour("beton", x, 0, v, [[.24, 0], [.24, 2.6], [.24, HP + .3]], 0xc4c8c7, 18); t.tour("laque", x, 0, v, [[.3, 0], [.3, .02], [.24, .03]], GRIS, 18); }
}

// ------------------------------------------------ les murs de bois : au nord et à l'est sous un bandeau vitré, à l'ouest au-dessus des portes
function bois(t) {
  for (let i = 0; i + 1 < NORD.length; i++) { const [a, b] = [NORD[i], NORD[i + 1]], l = Math.hypot(b[0] - a[0], b[1] - a[1]); t.dans(a[0], 0, a[1], Math.atan2(b[1] - a[1], b[0] - a[0])); t.pan("carrelage", [0, 0, .03], [l, 0, 0], [0, .14, 0], [0, 0, 1], BLANC); t.pan("treillis", [0, .14, 0], [l, 0, 0], [0, HB - .14, 0], [0, 0, 1], BOIS, 1.2, [i * .96, 0]); t.pan("laque", [0, HB, -.22], [l, 0, 0], [0, 0, .24], HA, 0xdfe3e1); t.pan("laque", [0, HB - .07, .02], [l, 0, 0], [0, .07, 0], [0, 0, 1], 0xc98f45);
    t.pan("ciel", [-.1, HB, -.24], [l + .2, 0, 0], [0, 2.6, 0], [0, 0, 1], [.30, .36, .40]); t.fin(); }
  for (const [x, v, a] of semis(NORD, .96)) { t.dans(x, 0, v, a); t.boite("laque", -.03, HB, -.16, .06, 2.4, .12, 0xdfe3e1, "bhf"); t.fin(); }
  t.pan("laque", [22.62, HB, .6], [0, 0, .5], [0, 2.6, 0], [-1, 0, 0], 0xdfe3e1); t.pan("laque", [-34.02, HB, 19.9], [-.3, 0, 0], [0, 2.6, 0], [0, 0, -1], 0xdfe3e1);
  // la porte par où l'on arrive (supposée)
  { const v = auV(NORD, 1.6); t.dans(1.6, 0, v + .02, -.066); t.boite("laque", -1, 0, 0, 2, 2.3, .07, SOMBRE, "bf"); for (const s of [-.93, .02]) { t.pan("laque", [s, .04, .075], [.91, 0, 0], [0, 2.18, 0], [0, 0, 1], 0xa9b3b4); t.pan("laque", [s + .2, 1, .08], [.5, 0, 0], [0, 1, 0], [0, 0, 1], 0x58666a); t.boite("metal", s < 0 ? -.12 : .08, .95, .08, .04, .3, .05, INOX, "f"); } t.boite("laque", -.3, 2.42, 0, .6, .22, .05, 0x1f7a4c, "f"); t.fin(); }
  // le mur ouest : « s » se compte depuis l'angle sud, comme sur la photo
  const l = 44.4, ang = Math.atan2(44.4, .8); t.dans(22.6, 0, 1, ang); const x = s => l - s, pan = (nom, s0, s1, y0, y1, c, v = 0) => t.pan(nom, [x(s1), y0, v], [s1 - s0, 0, 0], [0, y1 - y0, 0], [0, 0, 1], c, 1.6), b = (nom, s0, s1, y0, y1, v, p, c) => t.boite(nom, x(s1), y0, v, s1 - s0, y1 - y0, p, c, "f")
  pan("treillis", .2, l, HO, HP + .9, BOIS, .06); t.pan("bois", [0, HO, -.3], [l, 0, 0], [0, 0, .36], BAS, 0xc98f45, 2); pan("treillis", 0, .2, 0, HP + .9, BOIS, .02);
  pan("faience", .2, 6.2, 0, HO, BLANC); pan("faience", 2.4, 6, .75, HO, BLEU, .015); for (const [a, z, h] of [[2.4, 3.1, 1.05], [5.1, 6, 1.35], [4.4, 5.1, 1.0]]) pan("faience", a, z, .7, h, BLANC, .02); b("carrelage", .8, 2.4, 0, .55, 0, .5, BLANC);
  const verre = (s0, s1, c = 0x8f9a9c) => { pan("laque", s0, s1, 0, HO, c, -.02); const n = Math.max(1, Math.round((s1 - s0) / 1.05)); for (let i = 0; i <= n; i++) { const s = s0 + (s1 - s0) * i / n; b("laque", s - .035, s + .035, 0, HO, -.02, .08, 0xc6cccb); } for (const y of [0, 2.08]) b("laque", s0, s1, y, y + .07, -.02, .07, 0xc6cccb); for (let i = 0; i < n; i++) pan("voile", s0 + (s1 - s0) * i / n + .1, s0 + (s1 - s0) * (i + 1) / n - .1, .12, 2.02, 0xd5dedd, .01); };
  const noir = (s0, s1) => { pan("faience", s0, s1, 0, 1.25, BLANC, .05); b("laque", s0, s1, 1.25, HO, 0, .08, SOMBRE); };
  const baies = (s0, s1) => { const n = Math.round((s1 - s0) / 1.3), c = [[.035, .055, .022], [.065, .095, .050], [.12, .15, .13]]; for (let k = 0; k < 3; k++) pan("ciel", s0, s1, .62 + .61 * k, .62 + .61 * (k + 1), c[k], -.02); pan("faience", s0, s1, 0, .62, 0xdfe5e4, .02); for (let i = 0; i <= n; i++) { const s = s0 + (s1 - s0) * i / n; b("laque", s - .04, s + .04, .6, HO, -.02, .09, SOMBRE); } for (const y of [.6, 1.42, HO - .07]) b("laque", s0, s1, y, y + .07, -.02, .08, 0x59646a); };
  noir(6.2, 6.7); verre(6.7, 11); noir(11, 11.6); verre(11.6, 13.2, 0x79868a); noir(13.2, 13.9); verre(13.9, 20); noir(20, 21.4); baies(21.4, 26.6); noir(26.6, 28); baies(28, 33.2); noir(33.2, 34.4); verre(34.4, 40.6); noir(40.6, 41.4); pan("faience", 41.4, l, 0, HO, BLANC);
  // un panneau d'aplats bleus et blancs, un afficheur rouge éteint, deux petits panneaux
  b("laque", 17.4, 21.4, 3.35, 4.25, .06, .04, 0x4fa9c9); for (const [a, h] of [[17.7, .5], [18.3, .75], [20.3, .4], [20.8, .7]]) t.tri("laque", [[x(a), 3.4, .105], [x(a + .35), 3.4, .105], [x(a + .35), 3.4 + h, .105]], BLANC); b("laque", 18.9, 19.9, 4.42, 4.62, .06, .08, 0x5e2523); for (const s of [20.3, 27]) { b("laque", s, s + .6, .75, 1.2, .05, .02, 0xbfe0dd); b("laque", s + .15, s + .45, .85, 1.1, .07, .005, 0x46605f); } t.fin();
}

// ------------------------------------------------ le plafond : panneaux blancs, fentes sombres et lames pendues
function plafond(t) {
  etendue(t, "panneau", decale(CONTOUR, .3), [], plafondA, 0xe9f3f5, BAS, 3.2);
  for (const [i, F] of FENTES.entries()) { const e = i === 2 ? .45 : .62, A = decale(F, -e, false), B = decale(F, e, false), h = p => plafondA(...p) - .03, P = []; for (let j = 0; j + 1 < F.length; j++) { const q = [A[j], A[j + 1], B[j + 1], B[j]].map(p => [p[0], h(p) - .02, p[1]]); P.push(q[0], q[1], q[2], q[0], q[2], q[3]); } t.tri("uni", P, 0x3d474b, P.map(() => BAS)); for (const k of [-.3, .1, .35]) t.tube("metal", decale(F, k * e / .6, false).map(p => [p[0], h(p) - .08, p[1]]), k === .1 ? .07 : .02, 0x7b8589, 5); 
    for (const [x, v, a] of semis(F, 1.05, .4)) { const y = h([x, v]); t.dans(x, 0, v, a + PI / 2); t.boite("laque", -e - .05, y - .82, -.02, 2 * e + .1, .8, .04, BLANC, "h"); t.fin(); } }
  // projecteurs carrés, près des poteaux et au milieu de la salle
  for (const [x, v, a] of [...POTEAUX.map(([x, v, a]) => [x + 1.5 * Math.sin(a), v - 1.5 * Math.cos(a), a]).map(([x, v, a], i) => [POTEAUX[i][0] - 1.6 * Math.sin(a), POTEAUX[i][1] + 1.6 * Math.cos(a), a]), [1, 17, .3], [-14, 16, 0], [13, 13, .3], [9, 27, .3], [-24, 18, 1]]) { const y = plafondA(x, v); t.dans(x, 0, v, a); t.barre("metal", [0, y, 0], [0, y - .3, 0], .04, GRIS); t.boite("metal", -.75, y - .34, -.03, 1.5, .05, .06, GRIS, ""); for (const s of [-.62, .12]) { t.boite("laque", s, y - .46, -.25, .5, .09, .5, 0x8b9396, ""); t.pan("veille", [s + .06, y - .465, -.19], [.38, 0, 0], [0, 0, .38], BAS, [.8, .85, .84]); } t.fin(); }
}

// ------------------------------------------------ l'îlot bleu et ses trois jets, le bouillon
const ecume = (t, x, y, v, a, h) => t.tour("voile", x, y, v, Array.from({length: 6}, (_, i) => [a * Math.sin(i / 5 * PI) + 1e-3, h * (1 - Math.cos(i / 5 * PI)) / 2]), 0xffffff, 9);
function jets(t) {
  etendue(t, "carrelage", ILOT, [], .2, 0xe2e3de); const D = decale(ILOT, .02); bande(t, "faience", D, D, EAU - .3, .2, MARINE, (i, j) => { const a = ILOT[i], b = ILOT[j], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[1] - a[1]) / l, 0, -(b[0] - a[0]) / l]; });
  for (const [x, v] of JETS) { t.dans(x, .2, v, -.62); t.boite("metal", -.09, 0, -.09, .18, 1.62, .18, INOX, "b"); t.boite("metal", -.2, 0, -.2, .4, .02, .4, INOX, "b");
    t.tri("metal", [[-.09, 1.62, -.09], [.3, 1.9, -.13], [.3, 1.9, .13], [-.09, 1.62, -.09], [.3, 1.9, .13], [-.09, 1.62, .09]], 0xdfe3e4); t.tri("metal", [[.09, 1.62, -.09], [.34, 1.76, -.13], [.34, 1.76, .13], [.09, 1.62, -.09], [.34, 1.76, .13], [.09, 1.62, .09]], GRIS, Array(6).fill(BAS)); for (const s of [-1, 1]) t.tri("metal", [[-.09, 1.62, s * .09], [.09, 1.62, s * .09], [.34, 1.76, s * .13], [-.09, 1.62, s * .09], [.34, 1.76, s * .13], [.3, 1.9, s * .13]], INOX, Array(6).fill([0, 0, s]));
    const C = [[.3, 1.9, -.13], [.3, 1.9, .13], [.72, 1.55, .3], [.72, 1.55, -.3]]; t.tri("feuille", [C[0], C[1], C[2], C[0], C[2], C[3]], 0x4c5f60, Array(6).fill([.6, .8, 0])); t.tri("feuille", [C[0], C[3], [.34, 1.7, -.13], C[1], C[2], [.34, 1.7, .13]], 0x3b4849, [...Array(3).fill([0, 0, -1]), ...Array(3).fill([0, 0, 1])]);
    const r = hasard(7 + x * 10 | 0), jet = (e, w, o) => nappe(t, "voile", (s, k) => { const q = k ** 1.1, f = .06 * Math.sin(s * 23 + e * 40) + .03 * Math.sin(s * 61); return [.66 + e + 1.15 * Math.sqrt(q) * .95 + f * q, 1.56 - 1.78 * q, (s - .5) * (w + .5 * q)]; }, 16, 8, o, [.7, .5, 0]); jet(0, .55, 0xffffff); jet(-.07, .5, 0xe9f6f8); jet(.05, .42, 0xffffff);
    for (let i = 0; i < 14; i++) ecume(t, 1.7 + .6 * r(), -.36, -.6 + 1.2 * r(), .16 + .2 * r(), .2 + .16 * r()); t.fin(); }
  const r = hasard(12); for (let i = 0; i < 90; i++) { const a = r() * 6.283, d = 1.25 * Math.sqrt(r()), e = 1 - d / 1.3; ecume(t, 2.6 + d * Math.cos(a) * (i % 2 ? 1 : .9) + (i % 2 ? 1.1 : -1), -.14, 10.6 + d * Math.sin(a) * .7, .12 + .2 * r(), .14 + .55 * e * r()); }
}

// ------------------------------------------------ le toboggan, son escalier, les plantes et le champignon d'eau
function toboggan(t) {
  const n = PISTE.length - 1, pt = (i, a, R) => { const p = PISTE[i], q = PISTE[Math.min(n, i + 1)], o = PISTE[Math.max(0, i - 1)], l = Math.hypot(q[0] - o[0], q[1] - o[1]), nx = -(q[1] - o[1]) / l, nv = (q[0] - o[0]) / l; return [p[0] + nx * R * Math.cos(a), haute(i / n) + .62 + R * Math.sin(a), p[1] + nv * R * Math.cos(a)]; };
  // une gouttière épaisse, ouverte vers le haut : dehors crème, dedans plus clair, un joint tous les deux mètres
  for (const [R, c, s] of [[.62, CREME, 1], [.57, 0xf3efdd, -1]]) nappe(t, "laque", (u, k) => pt(Math.round(u * n), PI * (.86 + 1.28 * k), R), n, 12, c, p => { const i = PISTE.reduce((m, q, j) => Math.hypot(q[0] - p[0], q[1] - p[2]) < Math.hypot(PISTE[m][0] - p[0], PISTE[m][1] - p[2]) ? j : m, 0), C = PISTE[i]; return [s * (p[0] - C[0]), s * (p[1] - haute(i / n) - .62), s * (p[2] - C[1])]; });
  for (const a of [.86, 2.14]) t.tube("laque", PISTE.map((_, i) => pt(i, a * PI, .595)), .045, CREME, 6); for (let i = 3; i < n; i += 4) t.tube("laque", Array.from({length: 13}, (_, k) => pt(i, PI * (.86 + 1.28 * k / 12), .63)), .03, 0xd2c9ac, 5);
  for (const i of [7, 14, 19]) { const [x, v] = PISTE[i], y = haute(i / n); if (y > .5) t.cylindre("laque", x, 0, v, .1, y + .05, 0xd9d4c2, 12); }
  const {x0, x1, v0, v1, h} = PF, fer = (A, B, e = .035, c = BLANC) => t.barre("laque", A, B, e, c); t.boite("laque", x0, h - .22, v0, x1 - x0, .2, v1 - v0, 0x59625f, ""); t.pan("tole", [x0, h, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], HA, 0x8b9490); for (const x of [x0 + .1, x1 - .1]) for (const v of [v0 + .1, v1 - .1]) t.cylindre("laque", x, 0, v, .07, h - .2, 0x8e9896, 10);
  const main = (A, B) => { for (const y of [1.05, .55, .12]) fer([A[0], A[1] + y, A[2]], [B[0], B[1] + y, B[2]], y > 1 ? .045 : .02); const k = Math.max(2, Math.round(Math.hypot(B[0] - A[0], B[2] - A[2]) / .14)); for (let i = 0; i <= k; i++) { const p = A.map((a, j) => a + (B[j] - a) * i / k); t.pan("laque", [p[0] - .009, p[1] + .12, p[2]], [.018, 0, 0], [0, .93, 0], [0, 0, 1], BLANC); t.pan("laque", [p[0], p[1] + .12, p[2] - .009], [0, 0, .018], [0, .93, 0], [1, 0, 0], BLANC); if (i % 7 === 0) fer(p, [p[0], p[1] + 1.05, p[2]], .04); } };
  main([x0, h, v0], [x0, h, v1]); main([x1, h, v0 + .1], [x1, h, v1]); main([x0, h, v0], [-26.1, h, v0]); main([x0, h, v1], [-26.7, h, v1]); main([-25.1, h, v1], [x1, h, v1]); main([-26.7, 0, v1 + 4.2], [-26.7, h, v1]); main([-25.1, 0, v1 + 4.2], [-25.1, h, v1]);
  for (let i = 1; i < 16; i++) t.boite("tole", -26.65, h * i / 16 - .04, v1 + 4.2 - 4.2 * i / 16 - .02, 1.5, .04, .3, 0x4b5351, ""); for (const x of [-26.7, -25.1]) t.barre("laque", [x, -.05, v1 + 4.25], [x, h - .12, v1], .05, 0x59625f, .22);
  // le muret de carreaux bleus et sa haie
  t.boite("faience", -19.3, 0, 9.7, .8, .48, 14.3, BLEU, "b"); t.boite("carrelage", -19.36, .48, 9.64, .92, .05, 14.42, 0xe2e3de, ""); t.pan("uni", [-19.2, .535, 9.8], [.6, 0, 0], [0, 0, 14.1], HA, 0x4b3a2c);
  const r = hasard(91); for (let i = 0; i < 15; i++) { t.dans(-19.1 + .2 * r(), .3, 10.4 + i * .94, r() * 3); buisson(t, 1 + (i % 4 === 1 ? 1.1 : .6 * r()), r, 84); t.fin(); } for (const [x, v, h] of [[-22.6, 17, 1.9], [-23.4, 20.6, 1.7], [-22.4, 23.4, 1.5], [-28.6, 17.8, 2]]) { t.boite("carrelage", x - .35, 0, v - .35, .7, .6, .7, 0xd8dbd6, "b"); t.dans(x, .4, v, h); buisson(t, h, r); t.fin(); }
  const [cx, cv] = [-14.6, 15]; t.cylindre("metal", cx, -.4, cv, .09, 1.95, INOX, 12); t.tour("laque", cx, 1.45, cv, [[.1, .02], [.55, .02], [.42, .2], [.12, .3], [0, .31]], CREME, 20); nappe(t, "voile", (s, k) => { const a = s * 2 * PI, R = .56 + .42 * Math.sqrt(k) + .03 * Math.sin(s * 80) * k; return [cx + R * Math.cos(a), 1.5 - 1.6 * k, cv + R * Math.sin(a)]; }, 40, 7, 0xffffff, p => [p[0] - cx, .3, p[2] - cv]);
}
/** Une touffe de longues feuilles : légère, lue comme une plante d'intérieur. */
function buisson(t, h, r, n = 46) { for (let i = 0; i < n; i++) { const a = r() * 6.283, y = h * (.12 + .8 * r()), e = .04 + .13 * r(), L = .28 + .28 * r(), k = .65 + .7 * r(), C = Math.cos(a), S = Math.sin(a), p = [e * C, y, e * S], q = [(e + L) * C, y + L * (.55 - r()), (e + L) * S], m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + .06, (p[2] + q[2]) / 2], w = .06, n = [.35 * C, .9, .35 * S], c = teinte(FEUILLE).map(z => z * k); t.tri("feuille", [p, [m[0] - S * w, m[1], m[2] + C * w], q, p, q, [m[0] + S * w, m[1], m[2] - C * w]], c, Array(6).fill(n)); } t.cylindre("bois", 0, 0, 0, .025, h * .8, 0x6a5440, 6, false); }

// ------------------------------------------------ garde-corps de verre, chaises de surveillance, bacs, ballon, banc
function objets(t, r) {
  for (const C of CLOTURE) { const L = semis(C, 1.45, .1); t.tube("metal", C.map(([x, v]) => [x, 1.1, v]), .028, INOX, 8); L.forEach(([x, v, a], i) => { t.cylindre("metal", x, 0, v, .028, 1.08, INOX, 8); t.cylindre("metal", x, 0, v, .07, .015, INOX, 10); const q = L[i + 1]; if (!q) return; const d = [q[0] - x, q[1] - v]; nappe(t, "voile", (s, k) => [x + d[0] * (.05 + .9 * s), .1 + .88 * k, v + d[1] * (.05 + .9 * s)], 1, 1, 0xcfe6e6, [Math.sin(a), 0, -Math.cos(a)], true); for (const y of [.25, .85]) for (const s of [.05, .95]) t.boite("metal", x + d[0] * s - .03, y, v + d[1] * s - .03, .06, .05, .06, INOX, ""); }); }
  for (const [x, v, a] of CHAISES) { t.dans(x, 0, v, a); for (const s of [-1, 1]) { t.barre("laque", [s * .42, 0, .42], [s * .27, 1.5, .1], .055, BLANC); t.barre("laque", [s * .42, 0, -.5], [s * .27, 2.05, -.25], .055, BLANC); t.barre("laque", [s * .28, 1.72, .22], [s * .28, 1.72, -.25], .05, BLANC); } for (let i = 1; i < 5; i++) t.boite("laque", -.4 + i * .03, i * .28, .36 - i * .055, .8 - i * .06, .035, .12, BLANC, ""); t.boite("laque", -.29, 1.45, -.28, .58, .045, .5, BLANC, ""); t.boite("laque", -.29, 1.6, -.29, .58, .45, .035, BLANC, ""); t.fin(); }
  for (const [i, [x, v]] of BACS.entries()) { t.tour("laque", x, 0, v, [[.27, 0], [.33, .62], [.3, .62], [.28, .55], [0, .55]], 0xc6cac7, 4); t.dans(x, .5, v, i); buisson(t, 1.1 + .5 * (i % 2), r); t.fin(); }
  // le ballon bleu du petit bassin, le banc carrelé et son écran blanc, les poteaux à cordon, l'horloge sans chiffres
  t.tour("laque", 13.2, -.25, 12.6, Array.from({length: 13}, (_, i) => { const a = -.35 + i / 12 * (PI / 2 + .35); return [.95 * Math.cos(a) + 1e-4, .35 + .95 * Math.sin(a)]; }), 0x2a86c9, 26);
  t.boite("faience", -8.6, 0, 15, .7, .48, 8.4, BLANC, "b"); t.boite("carrelage", -8.62, .48, 14.96, .74, .04, 8.48, 0xe8ebe8, ""); nappe(t, "laque", (s, k) => [-8.55 - .25 * Math.sin(s * PI), .5 + 1.55 * k, 15.2 + 5.6 * s], 14, 2, 0xeef2f1, [1, 0, 0]); nappe(t, "laque", (s, k) => [-8.6 - .25 * Math.sin(s * PI), .5 + 1.55 * k, 15.2 + 5.6 * s], 14, 2, 0xe3e9e8, [-1, 0, 0]); t.tube("metal", Array.from({length: 15}, (_, i) => [-8.57 - .25 * Math.sin(i / 14 * PI), 2.07, 15.2 + 5.6 * i / 14]), .03, INOX, 6);
  for (const v of [31.2, 32.8, 34.4]) { t.cylindre("laque", 21.6, 0, v, .03, .95, 0x33383b, 8); t.cylindre("laque", 21.6, 0, v, .15, .02, 0x33383b, 14); } for (const v of [31.2, 32.8]) t.tube("tissu", Array.from({length: 9}, (_, i) => [21.6, .9 - .28 * 4 * (i / 8) * (1 - i / 8), v + 1.6 * i / 8]), .018, ROUGE, 5);
  for (const v of [6.8, 8.4]) t.boite("bois", 21.75, .4, v - .7, .4, .06, 1.4, 0xd7b582, ""); for (const v of [6.3, 7.3, 7.9, 8.9]) t.boite("metal", 21.8, 0, v, .3, .4, .05, INOX, "b");
  // échelles d'inox des bassins
  for (const [x, v, a] of [[-6, 25.6, 0], [-6, 32.4, 0], [19.4, 24, PI], [19.4, 32.4, PI], [19.3, 13.5, PI]]) { t.dans(x, 0, v, a); for (const z of [-.27, .27]) t.tube("metal", [[-.75, 0, z], [-.75, .62, z], [-.62, .84, z], [-.4, .9, z], [-.12, .82, z], [.02, .6, z], [.05, EAU - .2, z]], .021, INOX, 7); t.fin(); }
}
