// Balthazar, restaurant du 6 rue Santeuil : la salle principale, son mur de pierre et ses photos de famille.
// Repère : la porte sur la rue, à l'ouest ; x vers la droite en entrant (le sud), v vers le fond (l'est), y depuis le sol (15,55 m NGF).
// Mesuré : la façade et les murs de l'immeuble (BD TOPO), la rue (LiDAR).
// Vu sur deux photos du site du restaurant : le mur de moellons, le lambris rouge, les cadres (places calculées par la perspective), les tables, les deux sortes de sièges,
//   les ampoules, les pots suspendus, les rideaux, le plafond et son bandeau lumineux, la porte-fenêtre à trois vantaux.
// Supposé : la place de la salle dans la façade, le mur de droite, le mur du fond, la desserte et la porte de la cuisine, que les photos ne montrent pas.
import * as THREE from "three";
import {matiere, Marche, Tas} from "../moteur.js";
import {PLI, hasard, jour, lieuDe, mur, nappe, pris, salle} from "./outils.js";

const {abs, cos, sin, PI, max, min, hypot} = Math, TAU = 2 * PI, HA = [0, 1, 0], BA = [0, -1, 0], AV = [0, 0, 1], FO = [0, 0, -1], DR = [1, 0, 0], GA = [-1, 0, 0];
const XM = -4.3, XS = 2.05, VF = .32, VG = .2, VR = 9.6, H = 3.3;          // mur de pierre, mur de droite, façade et vitrages, fond, plafond
const HB = 2.92, XB = XM + .76, HL = 1.2;                                  // bandeau du plafond le long des pierres, haut du lambris
const BA_ = {x0: -3.53, x1: -1.2, y: 3.26}, BP = {x0: -.62, x1: 1.12, y: 2.62}; // porte-fenêtre à trois vantaux, porte d'entrée
const XC = -.72, VC = 1.75;                                                // limite des carreaux de ciment, tringle du rideau de l'entrée
const ROUGE = 0x79312b, PLAF = 0x8a4136, CADRE = 0x6c2a24, MUR = 0x86382e, CREME = 0xe9d8b2, RIDEAU = 0x93301f, BEIGE = 0xb59a78, NOIR = 0x1c1a1a, LAITON = 0xb98d4e, NOYER = 0x9a6a42, CUIR = 0xa8662f, CUIRS = 0x5c321f, ANCIEN = 0x5a3d22;
/** Les cadres du mur de pierre : v du centre, y du centre, largeur, hauteur, sorte. */
const CADRES = [[.98, 2.28, .74, .78, 1], [1.85, 2.23, .42, .37, 0], [2.42, 2.45, .3, .42, 0], [3.0, 2.24, .38, .36, 0], [3.43, 2.56, .28, .36, 0], [3.87, 2.36, .3, .38, 0], [3.97, 1.78, .42, .34, 0], [3.13, 1.64, .33, .42, 0], [2.7, 1.76, .27, .25, 0], [2.2, 1.78, .25, .35, 2], [1.55, 1.61, .28, .36, 0], [.95, 1.52, .3, .26, 0], [.47, 1.68, .25, .36, 0], [5.55, 2.44, .28, .4, 0], [5.55, 1.84, .43, .36, 0], [6.6, 2.2, .5, .4, 0], [7.4, 1.75, .3, .38, 0], [7.9, 2.35, .36, .44, 1], [8.6, 1.9, .4, .32, 0]];

// ------------------------------------------------------------------ matières dessinées ici
const melange = (a, b, t) => a.map((x, i) => x + (b[i] - x) * t), doux = (a, b, x) => { x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
function image(w, h, mx, my, point) { const d = new Uint8Array(4 * w * h); for (let j = 0, i = 0; j < h; j++) for (let k = 0; k < w; k++, i += 4) { const c = point(k, j); d[i] = min(255, max(0, c[0])); d[i + 1] = min(255, max(0, c[1])); d[i + 2] = min(255, max(0, c[2])); d[i + 3] = 255; } const t = new THREE.DataTexture(d, w, h); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.repeat.set(1 / mx, 1 / my); t.needsUpdate = true; return t; }
/** Moellons irréguliers noyés dans un mortier clair ; le relief est peint comme vu sous une lumière rasante qui tombe du plafond. */
function moellons() {
  const W = 1152, Hh = 768, mx = 4.8, my = 3.2, nx = 23, ny = 29, r = hasard(140), G = [], n = 64, B = Float32Array.from({length: n * n}, r);
  const bruit = (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, q = (k, l) => B[(l & 63) * n + (k & 63)]; return (q(i, j) * (1 - a) + q(i + 1, j) * a) * (1 - b) + (q(i, j + 1) * (1 - a) + q(i + 1, j + 1) * a) * b; };
  const T = [[118, 96, 72], [158, 130, 92], [92, 82, 72], [176, 150, 108], [134, 116, 92], [104, 96, 90], [148, 112, 74], [190, 166, 124]];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) G.push([(i + .5 * (j % 2) + .05 + .9 * r()) / nx, (j + .08 + .84 * r()) / ny, .45 + 1.1 * r() ** 1.4, .55 + .75 * r(), pris(r, T), .85 + .3 * r()]);
  const Z = new Float32Array(W * Hh), Q = new Int16Array(W * Hh);
  for (let y = 0, k = 0; y < Hh; y++) for (let x = 0; x < W; x++, k++) {
    const u = (x + 16 * (bruit(x / 18, y / 18) - .5) + 6 * (bruit(x / 6, y / 6) - .5)) / W, v = (y + 11 * (bruit(x / 18 + 31, y / 18) - .5) + 5 * (bruit(x / 6 + 9, y / 6) - .5)) / Hh, ci = Math.floor(u * nx), cj = Math.floor(v * ny); let a = 9, b = 9, m = 0;
    for (let q = -1; q < 2; q++) for (let p = -1; p < 2; p++) { const id = ((cj + q + ny) % ny) * nx + (ci + p + nx) % nx, g = G[id]; let dx = abs(u - g[0]), dy = abs(v - g[1]); if (dx > .5) dx = 1 - dx; if (dy > .5) dy = 1 - dy; dx *= nx / g[2]; dy *= ny / g[3]; const d = .55 * hypot(dx, dy) + .45 * max(dx, dy); if (d < a) { b = a; a = d; m = id; } else if (d < b) b = d; }
    Z[k] = doux(.06, .3, b - a + .3 * (bruit(x / 5, y / 5) - .5)) * doux(.95, .62, a + .25 * (bruit(x / 9, y / 9) - .5)); Q[k] = m;
  }
  return image(W, Hh, mx, my, (x, y) => { const k = y * W + x, h = Z[k], g = G[Q[k]], f = bruit(x / 2.6, y / 2.2), e = bruit(x / 16, y / 9), sous = Z[((y - 3 + Hh) % Hh) * W + x], sus = Z[((y + 3) % Hh) * W + x], l = (.80 + .34 * f) * (1 + .26 * (sous - sus)) * (.9 + .2 * bruit(x / 60, y / 50)), p = melange(g[4], [172, 146, 106], .15 + .5 * e), c = melange([222, 194, 146], p, .92 * h); return c.map(q => q * l * (h > .5 ? g[5] : 1)); });
}
/** Carreaux de ciment clairs à rinceaux gris. */
const carreaux = () => image(256, 256, .8, .8, (x, y) => { const u = (x / 64) % 1 - .5, v = (y / 64) % 1 - .5, r = hypot(u, v), a = Math.atan2(v, u), q = hypot(abs(u) - .5, abs(v) - .5), f = .5 - max(abs(u), abs(v)); let c = [226, 224, 214]; if (abs(r - .3 - .07 * cos(4 * a)) < .035) c = [128, 138, 140]; if (r < .16 + .07 * cos(8 * a)) c = [150, 152, 140]; if (r < .06) c = [226, 224, 214]; if (q < .2) c = [120, 130, 134]; if (q < .11) c = [214, 208, 190]; return c.map(k => k * (.8 + .2 * doux(0, .02, f))); });
let PIERRE = null, CIMENT = null;
/** Des surfaces dont la matière « nom » reçoit une texture du lieu ; la lumière reste celle de la salle. */
function habille(nom, tex, rugueux, dessin) { const t = new Tas(); dessin(t); const {g, l} = t.maille(), m0 = matiere(nom), m = m0.clone(); if (tex) m.map = tex; m.roughness = rugueux; m.onBeforeCompile = m0.onBeforeCompile; m.customProgramCacheKey = m0.customProgramCacheKey; for (const o of l) if (o.name === nom) o.material = m; return g; }

// ------------------------------------------------------------------ objets
const boule = (t, m, x, y, v, R, c, n = 12, k = 7) => t.tour(m, x, y - R, v, Array.from({length: k + 1}, (_, i) => [R * sin(i / k * PI) + 1e-4, R - R * cos(i / k * PI)]), c, n);
/** Feuilles et fleurs sèches dans une boîte (centre, demi-tailles). */
function feuillage(t, r, x, y, v, l, h, p, n, taille, teintes) { for (let i = 0; i < n; i++) { const a = r() * TAU, e = r() ** .5, P = [x + cos(a) * e * l, y + (2 * r() - 1) * h, v + sin(a) * e * p], L = taille * (.6 + .8 * r()), d = [cos(a) * L, (r() - .3) * L * 1.3, sin(a) * L], w = [-sin(a) * L * .22, .1 * L, cos(a) * L * .22], N = [cos(a) * .5, .75, sin(a) * .5], F = P.map((z, k) => z + d[k]), Mi = P.map((z, k) => z + d[k] * .5); t.tri("feuille", [P, Mi.map((z, k) => z + w[k]), F, P, F, Mi.map((z, k) => z - w[k])], pris(r, teintes), Array(6).fill(N)); } }
/** Chaise basse : coque de cuir fauve sur un piètement de fil noir. Le visage est tourné vers +v. */
function chaise(t) {
  const C = [[.22, .452], [.12, .462], [0, .452], [-.12, .458], [-.19, .5], [-.235, .6], [-.265, .73], [-.285, .84]], W = [.19, .215, .225, .225, .215, .205, .19, .15];
  const f = o => (s, k) => { const q = k * 7, i = min(6, Math.floor(q)), a = q - i, e = 2 * s - 1, v = C[i][0] + (C[i + 1][0] - C[i][0]) * a, y = C[i][1] + (C[i + 1][1] - C[i][1]) * a, w = W[i] + (W[i + 1] - W[i]) * a, dos = doux(.45, .75, k); return [e * w, y + .04 * e * e * (1 - dos) - o * (1 - dos), v + .06 * e * e * dos - o * dos]; };
  nappe(t, "laque", f(0), 5, 9, CUIR, p => [0, .5, .6]); nappe(t, "laque", f(.014), 5, 9, 0x8d5228, p => [0, -.5, -.6]);
  for (const s of [-1, 1]) t.tube("metal", [[s * .15, .45, .15], [s * .2, .03, .22], [s * .2, .009, .19], [s * .2, .009, -.2], [s * .2, .03, -.23], [s * .16, .45, -.13]], .008, NOIR, 5); t.barre("metal", [-.2, .012, .2], [.2, .012, .2], .014, NOIR);
}
/** Haute chaise de cuir brun capitonnée, clous de laiton, pieds de bois noir. */
function haute(t) {
  const y0 = .72, f = (R, bas) => (s, k) => { const u = min(1, max(0, (s - .2) / .6)), bras = s < .2 ? 1 - s / .2 : s > .8 ? (s - .8) / .2 : 0, a = PI * u, d = sin(a), h = y0 + .2 - .05 * bras + .4 * doux(.3, .9, d) + .035 * d; return [R * cos(a) * (1 + .1 * d * k - .1 * bras), bas + (h - bas) * k, .24 * bras + .02 - R * d * 1.02 - .1 * k * d]; };
  nappe(t, "laque", f(.285, .62), 18, 4, CUIRS, p => [p[0], 0, p[2] - .03]);
  nappe(t, "laque", (s, k) => { const p = f(.225, y0 + .02)(s, k), g = .012 * abs(sin(s * 7 * PI)) * sin(k * PI); return [p[0] * (1 - g * 3), p[1], p[2] + g]; }, 21, 5, 0x673a25, p => [-p[0], .05, .03 - p[2]]);
  nappe(t, "laque", (s, k) => { const a = f(.285, .62)(s, 1), b = f(.225, y0)(s, 1); return a.map((z, i) => z + (b[i] - z) * k + (i === 1 ? .022 * sin(k * PI) : 0)); }, 18, 2, 0x673a25, HA);
  nappe(t, "laque", (s, k) => { const x = -.23 + .46 * s, v = -.18 + .44 * k; return [x * (1 - .25 * doux(.5, 0, k)), y0 + .045 * (1 - abs(2 * s - 1) ** 4) * (1 - abs(2 * k - 1) ** 4) - .008 * abs(sin(s * 4 * PI) * sin(k * 4 * PI)), v]; }, 8, 8, CUIRS, HA); t.boite("laque", -.21, .62, .2, .42, y0 - .62 + .01, .06, CUIRS, "f");
  { const g = f(.222, y0 + .02), q = (s, k) => { const p = g(s, k); return [p[0], p[1], p[2] + .004]; }; for (const s of [.41, .47, .53, .59]) t.tube("laque", [.06, .25, .45, .65, .82, .95].map(k => q(s, k)), .0055, 0x5e3626, 5); } // les plis du dossier
  for (const s of [-1, 1]) t.boite("laque", s > 0 ? .2 : -.262, .62, .235, .062, .252, .03, CUIRS, "bf"); t.tube("or", Array.from({length: 13}, (_, i) => { const p = f(.289, .62)(i / 12, .03); return p; }), .005, LAITON, 4);
  t.tour("bois", 0, .56, 0, [[.23, 0], [.26, .06]], NOIR, 16); for (const [x, v] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) t.barre("bois", [x * .19, .6, v * .19], [x * .225, 0, v * .235], .042, NOIR); for (const v of [.21, -.21]) t.barre("bois", [-.2, .24, v], [.2, .24, v], .026, NOIR); for (const s of [-1, 1]) t.barre("bois", [s * .21, .3, -.2], [s * .21, .3, .2], .026, NOIR);
}
/** Pied de fonte : fût mouluré et quatre pattes courbes. */
function fonte(t, x, v, h, R = .27) { t.tour("metal", x, 0, v, [[.05, .06], [.06, .1], [.035, .14], [.03, h * .3], [.042, h * .33], [.03, h * .37], [.03, h - .12], [.05, h - .06], [.11, h - .012], [.11, h]], NOIR, 10); for (let i = 0; i < 4; i++) { const a = PI / 4 + i * PI / 2, c = cos(a), s = sin(a); t.tube("metal", [[x + c * .04, .17, v + s * .04], [x + c * .12, .15, v + s * .12], [x + c * R * .7, .05, v + s * R * .7], [x + c * R, .02, v + s * R]], .017, NOIR, 5); } t.boite("metal", x - .2, h - .02, v - .03, .4, .02, .06, NOIR, ""); }
const plateau = (t, x0, x1, v0, v1, h) => { t.boite("bois", x0, h - .038, v0, x1 - x0, .038, v1 - v0, NOYER, ""); };
/** Un couvert : serviette, couteau, verre à pied, gobelet. (x, v) au bord de la table, a : angle du convive. */
function couvert(t, r, x, y, v, a) { t.dans(x, y, v, a); t.coussin("tissu", .01, .001, -.13, .24, .022, .085, .01, 0xf0e6d2); t.barre("metal", [-.1, .028, -.12], [.09, .028, -.13], .012, 0x4a3a30, .006); const g = .03 * r(); t.tour("voile", .13 - g, .002, -.31, [[.033, 0], [.006, .008], [.005, .085], [.03, .11], [.042, .15], [.033, .21]], 0xf4f8f8, 9); t.tour("voile", -.02, .002, -.33 + g, [[.026, .002], [.036, .085]], 0xeef4f4, 9); t.tour("voile", -.02, .003, -.33 + g, [[0, 0], [.026, .001]], 0xffffff, 9); t.fin(); }
/** Rideau : une nappe à plis, de x0 à x1 sur le plan v, resserrée à mi-hauteur vers xs si l'embrasse est serrée. */
function rideau(t, x0, x1, v, y0, y1, c, plis = 7, creux = .06, tire = 0) { for (const n of [1, -1]) nappe(t, "velours", (s, k) => { const q = tire * sin(min(1, (1 - k) * 1.25) * PI * .5) ** 2; return [x0 + (x1 - x0) * s + q * (s - .5) * .4 + q, y0 + (y1 - y0) * k, v + creux * sin(s * plis * TAU) * (.7 + .3 * k)]; }, plis * 8, 7, c, [0, 0, n]); }
/** Pot suspendu : rosace, fil, ampoule, étrier de laiton et pot fleuri. */
function suspension(t, r, x, v, y, teintes, n, ample) { t.cylindre("or", x, H - .035, v, .05, .035, LAITON, 12); t.barre("uni", [x, y + .5, v], [x, H, v], .007, 0x4a3526); t.cylindre("or", x, y + .4, v, .02, .1, LAITON, 8); boule(t, "voile", x, y + .33, v, .058, 0xf6d9a0); boule(t, "veille", x, y + .33, v, .026, 0xffd58a, 7, 5); for (const s of [-1, 1]) t.barre("or", [x + s * .02, y + .5, v], [x + s * .11, y + .4, v], .008, LAITON); for (const s of [-1, 1]) t.barre("or", [x + s * .11, y + .4, v], [x + s * .11, y + .04, v], .008, LAITON); t.barre("or", [x - .11, y + .045, v], [x + .11, y + .045, v], .008, LAITON); t.tour("or", x, y - .03, v, [[0, 0], [.055, .001], [.07, .12], [.074, .12], [.066, .1]], LAITON, 14); feuillage(t, r, x, y + .14, v, ample, .07, ample * .8, n * 2 | 0, .055, teintes); }
/** Un cadre ancien et sa photo, réduite à des taches de gris : aucune image n'est recopiée. */
function photo(t, r, w, h, sorte) {
  if (sorte === 2) { t.boite("laque", -w * .45, -h * .4, 0, w * .9, h * .8, .02, 0xe8e4d6, "f"); t.coussin("laque", 0, -h * .5, .012, w * .6, h * .3, .02, .01, 0xe8e4d6); feuillage(t, r, 0, 0, .03, w * .28, h * .3, .004, 26, .05, [0x4f7a3e, 0x6d9450]); return; }
  const e = sorte ? .085 : .038, c = sorte ? 0xc39a55 : pris(r, [ANCIEN, 0x3d2a1c, 0x6d4a28]), a = -w / 2, b = -h / 2, p = sorte ? .045 : .03; t.boite(sorte ? "or" : "bois", a, b, 0, w, e, p, c, "f"); t.boite(sorte ? "or" : "bois", a, b + h - e, 0, w, e, p, c, "f"); t.boite(sorte ? "or" : "bois", a, b, 0, e, h, p, c, "f"); t.boite(sorte ? "or" : "bois", a + w - e, b, 0, e, h, p, c, "f");
  for (const [x, y, l, k] of [[a + e, b + e, w - 2 * e, .008], [a + e, b + h - e - .008, w - 2 * e, .008]]) t.boite("or", x, y, .01, l, k, p - .006, 0xcaa25a, "f"); for (const x of [a + e, a + w - e - .008]) t.boite("or", x, b + e, .01, .008, h - 2 * e, p - .006, 0xcaa25a, "f");
  const m = sorte ? .045 : .018; t.pan("uni", [a + e, b + e, .012], [w - 2 * e, 0, 0], [0, h - 2 * e, 0], AV, 0xd9ccb0); const X = a + e + m, Y = b + e + m, L = w - 2 * (e + m), K = h - 2 * (e + m), S = [0x2e2c2a, 0x57524b, 0x8b8478, 0xb9b1a1]; t.pan("uni", [X, Y, .0135], [L, 0, 0], [0, K, 0], AV, S[1]); t.pan("uni", [X, Y + K * .62, .0145], [L, 0, 0], [0, K * .38, 0], AV, pris(r, [S[0], S[2]])); t.pan("uni", [X, Y, .0145], [L, 0, 0], [0, K * .2, 0], AV, S[2]);
  for (let i = 0, n = 3 + r() * 3 | 0; i < n; i++) { const l = L * (.1 + .1 * r()), k = K * (.25 + .25 * r()), x = X + (L - l) * (i + .5 * r()) / n; t.pan("uni", [x, Y + K * .16, .0155 + i * 2e-4], [l, 0, 0], [0, k, 0], AV, pris(r, S)); }
}
const bouteille = (t, x, y, v, c, h = .3) => t.tour("laque", x, y, v, [[.036, .001], [.038, h * .6], [.014, h * .78], [.014, h], [0, h]], c, 8);

export default l => {
  const M = new Marche(), S = salle(XM, XS, VF, VR, 0, H, {lueur: 2.7}), L = [S], lampe = (x, y, v, f) => S.lampes.push({p: [x, y, v], f, veille: true});
  jour(S, [(BA_.x0 + BA_.x1) / 2, 1.75, VF], [1.1, 0, 0], [0, 1.45, 0], AV, .8, 3, 3); jour(S, [.25, 1.3, VF], [.8, 0, 0], [0, 1.2, 0], AV, .8, 2, 2);
  for (let i = 0; i < 9; i++) lampe(XM + .34, HB - .06, .9 + i * 1.02, .8);                                                         // le ruban lumineux qui rase les pierres
  const SPOTS = [[-2.4, 2.1], [-1.1, 2.5], [-2.2, 4.4], [-.2, 4.4], [-2.2, 6.6], [-.2, 6.6], [1.3, 5.6], [-.6, 8.4], [1.2, 8.4], [1.2, 2.8], [-2.8, 8.6]]; for (const [x, v] of SPOTS) lampe(x, H - .35, v, .55);
  const AMPOULES = [[-1.42, 2.28, 5.2, 1], [-1.52, 2.42, 3.9, 0], [-3.0, 2.3, 4.35, 0], [-2.95, 2.4, 6.5, 0], [-2.9, 2.35, 8.1, 0], [.3, 2.4, 7.4, 1]]; for (const [x, y, v] of AMPOULES) lampe(x, y - .1, v, .3);

  // où l'on marche, et ce qui arrête
  M.zone(XM + .3, VF + .3, XS - .3, VR - .3, 0); M.zone(-.3, -.3, .3, VF + .5, 0); const obst = (x0, x1, v0, v1, h = .8) => M.bloc((x0 + x1) / 2, (v0 + v1) / 2, (x1 - x0) / 2, (v1 - v0) / 2, 0, 0, h);
  const HT = {x0: -1.98, x1: -1.24, v0: 3.1, v1: 5.2}, TABLES = [[XM + .62, XM + 1.36, 2.7, 3.95], [XM + .82, XM + 1.56, 4.05, 5.35], [XM + .52, XM + 2.1, 5.95, 6.7], [XM + .52, XM + 2.1, 7.85, 8.6]];
  obst(HT.x0 - .1, HT.x1 + .1, HT.v0, HT.v1, 1.1); for (const [a, b, c, d] of TABLES) obst(a, b, c, d); M.bloc(-2.85, 1.35, .32, .32, 0, 0, .8); obst(-1.5, -.78, VC - .1, VC + .1, 2.4); obst(XS - .5, XS, 3.4, 7.6, 1); obst(1.0, 1.5, VC - .1, VC + .1, 2.4);
  const SIEGES = []; const pose = (f, x, v, a) => { SIEGES.push([f, x, v, a]); M.bloc(x, v, .16, .16, 0, 0, f === haute ? 1.2 : .85); };
  for (const [i, v] of [3.5, 4.15, 4.8].entries()) { pose(haute, HT.x0 - .3, v, -PI / 2 + .08 * (i - 1)); pose(haute, HT.x1 + .3, v + .02, PI / 2 + .1 * (1 - i)); }
  for (const [a, b, c, d] of TABLES.slice(0, 2)) for (const v of [c + .32, d - .32]) { pose(chaise, a - .1, v, -PI / 2); pose(chaise, b + .14, v, PI / 2 + .06); }
  for (const [a, b, c, d] of TABLES.slice(2)) for (const x of [a + .4, b - .4]) { pose(chaise, x, c - .1, 0); pose(chaise, x, d + .12, PI); }
  pose(chaise, -3.42, 1.4, -PI / 2 + .2); pose(chaise, -2.8, 1.95, PI);

  return lieuDe(l, {M, L, top: H + .1, rayon: 9, vues: ["b"], porte: {x: 0, w: 1, h: 2.2, v: 0}, boite: {x0: XM, x1: XS, v0: 0, v1: VR}, debuts: [[-.1, 1.5, 0]], regards: [[-.2, 1]], coques: [[XM - .6, XS + .6, H + .05, H + .3, 0, VR + .6], [XM - .5, XM - .1, 0, H, .3, VR], [XS + .1, XS + .5, 0, H, .3, VR], [XM - .5, XS + .5, 0, H, VR + .1, VR + .4]],
    mots: [[XM - .1, XM + .2, .3, VR, HL, HB, "Le mur de pierre", "Des moellons grattés, noyés dans un mortier clair, qu'un ruban de lumière caché dans le plafond éclaire en rasant."],
      [XM - .1, XM + .2, .3, VR, 0, HL, "Le lambris rouge", "Des planches peintes en rouge sombre, comme le plafond. Au-dessus pendent des photos de famille : ici, de simples taches de gris les remplacent."],
      [HT.x0 - .6, HT.x1 + .6, HT.v0 - .1, HT.v1 + .2, 0, 1.4, "La table haute", "Un long plateau de bois sur des pieds de fonte, entouré de hauts sièges de cuir brun capitonné."],
      [-3.6, -1.1, 1, 2.6, 1.7, H, "Les pots suspendus", "Chaque lampe porte un petit pot de laiton garni de plantes ou de fleurs sèches."],
      [-1.7, 1.6, VC - .2, VC + .2, 0, H, "Le rideau de l'entrée", "Un épais rideau rouge coupe le froid quand la porte s'ouvre."],
      [XM, XS, 6.9, VR + .1, .1, H, "Le fond de la salle", "Les photos ne montrent pas cette partie : la desserte, la porte de la cuisine et les deux dernières tables sont supposées."],
      [XM, XS, VF - .3, VR, -.1, .1, "Balthazar", "Restaurant de la rue Santeuil. La salle est simplifiée d'après deux photos du restaurant ; sa largeur, sa place dans la façade et tout le côté droit sont supposés."]],
    objets: () => [
      habille("tuffeau", PIERRE ||= moellons(), .95, t => { t.piece = S; const n = 26, m = 7; nappe(t, "tuffeau", (s, k) => [XM + .012 * sin(s * 61) * sin(k * 17), HL + (HB + .12 - HL) * k, VF + (VR - VF) * s], n, m, (s, k) => { const q = .6 + .4 * k ** 1.6; return [q, q * .97, q * .92]; }, DR, true); }),
      habille("carrelage", CIMENT ||= carreaux(), .4, t => { t.piece = S; t.pan("carrelage", [XC, 0, 0], [XS - XC, 0, 0], [0, 0, VR], HA, 0xffffff, .8); }),
      habille("laque", null, .4, t => { t.piece = S; for (const [f, x, v, a] of SIEGES) { t.dans(x, 0, v, a); f(t); t.fin(); } })],
    dessine(t, vitres) {
      const r = hasard(41), vb = vitres.b ||= []; t.piece = S;
      // ---- sol, plafond rouge, bandeau abaissé le long des pierres
      t.pan("planches", [XM, 0, VF - .2], [XC - XM, 0, 0], [0, 0, VR - VF + .2], HA, 0xb06f3e, .7); t.boite("metal", XC - .012, 0, 0, .024, .004, VR, LAITON, "b");
      t.pan("uni", [XB, H, VF], [XS - XB, 0, 0], [0, 0, VR - VF], BA, PLAF, .7); t.pan("uni", [XB, HB, VF], [0, 0, VR - VF], [0, H - HB, 0], DR, PLAF, .7); t.pan("uni", [XM + .14, HB, VF], [XB - XM - .14, 0, 0], [0, 0, VR - VF], BA, PLAF, .7); t.pan("uni", [XM + .14, HB, VF], [0, 0, VR - VF], [0, .12, 0], GA, 0xf2dcb0); t.pan("uni", [XM, HB + .12, VF], [.14, 0, 0], [0, 0, VR - VF], BA, 0xf2dcb0, 1); t.boite("veille", XM + .115, HB + .09, VF + .05, .02, .015, VR - VF - .1, 0xffe2a8, "");
      for (const [x, v] of SPOTS) { t.boite("metal", x - .055, H - .008, v - .055, .11, .008, .11, 0xc9c4bc, "h"); t.boite("veille", x - .035, H - .011, v - .035, .07, .004, .07, 0xfff0d0, "h"); }
      t.dans(-1.55, H, 2.75, 0); t.tour("laque", 0, -.03, 0, [[.0, .0], [.09, .0], [.1, .02], [.13, .02], [.15, -.0], [.21, .0], [.24, .03]], 0x4a2320, 26); t.fin(); // la bouche d'air ronde
      // ---- le lambris : planches à rainures et tablette, sur les trois murs
      const lambris = (a, b) => { t.pan("bois", [a, 0, .03], [b - a, 0, 0], [0, HL - .03, 0], AV, ROUGE, .6); for (let x = a + .11; x < b; x += .11) t.boite("uni", x - .004, .13, .03, .008, HL - .2, .001, 0x3f0f0e, "bhgdf"); t.boite("bois", a, 0, .03, b - a, .13, .015, ROUGE, "bf"); t.boite("bois", a, HL - .09, .03, b - a, .06, .012, ROUGE, "f"); t.boite("bois", a, HL - .03, 0, b - a, .035, .075, 0x86332c, "f"); };
      t.dans(XM, 0, 0, PLI.g); lambris(-VR, -VF); t.fin(); t.dans(XS, 0, 0, PLI.d); t.pan("enduit", [VF, HL, 0], [VR - VF, 0, 0], [0, H - HL, 0], AV, MUR, .6); lambris(VF, VR); t.fin();
      t.dans(0, 0, VR, PI); t.pan("enduit", [-XS, 0, 0], [XS - XM, 0, 0], [0, H, 0], AV, MUR, .6); lambris(-XS, -1.35); lambris(-.25, -XM); t.boite("bois", -1.35, 0, 0, 1.1, 2.2, .05, CADRE, "bf"); t.boite("bois", -1.26, .02, .05, .92, 2.08, .012, ROUGE, "f"); t.boite("veille", -.98, 1.42, .062, .36, .36, .004, 0x8a7046, "f"); t.boite("or", -.42, 1.0, .06, .05, .14, .03, LAITON, "f"); t.fin();
      // ---- la façade : mur crème, menuiseries rouges, la rue derrière
      t.dans(0, 0, VF); const TR = [{s: (BA_.x0 + BA_.x1) / 2, w: BA_.x1 - BA_.x0, y0: 0, y1: BA_.y}, {s: (BP.x0 + BP.x1) / 2, w: BP.x1 - BP.x0, y0: 0, y1: BP.y}]; mur(t, "enduit", XM, XS, 0, H, 0, 1, TR, CREME, .7); for (const {s, w, y1} of TR) { for (const e of [-1, 1]) t.pan("enduit", [s + e * w / 2, 0, -.3], [0, 0, .3], [0, y1, 0], [-e, 0, 0], CREME); t.pan("enduit", [s - w / 2, y1, -.3], [w, 0, 0], [0, 0, .3], BA, CREME); }
      t.fin(); const chassis = (x0, x1, y0, y1, bas = .22, e = .07) => { const z = VG - .03; t.boite("bois", x0, y0, z, e, y1 - y0, .06, CADRE, "b"); t.boite("bois", x1 - e, y0, z, e, y1 - y0, .06, CADRE, "b"); t.boite("bois", x0 + e, y1 - e, z, x1 - x0 - 2 * e, e, .06, CADRE, ""); t.boite("bois", x0 + e, y0, z, x1 - x0 - 2 * e, bas, .06, CADRE, "b"); vb.push([[x0 + e, y0 + bas, VG], [x1 - x0 - 2 * e, 0, 0], [0, y1 - y0 - bas - e, 0], AV]); };
      const poignee = (x, s) => { t.boite("metal", x - .015, .96, VG + .03, .03, .2, .012, 0x3a3434, "f"); t.barre("metal", [x, 1.08, VG + .055], [x + s * .11, 1.08, VG + .055], .018, 0x3a3434); };
      const A = BA_; t.boite("bois", A.x0, 2.42, VG - .05, A.x1 - A.x0, .2, .1, CADRE, ""); chassis(A.x0, A.x0 + .74, 0, 2.42); chassis(A.x0 + .74, A.x0 + 1.6, 0, 2.42); chassis(A.x0 + 1.6, A.x1, 0, 2.42); chassis(A.x0, A.x1, 2.62, A.y, .05, .05); poignee(A.x0 + .8, 1);
      chassis(-.5, .5, 0, 2.18); chassis(.5, BP.x1, 0, 2.18); t.boite("bois", BP.x0, 0, VG - .04, .12, 2.18, .08, CADRE, "b"); t.boite("bois", BP.x0, 2.18, VG - .05, BP.x1 - BP.x0, .1, .1, CADRE, ""); chassis(BP.x0, BP.x1, 2.28, BP.y, .04, .05); poignee(.44, -1); t.pan("uni", [A.x0, .002, VG - .1], [BP.x1 - A.x0, 0, 0], [0, 0, .25], HA, 0x4a3a30);
      t.boite("laque", XM + .42, 1.72, VF, .02, .06, .05, 0xb3221c, "f"); t.dans(XM + .36, 1.72, VF + .05); t.tour("laque", 0, 0, 0, [[0, 0], [.05, 0], [.055, .055], [.05, .055], [.047, .008]], 0xc0231c, 14); t.barre("laque", [.05, .04, 0], [.17, .055, .01], .014, 0xc0231c); t.fin(); t.boite("laque", XM + .55, 2.98, VF, .07, .11, .05, 0xeeeae0, "f"); // la petite casserole rouge et le détecteur
      // ---- rideaux
      t.barre("metal", [A.x0 - .1, 2.96, .5], [A.x1 + .15, 2.96, .5], .024, 0x3a2f28); rideau(t, A.x0 - .1, A.x0 + .2, .5, .03, 2.95, BEIGE, 4, .035, .04); rideau(t, A.x1 - .2, A.x1 + .12, .5, .03, 2.95, BEIGE, 4, .035, -.06);
      t.barre("metal", [-1.62, 3.0, VC], [1.6, 3.0, VC], .026, 0x3a2f28); for (const x of [-1.58, 0, 1.55]) t.barre("metal", [x, 3.0, VC], [x, H, VC], .016, 0x3a2f28); rideau(t, -1.5, -.76, VC, .02, 3.02, RIDEAU, 6, .075, .03); rideau(t, 1.18, 1.52, VC, .02, 3.02, RIDEAU, 4, .06, 0);
      // ---- tables, couverts, sièges
      plateau(t, HT.x0, HT.x1, HT.v0, (HT.v0 + HT.v1) / 2 - .003, 1.08); plateau(t, HT.x0, HT.x1, (HT.v0 + HT.v1) / 2 + .003, HT.v1, 1.08); for (const v of [3.62, 4.68]) fonte(t, (HT.x0 + HT.x1) / 2, v, 1.042, .3); for (const v of [3.5, 4.15, 4.8]) { couvert(t, r, HT.x0, 1.08, v, PI / 2); couvert(t, r, HT.x1, 1.08, v, -PI / 2); }
      for (const [i, [a, b, c, d]] of TABLES.entries()) { plateau(t, a, b, c, d, .75); if (i < 2) { fonte(t, (a + b) / 2, (c + d) / 2, .712, .3); for (const v of [c + .32, d - .32]) { couvert(t, r, a, .75, v, PI / 2); couvert(t, r, b, .75, v, -PI / 2); } } else { for (const x of [a + .4, b - .4]) { fonte(t, x, (c + d) / 2, .712, .26); couvert(t, r, x, .75, c, PI); couvert(t, r, x, .75, d, 0); } } for (const s of [0, .05]) t.tour("laque", (a + b) / 2 + s, .75, (c + d) / 2, [[.018, 0], [.02, .05], [.012, .065], [0, .066]], s ? 0x3a3634 : 0xeeeae0, 8); }
      { const x = -2.85, v = 1.35, F = []; for (let i = 0; i < 24; i++) F.push([x, .75, v], ...[i, i + 1].map(k => [x + .4 * cos(k / 24 * TAU), .75, v + .4 * sin(k / 24 * TAU)])); t.tri("bois", F, NOYER, F.map(() => HA)); t.tour("bois", x, .712, v, [[0, 0], [.4, 0], [.4, .038]], NOYER, 24); fonte(t, x, v, .712, .26); couvert(t, r, x - .36, .75, v, PI / 2); couvert(t, r, x, .75, v + .36, 0); }
      // ---- cadres, blason de bois
      t.dans(XM, 0, 0, PLI.g); for (const [v, y, w, h, s] of CADRES) { t.dans(-v, y, .02); photo(t, r, w, h, s); t.fin(); } t.dans(-1.72, 2.62, .02); t.tour("bois", 0, -.09, .0, [[0, 0], [.01, .0]], ANCIEN, 6); { const F = []; for (const [R, z, c] of [[1, .02, 0x6a3f22], [.7, .026, 0x23303c]]) { F.length = 0; for (let i = 0; i < 18; i++) F.push([0, 0, z], ...[i, i + 1].map(k => [.085 * R * cos(k / 18 * TAU), .11 * R * sin(k / 18 * TAU), z])); t.tri("bois", F, c, F.map(() => AV)); } } t.fin(); t.fin();
      // ---- ampoules pendues à leurs cordons, pots suspendus
      for (const [x, y, v, k] of AMPOULES) { { const e = k ? -.85 : .7; t.tube("tissu", [...Array.from({length: 11}, (_, i) => [x + e * (1 - i / 10), H - .03 - .17 * sin(i / 10 * PI) ** .8, v + .1 * (1 - i / 10)]), [x, y + .2, v]], .006, 0xc9ad7c, 5); t.cylindre("metal", x, H - .05, v, .012, .05, NOIR, 6); } t.cylindre("or", x, y + .11, v, .024, .1, LAITON, 10); if (k) t.tour("voile", x, y - .19, v, [[.03, 0], [.045, .02], [.06, .14], [.075, .2], [.06, .26], [.03, .31]], 0xffd890, 14); else boule(t, "voile", x, y + .04, v, .075, 0xffe0a4, 14, 8); t.tour("veille", x, y - (k ? .13 : .02), v, [[.004, 0], [.022, .04], [.022, k ? .16 : .08], [.004, k ? .2 : .11]], 0xffcf7a, 8); }
      const SEC = [0xc98a3a, 0xa8402c, 0xd9b27a, 0x8c2f3a, 0xe3cfa2], VERT = [0x5c7a3a, 0x7c9350, 0x466033]; suspension(t, r, -1.95, 2.35, 2.12, VERT, 40, .1); suspension(t, r, -2.6, 1.95, 2.2, SEC, 90, .2); suspension(t, r, -2.75, 2.45, 2.32, SEC.slice(1), 90, .17); suspension(t, r, -3.15, 1.9, 2.2, VERT, 40, .1);
      // ---- la desserte et les bouteilles (supposées)
      t.dans(XS, 0, 0, PLI.d); t.boite("bois", 3.4, 0, .045, 4.2, .9, .42, 0x5a3622, "bf"); t.boite("bois", 3.36, .9, .02, 4.28, .04, .49, NOYER, ""); for (let i = 0; i < 6; i++) { t.boite("bois", 3.45 + i * .7, .1, .465, .62, .72, .014, 0x6b4329, "f"); t.coussin("or", 3.76 + i * .7, .72, .49, .09, .015, .02, .007, LAITON); } for (const y of [1.55, 1.95]) t.boite("bois", 3.7, y, 0, 3.6, .035, .24, NOYER, ""); for (const y of [1.585, 1.985]) for (let x = 3.8; x < 7.2; x += .105) if (r() < .86) bouteille(t, x, y, .12, pris(r, [0x1f2a1a, 0x2c1a16, 0x3a4a22, 0x6b4a1c, 0x201c1c]), .27 + .05 * r()); for (let i = 0; i < 14; i++) t.tour("voile", 3.6 + (i % 7) * .1, .94, .16 + .11 * (i / 7 | 0), [[.028, .002], [.036, .1]], 0xf2f6f6, 8); for (let i = 0; i < 3; i++) t.cylindre("laque", 5.1 + i * .3, .94, .24, .11, .05 + .03 * i, 0xf0ece2, 16); t.boite("carton", 6.6, .94, .14, .3, .22, .2, 0x8a6a44); t.fin();
    }});
};
