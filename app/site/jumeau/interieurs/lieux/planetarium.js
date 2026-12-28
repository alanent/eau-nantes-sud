// Le Planétarium de Nantes, 8 rue des Acadiens : la salle ronde sous sa coupole, et un petit accueil.
// Repère : origine sur l'avancée nord-ouest du bâtiment, x vers le sud-ouest, v vers la salle, y depuis le sol intérieur (29,9 m NGF).
// Mesuré : l'emprise (BD TOPO), dont l'arrondi du sud-est donne le centre et le rayon de la salle ; la hauteur des toits (LiDAR), sous lesquels tiennent l'accueil et la coupole.
// Vu sur l'unique photo : les fauteuils rouges à dossier crème, sur deux rangs, tournés vers le centre ; le mur sombre, l'anneau noir au pied de la coupole, le ciel gris étoilé et la grande Lune.
// Supposé : la porte, tout l'accueil, le projecteur, le pupitre, le plan exact des 59 places. Le ciel et la Lune sont dessinés par le code : ni vraies étoiles, ni vraie carte de la Lune.
import * as THREE from "three";
import {Marche} from "../moteur.js";
import {hasard, jour, lieuDe, nappe, salle, teinte} from "./outils.js";

const CX = 3.05, CV = 9.35, RM = 4.42, RE = 4.62, RD = 4.2, YD = 2.12, HD = 3.6;                 // la salle : centre, mur, tambour, coupole (rayon, naissance, flèche)
const XG = -2.75, XD = 7.7, VP = 2.6, VA = 1.65, VF = 6.5, HA = 2.65, PX = 1.88;                 // l'accueil : côtés, front de part et d'autre de l'avancée, fond, plafond
const PORTE = Math.atan2(-CV + 1.2, -CX - .2), DEMI = .155, LUNE = PORTE + Math.PI, TAU = 2 * Math.PI; // la porte de la salle regarde l'entrée ; la Lune est en face
const HAUT = [0, 1, 0], BAS = [0, -1, 0], ROUGE = 0xa8141c, CREME = 0xd8d0b8, NUIT = 0x1d2233, NOIR = 0x141519, BLANC = 0xe9e7e1, BOIS = 0xb48a5e;
const pol = (a, r) => [CX + r * Math.cos(a), CV + r * Math.sin(a)];

// ------------------------------------------------------------------ le ciel : une image pour la coupole, une autre, plus fine, pour la Lune
function image(n, f) { const d = new Uint8Array(4 * n * n); f(d); const t = new THREE.DataTexture(d, n, n); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t; }
/** Bruit lisse sur une grille de m × m mailles, lu en (x, y) de 0 à 1. */
function bruit(m, r) { const g = Float32Array.from({length: (m + 1) * (m + 1)}, r); return (x, y) => { const u = Math.min(.9999, Math.max(0, x)) * m, w = Math.min(.9999, Math.max(0, y)) * m, i = u | 0, j = w | 0, a = u - i, b = w - j, s = a * a * (3 - 2 * a), t = b * b * (3 - 2 * b), k = j * (m + 1) + i; return (g[k] * (1 - s) + g[k + 1] * s) * (1 - t) + (g[k + m + 1] * (1 - s) + g[k + m + 2] * s) * t; }; }
/** Le ciel gris de la photo, plus clair vers l'horizon, avec un voile de nuages bas. Le centre de l'image est le zénith. */
function ciel() { const n = 512, r = hasard(59), a = bruit(9, r), b = bruit(46, r); return image(n, d => { for (let j = 0, o = 0; j < n; j++) for (let i = 0; i < n; i++, o += 4) { const x = i / (n - 1), y = j / (n - 1), q = Math.min(1, 2 * Math.hypot(x - .5, y - .5)), an = Math.atan2(y - .5, x - .5), pres = .5 + .5 * Math.cos(an - LUNE - .35), nuage = Math.max(0, q - .88) / .12 * Math.max(0, .5 * a(x, y) + .5 * b(x, y) - .36) * pres ** 6, c = 50 + 46 * q ** 1.8 * (.6 + .4 * pres) + 10 * a(x, y) + 130 * nuage; d[o] = c * .97; d[o + 1] = c * .985; d[o + 2] = c * 1.03; d[o + 3] = 255; } }); }
/** La Lune : une carte d'altitude faite de cratères tirés au sort, éclairée de côté ; quelques plaines plus sombres. */
function lune() {
  const n = 1024, r = hasard(1969), H = new Float32Array(n * n), E = new Float32Array(n * n), a = bruit(5, r), b = bruit(34, r), c = bruit(180, r), f = bruit(90, r);
  const cratere = (x, y, k, f) => { const e = k * 1.9; for (let j = Math.max(0, y - e | 0); j <= Math.min(n - 1, y + e); j++) for (let i = Math.max(0, x - e | 0); i <= Math.min(n - 1, x + e); i++) { const q = Math.hypot(i - x, j - y) / k; if (q > 1.9) continue; H[j * n + i] += f * k * (q < 1 ? .34 * (q * q * q - .62) : .13 * ((1.9 - q) / .9) ** 2); } };
  for (let i = 0; i < 3000; i++) { const k = i < 8 ? 26 + 24 * r() : i < 90 ? 9 + 13 * r() : i < 700 ? 4 + 5 * r() : 1.6 + 2.2 * r(), an = r() * TAU, q = Math.sqrt(r()) * n * .5; cratere(n / 2 + q * Math.cos(an), n / 2 + q * Math.sin(an), k, i < 8 ? .3 : .35 + .6 * r()); }
  for (const [x, y, q] of [[.36, .62, .5], [.68, .7, .38]]) { const X = x * n, Y = y * n, L = q * n * .5; for (let i = 0; i < 26; i++) { const an = i / 26 * TAU + .1 * r(), l = L * (.5 + .7 * r()); for (let s = 14; s < l; s += 1) { const u = Math.round(X + s * Math.cos(an)), w = Math.round(Y + s * Math.sin(an)); if (u > 1 && w > 1 && u < n - 2 && w < n - 2) for (let k = -1; k < 2; k++) E[(w + k) * n + u] = Math.max(E[(w + k) * n + u], .16 * (1 - s / l)); } } }
  return image(n, d => { for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++, k++) H[k] += 3.4 * b(i / n, j / n) + 2.2 * f(i / n, j / n) + .8 * c(i / n, j / n); for (let j = 0, o = 0; j < n; j++) for (let i = 0; i < n; i++, o += 4) { const k = j * n + i, x = i / n, y = j / n, dx = (H[k + (i < n - 1 ? 1 : 0)] - H[k - (i ? 1 : 0)]) * .5, dy = (H[k + (j < n - 1 ? n : 0)] - H[k - (j ? n : 0)]) * .5, om = Math.max(.4, Math.min(1.3, 1 + 1.1 * (dx * .8 + dy * .6))), mer = Math.max(0, Math.min(1, (.72 * a(x, y) + .28 * b(x, y) - .54) * 4.5)), q = 2 * Math.hypot(x - .5, y - .5), v = Math.min(252, 228 * om * (1 - .24 * mer) * (.92 + .1 * (b(x, y) - .5)) * (1 - .1 * q ** 4) + 130 * E[k]); d[o] = v; d[o + 1] = v; d[o + 2] = v * .99; d[o + 3] = 255; } });
}
/** Le point de la coupole dans une direction : azimut a, distance au zénith z. */
const voute = (a, z, e = 0) => [CX + (RD - e) * Math.sin(z) * Math.cos(a), YD + (HD - e) * Math.cos(z), CV + (RD - e) * Math.sin(z) * Math.sin(a)];
function maille(P, U, I, m) { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P.flatMap(([x, y, v]) => [x, y, -v]), 3)); if (U) g.setAttribute("uv", new THREE.Float32BufferAttribute(U.flat(), 2)); g.setIndex(I); g.computeVertexNormals(); return new THREE.Mesh(g, m); }
const treillis = (nu, nv) => { const I = []; for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + nu + 1; I.push(a, b, a + 1, a + 1, b, b + 1); } return I; };
function projection() {
  const M = o => new THREE.MeshBasicMaterial({side: THREE.DoubleSide, ...o}), P = [], U = [], nu = 72, nv = 18; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const a = i / nu * TAU, z = j / nv * Math.PI / 2, q = j / nv / 2; P.push(voute(a, z)); U.push([.5 + q * Math.cos(a), .5 + q * Math.sin(a)]); }
  // la Lune : un disque de 39 degrés de rayon, son centre à 62 degrés de hauteur
  const Z = 28 * Math.PI / 180, R = 39 * Math.PI / 180, L = [], W = [], c = [Math.cos(LUNE), Math.sin(LUNE)], N = [Math.sin(Z), Math.cos(Z)]; for (let j = 0; j <= 20; j++) for (let i = 0; i <= 72; i++) { const a = i / 72 * TAU, q = j / 20 * R, s = Math.sin(q), k = N[0] * Math.cos(q) + N[1] * s * Math.sin(a), y = N[1] * Math.cos(q) - N[0] * s * Math.sin(a), g = s * Math.cos(a), dx = c[0] * k - c[1] * g, dv = c[1] * k + c[0] * g; L.push(voute(Math.atan2(dv, dx), Math.acos(Math.min(1, Math.max(-1, y))), .03)); W.push([.5 + .497 * j / 20 * Math.cos(a), .5 + .497 * j / 20 * Math.sin(a)]); }
  // les étoiles : de petits losanges, plus denses en quelques endroits ; aucune sur la Lune
  const r = hasard(8), S = [], J = [], T = []; const etoile = (a, z, t, f) => { const o = S.length, k = 1 / Math.max(.15, Math.sin(z)); for (const [u, w] of [[-1, 0], [0, -1], [1, 0], [0, 1]]) { S.push(voute(a + u * t * k, z + w * t, .02)); T.push(f, f, f * .98); } J.push(o, o + 1, o + 2, o, o + 2, o + 3); }, hors = (a, z) => Math.cos(z) * N[1] + Math.sin(z) * N[0] * Math.cos(a - LUNE) < Math.cos(R + .03);
  for (let i = 0; i < 330; i++) { const a = r() * TAU, z = Math.acos(r() * .97 + .03), g = r() ** 7; if (hors(a, z)) etoile(a, z, .0016 + .0052 * g, .32 + .68 * Math.min(1, 2.4 * g + .5 * r())); } for (let i = 0; i < 6; i++) etoile(LUNE - 1.05 + .06 * r(), 1.02 + .09 * r(), .003, .9);
  const cm = ciel(), lm = lune(), e = maille(S, null, J, M({vertexColors: true})); e.geometry.setAttribute("color", new THREE.Float32BufferAttribute(T, 3)); return [maille(P, U, treillis(nu, nv), M({map: cm})), maille(L, W, treillis(72, 20), M({map: lm})), e];
}

// ------------------------------------------------------------------ les places : 36 contre le mur, 23 devant
const PLACES = []; { const pose = (n, r, a0, a1) => { for (let i = 0; i < n; i++) PLACES.push([a0 + (a1 - a0) * (i + .5) / n, r]); }; pose(18, 4.18, PORTE + .23, LUNE - .2); pose(18, 4.18, LUNE + .2, PORTE + TAU - .23); pose(11, 3.2, PORTE + .3, LUNE - .24); pose(12, 3.2, LUNE + .24, PORTE + TAU - .3); }
/** Un profil [[v, y]…] tiré sur la largeur 2 w, aux arêtes adoucies : dossiers et assises, à peu de frais. */
function tire(t, m, P, w, c) {
  const n = P.length, q = t.de(m), N = P.map((_, i) => { const a = P[(i + n - 1) % n], b = P[(i + 1) % n], l = Math.hypot(b[0] - a[0], b[1] - a[1]); return [(b[1] - a[1]) / l, (a[0] - b[0]) / l]; }), A = P.map(([v, y], i) => [-w, w].map(x => t.som(q, x, y, v, 0, N[i][1], N[i][0], x + v, y, c)));
  for (let i = 0; i < n; i++) { const [a, b] = A[i], [d, e] = A[(i + 1) % n]; q.I.push(a, e, b, a, d, e); } for (const s of [-1, 1]) { const o = P.map(([v, y]) => t.som(q, s * w, y, v, s, 0, 0, v, y, c)); for (let i = 1; i + 1 < n; i++) s > 0 ? q.I.push(o[0], o[i + 1], o[i]) : q.I.push(o[0], o[i], o[i + 1]); }
}
const DOS = [[.24, .36], [.13, .72], [.05, .99], [.01, 1.01], [-.03, .97], [.06, .36]], ASSISE = [[.14, .28], [.62, .3], [.67, .35], [.66, .42], [.6, .46], [.16, .42]], HOUSSE = [[.165, .66], [.085, .95], [.04, 1.03], [-.01, 1.04], [-.05, .99], [-.02, .8], [.0, .66]];
/** Un fauteuil, le dos en v = 0, tourné vers v : socle noir, assise et dossier rouges, haut du dossier habillé de crème, un peu couché. */
function fauteuil(t, l) { const w = l / 2; t.boite("uni", -w + .04, 0, .14, l - .08, .3, .38, NOIR, "bh"); tire(t, "velours", DOS, w - .02, teinte(ROUGE)); tire(t, "tissu", HOUSSE, w - .012, teinte(CREME)); tire(t, "velours", ASSISE, w - .012, teinte(ROUGE)); }

export default l => {
  const M = new Marche(), a = salle(XG, XD, 0, VF, 0, HA, {lueur: 1.7}), s = salle(CX - RM, CX + RM, CV - RM, CV + RM, 0, YD + HD, {lueur: .5}), L = [s, a], [ex, ev] = [Math.cos(PORTE), Math.sin(PORTE)];
  jour(a, [0, 1.3, .1], [1.5, 0, 0], [0, 1.2, 0], [0, 0, 1], .8, 3, 2); jour(a, [5.6, 1.7, VA], [1.3, 0, 0], [0, .6, 0], [0, 0, 1], .8, 2, 1);
  const spots = [[0, 1.2], [-1.6, 3.4], [.5, 3.5], [2.9, 3.2], [5.2, 3.2], [7, 3.3], [-1.7, 5.4], [7, 5.4]]; for (const [x, v] of spots) a.lampes.push({p: [x, HA - .15, v], f: 1.6, veille: true});
  // la clarté qui tombe de la Lune projetée, et les petits feux de sol
  s.lampes.push({p: [CX + 1.7 * Math.cos(LUNE), YD + 2.1, CV + 1.7 * Math.sin(LUNE)], f: 2.6, veille: true}, {p: [CX - 1.2 * Math.cos(LUNE), YD + 1.7, CV - 1.2 * Math.sin(LUNE)], f: 1.2, veille: true});
  // où l'on marche : l'avancée, l'accueil autour du tambour, le passage de la porte, le centre de la salle et l'allée d'en face
  M.zone(-PX + .3, .3, PX - .3, 3.4, 0); { const T = []; for (let i = 0; i <= 14; i++) { const q = Math.asin((CV - VF) / RE), an = -Math.PI + q + (Math.PI - 2 * q) * i / 14; T.push(pol(an, RE)); } M.forme([[[XG, VP], [PX, VP], [PX, VA], [XD, VA], [XD, VF], ...T.slice().reverse(), [XG, VF]]], 0); }
  const allee = (an, r0, r1, w) => { const [c, q] = [Math.cos(an), Math.sin(an)], g = (r, k) => [CX + r * c - k * q, CV + r * q + k * c]; M.forme([[g(r0, -w), g(r1, -w), g(r1, w), g(r0, w)]], 0, .3); }; allee(PORTE, 1.4, RE + 1, .64); allee(LUNE, 1.4, 3.6, .62); M.forme([Array.from({length: 24}, (_, i) => pol(i / 24 * TAU, 2.52))], 0, .28);
  M.bloc(CX, CV, .42, .42, 0, 0, 1.2); M.bloc(5.7, VA + 1.0, 1.35, .35, 0, 0, 1.1); M.bloc(-2.42, 4.9, .3, 1, 0, 0, .8);
  const objets = () => { const o = projection(); o.forEach((m, i) => { m.castShadow = false; m.renderOrder = i; m.name = ["coupole", "lune", "etoiles"][i]; }); d.toiles = o; return o; };
  const d = {M, L, top: YD + HD, vues: ["b"], sonde: () => [0, -1.2], boite: {x0: XG, x1: XD, v0: 0, v1: CV + RM}, debuts: [[0, 1.4, 0]], objets, quitte() { for (const m of d.toiles || []) { m.material.map?.dispose(); m.material.dispose(); } }};
  return lieuDe(l, Object.assign(d, {
    mots: [[CX - 5, CX + 5, CV - 5, CV + 5, YD, 7, "La coupole", "Le film est projeté au-dessus des têtes. La grande Lune reprend une photo de la salle ; ses cratères et les étoiles sont dessinés au hasard, ce n'est pas une carte du ciel."],
      [CX - .6, CX + .6, CV - .6, CV + .6, 0, 1.6, "Le projecteur", "Il est supposé ici, au centre de la salle : il n'apparaît pas sur la photo."],
      [CX - RM, CX + RM, CV - RM, CV + RM, .05, 1.1, "Les fauteuils", "59 places, en cercle, tournées vers le centre. Les fauteuils rouges et crème viennent de la photo ; leur plan exact est supposé."],
      [CX - 4.7, CX + 4.7, CV - 4.7, CV + 4.7, 0, YD, "La salle ronde", "Son centre et son rayon sont tirés de l'arrondi du bâtiment, visible du dehors. Intérieur simplifié."],
      [XG, XD, 0, VF, 0, HA, "L'accueil", "Il est entièrement supposé : aucune photo ne le montre. Seuls les murs du bâtiment et la hauteur du toit sont mesurés."]],
    dessine(t, vitres) {
      // ================ la salle : moquette, mur de panneaux sombres, anneau noir
      t.piece = s; nappe(t, "moquette", (u, k) => { const [x, v] = pol(u * TAU, RM * k); return [x, 0, v]; }, 40, 5, 0x55565c, HAUT, true); const a0 = PORTE + DEMI, a1 = PORTE + TAU - DEMI, vers = p => [CX - p[0], 0, CV - p[2]];
      nappe(t, "tissu", (u, k) => { const [x, v] = pol(a0 + (a1 - a0) * u, RM); return [x, YD * k, v]; }, 60, 3, 0x5b5c69, vers); nappe(t, "tissu", (u, k) => { const [x, v] = pol(PORTE - DEMI + 2 * DEMI * u, RM); return [x, 1.98 + (YD - 1.98) * k, v]; }, 4, 1, 0x5b5c69, vers);
      for (let i = 1; i < 26; i++) { const [x, v] = pol(a0 + (a1 - a0) * i / 26, RM - .004); t.barre("uni", [x, 0, v], [x, YD, v], .014, 0x24252b); }
      const anneau = (r0, y0, r1, y1, n) => nappe(t, "uni", (u, k) => { const [x, v] = pol(u * TAU, r0 + (r1 - r0) * k); return [x, y0 + (y1 - y0) * k, v]; }, 72, 1, NOIR, n); anneau(RM, YD - .06, RD - .06, YD - .06, BAS); anneau(RD - .06, YD - .06, RD - .06, YD + .07, vers); anneau(RD - .06, YD + .07, RD + .01, YD + .07, HAUT);
      PLACES.forEach(([an, r], i) => { const [x, v] = pol(an, r); t.dans(x, 0, v, an + Math.PI / 2); fauteuil(t, r > 4 ? .515 : .5); t.fin(); });
      // au centre, le projecteur ; en face, un petit panneau clair et une veilleuse, comme sur la photo
      t.tour("laque", CX, 0, CV, [[.4, 0], [.4, .72], [.36, .78], [.22, .8], [.22, .92], [0, .92]], 0x23252b, 24); t.tour("metal", CX, .92, CV, [[.13, 0], [.13, .06], [.1, .09]], 0x6d7178, 20); t.tour("laque", CX, .98, CV, [[.1, .03], [.08, .08], [.04, .11], [0, .12]], 0x3a4a66, 18); t.tour("veille", CX, .55, CV, [[.402, 0], [.402, .012]], 0x35506a, 24);
      for (const [k, w, h, y, c, m] of [[.5, .3, .34, 1.2, 0x0c0d10, "uni"], [-.36, .3, .25, 1.28, 0xd6d8d6, "laque"]]) { const an = LUNE + k, [x, v] = pol(an, RM); t.dans(x, 0, v, an + Math.PI / 2); t.boite(m, -w / 2, y, 0, w, h, .05, c, "f"); if (k > 0) t.pan("veille", [-.03, y + .14, .052], [.06, 0, 0], [0, .06, 0], [0, 0, 1], 0xf4f6ff); t.fin(); }
      for (const an of [PORTE - .2, PORTE + .2, LUNE - .17, LUNE + .17]) { const [x, v] = pol(an, 2.62); t.boite("veille", x - .025, .03, v - .025, .05, .03, .05, 0x8a5a2a, "b"); }
      { t.dans(...(([x, v]) => [x, 0, v])(pol(LUNE, RM)), LUNE + Math.PI / 2); t.boite("laque", -.55, 0, .02, 1.1, .92, .42, 0x23252b, "bf"); t.boite("laque", -.6, .92, 0, 1.2, .03, .5, 0x3a3c44, "f"); t.boite("laque", -.3, .95, .2, .6, .34, .03, NOIR, "b"); t.pan("veille", [-.27, .98, .232], [.54, 0, 0], [0, .28, 0], [0, 0, 1], 0x1c2b44); t.fin(); }

      // ================ la porte entre les deux : deux battants ouverts, un cadre
      { const [x, v] = pol(PORTE, RM), w = RM * Math.sin(DEMI) + .01; t.dans(x, 0, v, PORTE + Math.PI / 2); t.piece = a; const e = RE - RM + .06; for (const k of [-1, 1]) { t.boite("laque", k > 0 ? w - .05 : -w, 0, -e, .05, 1.98, e + .04, NOIR, "b"); } t.boite("laque", -w, 1.93, -e, 2 * w, .06, e + .04, NOIR, ""); t.pan("moquette", [-w, .003, -e], [2 * w, 0, 0], [0, 0, e + .02], HAUT, 0x3a3b40); for (const k of [-1, 1]) { t.dans(k * (w - .05), 0, -e, k * 1.35); t.boite("laque", k > 0 ? -.6 : 0, .01, -.04, .6, 1.91, .04, NUIT, ""); t.boite("metal", k > 0 ? -.52 : .49, .9, -.06, .03, .3, .02, 0xb9bcc0, ""); t.fin(); } t.fin(); }

      // ================ l'accueil
      t.piece = a; const mur = (x0, v0, x1, v1, nx, nv, y0 = 0, y1 = HA, c = BLANC) => t.pan("enduit", [x0, y0, v0], [x1 - x0, 0, v1 - v0], [0, y1 - y0, 0], [nx, 0, nv], c, 1);
      const dehors = (x, v) => Math.hypot(x - CX, v - CV) > RE; for (const [y, n, m, c] of [[0, HAUT, "lino", 0x8d8f94], [HA, BAS, "enduit", 0xf0eee9]]) { t.pan(m, [-PX, y, 0], [2 * PX, 0, 0], [0, 0, VA], n, c, 1); t.pan(m, [-PX, y, VA], [XD + PX, 0, 0], [0, 0, VP - VA], n, c, 1); nappe(t, m, (u, k) => { const x = XG + (XD - XG) * u, q = RE ** 2 - (x - CX) ** 2, fin = q > 0 ? Math.min(VF, CV - Math.sqrt(q)) : VF; return [x, y, VP + (fin - VP) * k]; }, 44, 4, c, n, true); }
      mur(-PX, 0, -PX, VP, 1, 0); mur(PX, 0, PX, VA, -1, 0); mur(XG, VP, -PX, VP, 0, 1); mur(XG, VP, XG, VF, 1, 0); mur(XD, VA, XD, VF, -1, 0); mur(XG, VF, CX - Math.sqrt(RE ** 2 - (CV - VF) ** 2) + .05, VF, 0, -1); mur(CX + Math.sqrt(RE ** 2 - (CV - VF) ** 2) - .05, VF, XD, VF, 0, -1);
      // le mur du front, à droite, avec sa fenêtre en bandeau
      mur(PX, VA, 4.3, VA, 0, 1); mur(6.9, VA, XD, VA, 0, 1); mur(4.3, VA, 6.9, VA, 0, 1, 0, 1.1); mur(4.3, VA, 6.9, VA, 0, 1, 2.3, HA); (vitres.b ||= []).push([[4.3, 1.1, VA - .1], [2.6, 0, 0], [0, 1.2, 0], [0, 0, 1]], [[-PX, 0, 0], [2 * PX, 0, 0], [0, HA, 0], [0, 0, 1]]); for (const x of [4.3, 5.58, 6.86]) t.boite("metal", x, 1.1, VA - .1, .04, 1.2, .08, 0x4a4e54, "bh"); for (const y of [1.1, 2.26]) t.boite("metal", 4.3, y, VA - .1, 2.6, .04, .1, 0x4a4e54, "");
      for (const x of [-PX, -.92, -.02, .88, PX - .05]) t.boite("metal", x, 0, .01, .05, HA, .06, 0x4a4e54, "bh"); for (const y of [0, 2.15, HA - .05]) t.boite("metal", -PX, y, .01, 2 * PX, .05, .06, 0x4a4e54, ""); for (const x of [-.12, .1]) t.boite("metal", x, .95, .07, .025, .35, .03, 0xc4c7ca, "");
      // le tambour de la salle, bleu nuit, semé de quelques points clairs
      const q0 = Math.asin((CV - VF) / RE), t0 = -Math.PI + q0 - .02, t1 = -q0 + .02, ext = p => [p[0] - CX, 0, p[2] - CV], bande = (x, y, y0, y1) => nappe(t, "enduit", (u, k) => { const [X, V] = pol(x + (y - x) * u, RE); return [X, y0 + (y1 - y0) * k, V]; }, Math.max(3, Math.ceil((y - x) * 14)), 4, NUIT, ext); bande(t0, PORTE - DEMI, 0, HA); bande(PORTE + DEMI, t1, 0, HA); bande(PORTE - DEMI, PORTE + DEMI, 1.96, HA);
      const r = hasard(7); for (let i = 0; i < 70; i++) { const an = t0 + (t1 - t0) * r(), y = .5 + 2 * r(), [x, v] = pol(an, RE + .006), e = .005 + .011 * r() ** 4; if (Math.abs(an - PORTE) < DEMI + .06) continue; t.dans(x, y, v, an - Math.PI / 2); t.tri("veille", [[-e, 0, 0], [0, -e, 0], [e, 0, 0], [-e, 0, 0], [e, 0, 0], [0, e, 0]], 0xb9c4dc, Array(6).fill([0, 0, 1])); t.fin(); }
      // un comptoir, une banquette, trois disques de planètes imaginées
      t.boite("bois", 4.45, 0, VA + .75, 2.5, 1, .5, BOIS, "b"); t.boite("laque", 4.4, 1, VA + .7, 2.6, .04, .62, 0xf1efe9, ""); t.boite("laque", 5.9, 1.04, VA + .85, .4, .28, .03, NOIR, ""); t.boite("tissu", XG + .06, .24, 3.95, .52, .2, 1.9, ROUGE, ""); t.boite("uni", XG + .1, 0, 4.05, .42, .24, 1.7, NOIR, "bh");
      [[0xc98a4a, .34], [0x6f93b8, .26], [0xb9573a, .3]].forEach(([c, k], i) => { t.dans(XD, 1.5, 2.6 + i * 1.15, Math.PI / 2); nappe(t, "laque", (u, w) => [k * w * Math.cos(u * TAU), k * w * Math.sin(u * TAU), .02 + .05 * (1 - w * w)], 28, 4, (u, w, p) => { const e = .75 + .25 * Math.sin(p[1] * (30 + 9 * i) + 2 * Math.sin(p[0] * 7)), z = new THREE.Color(c); return [z.r * e, z.g * e, z.b * e]; }, [0, 0, 1]); t.fin(); });
      for (const [x, v] of spots) { t.tour("metal", x, HA - .02, v, [[.08, 0], [.08, .02]], 0xc9ccd0, 16); nappe(t, "veille", (u, k) => [x + .065 * k * Math.cos(u * TAU), HA - .018, v + .065 * k * Math.sin(u * TAU)], 16, 1, 0xfff0d6, BAS, true); }
    }}));
};
