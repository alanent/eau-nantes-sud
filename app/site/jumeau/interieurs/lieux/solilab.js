// Le Solilab, 8 rue Saint-Domingue : la grande halle et ses bureaux en panneaux de bois.
// Repère : x vers le sud, v vers l'est, y depuis l'enrobé de la halle (7,8 m NGF) ; origine au milieu du pignon ouest.
// Mesuré : longueur et largeur de la halle (30 m, BD TOPO), pentes du toit, faîtage à 10 m et égouts à 5 m (LiDAR).
// Vu sur les trois photos : arcs de bois lamellé, verrières du toit, long mur vitré, bureaux empilés en panneaux de copeaux, dôme blanc,
//   lampes d'aluminium, tables et chaises pliantes ; salle de formation (carreaux gris, gaines, chaises rouges) ; bureau à fenêtres sur la halle.
// Déduit des photos : pas des arcs (4,86 m), place des bureaux à 38 m du pignon. Supposé : pignon et sa porte, côté nord, escalier, place des deux salles.
// La halle s'arrête ici derrière les bureaux : la suite (une trentaine de mètres) n'est pas montrée.
import * as THREE from "three";
import {Marche, matiere} from "../moteur.js";
import {MEUBLES} from "../meubles.js";
import {hasard, jour, lieuDe, mur, nappe, salle, tableau, volee} from "./outils.js";

const L2 = 15, FOND = 58, PAS = 4.86, PENTE = .343, VB = 38.5, E1 = 2.75, H1 = 2.6, H2 = 5.4, XQ = -2.9, HQ = .17;
const toit = x => 9.95 - PENTE * Math.abs(x);
const HAUT = [0, 1, 0], BAS = [0, -1, 0], AV = [0, 0, -1], FO = [0, 0, 1];
const OSB = 0xffffff, FACE = 0xf2dfc8, ARC = 0x8a5936, BRUN = 0x4a3223, PIN = 0xd2a878, NOIR = 0x1b1c1e, ALU = 0xc3c7ca, ROUGE = 0xc02a22, VIOLET = 0x5d3a78, BLANC = 0xe9e9e5, GALVA = 0xa9adb0;
/** Modules de bureaux : centre et nombre d'étages. */
const MODULES = [[-11.7, 2], [-9.1, 2], [-6.5, 2], [-3.8, 3], [-1.2, 3], [1.4, 3], [4, 3], [6.6, 2], [9.2, 2], [11.8, 2]];

/** Panneau de copeaux de bois collés : la matière qui fait le lieu, dessinée ici, copeau par copeau. */
function matiereOSB() {
  const m = matiere("solilab_osb"); if (m.userData.fait) return; m.userData.fait = true;
  const n = 512, c = document.createElement("canvas"), g = c.getContext("2d"), r = hasard(44); c.width = c.height = n; g.fillStyle = "#c08a45"; g.fillRect(0, 0, n, n);
  const tons = ["#d9a559", "#cb9148", "#b97c37", "#e3b56c", "#a86c2e", "#c98f49", "#d39c52", "#935a26"];
  for (let i = 0; i < 2600; i++) {
    const x = r() * n, y = r() * n, l = 10 + 34 * r(), e = 3 + 9 * r(), a = (r() - .5) * 2.6; g.fillStyle = tons[r() * tons.length | 0]; g.globalAlpha = .55 + .4 * r();
    for (const dx of [-n, 0, n]) for (const dy of [-n, 0, n]) { if (x + dx < -50 || x + dx > n + 50 || y + dy < -50 || y + dy > n + 50) continue; g.save(); g.translate(x + dx, y + dy); g.rotate(a); g.beginPath(); g.moveTo(-l / 2, -e / 2); g.lineTo(l / 2 - 4, -e / 2 + 1); g.lineTo(l / 2, e / 2); g.lineTo(-l / 2 + 3, e / 2 - 1); g.fill(); g.restore(); }
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.repeat.setScalar(1 / 1.5); m.map = t; m.roughness = .7;
}
const quad = (t, nom, a, b, c, d, n, col) => t.tri(nom, [a, b, c, a, c, d], col, Array(6).fill(n));

// ------------------------------------------------------------------ la charpente
/** Un demi-arc de bois lamellé : droit sous le toit, puis courbé jusqu'au sol. */
/** « coupe » : au-dessus des bureaux, l'arc s'arrête au plafond de la salle, dont les poteaux prennent le relais. */
function demiArc(t, v, s, coupe) {
  const axe = [[0, 9.32], [3, 8.29], [6, 7.26], [8.4, 6.38], [10, 5.65], [11.4, 4.75], [12.5, 3.7], [13.35, 2.45], [13.9, 1.2], [14.2, 0]].slice(0, coupe ? 7 : 10), n = axe.length - 1, e = .1;
  const bord = k => axe.map(([x, y], i) => { const a = axe[Math.max(0, i - 1)], b = axe[Math.min(n, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy), d = (i > 2 && i < 7 ? .4 : i === 0 ? .27 : i === n ? .27 : .34) * k; return i === n && !coupe ? [x + d, 0] : i === 0 ? [0, y + d] : [x - dy / l * d, y + dx / l * d]; });
  const H = bord(1), B = bord(-1), pt = (A, i, w) => [s * A[i][0], A[i][1], v + w];
  for (const w of [-1, 1]) nappe(t, "bois", (i, k) => pt(k > .5 ? H : B, Math.round(i * n), w * e), n, 1, ARC, [0, 0, w], true);
  nappe(t, "bois", (i, k) => pt(B, Math.round(i * n), (2 * k - 1) * e), n, 1, ARC, p => [-s, -.8, 0]); nappe(t, "bois", (i, k) => pt(H, Math.round(i * n), (2 * k - 1) * e), n, 1, ARC, p => [s, .8, 0]);
  t.barre("bois", [s * 12.4, 4.05, v], [s * 14.85, 4.6, v], .12, BRUN); if (!coupe) t.barre("bois", [s * 13.2, 2.9, v], [s * 14.85, 4.05, v], .1, BRUN); t.boite("bois", s * 14.82 - .09, coupe ? 2.7 : 0, v - .09, .18, toit(14.8) - (coupe ? 2.8 : .1), .18, BRUN, "b");
}
function charpente(t) {
  const n = Math.floor(FOND / PAS); for (let k = 1; k <= n; k++) for (const s of [-1, 1]) demiArc(t, k * PAS, s, s > 0 && k * PAS > VB && k * PAS < 50.5);
  for (const s of [-1, 1]) {
    const pente = (a, b, v0, v1, nom, c, y = 0) => t.pan(nom, [s * a, toit(a) + y, v0], [0, 0, v1 - v0], [s * (b - a), toit(b) - toit(a), 0], [-s * .324, -.946, 0], c, nom === "ciel" ? 0 : 2.4);
    pente(0, 4.9, 0, FOND, "tole", 0x7b766e); pente(6.4, L2, 0, FOND, "tole", 0x7b766e);
    for (let k = 0; k * PAS < FOND; k++) { const v0 = k * PAS, v1 = Math.min(FOND, v0 + PAS); pente(4.9, 6.4, v0, v0 + .55, "tole", 0x7b766e); pente(4.9, 6.4, v0 + .55, v1 - .55, "ciel", [1.05, 1.1, 1.14]); pente(4.9, 6.4, v1 - .55, v1, "tole", 0x7b766e); for (const x of [5.4, 5.9]) t.barre("metal", [s * x, toit(x) - .03, v0 + .55], [s * x, toit(x) - .03, v1 - .55], .035, 0x8a8c8c); }
    for (const x of [.25, 1.7, 3.2, 4.8, 6.5, 8, 9.6, 11.2, 12.8, 14.3]) t.barre("bois", [s * x, toit(x) - .11, 0], [s * x, toit(x) - .11, FOND], .09, BRUN, .2);
  }
}

// ------------------------------------------------------------------ les murs de la halle
/** Long mur vitré : trois rangs de carreaux entre des montants de bois ; en bas, des plaques translucides ; en haut, on voit dehors. */
function murVitre(t, vitres, s, cote) {
  const x = s * L2, n = [-s, 0, 0], r = hasard(7 + s), Y = [.12, 1.72, 3.3, 4.72];
  for (let v = 0; v < FOND - .1; v += PAS / 2) for (let j = 0; j < 3; j++) {
    const w = Math.min(PAS / 2, FOND - v), clair = v < VB && (cote ? (j === 2 || r() < .42) : j === 2 && r() < .5);
    if (!cote && j === 0) t.pan("beton", [x, Y[j], v], [0, 0, w], [0, Y[j + 1] - Y[j], 0], n, 0x9a968e, 1.4);
    else if (clair) (vitres[s > 0 ? "d" : "g"] ||= []).push([[x, Y[j], v], [0, 0, w], [0, Y[j + 1] - Y[j], 0], n]);
    else { const k = .5 + .16 * r(); t.pan("ciel", [x, Y[j], v], [0, 0, w], [0, Y[j + 1] - Y[j], 0], n, [k * .97, k, k * 1.01]); if (v < VB) for (let u = .2; u < w; u += .4) t.boite("uni", x - s * .012 - .006, Y[j], v + u, .012, Y[j + 1] - Y[j], .02, 0xaab0ae, "bh"); }
  }
  for (let v = PAS / 2; v < FOND; v += PAS / 2) t.boite("bois", x - (s > 0 ? .1 : 0), 0, v - .04, .1, 4.8, .08, PIN, "b");
  for (const y of Y) t.boite("bois", x - (s > 0 ? .12 : 0), y - .05, 0, .12, .1, FOND, y > 4 ? BRUN : PIN, ""); t.boite("beton", x - (s > 0 ? .16 : 0), 0, 0, .16, .1, FOND, 0x8c8983, "b");
}
function pignon(t, vitres) {
  // la porte coulissante est ouverte ; au-dessus, un remplissage translucide jusqu'au toit
  mur(t, "bois", -L2, L2, 0, 3.3, 0, 1, [{s: 0, w: 3, y0: 0, y1: 3}], 0x9a6a42, 2); (vitres.b ||= []).push([[-1.5, 0, -.12], [3, 0, 0], [0, 3, 0], FO]); tableau(t, "bois", {s: 0, w: 3, y0: 0, y1: 3}, -.12, 0, BRUN, true);
  for (const s of [-1, 1]) { quad(t, "ciel", [0, 3.3, 0], [s * L2, 3.3, 0], [s * L2, toit(L2), 0], [0, toit(0), 0], FO, [.5, .52, .53]); for (let x = 1.9; x < L2; x += 1.9) t.boite("bois", s * x - .05, 3.3, 0, .1, toit(x) - 3.3, .1, BRUN, "b"); }
  for (const y of [3.3, 5.2]) t.boite("bois", y > 5 ? -13.8 : -L2, y - .07, 0, y > 5 ? 27.6 : 2 * L2, .14, .13, BRUN, ""); t.boite("bois", -.06, 3.3, 0, .12, 6.4, .12, BRUN, "b"); for (let x = -14; x < L2; x += 1.9) if (Math.abs(x) > 3.4) t.boite("bois", x - .04, 0, 0, .08, 3.25, .05, BRUN, "b");
  t.boite("metal", -4.8, 3.02, .02, 6.6, .08, .1, 0x3a3c3e, ""); t.boite("bois", -4.6, .04, .06, 3.05, 2.98, .07, 0xb08050, ""); t.barre("bois", [-4.55, .15, .15], [-1.6, 2.9, .15], .12, 0x8a5c38, .03);
  // tout au fond, au-dessus des bureaux
  for (const s of [-1, 1]) quad(t, "solilab_osb", [0, 0, FOND], [s * L2, 0, FOND], [s * L2, toit(L2), FOND], [0, toit(0), FOND], AV, 0xc9c2b8);
}

// ------------------------------------------------------------------ les bureaux empilés
const FEN = {w: 1.9, h: 1.28, bas: 1.02}, PORTE = {s: 4, w: 1.5, y0: 0, y1: 2.15};
/** Ce que l'on voit à travers : le bureau de l'étage (deux fenêtres) et la salle de formation. */
const ouverte = (x, k) => k === 1 && (x === -3.8 || x === -1.2) || k === 0 && x > 8;
function fenetreNoire(t, x, y, v, vide) {
  const {w, h} = FEN, c = 0x202225; if (!vide) t.pan("laque", [x - w / 2, y, v + .07], [w, 0, 0], [0, h, 0], AV, 0x17191c); else t.pan("voile", [x - w / 2, y, v + .08], [w, 0, 0], [0, h, 0], AV, 0x4c5358);
  for (const [a, b, l, e] of [[-w / 2, 0, w, .05], [-w / 2, h - .05, w, .05], [-w / 2, 0, .05, h], [w / 2 - .05, 0, .05, h], [-w / 6 - .025, 0, .05, h], [w / 6 - .025, 0, .05, h]]) t.boite("metal", x + a, y + b, v + .01, l, e, .06, c, "");
}
function bureaux(t) {
  const trous = [{...PORTE}]; for (const [x, n] of MODULES) for (let k = 0; k < n; k++) if (k || x !== PORTE.s) trous.push({s: x, w: FEN.w, y0: k * E1 + FEN.bas, y1: k * E1 + FEN.bas + FEN.h, x, k});
  mur(t, "solilab_osb", -13, 13.1, 0, 5.2, VB, -1, trous.filter(o => !(o.k > 1)), FACE, 1.6); mur(t, "solilab_osb", -5.1, 5.3, 5.2, 8.12, VB, -1, trous.filter(o => o.k > 1), FACE, 1.6);
  for (const o of trous) { tableau(t, "bois", o, VB, VB + .2, PIN, true); if (o.k !== undefined) fenetreNoire(t, o.s, o.y0, VB, ouverte(o.x, o.k)); }
  // joints, bandeaux et chants des caissons
  for (const x of [-13, -10.4, -7.8, -5.1, -2.5, .1, 2.7, 5.3, 7.9, 10.5, 13.1]) t.boite("bois", x - .035, 0, VB - .03, .07, x > -5.2 && x < 5.4 ? 8.12 : 5.2, .03, 0xa87038, "ba");
  for (const y of [E1 - .06, 5.2]) t.boite("bois", -13, y - .06, VB - .045, 26.1, .12, .045, 0xb57c40, "a"); t.boite("bois", -5.1, 8.02, VB - .045, 10.4, .1, .045, 0xb57c40, "a");
  for (const [x, s, y0, y1] of [[-13, -1, 0, 5.2], [13.1, 1, H1 + .2, 5.2], [-5.1, -1, 5.2, 8.12], [5.3, 1, 5.2, 8.12]]) t.pan("solilab_osb", [x, y0, VB], [0, 0, FOND - VB], [0, y1 - y0, 0], [s, 0, 0], FACE, 2.4);
  for (const [x0, x1, y] of [[-13, -5.1, 5.2], [5.3, 13.1, 5.2], [-5.1, 5.3, 8.12]]) t.pan("bois", [x0, y, VB], [x1 - x0, 0, 0], [0, 0, FOND - VB], HAUT, 0xb08a58, 3);
  // deux suites de petites palettes, avec des signes imaginés
  // la salle de formation déborde des bureaux jusqu'au mur vitré : sa cloison et son dessus, vus de la halle
  t.pan("solilab_osb", [13.1, 0, VB], [L2 - 13.1, 0, 0], [0, H1 + .2, 0], AV, FACE, 1.6); t.pan("bois", [13.1, H1 + .2, VB], [L2 - 13.1, 0, 0], [0, 0, FOND - VB], HAUT, 0xb08a58, 3); t.boite("bois", 13.135, H1 + .1, VB - .045, L2 - 13.135, .1, .045, 0xb57c40, "a");
  const r = hasard(9); for (let i = 0; i < 9; i++) { const x = 5.75 + i * .6; caissette(t, x, 5.35 + .03 * r(), VB - .06, r); }
}
function caissette(t, x, y, v, r, a = 0) { t.dans(x, y, v, a); for (let i = 0; i < 4; i++) t.boite("bois", -.22, i * .15, -.03, .44, .115, .03, 0xa79a86, "a"); t.boite("uni", -.17, .06, -.045, .34, .42, .012, BLANC, "a"); const k = r() * 3 | 0; if (k !== 1) t.boite("uni", -.09, .14, -.05, .05, .26, .004, NOIR, "a"); t.boite("uni", -.09, k ? .14 : .24, -.05, .18, .05, .004, NOIR, "a"); if (k) t.boite("uni", .04, .14, -.05, .05, .18, .004, NOIR, "a"); t.fin(); }

// ------------------------------------------------------------------ mobilier de la halle
/** Un arbuste en bac, à grandes feuilles vernies, quelques-unes jaunies : on le voit de près en entrant. */
function arbuste(t, x, v, h, n, r) {
  for (let i = 0; i < 6; i++) { const a = i * 1.05 + r(), R = .25 + .45 * r(); t.tube("bois", [[x, .4, v], [x + .3 * R * Math.cos(a), h * .5, v + .3 * R * Math.sin(a)], [x + R * Math.cos(a), h * (.8 + .15 * r()), v + R * Math.sin(a)]], .016, 0x7a6552, 5); }
  for (let i = 0; i < n; i++) { const a = r() * 6.283, y = h * (.32 + .68 * r()), R = (.25 + .75 * Math.sqrt(r())) * (.95 - .45 * Math.abs(y / h - .68)), X = x + R * Math.cos(a), V = v + R * Math.sin(a), l = .13 + .08 * r(), b = a + (r() - .5) * 1.6, d = [Math.cos(b) * l, -(.2 + .8 * r()) * l, Math.sin(b) * l], w = [-Math.sin(b) * .042, .01, Math.cos(b) * .042], k = .7 + .7 * r(), c = r() < .05 ? [.62, .40, .04] : [.075 * k, .17 * k, .035 * k], N = [.4 * Math.cos(a), .85, .4 * Math.sin(a)], m = [X + d[0] * .5, y + d[1] * .45, V + d[2] * .5], q = [X + d[0], y + d[1], V + d[2]], g = m.map((z, j) => z + w[j]), f = m.map((z, j) => z - w[j]); t.tri("feuille", [[X, y, V], g, q, [X, y, V], q, f], c, Array(6).fill(N)); }
}
function chaisePliante(t, x, v, a, c, siege = c) {
  t.dans(x, 0, v, a); for (const s of [-1, 1]) { t.barre("metal", [s * .19, 0, .4], [s * .19, .86, -.06], .022, c); t.barre("metal", [s * .165, 0, -.02], [s * .165, .45, .36], .022, c); }
  for (let i = 0; i < 5; i++) t.boite("bois", -.2, .44, .0 + i * .078, .4, .016, .06, siege, ""); for (const y of [.66, .78]) t.boite("bois", -.2, y, .045 - (y - .58) * .42, .4, .075, .014, siege, ""); t.fin();
}
function tablePliante(t, x, v, a, l, p, c, pied, h = .74) { t.dans(x, 0, v, a); t.boite("bois", -l / 2, h - .03, -p / 2, l, .03, p, c, ""); for (const s of [-1, 1]) for (const k of [-1, 1]) t.barre("metal", [s * (l / 2 - .12), 0, k * (p / 2 - .06)], [s * (l / 2 - .12 - .03 * k), h - .03, -k * (p / 2 - .06)], .026, pied); t.fin(); }
function lampe(t, x, v, y) { t.tour("metal", x, y, v, [[.235, 0], [.225, .1], [.17, .22], [.09, .29], [.075, .31], [.075, .5], [.05, .54], [0, .55]], ALU, 14); t.tour("metal", x, y, v, [[.08, .28], [.16, .21], [.215, .1], [.225, .005]], 0x8d9092, 14); t.tour("veille", x, y + .1, v, [[0, 0], [.06, .04], [.05, .13]], 0xfff0d8, 8); t.barre("metal", [x, y + .55, v], [x, toit(x) - .1, v], .012, 0x3a3c3e); }
function dome(t, cx, cv, R, a) {
  const E = [0, .4, .82, 1.22, 1.5708], P = E.map((e, j) => { const k = j === 4 ? 1 : j === 3 ? 6 : 12; return Array.from({length: k}, (_, i) => { const b = a + (i + (j % 2) * .5) / k * 6.28319; return [cx + R * Math.cos(e) * Math.cos(b), .06 + R * Math.sin(e) * 1.03, cv + R * Math.cos(e) * Math.sin(b)]; }); });
  const face = (p, q, s, k) => t.tri("uni", [p, q, s], [.80 * k, .80 * k, .78 * k], Array(3).fill([0, 1, 2].map(i => (p[i] + q[i] + s[i]) / 3 - [cx, 0, cv][i])).map(n => { const u = q.map((x, i) => x - p[i]), w = s.map((x, i) => x - p[i]), m = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = Math.hypot(...m) * (m[0] * n[0] + m[1] * n[1] + m[2] * n[2] < 0 ? -1 : 1); return m.map(x => x / l); }));
  const r = hasard(5), k = () => .93 + .1 * r(); for (let j = 0; j < 2; j++) for (let i = 0; i < 12; i++) { const A = P[j], B = P[j + 1], d = j % 2; face(A[i], A[(i + 1) % 12], B[(i + d) % 12], k()); face(B[i], B[(i + 1) % 12], A[(i + 1 - d + 12) % 12], k()); }
  for (let i = 0; i < 6; i++) { const A = P[2], B = P[3]; face(A[2 * i], A[(2 * i + 1) % 12], B[i], k()); face(A[2 * i + 1], A[(2 * i + 2) % 12], B[i], k()); face(B[i], B[(i + 1) % 6], A[(2 * i + 2) % 12], k()); face(B[i], B[(i + 1) % 6], P[4][0], k()); }
  // son entrée : un petit sas de bois, la porte ouverte sur le noir
  t.dans(cx, 0, cv, a + Math.PI / 2 + .26); t.boite("solilab_osb", -.95, 0, -R - .12, .4, 2.15, 1.0, OSB, "b"); t.boite("solilab_osb", .55, 0, -R - .12, .4, 2.15, 1.0, OSB, "b"); t.boite("bois", -.95, 2.15, -R - .12, 1.9, .28, 1.0, 0x8d2f2a, ""); t.pan("uni", [-.55, 0, -R + .1], [1.1, 0, 0], [0, 2.15, 0], AV, 0x0c0c0e); t.pan("uni", [-.55, .01, -R - .12], [1.1, 0, 0], [0, 0, .22], HAUT, 0x2a2a2c);
  t.dans(.56, 0, -R - .13, -.9); t.boite("solilab_osb", 0, .02, -.04, .95, 2.1, .04, OSB, ""); t.boite("uni", .3, 1.2, -.046, .34, .46, .006, BLANC, "a"); t.fin(); t.fin();
}
function mobilierHalle(t, M) {
  const pose = (x, v, l, p, h = .8) => M.bloc(x, v, l, p, 0, 0, h), r = hasard(31);
  // les longues tables de l'assemblée, en équerre
  for (let i = 0; i < 5; i++) { tablePliante(t, 4.2, 9.4 + i * 1.62, Math.PI / 2, 1.6, .78, 0x8c8790, 0x4a4550); for (const s of [-1, 1]) for (const d of [-.4, .4]) { if (r() < .22) continue; const k = r() * 4 | 0; chaisePliante(t, 4.2 + s * .78, 9.4 + i * 1.62 + d, s > 0 ? Math.PI / 2 + .1 * r() : -Math.PI / 2 - .1 * r(), k ? [0, NOIR, ROUGE, VIOLET][k] : NOIR, k > 1 ? [0, 0, ROUGE, VIOLET][k] : 0xcfa36a); } } pose(4.2, 12.64, 1.05, 4.05);
  for (let i = 0; i < 3; i++) { tablePliante(t, 2.6 - i * 1.62, 17.6, 0, 1.6, .78, 0x8c8790, 0x4a4550); for (const d of [-.4, .4]) chaisePliante(t, 2.6 - i * 1.62 + d, 18.4, 0, i % 2 ? VIOLET : NOIR, i % 2 ? VIOLET : 0xcfa36a); } pose(1, 17.9, 2.4, .75);
  // le petit cercle, la table rouge et le coin de l'animateur
  for (const [x, v, a, c, s] of [[1.75, 9.3, 2.5, VIOLET, VIOLET], [2.15, 10.3, 1.9, NOIR, 0xcfa36a], [2.35, 11.4, 1.7, ROUGE, ROUGE], [1.9, 12.9, .5, ROUGE, ROUGE], [.4, 13.3, .1, NOIR, 0xcfa36a], [-.6, 14.2, -.3, VIOLET, VIOLET]]) { chaisePliante(t, x, v, a, c, s); pose(x, v + .1, .22, .22); }
  tablePliante(t, .5, 10.8, .25, .85, .6, 0xc99a62, ROUGE, .5); pose(.5, 10.8, .4, .3, .6); t.boite("bois", -1.2, .38, 11.6, 1.1, .5, .7, 0xc48a4c, "b"); t.boite("bois", -1.25, .88, 11.55, 1.2, .04, .8, 0xb67c42, ""); for (const x of [-1.18, -.2]) for (const v of [11.62, 12.2]) t.boite("bois", x, 0, v, .06, .4, .06, 0xb67c42, "bh"); pose(-.65, 11.95, .6, .4);
  t.pan("moquette", [XQ + .3, .006, 5], [3, 0, 0], [0, 0, 4.4], HAUT, 0x54307a, 1.5); t.boite("bois", -1.75, .7, 5.6, 1.6, .04, .75, 0xc9b183, ""); for (const x of [-1.7, -.25]) for (const v of [5.65, 6.25]) t.boite("bois", x, 0, v, .055, .7, .055, 0x5a2e22, "b"); t.boite("uni", -1.35, .74, 5.75, .42, .004, .3, BLANC, ""); t.boite("uni", -1.33, .745, 5.77, .38, .003, .07, ROUGE, ""); t.boite("laque", -.6, .74, 6, .12, .1, .08, 0xe9e2d0, "b"); pose(-.95, 5.98, .82, .4); chaisePliante(t, -2.1, 7.4, 2.2, NOIR, 0xcfa36a); pose(-2.1, 7.4, .22, .22);
  for (const [x, v, a] of [[-2.45, 10.2, .85]]) { t.dans(x, 0, v, a); for (const [p, q] of [[-.38, .05], [.38, .05], [0, .75]]) t.barre("metal", [p, 0, q], [p * .3, 1.95, .1], .03, NOIR); t.boite("laque", -.4, .85, -.02, .8, 1.1, .03, 0xf0f0ee, ""); t.pan("uni", [-.3, 1.65, -.022], [.42, 0, 0], [0, .03, 0], AV, 0x35506a); t.pan("uni", [-.3, 1.5, -.022], [.55, 0, 0], [0, .025, 0], AV, 0x35506a); t.fin(); pose(x, v + .2, .4, .3, 1.8); }
  // au fond : le dôme blanc, un comptoir, des claies de bois, des tables rondes
  dome(t, 9.6, 27.5, 3.35, -2.35); for (const a of [0, .785]) M.bloc(9.6, 27.5, 2.75, 2.75, a, 0, 3); M.bloc(7.4, 25.2, .9, .7, -.6, 0, 2);
  for (const v of [15.2, 16.6, 21.3]) { t.dans(13.1, 0, v, Math.PI / 2 - .12); for (let y = .15; y < 1.95; y += .13) t.boite("bois", -.6, y, -.02, 1.2, .075, .025, 0x6d4a34, ""); for (const x of [-.6, .56]) t.boite("bois", x, 0, 0, .05, 2.05, .05, 0x5a3a28, "b"); t.barre("bois", [-.5, 0, .5], [-.5, 1.6, .03], .04, 0x5a3a28); t.barre("bois", [.5, 0, .5], [.5, 1.6, .03], .04, 0x5a3a28); t.fin(); M.bloc(13, v, .35, .65, 0, 0, 1.9); }
  t.boite("bois", 11.4, 0, 18.1, .7, 1.05, 2.3, 0x33262a, "b"); t.boite("bois", 11.35, 1.05, 18.05, .8, .05, 2.4, 0xc9b183, ""); pose(11.75, 19.25, .4, 1.2, 1.1); for (let i = 0; i < 24; i++) t.boite("uni", 11.392, .12 + .15 * (i % 6), 18.2 + .55 * (i / 6 | 0) + .1 * (i % 2), .008, .06, .06, [ROUGE, 0xd9b36a, BLANC, 0x4a8a80][i % 4], "d");
  for (const [x, v] of [[-.5, 24.5], [2.6, 27], [-.8, 30.5], [2.9, 33]]) { t.cylindre("bois", x, .71, v, .55, .03, 0xc9a56c, 20); t.cylindre("bois", x, .0, v, .28, .03, NOIR, 14); t.cylindre("metal", x, 0, v, .035, .71, NOIR, 8, false); pose(x, v, .5, .5); for (let i = 0; i < 3; i++) { const a = i * 2.09 + v, X = x + .95 * Math.cos(a), V = v + .95 * Math.sin(a), c = [NOIR, ROUGE, VIOLET][(i + v | 0) % 3]; chaisePliante(t, X, V, a - Math.PI / 2, c, c === NOIR ? 0xcfa36a : c); pose(X, V, .2, .2); } }
  // sur le quai : bacs plantés et matériel de réemploi
  t.dans(0, HQ, 0); for (const [x, v, h] of [[-3.9, 6.4, 3.4], [-3.75, 8.7, 2.8], [-4.3, 11.2, 3.1], [-4.1, 20, 2.4], [-4.3, 30, 2.7]]) { t.dans(x, 0, v - .2); t.boite("bois", -.45, 0, -.2, .9, .5, .9, 0x8d6a48, "b"); t.pan("uni", [-.42, .46, -.17], [.84, 0, 0], [0, 0, .84], HAUT, 0x3a2c20); t.fin(); arbuste(t, x, v + .1, h, h > 2.6 ? 420 : 260, r); M.bloc(x, v + .1, .5, .5, 0, 0, 2); }
  for (const [x, v, h] of [[-13.4, 8, .9], [-13.4, 9.4, .5], [-13.4, 23, 1.0], [-13.4, 24.3, .7], [-13.4, 25.6, .1]]) { t.dans(x, 0, v); MEUBLES.palette(t, {h}, r); t.fin(); M.bloc(x, v + .5, .45, .55, 0, 0, 1.2); } for (const v of [13, 15.8, 18.6]) { t.dans(-13.9, 0, v, -Math.PI / 2); MEUBLES.etagere(t, {l: 2.4, h: 2.2, p: .6}, r); t.fin(); M.bloc(-13.6, v, .35, 1.25, 0, 0, 2.2); } t.fin();
  t.dans(14.72, 3.42, 16, -Math.PI / 2); for (let i = 0; i < 7; i++) caissette(t, 0 + i * .62, 0, 0, r); t.fin();
}

// ------------------------------------------------------------------ la salle de formation
const FO0 = {x0: 6.9, x1: 14.86, v0: 38.72, v1: 50};
function chaiseRouge(t, x, v, a) { t.dans(x, 0, v, a); t.coussin("tissu", 0, .43, .22, .44, .06, .42, .03, 0xa81c22); t.coussin("tissu", 0, .6, .0, .43, .3, .05, .025, 0xa81c22); for (const s of [-1, 1]) { t.barre("metal", [s * .2, 0, .44], [s * .19, .44, .24], .022, NOIR); t.barre("metal", [s * .2, 0, -.02], [s * .19, .44, .2], .022, NOIR); t.barre("metal", [s * .19, .44, .02], [s * .19, .66, -.02], .022, NOIR); } t.fin(); }
function tableBlanche(t, x, v, a, l = 1.6) { t.dans(x, 0, v, a); t.boite("laque", -l / 2, .71, -.4, l, .03, .8, 0xf0f0ee, ""); for (const s of [-1, 1]) { t.boite("laque", s * (l / 2 - .3) - .035, .1, -.035, .07, .61, .07, 0xe4e4e2, "bh"); t.barre("laque", [s * (l / 2 - .3), .1, -.36], [s * (l / 2 - .3), .1, .36], .05, 0xe4e4e2); for (const k of [-1, 1]) t.cylindre("uni", s * (l / 2 - .3), 0, k * .36, .035, .075, NOIR, 8); } t.fin(); }
function gaine(t, P, r) { t.tube("metal", P, r, GALVA, 12); for (let i = 0; i + 1 < P.length; i++) { const [a, b] = [P[i], P[i + 1]], l = Math.hypot(...b.map((x, k) => x - a[k])), n = Math.floor(l / .45); for (let k = 1; k < n; k++) { const s = k / n, e = .012 / l; t.tube("metal", [a.map((x, q) => x + (b[q] - x) * (s - e)), a.map((x, q) => x + (b[q] - x) * (s + e))], r + .008, 0x8b8f92, 12); } } }
function formation(t, vitres, M) {
  const {x0, x1, v0, v1} = FO0, r = hasard(12), T = .48; t.pan("uni", [x0, 0, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], HAUT, 0x2a2b2d);
  for (let x = x0; x < x1 - .01; x += T) for (let v = v0; v < v1 - .01; v += T) { const k = r(), c = k < .1 ? 0x232427 : k < .19 ? 0x4b3830 : [0x595d61, 0x54585c, 0x5e6165][r() * 3 | 0]; t.pan("laque", [x + .004, .003, v + .004], [Math.min(T, x1 - x) - .008, 0, 0], [0, 0, Math.min(T, v1 - v) - .008], HAUT, c); }
  t.pan("tissu", [x0, H1, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], BAS, 0xb5a994, 1.2); for (let x = x0 + 1.2; x < x1; x += 1.2) t.boite("bois", x - .015, H1 - .012, v0, .03, .012, v1 - v0, 0x5a4634, "h"); for (const v of [v0 + 2.8, v0 + 5.6, v0 + 8.4]) t.boite("bois", x0, H1 - .012, v - .012, x1 - x0, .012, .024, 0x6d5842, "h");
  // cloisons de copeaux : au fond, à gauche, et côté halle avec ses fenêtres
  t.pan("solilab_osb", [x0, 0, v1], [x1 - x0, 0, 0], [0, H1, 0], AV, OSB, 1.2); for (const x of [9.4, 11.9]) t.boite("bois", x, 0, v1 - .008, .012, H1, .008, 0x5a4022, "ba"); t.dans(x0, 0, 0, -Math.PI / 2); mur(t, "solilab_osb", -v1, -v0, 0, H1, 0, 1, [{s: -44.4, w: 1, y0: 0, y1: 2.1}], OSB, 1.2); t.fin();
  const tr = [9.2, 11.8].map(s => ({s, w: FEN.w, y0: FEN.bas, y1: FEN.bas + FEN.h})); mur(t, "solilab_osb", x0, x1, 0, H1, v0, 1, tr, OSB, 1.2);
  // le mur du dehors : montants de pin, plaques translucides et un carreau clair
  for (let i = 0; i < 6; i++) { const v = v0 + i * (v1 - v0) / 6, w = (v1 - v0) / 6; for (const [a, b] of [[.12, 1.02], [1.12, H1 - .12]]) if (i === 4 && a > 1 || i === 1 && a > 1) (vitres.d ||= []).push([[x1, a, v], [0, 0, w], [0, b - a, 0], [-1, 0, 0]]); else t.pan("ciel", [x1, a, v], [0, 0, w], [0, b - a, 0], [-1, 0, 0], [.72, .75, .77]); t.boite("bois", x1 - .13, 0, v - .05, .13, H1, .1, PIN, "b"); t.boite("bois", x1 - .13, 0, v + w / 2 - .04, .13, H1, .08, PIN, "b"); }
  for (const [y, h] of [[0, .14], [1.0, .14], [H1 - .14, .14]]) t.boite("bois", x1 - .15, y, v0, .15, h, v1 - v0, PIN, "");
  // les vieux poteaux de la halle, leurs jambes de force et la poutre
  for (const [x, vs] of [[9.7, [41.6, 45.2, 48.9]], [14.5, [41.6, 45.2, 48.9]]]) { t.boite("bois", x - .12, H1 - .3, v0, .24, .28, v1 - v0, BRUN, "h"); for (const v of vs) { t.boite("bois", x - .11, 0, v - .11, .22, H1 - .3, .22, BRUN, "b"); for (const s of [-1, 1]) t.barre("bois", [x, 1.55, v + s * .1], [x, H1 - .28, v + s * .78], .12, s > 0 ? BRUN : 0xc4935c, .16); M.bloc(x, v, .12, .12, 0, 0, 2.6); } }
  // gaines de ventilation, tubes, projecteur
  gaine(t, [[8.6, 2.38, v0], [8.6, 2.38, 48.3], [8.6, 2.2, 49.4]], .15); gaine(t, [[11.0, 2.38, v0], [11.0, 2.38, 48.3], [11.0, 2.2, 49.4]], .15); gaine(t, [[13.1, 2.38, v0], [13.1, 2.38, 48.3], [13.1, 2.2, 49.4]], .15); gaine(t, [[x0, 2.05, 49.62], [14.2, 2.05, 49.62]], .19);
  for (const v of [40.8, 44.2, 47.4]) for (const x of [7.7, 12.05]) { t.boite("laque", x - .65, H1 - .15, v - .08, 1.3, .05, .16, 0xd8d8d4, ""); t.boite("veille", x - .6, H1 - .19, v - .05, 1.2, .04, .1, 0xfff4e4, "h"); }
  t.boite("laque", 10.1, 2.05, 42.2, .34, .12, .28, 0xe4e4e2, ""); t.barre("metal", [10.27, 2.17, 42.34], [10.27, H1, 42.34], .04, 0xe4e4e2); t.cylindre("veille", 10.45, 2.09, 42.3, .03, .04, 0xdfeeff, 10);
  // l'écran, le tableau blanc, le radiateur
  t.dans(14.3, 0, 42.6, -Math.PI / 2); t.boite("laque", -1.15, 2.2, -.05, 2.3, .09, .09, 0xeceae6, ""); t.boite("uni", -1.1, .72, -.02, 2.2, 1.5, .012, NOIR, ""); t.pan("veille", [-1.0, .84, -.0205], [2.0, 0, 0], [0, 1.28, 0], AV, [.30, .52, .55]); t.pan("veille", [-1.0, 1.94, -.022], [.16, 0, 0], [0, .16, 0], AV, [.6, .08, .14]); for (let i = 0; i < 3; i++) { t.pan("veille", [-.7, 1.7 - i * .32, -.022], [.12, 0, 0], [0, .12, 0], AV, [.12, .2, .22]); for (let k = 0; k < 2; k++) t.pan("veille", [-.45, 1.76 - i * .32 - k * .07, -.022], [.9 - .3 * r(), 0, 0], [0, .025, 0], AV, [.12, .2, .22]); } t.fin();
  t.boite("laque", 7.4, .95, v1 - .03, 2.0, 1.15, .025, 0xf2f2f0, "a"); t.dans(13.7, 0, v1, Math.PI); MEUBLES.radiateur(t, {l: .85, h: .85}); t.fin();
  // vingt places, tournées vers l'écran ; tables à roulettes
  for (let k = 0; k < 3; k++) for (let i = 0; i < 6; i++) { if (k === 2 && i > 5) continue; const v = 40.6 + i * .78 + .1 * r(), x = 10.75 - k * .95 + .08 * r(); chaiseRouge(t, x, v, -Math.PI / 2 + .1 * (r() - .5)); } M.bloc(10.0, 42.6, 1.25, 2.4, 0, 0, .9);
  for (const [x, v, a] of [[12.9, 47.3, 2.7], [13.6, 47.9, 2.4], [12.6, 48.6, 3]]) chaiseRouge(t, x, v, a); tableBlanche(t, 13.4, 46.4, Math.PI / 2 + .1, 1.7); t.boite("laque", 13.25, .745, 46.2, .3, .02, .24, 0x2a2c30, "b"); M.bloc(13.4, 46.9, .5, 1.1, 0, 0, .9); M.bloc(12.9, 48.2, .3, .5, 0, 0, .9); tableBlanche(t, 10.9, 49.1, 0, 1.8); M.bloc(10.9, 49.1, .9, .45, 0, 0, .8); t.coussin("tissu", 11.3, .74, 49.1, .4, .14, .22, .06, 0x6a5c4a);
}

// ------------------------------------------------------------------ l'entrée des bureaux, l'escalier et le bureau de l'étage
function accueil(t, M) {
  const x0 = 1.4, x1 = 6.8, v0 = 38.72, v1 = 47; t.pan("solilab_osb", [x0, 0, v0 - .22], [x1 - x0, 0, 0], [0, 0, v1 - v0 + .22], HAUT, 0xd8cdbd, 1.6);
  mur(t, "solilab_osb", x0, x1, 0, H1, v0, 1, [PORTE], OSB, 1.4); t.pan("solilab_osb", [x0, 0, v1], [x1 - x0, 0, 0], [0, H1, 0], AV, OSB, 1.4); t.pan("solilab_osb", [x0, 0, v0], [0, 0, v1 - v0], [0, H1, 0], [1, 0, 0], OSB, 1.4); t.dans(x1, 0, 0, Math.PI / 2); mur(t, "solilab_osb", v0, v1, 0, H1, 0, 1, [{s: 44.4, w: 1, y0: 0, y1: 2.1}], OSB, 1.4); t.fin();
  t.dans(x1, 0, 0, Math.PI / 2); tableau(t, "bois", {s: 44.4, w: 1, y0: 0, y1: 2.1}, -.1, 0, PIN, true); t.fin();
  // plafond, percé au-dessus de l'escalier
  const trou = [1.6, 3, 40.4, 44.9]; for (const [a, b, c, d] of [[x0, x1, v0, trou[2]], [x0, trou[0], trou[2], trou[3]], [trou[1], x1, trou[2], trou[3]], [x0, x1, trou[3], v1]]) t.pan("enduit", [a, H1, c], [b - a, 0, 0], [0, 0, d - c], BAS, 0xe6e2d8, 1.6);
  volee(t, M, 1.62, 2.98, 40.6, 44.9, 0, E1, "bois", 0xb98a55, 0xd2ab7c, {flanc: "solilab_osb"}); for (const [a, b] of [[40.75, 44.8]]) { t.barre("bois", [2.96, 1.0, a], [2.96, H1 - .05, 43.2], .06, PIN); for (let i = 0; i < 5; i++) { const v = a + .1 + i * .56, y = (v - 40.6) / 4.3 * E1; t.barre("bois", [2.96, y, v], [2.96, 1.0 + (v - a) / 2.45 * (H1 - 1.05), v], .045, PIN); } } M.bloc(3.02, 42.9, .06, 2.2, 0, 0, 2.4);
  for (const [x, v] of [[5, 40.4], [5, 43.4], [5, 46]]) { t.boite("laque", x - .6, H1 - .05, v - .08, 1.2, .05, .16, 0xe4e4e0, "h"); t.boite("veille", x - .56, H1 - .075, v - .05, 1.12, .025, .1, 0xfff4e4, "h"); }
  t.dans(x1, 0, 41.4, Math.PI / 2); for (const [x, y, w, h, c] of [[-1.3, 1.1, .5, .7, 0xe9e2d0], [-.7, 1.3, .3, .42, 0x4a8a80], [-.3, 1.05, .6, .42, 0xf0f0ee], [.4, 1.2, .42, .6, 0xd98a3a]]) t.boite("uni", x, y, .002, w, h, .008, c, "f"); t.fin(); t.dans(5.9, 0, v1, Math.PI); MEUBLES.banc(t, {l: 1.6, c: 0xb98a55}); t.fin(); M.bloc(5.9, 46.7, .8, .25, 0, 0, .9);
}
const BU = {x0: -5.1, x1: 1.3, v0: 38.72, v1: 44.7};
function fenetrePVC(t, s, y, w, h, v) { const c = 0xf2f2f0; for (const [a, b, l, e] of [[-w / 2, 0, w, .08], [-w / 2, h - .08, w, .08], [-w / 2, 0, .08, h], [w / 2 - .08, 0, .08, h], [-w / 6 - .05, 0, .1, h], [w / 6 - .05, 0, .1, h]]) t.boite("laque", s + a, y + b, v, l, e, .06, c, ""); }
function bureauHaut(t, M, couloir) {
  const {x0, x1, v0, v1} = BU, r = hasard(3); t.dans(0, E1, 0); const h = H2 - E1;
  t.pan("solilab_osb", [x0, 0, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], HAUT, 0xd8cdbd, 1.2); t.pan("enduit", [x0, h, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], BAS, 0xe4e0d6, 1.2); t.boite("bois", x0, h - .16, 41.4, x1 - x0, .16, .12, 0xc9a070, "h");
  const tr = [-3.8, -1.2].map(s => ({s, w: FEN.w, y0: FEN.bas, y1: FEN.bas + FEN.h})); mur(t, "solilab_osb", x0, x1, 0, h, v0, 1, tr, OSB, 1.2); for (const o of tr) fenetrePVC(t, o.s, o.y0, o.w, o.y1 - o.y0, v0 - .06);
  mur(t, "solilab_osb", x0, x1, 0, h, v1, -1, [{s: -.4, w: .95, y0: 0, y1: 2.08}], OSB, 1.2); tableau(t, "bois", {s: -.4, w: .95, y0: 0, y1: 2.08}, v1, v1 + .15, PIN, true); for (const [x, s] of [[x0, 1], [x1, -1]]) t.pan("solilab_osb", [x, 0, v0], [0, 0, v1 - v0], [0, h, 0], [s, 0, 0], OSB, 1.2);
  // les postes : plateaux clairs, écrans, sièges noirs, lampes à bras d'aluminium
  const poste = (x, v, a, c) => { meubleA(t, "bureau", {l: 1.5, p: .75, c, chaise: false}, x, v, a, r); t.dans(x, 0, v, a); t.dans(.1, 0, 1.45, Math.PI + .3); MEUBLES.siege(t, {c: 0x1e1f22}); t.fin(); t.cylindre("metal", -.55, .74, .2, .07, .025, ALU, 12); t.barre("metal", [-.55, .76, .2], [-.72, 1.12, .16], .018, ALU); t.barre("metal", [-.72, 1.12, .16], [-.42, 1.42, .24], .018, ALU); t.tour("metal", -.36, 1.3, .27, [[.1, 0], [.09, .07], [.04, .13], [0, .14]], ALU, 12); t.boite("laque", .35, .74, .34, .32, .018, .24, 0x2a2c30, "b"); t.cylindre("laque", .02, .74, .5, .04, .09, 0xf0efe9, 10); t.fin(); };
  poste(-1.05, 41.55, 0, 0xe3dccd); poste(-2.6, 41.55, 0, 0xd8d8d2); poste(x1 - .02, 42.6, Math.PI / 2, 0xe3dccd); poste(-1.05, 41.5, Math.PI, 0xe3dccd); poste(-2.6, 41.5, Math.PI, 0xe3dccd); M.bloc(-1.82, 41.53, 1.55, .78, 0, E1, E1 + 1); M.bloc(.9, 42.6, .4, .75, 0, E1, E1 + 1);
  // affichettes sans texte, porte-manteau, fanions, plante, table basse sous la fenêtre
  t.dans(x1, 0, 0, Math.PI / 2); for (const [v, y, w, e, c] of [[42.0, 1.35, .42, .3, 0xf0efe9], [42.5, 1.45, .3, .42, 0xf0efe9], [42.05, 1.0, .3, .3, 0x35609a], [42.85, 1.25, .3, .42, 0x9ac0d8], [42.5, 1.05, .28, .36, 0xf0efe9], [43.25, 1.1, .3, .42, 0xb8332c], [41.3, 1.6, .22, .3, 0xe9e2d0]]) t.boite("uni", v - w / 2, y, .002, w, e, .006, c, "f"); t.cylindre("uni", 40.3, 1.75, .02, .13, .05, NOIR, 14); t.fin();
  t.boite("uni", -2.62, 1.5, v0, .22, .3, .008, 0xe9e2d0, "f"); t.boite("bois", -4.9, .55, v0 + .02, 1.4, .04, .42, 0x8a5a34, ""); for (const x of [-4.85, -3.6]) for (const v of [v0 + .05, v0 + .36]) t.boite("bois", x, 0, v, .05, .55, .05, 0x8a5a34, "b"); t.boite("bois", -4.85, .4, v0 + .05, 1.3, .1, .36, 0x8a5a34, ""); t.tour("laque", -4.2, .59, v0 + .22, [[.06, 0], [.085, .15], [0, .14]], 0xe0561e, 12); for (let i = 0; i < 6; i++) t.barre("feuille", [-4.2, .72, v0 + .22], [-4.2 + .12 * Math.cos(i), .86 + .03 * i, v0 + .22 + .1 * Math.sin(i)], .02, 0x4a7a3a, .006); M.bloc(-4.2, v0 + .25, .7, .25, 0, E1, E1 + .8);
  t.tube("uni", Array.from({length: 9}, (_, i) => [-4.9 + i * .74, h - .12 - .22 * Math.sin(i / 8 * 3.14), 39.6 + i * .1]), .005, NOIR, 4); for (let i = 1; i < 16; i++) { const s = i / 16, x = -4.9 + s * 5.92, y = h - .125 - .22 * Math.sin(s * 3.14), v = 39.6 + s * .8; t.tri("feuille", [[x - .07, y, v], [x + .07, y, v], [x, y - .17, v]], [0xd84a7a, 0xe0b030, 0x4a9a8a, 0xe07030][i % 4], [AV, AV, AV]); }
  for (const x of [-3.4, -.6]) { t.boite("laque", x - .65, h - .06, 42.6, 1.3, .06, .16, 0xe4e4e0, "h"); t.boite("veille", x - .6, h - .085, 42.63, 1.2, .025, .1, 0xfff4e4, "h"); } meubleA(t, "etagere", {l: 1.3, h: 1.8, p: .4, quoi: "x"}, -4.3, v1 - .02, Math.PI, r); M.bloc(-4.3, v1 - .22, .65, .22, 0, E1, E1 + 1.8);
  // le palier
  t.piece = couloir;
  t.pan("solilab_osb", [x0, 0, 44.88], [3 - x0, 0, 0], [0, 0, 1.62], HAUT, 0xd8cdbd, 1.4); mur(t, "solilab_osb", x0, 1.6, 0, h, 44.88, 1, [{s: -.4, w: .95, y0: 0, y1: 2.08}], OSB, 1.4); t.pan("solilab_osb", [x0, 0, 46.5], [3 - x0, 0, 0], [0, h, 0], AV, OSB, 1.4); t.pan("solilab_osb", [x0, 0, 44.88], [0, 0, 1.62], [0, h, 0], [1, 0, 0], OSB, 1.4);
  for (const [x, s] of [[1.6, 1], [3, -1]]) t.pan("solilab_osb", [x, H1 - E1, 40.4], [0, 0, s > 0 ? 4.48 : 6.1], [0, h + E1 - H1, 0], [s, 0, 0], OSB, 1.4); t.pan("solilab_osb", [1.6, H1 - E1, 40.4], [1.4, 0, 0], [0, h + E1 - H1, 0], FO, OSB, 1.4); t.pan("enduit", [x0, h, 44.88], [3 - x0, 0, 0], [0, 0, 1.62], BAS, 0xe4e0d6, 1.4); t.pan("enduit", [1.6, h, 40.4], [1.4, 0, 0], [0, 0, 4.48], BAS, 0xe4e0d6, 1.4); t.boite("bois", 1.6, H1 - E1, 44.86, 1.4, E1 - H1, .04, PIN, "a");
  for (const x of [-3, 1.2]) { t.boite("laque", x - .6, h - .05, 45.6, 1.2, .05, .16, 0xe4e4e0, "h"); t.boite("veille", x - .56, h - .075, 45.63, 1.12, .025, .1, 0xfff4e4, "h"); } t.fin();
}
const meubleA = (t, nom, o, x, v, a, r) => { t.dans(x, 0, v, a); MEUBLES[nom](t, o, r); t.fin(); };

export default l => {
  matiereOSB(); const M = new Marche(), lampes = []; for (const x of [-9.6, -3.2, 3.2, 8.6]) for (let k = 0; k < 7; k++) lampes.push([x, (k + .5) * PAS + 1.2]);
  const h = salle(-L2, L2, 0, FOND, 0, 9.9, {lueur: 1.35}), f = salle(FO0.x0, FO0.x1, FO0.v0, FO0.v1, 0, H1, {coins: true, lueur: 1.6}), a = salle(1.4, 6.8, VB, 47, 0, H1, {coins: true}), b = salle(BU.x0, BU.x1, BU.v0, BU.v1, E1, H2, {coins: true, lueur: 1.6}), p = salle(-5.1, 3, 40.4, 46.5, H1, H2, {coins: true, lueur: 1.1}), L = [f, a, b, p, h];
  for (let k = 0; k < 8; k++) { const v = (k + .5) * PAS; jour(h, [L2 - .05, 2.5, v], [0, 0, 2.2], [0, 2.2, 0], [-1, 0, 0], .85); if (k % 2) jour(h, [-L2 + .05, 3.3, v], [0, 0, 4.4], [0, 1.3, 0], [1, 0, 0], .35, 2, 1); for (const s of [-1, 1]) if (k % 2) jour(h, [s * 5.65, toit(5.65) - .1, v - PAS / 2], [.7, 0, 0], [0, 0, 4.2], BAS, 1, 1, 2); }
  jour(h, [0, 5.4, .1], [11, 0, 0], [0, 1.9, 0], FO, .4, 4, 1); jour(h, [5.65, 7.9, 48], [.7, 0, 0], [0, 0, 8], BAS, .8, 1, 2); jour(h, [-5.65, 7.9, 48], [.7, 0, 0], [0, 0, 8], BAS, .8, 1, 2);
  for (const [x, v] of lampes) if (Math.abs(x) < 4) h.lampes.push({p: [x, 5.7, v], f: 5, veille: true}); else h.lampes.push({p: [x, 4.9, v], f: 3.4, veille: true});
  jour(f, [FO0.x1 - .02, 1.35, 41.5], [0, 0, 2.7], [0, 1.15, 0], [-1, 0, 0], .7, 3, 2); jour(f, [FO0.x1 - .02, 1.35, 47.2], [0, 0, 2.7], [0, 1.15, 0], [-1, 0, 0], .7, 3, 2); for (const v of [40.8, 44.2, 47.4]) for (const x of [7.7, 12.05]) f.lampes.push({p: [x, 2.3, v], f: 1.1, veille: true});
  jour(a, [4, 1.1, VB + .1], [.7, 0, 0], [0, 1, 0], FO, 1, 2, 2, h); for (const v of [40.4, 43.4, 46]) a.lampes.push({p: [5, 2.4, v], f: 1.3, veille: true}); for (const x of [-3.8, -1.2]) jour(b, [x, E1 + 1.66, 38.75], [.95, 0, 0], [0, .64, 0], FO, 2.2, 2, 2); for (const x of [-3.4, -.6]) b.lampes.push({p: [x, H2 - .3, 42.7], f: 1.5, veille: true}); for (const x of [-3, 1.2]) p.lampes.push({p: [x, H2 - .3, 45.7], f: 1.2, veille: true}); p.lampes.push({p: [2.3, H2 - .3, 42], f: .9, veille: true});
  // où l'on marche : la halle, le quai, l'entrée des bureaux, la salle, l'étage
  M.zone(XQ - .15, .3, 13.6, VB - .3, 0); M.zone(-14.4, 3.3, XQ, VB - .3, HQ); M.zone(3.55, VB - .6, 4.45, 39.3, 0); M.zone(1.7, 39, 6.5, 40.75, 0); M.zone(3.35, 39, 6.5, 46.7, 0); M.zone(6.2, 44.2, 7.4, 44.6, 0); M.zone(FO0.x0 + .3, FO0.v0 + .3, FO0.x1 - .45, FO0.v1 - .3, 0); M.zone(-4.8, 45.15, 2.7, 46.2, E1); M.zone(1.92, 44.6, 2.68, 45.4, E1); M.zone(-.6, 44.2, -.2, 45.4, E1); M.zone(BU.x0 + .3, BU.v0 + .3, BU.x1 - .3, BU.v1 - .3, E1);
  for (let k = 1; k < 8; k++) for (const s of [-1, 1]) M.bloc(s * 13.85, k * PAS, .55, .12, 0, 0, 2.6);
  return lieuDe(l, {M, L, top: 10, rayon: 60, vues: ["b", "d", "g"], sonde: c => c === "b" ? [0, -3] : c === "d" ? [L2 + 2.4, 14] : [-L2 - 2, 14], porte: {x: 0, w: 3, h: 3, v: 0}, boite: {x0: -L2, x1: L2, v0: 0, v1: FOND}, debuts: [[-.2, 3.1, 0]], regards: [[.33, .944]],
    mots: [[-16, 16, 0, 60, 6.6, 11, "La charpente", "Des arcs en bois lamellé portent le toit et descendent jusqu'au sol. Largeur et pentes viennent des mesures ; l'écart entre les arcs est déduit d'une photo."],
      [6.2, 13.1, 23.6, 31.5, 0, 4, "Le dôme", "Une petite salle ronde en toile blanche, posée dans la halle. On ne la voit que du dehors ; sa taille est estimée sur photo."],
      [-13.2, 13.3, 38, 38.75, 0, 9, "Les bureaux empilés", "Des caissons en panneaux de copeaux de bois, sur deux et trois niveaux. Entrez par la porte : une salle et un bureau sont ouverts. La place de la porte est supposée."],
      [6.8, 15.1, 38.7, 50.2, 0, 2.75, "La salle de formation", "Carreaux gris, gaines apparentes, chaises rouges et mur translucide, d'après une photo. Sa place exacte dans le bâtiment est supposée."],
      [-5.2, 1.5, 38.7, 44.9, 2.7, 5.5, "Un bureau partagé", "Ses fenêtres donnent dans la halle, comme sur la photo. Les affichettes sont imaginées."],
      [14.2, 15.3, 0, 38, 0, 5.2, "Le mur vitré", "Des carreaux clairs et des plaques translucides, entre des montants de bois, éclairent toute la halle."],
      [-15.2, -2.8, 0, 38, 0, 6, "Le côté nord", "Aucune photo ne le montre : ce quai et ses étagères sont supposés."],
      [-16, 16, -1, 1, 0, 10, "Le pignon et sa porte", "Version simplifiée de l'intérieur. Ce pignon est supposé, et la halle continue derrière les bureaux. Une réhabilitation des trois bâtiments est annoncée de 2027 à 2029."]],
    dessine(t, vitres) {
      const N = M.fait ? new Marche() : M; M.fait = true; // les obstacles ne sont posés qu'une fois
      t.piece = h; t.pan("beton", [XQ, 0, -.12], [L2 - XQ, 0, 0], [0, 0, VB + .12], HAUT, 0x7d7973, 1.9); t.pan("beton", [-L2, 0, VB], [2, 0, 0], [0, 0, FOND - VB], HAUT, 0x7d7973, 4); t.pan("beton", [-L2, 0, 0], [L2 + XQ, 0, 0], [0, 0, 3], HAUT, 0x7d7973, 2); t.pan("beton", [-L2, HQ, 3], [L2 + XQ, 0, 0], [0, 0, VB - 3], HAUT, 0x9c978d, 2); t.pan("beton", [XQ, 0, 3], [0, 0, VB - 3], [0, HQ, 0], [1, 0, 0], 0xa8a398, 3); t.pan("beton", [-L2, 0, 3], [L2 + XQ, 0, 0], [0, HQ, 0], AV, 0xa8a398, 3);
      quad(t, "uni", [3.1, .004, 1], [3.16, .004, 1], [1.0, .004, 23], [.94, .004, 23], HAUT, 0xb9b6ae); charpente(t); murVitre(t, vitres, 1, true); murVitre(t, vitres, -1, false); pignon(t, vitres); bureaux(t); mobilierHalle(t, N); for (const [x, v] of lampes) lampe(t, x, v, Math.abs(x) < 4 ? 5.75 : 4.95);
      t.piece = f; formation(t, vitres, N); t.piece = a; accueil(t, N); t.piece = b; bureauHaut(t, N, p);
    }});
};
