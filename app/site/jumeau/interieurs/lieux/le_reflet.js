// Le Reflet, restaurant du 4 rue des Trois-Croissants : la salle, son mur de pierre éclairé par en dessous et le grand miroir qui la double.
// Repère : la porte sur la rue, au sud ; x vers la droite en entrant (l'est), v vers le fond (le nord), y depuis le sol (7,95 m NGF).
// Mesuré : la façade de 7,4 m et les murs de l'immeuble (BD TOPO), l'altitude de la rue (LiDAR).
// Vu sur une photo de la fiche du restaurant (places et tailles calculées par la perspective) : le mur de pierre et sa lumière rasante, les bouteilles, la banquette, les coussins, les tables,
//   les chaises blanches, le miroir et ses joints noirs, la cloison de contreplaqué et son passage sombre, les tubes noirs, le nuage de papiers blancs.
// Supposé : la place de la salle derrière la façade, la vitrine et la porte, le côté rue, ce qu'il y a derrière la cloison. Dans le miroir, c'est la salle redessinée à l'envers.
import * as THREE from "three";
import {matiere, Marche, Tas} from "../moteur.js";
import {PLI, force, hasard, jour, lieuDe, mur, nappe, pris, salle} from "./outils.js";

const {abs, cos, sin, PI, max, min, hypot, floor} = Math, TAU = 2 * PI, HA = [0, 1, 0], BA = [0, -1, 0], AV = [0, 0, 1], FO = [0, 0, -1], DR = [1, 0, 0], GA = [-1, 0, 0];
const XM = -3.35, XB = .8, XN = 1.85, XE = 3.3, VF = .35, VP = 4.75, VN = 3.72, H = 2.5;   // miroir, cloison de bois, bout de la banquette, mur est ; façade, pierres, niche ; plafond
const PA = {v0: 1.75, v1: 3.0, h: 1.98}, VI = {x0: -3.1, x1: -.72, y0: .5, y1: 2.28}, PO = {x0: -.5, x1: .5, y1: 2.28}; // passage de la cloison, vitrine, porte
const BLANC = 0xe6e1d8, PEINT = 0xe9e6e0, NOIR = 0x17171a, GRIS = 0x3a3a40, MIEL = 0xfff8ee, SOL = 0x9a7558, ALU = 0xb9bcc0;
const PAS = 1.03, TABLES = [0, 1, 2, 3].map(i => XM + .06 + PAS * i), LT = .96, V0T = 3.32, V1T = 4.0;       // quatre tables le long de la banquette : bord gauche, longueur, profondeur
const RUE = [[-3.05, 1.42], [-1.9, 1.42]], TUBES = [-2.95, -2.05, -1.15, -.25, .5].map(x => [x, 3.66]).concat([[-2.6, 1.8], [-1.5, 1.8]]);

// ------------------------------------------------------------------ matières dessinées ici
const doux = (a, b, x) => { x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }, melange = (a, b, t) => a.map((x, i) => x + (b[i] - x) * t);
const grain = g => { const n = 64, r = hasard(g), B = Float32Array.from({length: n * n}, r); return (x, y) => { const i = floor(x), j = floor(y), a = x - i, b = y - j, p = (j & 63) * n, q = (j + 1 & 63) * n, k = i & 63, l = i + 1 & 63; return (B[p + k] * (1 - a) + B[p + l] * a) * (1 - b) + (B[q + k] * (1 - a) + B[q + l] * a) * b; }; };
function image(w, h, mx, my, point) { const d = new Uint8Array(4 * w * h); for (let j = 0, i = 0; j < h; j++) for (let k = 0; k < w; k++, i += 4) { const c = point(k, j); d[i] = min(255, max(0, c[0])); d[i + 1] = min(255, max(0, c[1])); d[i + 2] = min(255, max(0, c[2])); d[i + 3] = 255; } const t = new THREE.DataTexture(d, w, h); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.repeat.set(1 / mx, 1 / my); t.needsUpdate = true; return t; }
/** Le mur de moellons : une image et, à la même échelle, la saillie de chaque pierre (en mètres), pour un vrai relief. */
const LM = XN - XM, PX = 832, PY = 416; let PIERRE = null;
function moellons() {
  const nx = 25, ny = 21, nu = nx - 2, nv = ny - 2, r = hasard(143), G = [], b = grain(3), Z = new Float32Array(PX * PY), Q = new Int16Array(PX * PY), T = [[176, 164, 146], [154, 142, 126], [194, 184, 166], [142, 131, 118], [168, 152, 128], [206, 196, 180]];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) G.push([i + .5 * (j % 2) + .05 + .9 * r(), j + .1 + .8 * r(), .5 + 1.15 * r() ** 1.3, .5 + .7 * r(), pris(r, T), .5 + .5 * r(), (r() - .5) * 1.3, (r() - .5) * 1.3]);
  for (let y = 0, k = 0; y < PY; y++) for (let x = 0; x < PX; x++, k++) {
    const u = 1 + (x + 15 * (b(x / 15, y / 15) - .5) + 6 * (b(x / 5, y / 5) - .5)) / PX * nu, v = 1 + (y + 11 * (b(x / 15 + 31, y / 15) - .5) + 5 * (b(x / 5 + 9, y / 5) - .5)) / PY * nv, ci = floor(u), cj = floor(v); let a = 9, c = 9, m = 0, X = 0, Y = 0;
    for (let q = -1; q < 2; q++) for (let p = -1; p < 2; p++) { const id = min(ny - 1, max(0, cj + q)) * nx + min(nx - 1, max(0, ci + p)), g = G[id], dx = (u - g[0]) / g[2], dy = (v - g[1]) / g[3], d = .6 * hypot(dx, dy) + .4 * max(abs(dx), abs(dy)); if (d < a) { c = a; a = d; m = id; X = dx; Y = dy; } else if (d < c) c = d; }
    const g = G[m], dos = min(1, (c - a) * 1.5), taille = abs((b(x / 13, y / 9) * 3.2) % 1 - .5); Z[k] = (dos * (2 - dos)) ** .8 * (g[5] + .3 * (g[6] * X + g[7] * Y)) + .34 * (taille - .25) + .2 * (b(x / 4, y / 3.4) - .5); Q[k] = m;
  }
  const haut = (x, y) => Z[min(PY - 1, max(0, y)) * PX + min(PX - 1, max(0, x))], brique = [176, 112, 80], chaux = [230, 220, 204];
  const map = image(PX, PY, LM, H, (x, y) => { const h = haut(x, y), g = G[Q[y * PX + x]], f = b(x / 1.7, y / 1.5), e = b(x / 22, y / 17), l = (.80 + .4 * f) * min(1.45, 1 - .55 * (haut(x, y + 2) - haut(x, y - 2)) + .2 * (haut(x + 2, y) - haut(x - 2, y))); let c = melange([86, 74, 62], melange(g[4], [214, 204, 188], .5 * e), doux(-.05, .5, h));
    const p = x / PX * LM + XM, z = doux(XB - .15, XB + .1, p + .5 * (b(x / 30, y / 24) - .5)) * doux(XN, XN - .3, p); if (z > .5) c = b(x / 26 + 7, y / 40) > .42 ? melange(c, chaux, .8) : melange(c, y % 13 < 2 ? chaux : brique, .6); return c.map(q => q * l); }); // près de la cloison, des restes d'enduit et de brique ; la lumière vient d'en bas
  return {map, haut: (x, y) => .058 * doux(0, .07, x - XM) * haut(floor((x - XM) / LM * PX), floor(y / H * PY))};
}
/** Contreplaqué de pin : de grandes veines qui s'ouvrent en ogive, plus rousses. */
let PIN = null; const contreplaque = () => { const b = grain(11), n = 512; return image(n, n, 1.6, 1.6, (x, y) => { const u = x / n, v = y / n, w = v * 15 + 1.1 * sin(u * TAU + 3 * sin(v * TAU)) + .5 * sin(u * 2 * TAU + 1) + 1.6 * sin(v * TAU + 2) + .5 * (b(x / 16, y / 4) - .5), f = w - floor(w), t = doux(.2, .95, f) * doux(1, .95, f), g = b(x / 26, y / 1.1), h = b(x / 9, y / 1.6 + 40); return melange([235, 194, 144], [208, 147, 92], min(1, .34 * t + .26 * g + .16 * h)).map(c => c * (.94 + .1 * b(x / 64, y / 64))); }); };
/** Des surfaces dont la matière « nom » reçoit une texture du lieu ; la lumière reste celle de la salle. */
function habille(nom, tex, rugueux, dessin) { const t = new Tas(); dessin(t); const {g, l} = t.maille(), m0 = matiere(nom), m = m0.clone(); if (tex) m.map = tex; m.roughness = rugueux; m.onBeforeCompile = m0.onBeforeCompile; m.customProgramCacheKey = m0.customProgramCacheKey; for (const o of l) if (o.name === nom) o.material = m; return g; }

// ------------------------------------------------------------------ le miroir : tout ce qui est dans la salle est recopié de l'autre côté, à peine assombri
const double = p => ({...p, x0: 2 * XM - p.x1, x1: 2 * XM - p.x0, lampes: p.lampes.map(l => ({...l, p: [2 * XM - l.p[0], l.p[1], l.p[2]]})), baies: p.baies.map(b => ({...b, p: [2 * XM - b.p[0], b.p[1], b.p[2]], u: [-b.u[0], b.u[1], b.u[2]], n: [-b.n[0], b.n[1], b.n[2]], pts: b.pts.map(q => [2 * XM - q[0], q[1], q[2]])}))});
function reflete(t, paires) { for (const q of t.m.values()) { const n = q.n, m = q.I.length; for (let i = 0; i < n; i++) { const a = 3 * i; q.P.push(2 * XM - q.P[a], q.P[a + 1], q.P[a + 2]); q.N.push(-q.N[a], q.N[a + 1], q.N[a + 2]); q.U.push(q.U[2 * i], q.U[2 * i + 1]); q.C.push(q.C[a] * .88, q.C[a + 1] * .9, q.C[a + 2] * .89); q.R.push(paires.get(q.R[i]) || q.R[i]); } for (let i = 0; i < m; i += 3) q.I.push(n + q.I[i], n + q.I[i + 2], n + q.I[i + 1]); q.n = 2 * n; } }

// ------------------------------------------------------------------ objets
/** Chaise de bistrot en bois peint en blanc, large dossier cintré. Le visage est tourné vers +v. */
function chaise(t) {
  const c = PEINT; t.coussin("laque", 0, .435, 0, .42, .032, .40, .014, c); for (const s of [-1, 1]) { t.barre("laque", [s * .175, .44, .17], [s * .185, 0, .19], .036, c, .036); t.barre("laque", [s * .18, 0, -.265], [s * .172, .44, -.175], .034, c, .044); t.barre("laque", [s * .172, .44, -.175], [s * .185, .80, -.262], .034, c, .04); t.boite("laque", s * .175 - .012, .375, -.17, .024, .06, .34, c, ""); }
  t.boite("laque", -.17, .375, .155, .34, .06, .024, c, ""); t.boite("laque", -.17, .375, -.19, .34, .06, .024, c, "");
  const f = o => (s, k) => { const e = 2 * s - 1; return [e * .222, .62 + .235 * k - .018 * e * e * (2 * k - 1), -.228 - .055 * k - .055 * (1 - e * e) + .03 + o]; }; for (const [o, n] of [[.011, 1], [-.011, -1]]) nappe(t, "laque", f(o), 8, 2, c, [0, 0, n]); for (const k of [0, 1]) nappe(t, "laque", (s, q) => f(.011 - .022 * q)(s, k), 8, 1, c, [0, 2 * k - 1, 0], true); for (const s of [0, 1]) nappe(t, "laque", (k, q) => f(.011 - .022 * q)(s, k), 1, 1, c, [2 * s - 1, 0, 0], true);
}
const tabouret = t => { t.tour("laque", 0, .43, 0, [[0, 0], [.16, 0], [.175, .012], [.175, .03], [.16, .04], [0, .04]], PEINT, 22); for (let i = 0; i < 4; i++) { const a = PI / 4 + i * PI / 2, k = cos(a), s = sin(a); t.tube("laque", [[.1 * k, .43, .1 * s], [.15 * k, .38, .15 * s], [.165 * k, .2, .165 * s], [.19 * k, 0, .19 * s]], .014, PEINT, 6); } };
/** Coussin carré aux quatre pointes, gris foncé. */
const coussin = (t, w, h, e, c) => { for (const n of [-1, 1]) nappe(t, "tissu", (s, k) => { const a = 2 * s - 1, b = 2 * k - 1; return [a * w / 2 * (.9 + .1 * b * b), b * h / 2 * (.9 + .1 * a * a), n * e * (1 - a ** 4) * (1 - b ** 4)]; }, 8, 8, c, [0, 0, n]); };
const bouteille = (t, r, x, y, v, e) => { const c = pris(r, [0x14160f, 0x1a1714, 0x0f1512]); t.tour("laque", x, y, v, [[0, .004], [.036, .002], [.038, .18], [.034, .205], [.015, .235], [.014, .3], [0, .3]], c, 12); t.tour("laque", x, y + .045, v, [[.0388, 0], [.0388, .085]], [0xe9e2d0, 0xefe9dc, 0xd9b83a, 0xe6ddd0, 0xefe9dc, 0xc8453a, 0xe9e2d0][e], 12); t.tour("laque", x, y + .245, v, [[.0155, 0], [.0155, .058], [0, .0585]], pris(r, [0x7a1c1a, 0x18181a, 0x18181a, 0x8a7a3a]), 10); };
/** Tables : pieds d'acier blanc ici, plateaux de contreplaqué à part, avec leur texture. */
const pieds = (t, x, v0, v1) => { for (const a of [x + .05, x + LT - .1]) for (const v of [v0 + .05, v1 - .1]) t.boite("laque", a, 0, v, .05, .722, .05, PEINT, "bh"); t.boite("laque", x + .06, .68, v0 + .06, LT - .12, .04, v1 - v0 - .12, PEINT, "h"); };
const plateau = (t, x, v0, v1) => { t.boite("bois", x, .724, v0, LT, .028, v1 - v0, MIEL, ""); };
/** Ce qui est posé : carton plié, pots, serviette noire et couverts. */
function dresse(t, r, x, v0, v1) {
  const y = .7525, cx = x + LT * (.42 + .2 * r()), cv = (v0 + v1) / 2 + .05 * (r() - .5); t.dans(cx, y, cv, .2 * (r() - .5)); for (const n of [-1, 1]) t.pan("feuille", [-.08, 0, n * .035], [.16, 0, 0], [0, .115, -n * .03], [0, .25, n], 0xf3e6e0); t.fin();
  for (let i = 0; i < 2; i++) { const a = cx + .17 + .055 * i; t.tour("voile", a, y, cv + .04, [[.02, .001], [.021, .05]], 0xf4f4f0, 10); t.tour("laque", a, y + .002, cv + .04, [[.017, 0], [.017, .035], [0, .035]], i ? 0x3a3230 : 0xf4f2ec, 10); t.tour("metal", a, y + .05, cv + .04, [[.021, 0], [.019, .016], [0, .02]], 0xd4d6d8, 10); }
  if (r() < .7) { t.dans(cx - .2, y, cv + .02, .3 * (r() - .5)); for (let i = 0; i < 3; i++) t.boite("laque", -.02 + i * .012, 0, -.03 + i * .02, .03, .13 - .02 * i, .004, [0xf6f2ea, 0xe9d8d2, 0xf6f2ea][i], "b"); t.fin(); }
  for (const s of [-1, 1]) { const a = x + LT / 2 + s * .25, w = v0 + .13; t.boite("tissu", a - .11, y, w - .035, .22, .006, .07, 0x1e1d20, "b"); for (const d of [-.012, .012]) t.boite("metal", a - .1, y + .006, w + d - .005, .19, .003, .009, 0xd6d8da, "b"); }
}
/** Une feuille de papier blanc ovale, ajourée, comme un petit poisson pendu. */
function papier(t, x, y, v, a, b, L) { const F = [], N = [], e = L * .42, q = [cos(a) * cos(b), sin(b), sin(a) * cos(b)], w = [-sin(a), .25, cos(a)], P = (k, z) => { const h = k / 12 * TAU, i = cos(h) * L * z, j = sin(h) * e * z * (1 - .25 * cos(h)); return [x + q[0] * i + w[0] * j, y + q[1] * i + w[1] * j, v + q[2] * i + w[2] * j]; }; for (let k = 0; k < 12; k++) F.push(P(k, 1), P(k + 1, 1), P(k + 1, .7), P(k, 1), P(k + 1, .7), P(k, .7)); for (let k = 0; k < 12; k += 2) F.push([x, y, v], P(k, .45), P(k + 2, .45)); for (let i = 0; i < F.length; i++) N.push([0, -1, 0]); t.tri("feuille", F, [1.45, 1.42, 1.34], N); }

export default l => {
  const M = new Marche(), S = salle(XM, XN, VF, VP, 0, H, {lueur: 2.5}), K = salle(XB + .1, XE, VF, VN - .1, 0, 2.4, {lueur: 1.5}), lampe = (p, x, y, v, f) => p.lampes.push({p: [x, y, v], f, veille: true});
  jour(S, [(VI.x0 + VI.x1) / 2, 1.4, VF], [1.15, 0, 0], [0, .85, 0], AV, .6, 3, 2); jour(S, [0, 1.3, VF], [.42, 0, 0], [0, .9, 0], AV, .6, 1, 2);
  for (let x = XM + .22; x < XN; x += .43) lampe(S, x, .84, VP - .13, .26);                    // le ruban de lumière caché derrière la banquette
  for (const [x, v] of TUBES) lampe(S, x, 1.9, v, .5); for (const x of [-2.4, -.6]) lampe(S, x, 2.3, 2.6, .55); lampe(K, 2.3, 2.2, 1.6, .9); lampe(K, 2.6, 2.2, 3, .3);
  const S2 = double(S), K2 = double(K), paires = new Map([[S, S2], [K, K2]]), L = [S, K, S2, K2];

  // où l'on marche, et ce qui arrête
  M.zone(XM + .32, VF + .3, XB - .3, VP - .3, 0); M.zone(XB - .5, PA.v0 + .27, 2.15, PA.v1 - .27, 0); M.zone(-.22, -.3, .22, VF + .5, 0); const bloc = (x0, x1, v0, v1, h = .8) => M.bloc((x0 + x1) / 2, (v0 + v1) / 2, (x1 - x0) / 2, (v1 - v0) / 2, 0, 0, h);
  bloc(XM, XN, V0T + .1, VP); const CH = []; TABLES.slice(0, 4).forEach((x, i) => { for (const s of [-1, 1]) CH.push([x + LT / 2 + s * .245, V0T - .02 - .03 * ((i * 7 + s) % 3), .06 * s * ((i % 3) - 1)]); }); bloc(XM, XB, V0T - .22, V0T + .1);
  const CR = []; for (const [x, v] of RUE) { bloc(x, x + LT, v - .3, v + .7); for (const s of [-1, 1]) CR.push([x + LT / 2 + s * .24, v - .04, 0]); }

  /** Tout ce qui est en contreplaqué : cloison, banquette, plateaux. */
  const bois = t => {
    t.piece = S; for (const x of TABLES) plateau(t, x, V0T, V1T); for (const [x, v] of RUE) plateau(t, x, v, v + .68);
    t.boite("bois", XM, .08, VP - .72, XN - XM, .30, .03, MIEL, "bf"); t.boite("bois", XM, .38, VP - .74, XN - XM, .035, .56, MIEL, "b"); t.boite("bois", XM, .415, VP - .25, XN - XM, .455, .035, MIEL, "b"); t.pan("bois", [XM, .87, VP - .25], [XN - XM, 0, 0], [0, 0, .035], HA, MIEL);
    const pan = (v0, v1, y0, y1) => t.pan("bois", [XB, y0, v0], [0, 0, v1 - v0], [0, y1 - y0, 0], GA, MIEL, .4); pan(VF, PA.v0, 0, H); pan(PA.v1, VN, 0, H); pan(PA.v0, PA.v1, PA.h, H); t.pan("bois", [XB, 0, VN], [XN - XB, 0, 0], [0, H, 0], AV, MIEL, .4);
  };
  return lieuDe(l, {M, L, top: H + .1, rayon: 9, vues: ["b"], porte: {x: 0, w: 1, h: 2.2, v: 0}, boite: {x0: XM, x1: XE, v0: 0, v1: VP}, debuts: [[.15, 1.85, 0]], regards: [[-.86, .5]], coques: [[2 * XM - XE - .4, XE + .4, H + .05, H + .3, 0, VP + .5], [XM - 7, XE + .4, 0, H, VP + .12, VP + .5], [XE + .05, XE + .4, 0, H, 0, VP], [2 * XM - XE, XM - .05, 0, H, .05, VF - .02]],
    mots: [[XM - .1, XN, VP - .2, VP + .1, .9, 1.62, "Le mur de pierre", "Des moellons laissés bruts, éclairés par en dessous : un ruban de lumière est caché derrière le dossier de la banquette."],
      [XM - .1, XN, VP - .35, VP + .1, 1.6, 2.1, "Les bouteilles", "Des bouteilles de vin semblent flotter devant les pierres. Chacune tient par une fine tige fixée au mur."],
      [2 * XM - XE, XM + .05, 0, VP + .1, 0, H, "Le miroir", "Un mur entier de miroir, en panneaux aux joints noirs, double la longueur de la salle. Ce que vous y voyez est la même salle, redessinée à l'envers."],
      [XM, XN, VP - .8, VP - .2, 0, 1.0, "La banquette", "Une longue banquette de contreplaqué, avec des coussins gris foncé. Les tables sont dans le même bois."],
      [-1.4, .7, 1.7, 3.5, 1.9, H, "Le nuage de papiers", "Des dizaines de papiers blancs découpés, pendus au plafond comme un banc de poissons. Leur forme est simplifiée."],
      [XB - .05, XE, VF, VN, 0, H, "Derrière la cloison", "La photo ne montre qu'un passage sombre dans une cloison de contreplaqué. Ce qu'il y a derrière est supposé."],
      [XM, XB, VF - .4, VF + .1, 0, H, "Le côté rue", "La vitrine, la porte et les deux tables près de la rue sont supposées : la photo regarde de l'autre côté."],
      [XM, XN, VF, VP, -.1, .1, "Le Reflet", "Restaurant de la rue des Trois-Croissants. La salle est une version simplifiée, d'après une seule photo ; sa place dans l'immeuble est supposée."]],
    objets: () => [
      habille("pierre", (PIERRE ||= moellons()).map, .92, t => { // les moellons, avec leur vrai relief, au-dessus de la banquette
        t.piece = S; const q = t.de("pierre"), nx = 172, ny = 56, y0 = .62, o = q.n, C = Array.from({length: ny + 1}, (_, j) => { const k = .62 + 2.3 * Math.exp(-max(0, (H - y0) * j / ny - .24) / .26); return [k, k * .975, k * .93]; }), Y = j => y0 + (H - y0) * j / ny, X = i => XM + LM * i / nx, dx = LM / nx, dy = (H - y0) / ny, z = PIERRE.haut; for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const x = X(i), y = Y(j), a = -(z(x + dx, y) - z(x - dx, y)) / (2 * dx) * .8, b = -(z(x, y + dy) - z(x, y - dy)) / (2 * dy) * .8, n = hypot(a, b, 1); t.som(q, x, y, VP - z(x, y), a / n, b / n, -1 / n, x - XM, y, C[j]); }
        for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = o + j * (nx + 1) + i, e = a + nx + 1; q.I.push(a, a + 1, e + 1, a, e + 1, e); } reflete(t, paires); }),
      habille("bois", PIN ||= contreplaque(), .38, t => { bois(t); reflete(t, paires); })],
    dessine(t, vitres) {
      const r = hasard(43), vb = vitres.b ||= []; t.piece = S;
      // ---- sol de larges lames brunes, plafond, fond de niche
      t.pan("planches", [XM, 0, VF - .3], [XB - XM, 0, 0], [0, 0, VP - VF + .3], HA, SOL, .5); t.pan("planches", [XB, 0, VN], [XN - XB, 0, 0], [0, 0, VP - VN], HA, SOL, .5); for (let i = 0; i < 26; i++) { const w = .15, x = XM + w * floor(r() * (XB - XM) / w), v = VF + (3.1 - VF) * r(); t.pan("planches", [x + .002, .0015, v], [min(w - .004, XB - x), 0, 0], [0, 0, .5 + .6 * r()], HA, pris(r, [0x6e4f3a, 0x7f6049, 0xb08a68])); } t.pan("enduit", [XM, H, VF], [XB - XM, 0, 0], [0, 0, VP - VF], BA, BLANC, .6); t.pan("enduit", [XB, H, VN], [XN - XB, 0, 0], [0, 0, VP - VN], BA, BLANC, .6);
      nappe(t, "beton", (s, k) => [XN - .012 * sin(s * 31 + k * 9) * sin(k * 23), H * k, VN + (VP - VN) * s], 10, 16, (s, k) => { const g = .72 + .28 * sin(s * 7 + 5 * sin(k * 6)) * sin(k * 11 + 3 * s); return [.72 * g, .67 * g, .58 * g]; }, GA);
      // ---- la façade : mur blanc, vitrine et porte à cadres noirs
      t.dans(0, 0, VF); const TR = [{s: (VI.x0 + VI.x1) / 2, w: VI.x1 - VI.x0, y0: VI.y0, y1: VI.y1}, {s: 0, w: 1, y0: 0, y1: PO.y1}]; mur(t, "enduit", XM, XB, 0, H, 0, 1, TR, BLANC, .6); for (const o of TR) { for (const e of [-1, 1]) t.pan("enduit", [o.s + e * o.w / 2, o.y0, -.3], [0, 0, .3], [0, o.y1 - o.y0, 0], [-e, 0, 0], BLANC); t.pan("enduit", [o.s - o.w / 2, o.y1, -.3], [o.w, 0, 0], [0, 0, .3], BA, BLANC); if (o.y0) t.pan("enduit", [o.s - o.w / 2, o.y0, -.3], [o.w, 0, 0], [0, 0, .3], HA, BLANC); } t.fin();
      const Z = VF - .24, chassis = (x0, x1, y0, y1, e = .055, bas = e) => { t.boite("laque", x0, y0, Z, e, y1 - y0, .06, NOIR, "b"); t.boite("laque", x1 - e, y0, Z, e, y1 - y0, .06, NOIR, "b"); t.boite("laque", x0 + e, y1 - e, Z, x1 - x0 - 2 * e, e, .06, NOIR, ""); t.boite("laque", x0 + e, y0, Z, x1 - x0 - 2 * e, bas, .06, NOIR, ""); const A = [x0 + e, y0 + bas, Z + .02], w = x1 - x0 - 2 * e, h = y1 - y0 - bas - e; vb.push([A, [w, 0, 0], [0, h, 0], AV], [[2 * XM - A[0] - w, A[1], A[2]], [w, 0, 0], [0, h, 0], AV]); };
      const vm = (VI.x0 + VI.x1) / 2; chassis(VI.x0, vm, VI.y0, VI.y1); chassis(vm, VI.x1, VI.y0, VI.y1); chassis(PO.x0, PO.x1, 0, 2.02, .08, .16); chassis(PO.x0, PO.x1, 2.02, PO.y1, .05); t.boite("metal", PO.x0 + .13, .85, Z + .06, .025, .5, .035, ALU, "f"); t.pan("uni", [PO.x0, .003, 0], [1, 0, 0], [0, 0, VF + .25], HA, 0x4a463f);
      // ---- le miroir : joints noirs entre les panneaux, filet au sol et au plafond, ruban clair contre les pierres
      for (let v = VP - .2; v > VF; v -= .765) t.boite("laque", XM + .002, .012, v - .005, .006, H - .012, .01, NOIR, "bhg"); for (const [y, h] of [[0, .014], [1.145, .011], [H - .012, .012]]) t.boite("laque", XM + .002, y, VF, .007, h, VP - .1 - VF, NOIR, "g"); t.boite("veille", XM + .004, .9, VP - .12, .012, H - .9, .05, 0xf0ebe0, "bhg");
      // ---- banquette : plinthe, galettes, ruban lumineux, coussins gris
      t.boite("uni", XM, 0, VP - .66, XN - XM, .08, .05, NOIR, "bhf"); t.boite("veille", XM, .80, VP - .2, XN - XM, .02, .03, 0xfff3dc, "b"); for (const x of [...TABLES, XB + .03]) { t.coussin("tissu", x + .24, .412, VP - .5, .46, .04, .42, .018, 0x5b5b62); t.coussin("tissu", x + .72, .412, VP - .5, .46, .04, .42, .018, 0x55555c); }
      [...TABLES, XB + .03].forEach((x, i) => { for (const [d, k] of i % 2 ? [[.3, .12], [.62, -.2]] : [[.2, -.1], [.78, .14]]) { t.dans(x + d, .655, VP - .34 - .02 * r(), 0); const T0 = t.de("tissu"), n0 = T0.n; coussin(t, .42, .41, .085, pris(r, [0x48484f, 0x404147, 0x504f55])); for (let j = n0; j < T0.n; j++) { const X = T0.P[3 * j] - x - d, Y = T0.P[3 * j + 1] - .655, c = cos(k), s = sin(k); T0.P[3 * j] = x + d + X * c - Y * s; T0.P[3 * j + 1] = .655 + X * s + Y * c; T0.P[3 * j + 2] += (Y * c) * .22; } t.fin(); } });
      // ---- tables et chaises
      for (const x of TABLES) { pieds(t, x, V0T, V1T); dresse(t, r, x, V0T, V1T); } for (const [x, v] of RUE) { pieds(t, x, v, v + .68); dresse(t, r, x, v, v + .68); } for (const [x, v, a] of [...CH, ...CR]) { t.dans(x, 0, v, a); chaise(t); t.fin(); } for (const x of [RUE[0][0] + .5, RUE[1][0] + .55]) { t.dans(x, 0, 2.0, .3); tabouret(t); t.fin(); }
      // le chant du contreplaqué : un pli sombre au milieu de chaque bord
      for (const [x, v0, v1] of [...TABLES.map(x => [x, V0T, V1T]), ...RUE.map(([x, v]) => [x, v, v + .68])]) for (const v of [v0 - .0008, v1 - .0002]) t.boite("uni", x, .734, v, LT, .007, .001, 0x8a5a32, "bh");
      // ---- les bouteilles devant les pierres
      for (let i = 0; i < 7; i++) { const x = XM + .38 + i * .69, v = VP - .23, y = 1.65 + .012 * (i % 3); bouteille(t, r, x, y, v, i); t.barre("metal", [x, y + .262, v + .3], [x, y + .262, v - .045], .007, 0xc8c4ba); t.tour("metal", x, y + .255, v, [[.018, 0], [.018, .014]], 0xc8c4ba, 10); }
      // ---- les tubes noirs au-dessus des tables
      for (const [x, v] of TUBES) { t.tour("laque", x, 1.95, v, [[.03, 0], [.032, .003], [.032, .42], [0, .422]], NOIR, 16); t.tour("veille", x, 1.956, v, [[0, 0], [.029, .001]], 0xfff0d2, 14); t.barre("uni", [x, 2.37, v], [x, H, v], .008, NOIR); t.tour("laque", x, H - .02, v, [[0, 0], [.04, .001], [.04, .02]], NOIR, 14); }
      // ---- le nuage de papiers blancs, au-dessus de l'allée
      for (let i = 0; i < 175; i++) { const a = r() * TAU, d = Math.sqrt(r()), x = -.42 + .8 * d * cos(a), v = 2.62 + .6 * d * sin(a), y = 2.03 + .24 * r() + .1 * d * d; papier(t, x, y, v, a + PI / 2 + .9 * (r() - .5), .7 * (r() - .5), .075 + .03 * r()); if (i % 6 === 0) t.barre("uni", [x, y, v], [x, H, v], .002, 0xd8d6d0); }
      // ---- la carte affichée sur la cloison, le cadre du passage
      t.boite("feuille", XB - .004, 1.36, 3.2, .003, .30, .21, 0xf6f1e8, "d"); for (let i = 0; i < 8; i++) { const w = .05 + .08 * r(); t.boite("uni", XB - .0052, 1.60 - i * .027, 3.305 - w / 2, .001, .004, w, 0x9a948c, "d"); } for (const v of [PA.v0 - .001, PA.v1 - .029]) t.boite("laque", XB - .008, 0, v, .12, PA.h, .03, NOIR, "b"); t.boite("laque", XB - .008, PA.h - .03, PA.v0, .12, .03, PA.v1 - PA.v0, NOIR, "");
      // ---- derrière la cloison : un office sombre, plan et étagères d'acier
      t.piece = K; const D = 0x2b2c30, x0 = XB + .1, v1 = VN - .1; t.pan("carrelage", [XB, 0, VF], [XE - XB, 0, 0], [0, 0, v1 - VF], HA, 0x4a4845, .7); t.pan("uni", [x0, 2.4, VF], [XE - x0, 0, 0], [0, 0, v1 - VF], BA, 0x3a3b40, .8); t.pan("faience", [XE, 0, VF], [0, 0, v1 - VF], [0, 2.4, 0], GA, 0x8c9096, .6); t.pan("uni", [x0, 0, VF], [XE - x0, 0, 0], [0, 2.4, 0], AV, D, .8); t.pan("uni", [x0, 0, v1], [XE - x0, 0, 0], [0, 2.4, 0], FO, D, .8); for (const [a, b, c, d] of [[VF, PA.v0, 0, 2.4], [PA.v1, v1, 0, 2.4], [PA.v0, PA.v1, PA.h, 2.4]]) t.pan("uni", [x0, c, a], [0, 0, b - a], [0, d - c, 0], DR, D, .8);
      t.boite("metal", 2.62, .86, .5, .66, .04, 2.9, 0xa8abaf, ""); for (let i = 0; i < 4; i++) t.boite("metal", 2.66, .1, .52 + i * .71, .6, .74, .69, 0x7a7d82, "b"); for (const y of [1.45, 1.8]) t.boite("metal", 3.0, y, .6, .28, .025, 2.6, 0x9a9da1, ""); for (let i = 0; i < 16; i++) { const v = .7 + .3 * (i % 8), y = i < 8 ? 1.475 : 1.825; t.tour("laque", 3.12, y, v, [[.05, 0], [.085, .02 + .1 * r()], [.08, .03 + .1 * r()], [0, .03]], pris(r, [0xe8e6e0, 0x4a4c50, 0xb8bbbe]), 12); }
      t.boite("laque", 1.0, 0, .45, 1.5, 1.05, .55, 0x1e1f22, "b"); t.boite("laque", 1.0, 0, 3.05, .75, 1.75, .5, 0x1b1b1e, "b"); t.boite("metal", 1.75, 1.95, 1.9, .5, .02, .5, 0x9a9da1, ""); t.boite("veille", 1.9, 2.385, 1.4, .8, .012, .1, 0xe8ecf0, "h");
      reflete(t, paires);
    }});
};
