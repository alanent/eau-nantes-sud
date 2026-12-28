// La Locomotive, maison de quartier Nantes Erdre, 109 avenue de la Gare de Saint-Joseph : la bibliothèque du rez-de-chaussée.
// Repère : x vers le nord-est le long de l'avenue, v vers le fond (nord-ouest), y depuis le sol intérieur (33,75 m NGF) ; origine à la porte, dans l'angle rentrant.
// Mesuré : emprise de l'aile (BD TOPO), toit à 8 m du sol et patio derrière (LiDAR), point d'adresse devant l'angle rentrant.
// Vu sur la photo : béton brut très haut, poteaux carrés, rayonnages blancs, grand bureau blanc en équerre, présentoir de bois sur roulettes,
//   fauteuils coques gris et vert, sol beige, haie de plantes, panneau suspendu. Tout ce coin-là est posé d'après elle.
// Supposé : la place de la bibliothèque dans le bâtiment, la porte, les fenêtres, le plafond (4,6 m), les autres rayonnages et le coin des enfants.
import * as THREE from "three";
import {Marche, matiere} from "../moteur.js";
import {MEUBLES} from "../meubles.js";
import {hasard, jour, lieuDe, mur, nappe, salle, tableau} from "./outils.js";

const X0 = -12.35, X1 = 8.1, XA = -3.35, V1 = 14.2, VA = -4.7, H = 4.6;
const HAUT = [0, 1, 0], BAS = [0, -1, 0], AV = [0, 0, -1], FO = [0, 0, 1];
const BETON = 0xc6c3bc, SOL = 0xc4b08d, BLANC = 0xf1f1ee, BOUL = 0xd9b88a, GRIS = 0xb9b3a8, VERT = 0x41554f, NOIR = 0x26272a, ALU = 0xb4b7b9;
/** Couvertures : fond, dessin. Des couleurs seulement, aucun vrai livre. */
const COUV = [[0x2f6f8f, 0xe8c34a], [0xb8432f, 0xf0e2c4], [0x3d8a5a, 0xf2f0e4], [0xe0a52c, 0x7a2f2a], [0x5a4a8a, 0xe9c0c8], [0xe8e2d0, 0x3f5e8b], [0x1f2a3a, 0xd9803a], [0xc76f8e, 0xfaf0dc], [0x6fb0c0, 0x24405a], [0x8a9a3c, 0xf4ead0]];

/** Dos de livres dessinés ici : beaucoup de blanc et de tons clairs, quelques couleurs vives, comme sur la photo. */
function matiereDos() {
  const m = matiere("locomotive_dos"); if (m.userData.fait) return; m.userData.fait = true;
  const W = 1024, h = 256, c = document.createElement("canvas"), g = c.getContext("2d"), r = hasard(33); c.width = W; c.height = h; g.fillStyle = "#8f8c86"; g.fillRect(0, 0, W, h);
  const tons = ["#f1eee6", "#e6e0d2", "#f6f4ef", "#d9d3c6", "#c8ccd0", "#ece4d0", "#b9443a", "#3f6f8f", "#e0b04a", "#4d5a66", "#7f9f86", "#c98a5a", "#2f3338", "#a9bccb"];
  for (let x = 0; x < W;) {
    const l = Math.min(W - x, 12 + 24 * r()), y = 4 + 62 * r() ** 1.6, c0 = tons[r() * tons.length | 0], e = r() < .5 ? "#3a3a3a" : "#f4f1ea";
    g.fillStyle = c0; g.fillRect(x, y, l, h - y); g.fillStyle = "rgba(0,0,0,.28)"; g.fillRect(x + l - 1.5, y, 1.5, h - y); g.fillStyle = "rgba(255,255,255,.25)"; g.fillRect(x + 1, y, 2, h - y);
    g.globalAlpha = .7; g.fillStyle = e; g.fillRect(x + l * .35, y + 24, l * .3, 50 + 50 * r()); g.globalAlpha = 1; g.fillStyle = "#f7f7f4"; g.fillRect(x + 2, h - 44, l - 4, 24); x += l;
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.anisotropy = 8; m.map = t; m.roughness = .8;
}
/** Un rang de dos de livres : l'image des dos est ramenée à la hauteur du rayon, avec un tirage pour chaque rang. */
function dos(t, x, y, v, l, h, r) { const u = r(), n = [0, 0, 1]; t.tri("locomotive_dos", [[x, y, v], [x + l, y, v], [x + l, y + h, v], [x, y, v], [x + l, y + h, v], [x, y + h, v]], 0xffffff, Array(6).fill(n), [[u, 0], [u + l * 1.15, 0], [u + l * 1.15, .985], [u, 0], [u + l * 1.15, .985], [u, .985]]); }
function couverture(t, x, y, v, l, h, r) { const [a, b] = COUV[r() * COUV.length | 0], k = r(); t.boite("laque", x, y, v, l, h, .018, a, "bf"); const z = v + .0195; if (k < .4) t.pan("uni", [x + l * .15, y + h * .2, z], [l * .7, 0, 0], [0, h * .35, 0], FO, b); else if (k < .75) t.tri("uni", [[x + l * .12, y + h * .12, z], [x + l * .88, y + h * .12, z], [x + l * .5, y + h * .62, z]], b, [FO, FO, FO]); else t.pan("uni", [x + l * .1, y + h * .1, z], [l * .45, 0, 0], [0, h * .5, 0], FO, b); t.pan("uni", [x + l * .12, y + h * .8, z], [l * .76, 0, 0], [0, h * .07, 0], FO, b); }
/** Rayonnage blanc, le dos en v = 0. */
function rayonnage(t, l, h, r, {n = 5, p = .32, plein = .8, dossier = true} = {}) {
  const k = Math.max(1, Math.round(l)), w = l / k, e = h / n; if (dossier) t.pan("laque", [-l / 2, .06, .01], [l, 0, 0], [0, h - .06, 0], FO, 0xdedfdc);
  for (let i = 0; i <= k; i++) t.boite("laque", -l / 2 + i * w - .015, 0, 0, .03, h, p, BLANC, "b"); for (let j = 0; j <= n; j++) t.boite("laque", -l / 2, j ? j * e - .025 : .05, .012, l, .025, p - .012, BLANC, "gd"); t.pan("laque", [-l / 2, 0, p - .05], [l, 0, 0], [0, .06, 0], FO, 0xd0d1ce);
  for (let i = 0; i < k; i++) for (let j = 0; j < n; j++) { const x = -l / 2 + i * w + .02, y = j ? j * e + .001 : .076, W = w - .04, ha = e - .075 - (j ? 0 : .05), q = r(); if (q > plein + .12) continue; if (q > plein) { for (let c = 0; c < 4; c++) if (r() < .85) couverture(t, x + .02 + c * W / 4, y, p - .1, W / 4 - .05, Math.min(ha, .24), r); continue; } const g = W * (.7 + .3 * r()), b = ha * (.78 + .2 * r()); dos(t, x, y, p - .06, g, b, r); if (g < W - .02) t.pan("uni", [x + g, y, .02], [0, 0, p - .08], [0, b * .9, 0], [1, 0, 0], 0x6a5a4c); t.pan("uni", [x, y + b * .86, .02], [g, 0, 0], [0, 0, p - .08], HAUT, 0xcfc6b2); }
}
/** Fauteuil coque : l'assise et le dossier d'une seule pièce, sur quatre pieds. */
function coque(t, x, v, a, c, pied = 0xd8b98c, k = 1) {
  t.dans(x, 0, v, a); const g = (s, q, d) => { const b = (s - .5) * 4.5 - Math.PI / 2, dos = .5 + .5 * Math.cos((s - .5) * 4.5 * .8), y = .36 + (.24 + .24 * dos ** 1.5) * q, R = (.27 + .07 * q ** .7) * k + d; return [R * 1.05 * Math.cos(b), y * k, .28 + R * Math.sin(b)]; }, c0 = [0, 0, .28];
  nappe(t, "uni", (s, q) => g(s, q, 0), 16, 3, c, p => [c0[0] - p[0], .05, c0[2] - p[2]]); nappe(t, "uni", (s, q) => g(s, q, .035), 16, 3, c, p => [p[0] - c0[0], .05, p[2] - c0[2]]); nappe(t, "uni", (s, q) => g(s, 1, .035 * q), 16, 1, c, HAUT, true); for (const s of [0, 1]) nappe(t, "uni", (q, w) => g(s, q, .035 * w), 3, 1, c, [0, 0, 1], true);
  t.coussin("uni", 0, .355 * k, .29, .54 * k, .1, .52 * k, .045, c, .012); for (const s of [-1, 1]) for (const [f, w] of [[.12, -.04], [.44, .06]]) t.barre("bois", [s * .16, .37 * k, .28 + (f - .28) * .8], [s * .25, 0, f + w], .036, pied, .036); t.fin();
}
/** Présentoir de bouleau sur roulettes : des livres de face, quelques rangs, et une ardoise verte arrondie sur le côté. */
function presentoir(t, M, x, v, a, r) {
  const l = 1.22, h = 1.78, p = .62, y0 = .12; t.dans(x, 0, v, a); for (const s of [-1, 1]) { t.boite("bois", s < 0 ? -l / 2 : l / 2 - .03, y0, -p / 2, .03, h, p, BOUL, ""); for (const w of [-1, 1]) { t.cylindre("uni", s * (l / 2 - .07), 0, w * (p / 2 - .07), .045, .09, NOIR, 10); t.boite("metal", s * (l / 2 - .07) - .03, .08, w * (p / 2 - .07) - .03, .06, .04, .06, ALU, ""); } }
  t.boite("bois", -l / 2, y0 + h - .03, -p / 2, l, .03, p, BOUL, ""); t.boite("bois", -l / 2, y0, -p / 2, l, .03, p, BOUL, ""); t.boite("bois", -l / 2 + .03, y0 + .03, -.012, l - .06, h - .06, .024, BOUL, "bhgd"); t.boite("bois", -.015, y0 + .03, .012, .03, h - .06, p / 2 - .014, BOUL, "bhf"); t.boite("bois", -.015, y0 + .03, -p / 2, .03, h - .06, p / 2 - .014, BOUL, "bha");
  for (const f of [0, Math.PI]) { t.dans(0, 0, 0, f); const Y = [.15, .47, .8, 1.02, 1.24, 1.46]; Y.forEach((y, j) => { t.boite("bois", -l / 2 + .03, y, .014, l - .06, .022, p / 2 - .02, 0xe2c69a, "fgd"); if (j) t.boite("bois", -l / 2 + .03, y, p / 2 - .022, l - .06, .045, .014, 0xe2c69a, ""); for (const s of [-1, 1]) { const x0 = s < 0 ? -l / 2 + .05 : .035; if (j > 1) for (let i = 0; i < (j === 5 ? 2 : 4); i++) { if (r() < .1) continue; const w = j === 5 ? .2 : .115; couverture(t, x0 + (j === 5 ? .04 + i * .25 : i * .133), y + .024, .2, w, j === 5 ? .23 : .165, r); } else if (j) for (let i = 0; i < 6; i++) t.boite("laque", x0 + .05 + i * .035 + (i > 3 ? .14 : 0), y + .023, .05, .028, .17 + .05 * r(), .18, COUV[r() * 10 | 0][0], "b"); else if (s < 0) couverture(t, x0 + .1, y + .022, .16, .13, .19, r); } }); t.fin(); }
  // l'ardoise : un galet vert sombre
  { const G = Array.from({length: 28}, (_, i) => { const b = i / 28 * 6.283, q = 1 + .10 * Math.cos(2 * b + .6) + .05 * Math.cos(3 * b); return [l / 2 + .012, y0 + 1.16 + .4 * q * Math.sin(b), .02 + .225 * q * Math.cos(b)]; }), T = []; for (let i = 0; i < 28; i++) T.push([l / 2 + .012, y0 + 1.16, .02], G[i], G[(i + 1) % 28]); t.tri("uni", T, 0x24504e, T.map(() => [1, 0, 0])); for (let i = 0; i < 4; i++) t.pan("uni", [l / 2 + .014, y0 + 1.36 - i * .11, -.1 + .02 * i], [0, 0, .2 - .03 * i], [0, .012, 0], [1, 0, 0], 0xc9d6d0); }
  t.fin(); M.bloc(x, v, l / 2, p / 2, a, 0, 1.9);
}
/** Une haie de feuillage dans un bac blanc. */
function haie(t, M, x, v, a, l, h, r) { t.dans(x, 0, v, a); t.boite("laque", -l / 2, 0, -.2, l, .42, .4, 0xe6e6e2, "b"); t.pan("uni", [-l / 2, .4, -.18], [l, 0, 0], [0, 0, .36], HAUT, 0x2a241c); t.boite("uni", -l / 2 + .12, .4, -.05, l - .24, h - .85, .1, 0x25391f, "b"); for (let i = 0; i < 1500 * l; i++) { const X = (r() - .5) * l, y = .38 + (h - .38) * r() ** .8, V = (r() - .5) * .42, b = r() * 6.283, L = .1 + .1 * r(), d = [Math.cos(b) * L, (r() - .35) * L, Math.sin(b) * L], w = [-Math.sin(b) * .02, 0, Math.cos(b) * .02], k = .55 + .9 * r(), m = [X + d[0] * .5, y + d[1] * .5 + .015, V + d[2] * .5], q = [X + d[0], y + d[1], V + d[2]], N = [.2 * Math.cos(b), .8, V < 0 ? -.6 : .6]; t.tri("feuille", [[X, y, V], m.map((z, j) => z + w[j]), q, [X, y, V], q, m.map((z, j) => z - w[j])], [.045 * k, .115 * k, .03 * k], Array(6).fill(N)); } t.fin(); M.bloc(x, v, l / 2, .24, a, 0, h); }
/** Un cercle de lumière suspendu. */
function anneau(t, x, v, y, R) { const c = (q, w) => Array.from({length: 33}, (_, i) => [x + q * Math.cos(i / 32 * 6.283), y + w, v + q * Math.sin(i / 32 * 6.283)]); const A = c(R, 0), B = c(R - .07, 0); nappe(t, "veille", (s, k) => (k ? B : A)[Math.round(s * 32)], 32, 1, 0xfff6ea, BAS, true); nappe(t, "laque", (s, k) => { const p = A[Math.round(s * 32)]; return [p[0], y + .07 * k, p[2]]; }, 32, 1, BLANC, p => [p[0] - x, 0, p[2] - v]); nappe(t, "laque", (s, k) => { const p = B[Math.round(s * 32)]; return [p[0], y + .07 * k, p[2]]; }, 32, 1, BLANC, p => [x - p[0], 0, v - p[2]]); nappe(t, "laque", (s, k) => { const p = (k ? B : A)[Math.round(s * 32)]; return [p[0], y + .07, p[2]]; }, 32, 1, BLANC, HAUT, true); for (let i = 0; i < 3; i++) { const b = i * 2.094; t.barre("metal", [x + (R - .035) * Math.cos(b), y + .07, v + (R - .035) * Math.sin(b)], [x, H - .05, v], .006, 0x8a8c8e); } t.cylindre("laque", x, H - .05, v, .07, .05, BLANC, 12, false); }
const visuel = (t, x, y, v, l, h, r) => { const [a, b] = COUV[r() * 10 | 0]; t.boite("laque", x, y, v, l, h, .012, BLANC, "b"); t.pan("uni", [x + l * .1, y + h * .3, v + .0135], [l * .8, 0, 0], [0, h * .6, 0], FO, a); t.pan("uni", [x + l * .3, y + h * .42, v + .015], [l * .4, 0, 0], [0, h * .3, 0], FO, b); };

// ------------------------------------------------------------------ l'accueil, posé d'après la photo
const BUR = [-2.35, 3.55, .30];                       // angle du bureau, et son orientation
function accueil(t, M, r) {
  const [x, v, a] = BUR, L = 3.5, P = .78, y = .74, c = Math.cos(a), s = Math.sin(a), en = (p, q) => [x + c * p - s * q, v + s * p + c * q]; t.dans(x, 0, v, a);
  t.boite("laque", 0, y - .05, 0, L, .05, P, BLANC, ""); t.boite("laque", 0, y - .05, P, .95, .05, 2.0, BLANC, "f"); t.boite("laque", .06, 0, .1, 1.05, y - .05, .52, 0xe9e9e6, "bh"); t.boite("laque", L - .5, 0, .1, .42, y - .05, .58, 0xe9e9e6, "bh"); t.boite("laque", .06, 0, P + 1.5, .8, y - .05, .42, 0xe9e9e6, "bh"); t.boite("laque", 1.1, .3, .5, L - 1.6, .38, .02, 0xdcdcd8, "h"); t.boite("uni", .58, 0, .096, .008, y - .06, .004, 0xc4c4c0, "ba");
  // deux postes, vus de dos par le visiteur
  for (const [X, V, b] of [[.62, .5, .15], [.45, 1.9, .9]]) { t.dans(X, y, V, b); t.boite("laque", -.27, .12, -.02, .54, .34, .03, NOIR, ""); t.pan("ciel", [-.255, .135, .0105], [.51, 0, 0], [0, .31, 0], FO, [.06, .08, .1]); t.boite("metal", -.03, .01, -.05, .06, .2, .03, NOIR, ""); t.boite("metal", -.12, 0, -.1, .24, .012, .18, NOIR, "b"); t.boite("laque", -.22, 0, .2, .44, .018, .14, 0x3a3c40, "b"); t.boite("laque", .28, 0, .22, .06, .025, .1, 0x3a3c40, "b"); t.fin(); }
  t.dans(.18, y, .14, Math.PI + .15); t.boite("bois", -.14, 0, -.02, .28, .36, .018, 0xb98a5a, ""); t.boite("uni", -.115, .025, -.0, .23, .31, .004, 0xf4f2ec, "f"); t.pan("uni", [-.09, .27, .0045], [.18, 0, 0], [0, .03, 0], FO, 0x8d3a30); for (let i = 0; i < 6; i++) t.pan("uni", [-.09, .22 - i * .03, .0045], [.17 - .05 * r(), 0, 0], [0, .008, 0], FO, 0x6a6a6a); t.fin();
  for (const [X, V, b] of [[1.75, .3, .1], [2.0, .27, -.05], [2.25, .3, .2], [2.62, .3, -.1]]) { t.dans(X, y, V, Math.PI + b); visuel(t, -.09, 0, 0, .18, .22, r); t.boite("laque", -.09, 0, -.08, .18, .01, .1, BLANC, "b"); t.fin(); } t.boite("uni", 1.25, y, .3, .22, .012, .3, 0xf0eee6, "b"); t.boite("laque", 1.9, y, .52, .16, .09, .12, 0x3f5e6b, "b"); t.tour("laque", 2.95, y, .5, [[.04, 0], [.045, .11], [.04, .11]], 0xc76f3a, 12);
  for (const [X, V, b] of [[1.55, 1.35, Math.PI + .3], [1.35, 2.3, 2.2]]) { t.dans(X, 0, V, b); MEUBLES.siege(t, {c: 0x2b2d31}); t.fin(); } t.fin();
  for (const [p, q, l, w] of [[L / 2, P / 2, L / 2, P / 2], [.48, P + 1, .48, 1]]) { const [X, V] = en(p, q); M.bloc(X, V, l, w, a, 0, 1); }
  // les fauteuils coques des visiteurs, le fauteuil vert, le présentoir et la haie
  for (const [X, V, b] of [[-1.35, 3.0, .15], [.15, 3.35, .45]]) { coque(t, X, V, b, GRIS); M.bloc(X, V + .25, .3, .3, 0, 0, .8); } coque(t, -6.6, 4.35, -1.9, VERT, 0xc9a878, 1.12); M.bloc(-6.35, 4.3, .35, .35, 0, 0, .9); presentoir(t, M, -5.45, 2.75, -1.04, r); haie(t, M, 1.45, 6.35, .3, 1.7, 1.45, r); haie(t, M, -1.95, 7.1, .3, 1.5, 1.45, r);
}
function panneau(t, x, v, a, l) { t.dans(x, 0, v, a); t.boite("laque", -l / 2, 2.55, -.012, l, .34, .024, 0xf4f3ef, ""); for (const [f, n] of [[.0125, FO], [-.0125, AV]]) { t.pan("uni", [-l * .36, 2.74, f], [l * .5, 0, 0], [0, .05, 0], n, 0x3a3c3e); t.pan("uni", [-l * .36, 2.64, f], [l * .72, 0, 0], [0, .05, 0], n, 0x3a3c3e); } for (const s of [-1, 1]) t.barre("metal", [s * l * .42, 2.89, 0], [s * l * .42, H, 0], .006, 0x7a7c7e); t.fin(); }

// ------------------------------------------------------------------ les murs, le sol, le plafond
const POTEAUX = [[-4.95, 4.8], [-4.95, 10.5], [2.7, 10.5]];
const BAIES = {rue: [{s: 0, w: 1.9, y0: 0, y1: 2.6}, {s: 3.2, w: 2.6, y0: .3, y1: 3.1}, {s: 6.3, w: 2.6, y0: .3, y1: 3.1}], avancee: [{s: -10.2, w: 2.6, y0: .5, y1: 3.1}, {s: -6.2, w: 3.4, y0: .5, y1: 3.1}], patio: [{s: -.6, w: 2.4, y0: .3, y1: 3.1}, {s: 2.7, w: 3.2, y0: .3, y1: 3.1}, {s: 6.2, w: 2.6, y0: .3, y1: 3.1}]};
/** Joints de banches et trous d'écarteurs : ce qui fait lire du béton coulé. Repère courant, mur en v = 0 vu de +v. */
function banches(t, a, b, trous = []) { const libre = (x, y, e = .05) => !trous.some(o => Math.abs(x - o.s) < o.w / 2 + e && y > o.y0 - .1 && y < o.y1 + .1); for (let x = a + 1.2; x < b - .2; x += 2.4) { if (trous.some(o => Math.abs(x - o.s) < o.w / 2 + .03)) { t.boite("uni", x - .006, 3.12, 0, .012, H - 3.12, .003, 0x9a9791, "bhf"); continue; } t.boite("uni", x - .006, 0, 0, .012, H, .003, 0x9a9791, "bhf"); } if (b - a > 1) t.boite("uni", a, 3.3, 0, b - a, .01, .003, 0xa19e98, "gdf"); for (let x = a + .6; x < b; x += 1.2) for (const y of [.55, 1.9, 3.9]) if (libre(x, y, .15)) { const P = []; for (let i = 0; i < 8; i++) { const c = i / 8 * 6.283, d = (i + 1) / 8 * 6.283; P.push([x, y, .004], [x + .022 * Math.cos(c), y + .022 * Math.sin(c), .004], [x + .022 * Math.cos(d), y + .022 * Math.sin(d), .004]); } t.tri("uni", P, 0x807d78, P.map(() => FO)); } }
/** Châssis d'alu sombre dans une baie, et la vue derrière. */
function chassis(t, vitres, cote, o, v, n, porte = false) { const e = .3 * n; tableau(t, "beton", o, v - e, v, BETON, true); (vitres[cote] ||= []).push([[o.s - o.w / 2, o.y0, v - e], [o.w, 0, 0], [0, o.y1 - o.y0, 0], [0, 0, n]]); const z = v - e + (n > 0 ? 0 : -.06), k = porte ? 2 : Math.round(o.w / 1.2); for (let i = 0; i <= k; i++) t.boite("metal", o.s - o.w / 2 + i * (o.w - .07) / k, o.y0, z, .07, o.y1 - o.y0, .06, 0x3a3d40, "b"); for (const y of [o.y0, o.y1 - .07, ...(porte ? [2.15] : [])]) t.boite("metal", o.s - o.w / 2, y, z, o.w, .07, .06, 0x3a3d40, ""); if (porte) for (const s of [-1, 1]) t.barre("metal", [o.s + s * .12, .85, z + .1], [o.s + s * .12, 1.35, z + .1], .03, ALU); }
function enveloppe(t, vitres, p, q) {
  t.pan("lino", [X0, 0, 0], [X1 - X0, 0, 0], [0, 0, V1], HAUT, SOL, 1.1); t.boite("moquette", -1.1, 0, .12, 2.2, .012, 1.5, 0x3a3a3a, "b");
  t.pan("tissu", [X0, H, 0], [X1 - X0, 0, 0], [0, 0, V1], BAS, 0xcfc9bd, 1.3); const joints = (a, b, v0, v1) => { for (let x = a + 1.2; x < b; x += 1.2) t.pan("uni", [x - .006, H - .002, v0], [.012, 0, 0], [0, 0, v1 - v0], BAS, 0x8f8a80); }; joints(X0, X1, 0, V1);
  mur(t, "enduit", XA, X1, 0, H, 0, 1, BAIES.rue, BETON); BAIES.rue.forEach((o, i) => chassis(t, vitres, "b", o, 0, 1, !i)); banches(t, XA, X1, BAIES.rue);
  mur(t, "enduit", X0, X1, 0, H, V1, -1, [...BAIES.patio, {s: -9.6, w: 1.8, y0: 0, y1: 2.2}], BETON); BAIES.patio.forEach(o => chassis(t, vitres, "h", o, V1, -1)); t.dans(0, 0, V1, Math.PI); banches(t, -X1, -X0, [...BAIES.patio.map(o => ({...o, s: -o.s})), {s: 9.6, w: 1.8, y0: 0, y1: 2.2}]); t.fin();
  t.pan("enduit", [X0, 0, 0], [0, 0, V1], [0, H, 0], [1, 0, 0], BETON, 1.2); t.dans(X0, 0, 0, -Math.PI / 2); banches(t, -V1, 0); t.fin();
  const pn = {s: 4.2, w: 1.8, y0: 0, y1: 2.2}; t.dans(X1, 0, 0, Math.PI / 2); mur(t, "enduit", 0, V1, 0, H, 0, 1, [pn], BETON); banches(t, 0, V1, [pn]); porteFermee(t, pn.s); t.fin(); t.dans(0, 0, V1, Math.PI); porteFermee(t, 9.6); t.fin();
  // l'avancée vers l'avenue
  t.piece = q; t.pan("lino", [X0, 0, VA], [XA - X0, 0, 0], [0, 0, -VA], HAUT, SOL, 1.1); t.pan("tissu", [X0, H, VA], [XA - X0, 0, 0], [0, 0, -VA], BAS, 0xcfc9bd, 1.3); joints(X0, XA, VA, 0); t.pan("enduit", [X0, 0, VA], [0, 0, -VA], [0, H, 0], [1, 0, 0], BETON, 1.2); t.pan("enduit", [XA, 0, VA], [0, 0, -VA], [0, H, 0], [-1, 0, 0], BETON, 1.2);
  mur(t, "enduit", X0, XA, 0, H, VA, 1, BAIES.avancee, BETON); BAIES.avancee.forEach(o => chassis(t, vitres, "b", o, VA, 1)); t.dans(0, 0, VA); banches(t, X0, XA, BAIES.avancee); t.fin();
  t.piece = p;
  for (const [x, v] of POTEAUX) { t.boite("enduit", x - .21, 0, v - .21, .42, H, .42, 0xe9e6df, "bh"); for (const s of [-1, 1]) t.boite("uni", x - .211, .001, v + s * .2 - .004, .422, H - .01, .008, 0x8f8d88, "bh"); }
}
/** Double porte pleine, avec son hublot : le reste de la maison de quartier n'est pas montré. */
function porteFermee(t, s) { t.pan("bois", [s - .9, 0, -.1], [1.8, 0, 0], [0, 2.2, 0], FO, BOUL); for (const x of [s - .9, s - .02, s + .86]) t.boite("bois", x, 0, -.1, .04, 2.2, .1, 0xc39f70, "bf"); t.boite("bois", s - .9, 2.16, -.1, 1.8, .04, .1, 0xc39f70, "f"); for (const k of [-1, 1]) { t.boite("laque", s + k * .32 - .09, 1.1, -.098, .18, .75, .006, 0x23272a, "f"); t.barre("metal", [s + k * .1, .95, -.06], [s + k * .1, 1.2, -.06], .025, ALU); } }

// ------------------------------------------------------------------ les rayons et les coins de lecture
function rayons(t, M, r, q) {
  const pose = (x, v, a, l, h, o = {}) => { t.dans(x, 0, v, a); rayonnage(t, l, h, r, o); t.fin(); const c = Math.cos(a), s = Math.sin(a), p = (o.p || .32) / 2; M.bloc(x - s * p, v + c * p, l / 2, p, a, 0, h); }, dble = (x, v, a, l, h, o) => { pose(x, v, a, l, h, o); pose(x, v, a + Math.PI, l, h, o); };
  // le long du mur du fond, celui de la photo, puis derrière le bureau
  pose(X0 + .02, 1.6, -Math.PI / 2, 3, 1.85); pose(X0 + .02, 5.9, -Math.PI / 2, 5, 1.85); pose(X0 + .02, 11.2, -Math.PI / 2, 5, 1.85); pose(-6.3, V1 - .02, Math.PI, 4, 1.85); pose(-3, V1 - .02, Math.PI, 2, 1.85);
  dble(-8.6, 8.4, 0, 4, 1.5, {n: 4}); dble(-8.6, 11.1, 0, 4, 1.5, {n: 4}); dble(-9.6, 5.9, 0, 2, 1.5, {n: 4}); pose(X1 - .02, 10.4, Math.PI / 2, 5, 1.85); pose(X1 - .02, 1.6, Math.PI / 2, 2, 1.85);
  // le coin des enfants, dans l'avancée : meubles bas, tapis ronds, poufs
  const p = t.piece; t.piece = q;
  pose(X0 + .02, -2.4, -Math.PI / 2, 3, 1.1, {n: 3, plein: .5}); pose(XA - .02, -2.4, Math.PI / 2, 3, 1.1, {n: 3, plein: .5}); for (const [x, v, R, c] of [[-8.6, -2.6, 1.35, 0x7fa9a0], [-6.3, -1.6, .85, 0xd9b36a]]) t.cylindre("uni", x, 0, v, R, .012, c, 40); for (const [x, v, c] of [[-9.3, -2.2, 0xd98a4a], [-8.2, -3.3, 0x41554f], [-7.8, -2.0, 0xc9b48a], [-6.2, -1.3, 0xa9554a]]) { t.tour("tissu", x, .01, v, [[.24, 0], [.29, .08], [.29, .24], [.22, .33], [0, .35]], c, 18); M.bloc(x, v, .22, .22, 0, 0, .4); }
  for (const x of [-10.9, -5.0]) { t.boite("bois", x - .5, 0, -.3, 1.0, .5, .5, BOUL, "b"); for (let i = 0; i < 4; i++) for (let k = 0; k < 2; k++) couverture(t, x - .45 + i * .235, .3 + .012, -.28 + k * .2, .2, .26, r); M.bloc(x, -.05, .5, .25, 0, 0, .6); }
  t.piece = p;
  // côté patio : tables de travail, fauteuils et revues
  for (const v of [9.0, 11.6]) { t.boite("bois", 4.3, .72, v - .45, 2.2, .03, .9, BOUL, ""); for (const x of [4.4, 6.34]) for (const w of [-.4, .34]) t.boite("metal", x, 0, v + w, .05, .72, .05, BLANC, "bh"); M.bloc(5.4, v, 1.1, .45, 0, 0, .8); for (const x of [4.9, 5.9]) for (const s of [-1, 1]) { t.dans(x, 0, v + s * .82, s > 0 ? Math.PI : 0); MEUBLES.chaise(t, {c: BOUL, a: 0x41554f}); t.fin(); M.bloc(x, v + s * .62, .2, .2, 0, 0, .8); } for (let i = 0; i < 2; i++) t.boite("uni", 4.7 + i * .95, .75, v - .15, .26, .025, .2, COUV[i * 3 + 1][0], "b"); }
  for (const [x, v, a, c] of [[-.9, 12.6, 2.7, GRIS], [.6, 12.7, -2.8, VERT], [-1.1, 10.6, .5, VERT], [.7, 10.5, -.4, GRIS]]) { coque(t, x, v, a, c, 0xd8b98c, 1.08); M.bloc(x - .28 * Math.sin(a), v + .28 * Math.cos(a), .34, .34, 0, 0, .9); } t.cylindre("bois", -.2, .4, 11.6, .42, .03, BOUL, 24); t.cylindre("metal", -.2, 0, 11.6, .03, .4, BLANC, 8, false); t.cylindre("metal", -.2, 0, 11.6, .24, .02, BLANC, 18); M.bloc(-.2, 11.6, .32, .32, 0, 0, .5);
  presentoir(t, M, 5.6, 2.3, .5, r); panneau(t, -6.6, 7.3, -1.2, 1.25); panneau(t, -8.6, 9.8, 0, 1.25); panneau(t, -7.9, -.2, .1, 1.25); panneau(t, 5.4, 7.6, 0, 1.25);
}
const RONDS = [[-8.8, 2.4, 3.15, .55], [-8.4, 6.8, 3.15, .55], [-8.4, 12.2, 3.15, .55], [-2.2, 5.0, 3.3, .7], [-.4, 11.5, 3.15, .6], [5.4, 10.3, 3.15, .6], [4.6, 3.4, 3.15, .6], [-8, -2.4, 3.1, .6]];

export default l => {
  matiereDos(); const M = new Marche(), p = salle(X0, X1, 0, V1, 0, H, {coins: true, lueur: 2.35}), q = salle(X0, XA, VA, 0, 0, H, {coins: true, lueur: 2.35}), L = [p, q];
  for (const o of BAIES.rue) jour(p, [o.s, (o.y0 + o.y1) / 2, .02], [o.w / 2, 0, 0], [0, (o.y1 - o.y0) / 2, 0], FO, .9); for (const o of BAIES.patio) jour(p, [o.s, (o.y0 + o.y1) / 2, V1 - .02], [o.w / 2, 0, 0], [0, (o.y1 - o.y0) / 2, 0], AV, .9); for (const o of BAIES.avancee) jour(q, [o.s, (o.y0 + o.y1) / 2, VA + .02], [o.w / 2, 0, 0], [0, (o.y1 - o.y0) / 2, 0], FO, .9);
  jour(p, [(X0 + XA) / 2, 1.8, .02], [4.4, 0, 0], [0, 1.8, 0], FO, 1, 3, 2, q); jour(q, [(X0 + XA) / 2, 1.8, -.02], [4.4, 0, 0], [0, 1.8, 0], AV, 1, 3, 2, p); for (const [x, v, y, R] of RONDS) (v < 0 ? q : p).lampes.push({p: [x, y - .1, v], f: 5.5 * R / .6, veille: true}); for (const [x, v] of [[2.2, 6.6], [1.2, 1.6], [-5.6, .6], [-10.8, 9.6]]) p.lampes.push({p: [x, H - .25, v], f: 2.6, veille: true});
  M.zone(X0 + .3, .3, X1 - .3, V1 - .3, 0); M.zone(X0 + .3, VA + .3, XA - .3, .4, 0); for (const [x, v] of POTEAUX) M.bloc(x, v, .21, .21, 0, 0, H);
  return lieuDe(l, {M, L, top: H, rayon: 45, vues: ["b", "h"], sonde: c => c === "b" ? [0, -7.5] : [2.7, V1 + 3], porte: {x: 0, w: 1.9, h: 2.6, v: 0}, boite: {x0: X0, x1: X1, v0: VA, v1: V1}, debuts: [[.75, 1.75, 0]], regards: [[-.89, .456]],
    mots: [[-3.8, 1.5, 3, 7, 0, 1.4, "Le bureau d'accueil", "Un grand plan blanc en équerre, où l'on s'assoit face au bibliothécaire. Placé d'après une photo."],
      [-6.2, -4.7, 1.9, 3.6, 0, 2, "Le présentoir à roulettes", "En bois clair, avec les livres montrés de face. Les couvertures sont imaginées."],
      [X0 - .2, X0 + .5, 0, V1 + .2, 0, 2, "Les rayonnages blancs", "Ils courent le long du mur, comme sur la photo. Leur nombre et leur rangement sont supposés."],
      [X0 - .1, XA + .1, VA - .4, 0, 0, 3.2, "Le coin des enfants", "Supposé : aucune photo ne montre cette partie de la salle."],
      [X0 - .2, X1 + .2, VA - .4, V1 + .4, 2.9, 5, "Le béton brut", "Les murs et les poteaux sont en béton laissé nu. La hauteur du plafond est supposée ; le toit, lui, est à 8 m du sol."],
      [3.8, 7, 7.8, 12.8, 0, 1.2, "Les tables de lecture", "Supposées, comme les baies sur le patio."],
      [X1 - .3, X1 + .3, 3, 5.4, 0, 2.4, "Le reste de la maison de quartier", "Version simplifiée : seule la bibliothèque est montrée. La maison de quartier Nantes Erdre est ouverte depuis 2023."]],
    dessine(t, vitres) { const N = M.fait ? new Marche() : M, r = hasard(154); M.fait = true; t.piece = p; enveloppe(t, vitres, p, q); accueil(t, N, r); rayons(t, N, r, q); for (const [x, v, y, R] of RONDS) anneau(t, x, v, y, R); }});
};
