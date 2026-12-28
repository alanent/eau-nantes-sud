// Institut d'études avancées et Maison des sciences de l'homme Ange-Guépin : la bibliothèque Julien-Gracq, au-dessus de la Loire.
// Repère : origine sur la façade nord, x vers l'ouest, v vers la Loire, y depuis le sol de la bibliothèque (11,4 m NGF, premier étage supposé).
// Mesuré : l'emprise en coin du corps central (BD TOPO), ses deux longues façades qui s'écartent de 9,3°, le toit bas à 16,4 m côté Loire (LiDAR).
// Vu sur les photos : moquette cramoisie, plafond rouge percé de trous ronds, poteaux de béton à plinthe rouge, longue façade vitrée, terrasse, bureau vitré,
//   boîtes d'archives, rayonnages gris perpendiculaires au fleuve. En remettant les photos en perspective : plafond à 2,9 m, poteaux tous les 7,7 m,
//   montants tous les 0,88 m, et la cloison du bureau fait avec la façade le même angle que les deux murs mesurés : la bibliothèque est donc bien dans ce corps.
// Supposé : l'étage, la place exacte des rayonnages, le mur du fond et ses portes, le mobilier hors photo. Le hall et l'escalier ne sont pas montrés.
import * as THREE from "three";
import {Marche, Tas, matiere} from "../moteur.js";
import {MEUBLES} from "../meubles.js";
import {texture} from "../textures.js";
import {force, hasard, jour, lieuDe, pris, salle} from "./outils.js";

const X0 = -39, X1 = 3, VF = 6.5, H = 2.9, HAUT = [0, 1, 0], BAS = [0, -1, 0], AV = [0, 0, -1], FO = [0, 0, 1];
const PENTE = -.1637, V = x => 11.79 + (5.15 - x) * -PENTE, ANGLE = Math.atan(PENTE), LG = (X1 - X0) / Math.cos(ANGLE);      // la façade vitrée côté Loire, en retrait de 2 m sur le mur mesuré
const MOQ = 0xb3142f, PLAF = 0xc83c25, BET = 0xd2ccc3, PLINTHE = 0xd2341f, ALU = 0xc6cad0, ALU2 = 0x84888f, BLANC = 0xeeedeb, RAY = 0x7d7781, NOIR = 0x1f2023, KRAFT = 0xc9a67c, BORD = 0x9d1022;
const COL = [-34.4, -26.7, -19, -11.3, -3.6], VC = 12.62;                      // les poteaux : une file droite, une file le long du verre
const BX0 = -14.7, BX1 = -7.9, BV0 = 7.6, BV1 = 11.35;                         // le bureau vitré
const RANGS = Array.from({length: 8}, (_, i) => -38.25 + 1.925 * i), VR = 9.1; // les rayonnages, tournés vers le fleuve
const TABLES = [[-9.5, .58], [-7.2, .58]];                                    // tables le long du verre : abscisse, distance au verre

/** Une matière propre au lieu : un dessin répété tous les m mètres. */
function propre(nom, cote, m, rugueux, dessin) { const q = matiere(nom); if (q.userData.fait) return; q.userData.fait = true; const c = document.createElement("canvas"); c.width = c.height = cote; dessin(c.getContext("2d"), cote / m); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.repeat.setScalar(1 / m); q.map = t; q.roughness = rugueux; }
/** Le plafond : des trous ronds de trois tailles, semés sans jamais se toucher. */
function trous(g, k) { const r = hasard(173), T = []; k *= .56; g.fillStyle = "#fff"; g.fillRect(0, 0, k, k); for (const [n, d] of [[70, .021], [110, .0145], [420, .0075]]) for (let i = 0, e = 0; i < n && e < 6000; e++) { const x = r(), y = r(); if (T.some(([a, b, c]) => { const u = Math.abs(a - x), w = Math.abs(b - y); return Math.hypot(Math.min(u, 1 - u), Math.min(w, 1 - w)) < c + d + .011; })) continue; T.push([x, y, d]); i++; } g.fillStyle = "#4b1d1c"; for (const [x, y, d] of T) for (const a of [-1, 0, 1]) for (const b of [-1, 0, 1]) { g.beginPath(); g.arc((x + a) * k, (y + b) * k, d * k * .8, 0, 7); g.fill(); } }
/** La moquette : un poil ras, uni, sans damier. */
function poil(g, k) { const n = Math.round(k * .8), d = g.createImageData(n, n), r = hasard(29); for (let i = 0; i < n * n; i++) { const c = 205 + 50 * r(); d.data.set([c, c, c, 255], 4 * i); } g.putImageData(d, 0, 0); }

// Les vitres sont rangées à part : une matière plus claire que le voile, qui ne fait pas d'ombre.
let G; const glace = t => { G.T = t.T; G.piece = t.piece; return G; };
function verrerie() { const {g, l} = G.maille(), m0 = matiere("voile"), m = m0.clone(); m.map = texture("uni"); m.roughness = .05; m.opacity = .2; m.onBeforeCompile = m0.onBeforeCompile; m.customProgramCacheKey = m0.customProgramCacheKey; for (const o of l) o.material = m; return g; }

// ------------------------------------------------------------------ mobilier
/** Chaise de lecture : coque de bois sombre, pieds chromés. Le visage est tourné vers +v. */
function chaise(t, x, v, a, c = 0x3a2b28) { t.dans(x, 0, v, a); t.coussin("laque", 0, .44, .02, .42, .03, .42, .015, c); t.coussin("laque", 0, .56, -.2, .4, .3, .03, .015, c); t.boite("laque", -.09, .45, -.2, .18, .14, .02, c, ""); for (const s of [-1, 1]) { t.tube("metal", [[s * .2, 0, .24], [s * .17, .43, .17]], .011, ALU, 5); t.tube("metal", [[s * .2, 0, -.26], [s * .17, .43, -.15]], .011, ALU, 5); } t.fin(); }
/** Chaise grise garnie, bras noirs : celle du premier plan. */
function chaiseGrise(t, x, v, a) { const c = 0x8a8388; t.dans(x, 0, v, a); t.coussin("tissu", 0, .43, .04, .47, .07, .46, .035, c, .012); t.coussin("tissu", 0, .55, -.21, .44, .4, .045, .022, c); for (const s of [-1, 1]) { t.tube("metal", [[s * .23, 0, .27], [s * .2, .43, .2]], .013, 0x5a5c60, 6); t.tube("metal", [[s * .23, 0, -.3], [s * .2, .45, -.18], [s * .2, .72, -.22]], .013, 0x5a5c60, 6); t.boite("laque", s * .235 - .015, .52, -.24, .03, .17, .06, NOIR, ""); } t.fin(); }
function table(t, x, v, a, l = 1.6, p = .8) { t.dans(x, 0, v, a); t.boite("laque", -l / 2, .715, -p / 2, l, .028, p, 0xb9b8b9, ""); t.boite("metal", -l / 2 + .04, .67, -p / 2 + .04, l - .08, .045, p - .08, ALU2, "h"); for (const i of [-1, 1]) for (const j of [-1, 1]) t.cylindre("metal", i * (l / 2 - .06), 0, j * (p / 2 - .06), .026, .7, 0xc2c4c8, 10, false); t.fin(); }
/** Un dos de livre et sa tranche : quatre faces, assez pour une rangée. */
const livre = (t, x, y, l, h, p, z, n, c) => { const v = z - n * p; t.pan("uni", [x, y, z], [l, 0, 0], [0, h, 0], [0, 0, n], c); t.pan("uni", [x, y + h, Math.min(v, z)], [l, 0, 0], [0, 0, p], HAUT, 0xcfc6b4); for (const s of [0, 1]) t.pan("uni", [x + s * l, y, Math.min(v, z)], [0, 0, p], [0, h, 0], [2 * s - 1, 0, 0], s ? force(c, .8) : 0xb9b0a0); };
const DOS = [0x6a3b2c, 0x8a6a48, 0xd9cfbc, 0xa8937a, 0x3a4a5a, 0x2c3436, 0xcfc6b6, 0x7a2d2c, 0x9c7a50, 0x55604c, 0xb79f7c, 0x4a3a34, 0x5a4334, 0x7d5a3c];
/** Un rang double de rayonnages gris ; repère courant : la longueur le long de x, n travées d'un mètre. */
function rayonnage(t, r, n, sautes) {
  const h = 2.25, p = .27, Y = [.09, .43, .78, 1.13, 1.48, 1.83]; t.boite("laque", 0, .09, -.012, n, h - .09, .024, 0x4b464f, "b");
  for (let i = 0; i <= n; i++) t.boite("laque", i - .016, 0, -p, .032, h, 2 * p, RAY, "b"); t.boite("laque", -.016, h - .03, -p, n + .032, .03, 2 * p, RAY, "");
  for (const y of Y) for (const s of [-1, 1]) { t.pan("laque", [0, y, s < 0 ? -p : .012], [n, 0, 0], [0, 0, p - .012], HAUT, 0x8d8892); t.pan("laque", [0, y - .025, s * p], [n, 0, 0], [0, .03, 0], [0, 0, s], 0xaaa5ae); t.pan("laque", [0, y - .025, s < 0 ? -p : .012], [n, 0, 0], [0, 0, p - .012], BAS, 0x6a6570); }
  for (let i = 0; i < n; i++) for (const s of [-1, 1]) { if (sautes.includes(i)) continue; for (const y of Y) { let x = .03, f = .3 + .62 * r(), serie = 0, c = pris(r, DOS), hh = .2 + .06 * r(); if (r() < .06) continue; while (x < f) { if (serie-- <= 0) { c = pris(r, DOS); hh = .19 + .09 * r(); serie = r() < .22 ? 5 + r() * 4 | 0 : 0; } const l = serie > 0 ? .034 : .014 + .03 * r(); livre(t, i + (s > 0 ? x : 1 - x - l), y + .005, l, hh + .012 * r(), .17, s * (p - .03), s, force(c, .8 + .35 * r())); x += l + .002; } } }
}
/** Un rayonnage de boîtes d'archives, vu de face : repère courant, tourné vers +v. */
function archives(t, r, l) {
  const Y = [.08, .43, .78, 1.13, 1.48, 1.83], n = Math.round(l / 1.2), w = l / n; for (let i = 0; i <= n; i++) t.boite("metal", i * w - .015, 0, -.36, .03, 2.2, .36, 0x55555b, "b"); t.pan("uni", [0, 0, -.35], [l, 0, 0], [0, 2.2, 0], FO, 0x2a2426); t.pan("metal", [0, 0, -.35], [l, 0, 0], [0, 2.2, 0], AV, 0x8f8b90);
  for (const y of [...Y, 2.18]) t.boite("metal", 0, y - .025, -.36, l, .025, .36, 0x5d5d63, "");
  for (let i = 0; i < n; i++) for (const [q, y] of [...Y, 2.18].entries()) { if (q === 6 && r() < .45) continue; let x = i * w + .03; const bleu = r() < .4; while (x < (i + 1) * w - .12) { const b = q === 6 ? .3 + .1 * r() : .094 + .008 * r(), h = q === 6 ? .16 + .08 * r() : .3, c = force(r() < .08 ? 0xe2ddd2 : KRAFT, .86 + .2 * r()); if (x + b > (i + 1) * w - .02 || r() < .04) { x += b; continue; } t.boite("carton", x, y, -.33, b - .005, h, .3 + .02 * r(), c, "bf"); const z = -.33 + .3225; if (q < 6) { t.pan("uni", [x + b * .3, y + .05, z], [b * .35, 0, 0], [0, .03, 0], FO, 0x3a2e24); if (bleu) t.pan("uni", [x + .004, y + .11, z], [b - .014, 0, 0], [0, .04, 0], FO, r() < .8 ? 0x4fb6c4 : 0xe9e6de); } x += b; } }
}
/** L'étagère rouge du premier plan, chargée de piles de livres couchés. */
function rouge(t, r) { for (const y of [.12, .52, .92]) { t.boite("laque", 0, y, 0, .95, .03, .42, BORD, ""); let x = .06; while (x < .75) { const w = .2 + .05 * r(), k = y > .9 ? 9 : 7; let h = y + .03; for (let i = 0; i < k; i++) { const e = .018 + .03 * r(); if (h + e > y + .38 && y < .9) break; t.boite("uni", x + .02 * r(), h, .06 + .05 * r(), w - .03 * r(), e, .3 - .05 * r(), force(pris(r, [0xe2dac8, 0xc9b592, 0xd8cdb8, 0xa9835c, 0x8d2f2e, 0x35506a, 0xe9e4d8]), .9 + .15 * r()), "b"); h += e; } x += w + .05; } } for (const x of [-.03, .95]) t.boite("laque", x, 0, 0, .03, 1.1, .42, BORD, "b"); }

// ------------------------------------------------------------------ la salle
function enveloppe(t, vitres) {
  // sol, plafond : le même quadrilatère en coin, découpé en bandes
  const N = 28; for (let i = 0; i < N; i++) { const a = X0 + (X1 - X0) * i / N, b = X0 + (X1 - X0) * (i + 1) / N; for (let j = 0; j < 7; j++) { const p = (x, k) => VF + (V(x) + .02 - VF) * k / 7; for (const [nom, y, n, c] of [["iea_sol", 0, HAUT, MOQ], ["iea_plafond", H, BAS, PLAF]]) { const A = [a, y, p(a, j)], B = [b, y, p(b, j)], C = [b, y, p(b, j + 1)], D = [a, y, p(a, j + 1)]; t.tri(nom, [A, B, C, A, C, D], c, Array(6).fill(n)); } } }
  // le mur du fond et les deux bouts, enduits de gris clair
  t.pan("enduit", [X0, 0, VF], [X1 - X0, 0, 0], [0, H, 0], FO, 0xd9d6d4, 1.2); for (const [x, n] of [[X0, 1], [X1, -1]]) t.pan("enduit", [x, 0, VF], [0, 0, V(x) - VF], [0, H, 0], [n, 0, 0], BLANC, 1.2); t.boite("uni", X0, 0, VF, X1 - X0, .08, .012, PLINTHE, "bf"); for (const [x, l] of [[X0, .012], [X1 - .012, .012]]) t.boite("uni", x, 0, VF, l, .08, V(x) - VF, PLINTHE, "b");
  for (const x of [-20.4, -5.2]) porte(t, x, x < -10 ? 1.5 : .93);
  // le joint de sol, métallique, qui traverse la moquette au droit du poteau
  for (const x of [COL[2] - .5, COL[3] - .28]) t.boite("metal", x, 0, VF, .035, .003, V(x) - VF, 0xb9b3b0, "b");
}
function porte(t, x, l) { t.boite("laque", x - l / 2 - .06, 0, VF, l + .12, 2.16, .02, 0x9b9a9d, "bf"); const n = l > 1 ? 2 : 1; for (let i = 0; i < n; i++) { const a = x - l / 2 + i * l / n + .004, b = l / n - .008; t.boite("laque", a, .01, VF + .02, b, 2.08, .012, 0xe4e2e0, "bf"); t.boite("metal", a + (i ? .05 : b - .17), 1.0, VF + .06, .12, .02, .02, ALU, ""); t.boite("metal", a + (i ? .05 : b - .07), .95, VF + .032, .02, .12, .03, ALU, ""); } }
function poteaux(t, M) {
  for (const x of COL) for (const [v, c] of [[VC, .42], [V(x) - .32, .4]]) { if (v === VC && x < -23) { /* pris dans un rayonnage, il en remplace une travée */ } t.dans(x, 0, v, v === VC ? 0 : ANGLE); t.boite("beton", -c / 2, 0, -c / 2, c, H, c, BET, "bh"); for (const y of [1.02, 2.02]) for (const s of [-1, 1]) { t.boite("uni", -c / 2 - .001, y, s > 0 ? c / 2 : -c / 2 - .001, c + .002, .006, .001, 0x8b867e, "bh"); t.boite("uni", s > 0 ? c / 2 : -c / 2 - .001, y, -c / 2, .001, .006, c, 0x8b867e, "bh"); } t.boite("laque", -c / 2 - .012, 0, -c / 2 - .012, c + .024, .085, c + .024, PLINTHE, "b"); t.fin(); M?.bloc(x, v, c / 2, c / 2, 0, 0, H); }
}
/** La façade : montants profonds d'aluminium, traverse haute, porte-fenêtre sombre, puis la terrasse, son parapet et l'auvent de verre. */
function facade(t, vitres) {
  t.dans(X0, 0, V(X0), ANGLE); const n = Math.round(LG / .875), w = LG / n; for (let i = 0; i <= n; i++) { t.boite("metal", i * w - .028, .1, -.06, .056, H - .1, .2, ALU, "bh"); t.boite("laque", i * w - .03, .1, -.075, .06, H - .1, .016, 0x7c8087, "bh"); }
  t.boite("laque", 0, 0, -.09, LG, .1, .24, 0xc9ccd0, "b"); t.boite("metal", 0, 2.24, -.05, LG, .05, .1, 0x5c5f65, ""); t.boite("metal", 0, H - .07, -.07, LG, .07, .2, 0x4a4c51, "h");
  for (const i of [3, 27, 40]) { t.boite("laque", i * w + .03, .1, -.03, .07, 2.14, .07, 0x3b3d42, "b"); t.boite("laque", (i + 1) * w - .1, .1, -.03, .07, 2.14, .07, 0x3b3d42, "b"); t.boite("laque", i * w + .1, .1, -.03, w - .2, .09, .07, 0x3b3d42, "b"); t.boite("laque", i * w + .1, 2.15, -.03, w - .2, .09, .07, 0x3b3d42, ""); t.boite("metal", (i + 1) * w - .09, 1.02, -.085, .03, .03, .06, ALU, ""); t.boite("metal", (i + 1) * w - .2, 1.02, -.1, .14, .025, .02, ALU, ""); }
  for (let i = 0; i < n; i++) glace(t).pan("voile", [i * w, .1, .06], [w, 0, 0], [0, H - .1, 0], AV, 0xe6eef0);
  // la terrasse : lames de bois, parapet de béton, lisses de métal
  t.pan("planches", [0, -.03, .14], [LG, 0, 0], [0, 0, 1.6], HAUT, 0x8f8175, 2); t.boite("beton", 0, -.03, 1.5, LG, .67, .2, 0xb9b4a9, "b"); for (const y of [.8, .98]) t.boite("metal", 0, y, 1.58, LG, .035, .035, 0x70757a, ""); for (let i = 0; i * 1.75 < LG; i++) { t.boite("metal", i * 1.75 + .4, .3, 1.47, .012, .7, .11, 0x70757a, ""); t.boite("metal", i * 1.75 + .36, .3, 1.485, .1, .14, .015, 0x5c6166, ""); }
  t.pan("beton", [0, H + .02, -.02], [LG, 0, 0], [0, 0, .6], BAS, 0x9f9a92, 2); t.pan("beton", [0, H + .02, .58], [LG, 0, 0], [0, .5, 0], FO, 0x9f9a92, 2); for (let i = 0; i * 1.75 < LG; i++) { const x = i * 1.75 + .02; t.barre("metal", [x, 2.72, .15], [x, 3.02, 1.72], .05, 0x8b9096, .09); const k = Math.min(1.71, LG - x - .02); if (k > .2) { t.tri("iea_auvent", [[x + .03, 2.77, .2], [x + k, 2.77, .2], [x + k, 3.06, 1.7], [x + .03, 2.77, .2], [x + k, 3.06, 1.7], [x + .03, 3.06, 1.7]], 0xc4efe8, Array(6).fill([0, -.98, .19])); } } t.boite("metal", 0, 3.0, 1.69, LG, .1, .04, 0x8b9096, "");
  t.fin();
  // la ville derrière : un long écran le long de la Loire, un autre au bout de la terrasse
  const c = Math.cos(ANGLE), s = Math.sin(ANGLE), P = (a, d) => [X0 + a * c - d * s, V(X0) + a * s + d * c], A = P(-1, 1.95), B = P(LG + .4, 1.95), D = P(LG, 0); (vitres.h ||= []).push([[A[0], -3, A[1]], [B[0] - A[0], 0, B[1] - A[1]], [0, 8.5, 0], [s, 0, -c]]); vitres.h.push([[D[0] + .12, -3, D[1] - .1], [B[0] - D[0] - .1, 0, B[1] - D[1] + .1], [0, 8.5, 0], [-c, 0, -s]]); const E = P(0, 0), F = P(0, 1.95); t.pan("beton", [E[0], -.1, E[1]], [F[0] - E[0], 0, F[1] - E[1]], [0, 4, 0], [c, 0, s], 0xb9b4a9, 1);
}
function plafond(t, S) {
  for (let x = X0 + 2.2; x < X1; x += 3.85) for (const d of [1.75, 5.2]) { const v = V(x) - d; if (x > BX0 - .5 && x < BX1 + .5 && v < BV1 + .3) continue; t.tour("laque", x, H - .012, v, [[.075, .001], [.115, 0], [.12, .012]], 0xf6f4f0, 22); t.tour("veille", x, H - .011, v, [[0, 0], [.076, .001]], 0xfff1dc, 18); S.lampes.push({p: [x, H - .15, v], f: .95, veille: true}); }
  for (let x = X0 + 4.1; x < X1; x += 3.85) { const v = V(x) - 2.5; for (const [a, b] of [[.24, .19], [.15, .1], [.06, 0]]) t.tour("laque", x, H - .02, v, b ? [[b, .001], [a - .012, 0], [a, .02]] : [[0, 0], [a, .02]], 0xb8301f, 22); for (const q of [.17, .08]) t.tour("uni", x, H - .006, v, [[q - .02, 0], [q + .02, .0005]], 0x2a0d0b, 22); }
  for (const x of [-19.9, -5.1]) { t.boite("laque", x, H - .1, V(x) - 3.2, .3, .1, .05, 0xf1efec, "h"); t.boite("veille", x + .02, H - .09, V(x) - 3.205, .26, .07, .002, 0xbfe6c8, "bh"); }
}
/** Le petit bureau vitré : profils blancs, porte au bout, deux postes de travail. */
function bureau(t) {
  const c = 0xe9e8ea; t.pan("enduit", [BX0, 0, BV0], [BX1 - BX0, 0, 0], [0, H, 0], FO, 0x7f7a7e, 1); t.pan("enduit", [BX1, 0, BV0], [0, 0, BV1 - BV0], [0, H, 0], [-1, 0, 0], 0x8f8a8e, 1); t.pan("enduit", [BX0 + .12, 0, BV0], [0, 0, BV1 - BV0], [0, H, 0], [1, 0, 0], 0x8f8a8e, 1); t.boite("enduit", BX0, 0, BV0 - .1, .12, H, BV1 - BV0 + .16, 0xd2cfd0, "bhd"); t.pan("enduit", [BX1 + .1, 0, BV0 - .1], [0, 0, BV1 - BV0 + .1], [0, H, 0], [1, 0, 0], 0xd9d6d4, 1); t.pan("enduit", [BX0, 0, BV0 - .1], [BX1 + .1 - BX0, 0, 0], [0, H, 0], AV, 0xd9d6d4, 1); t.pan("enduit", [BX0 + .12, 0, BV1 + .06], [.2, 0, 0], [0, H, 0], FO, 0xbab6ba); t.pan("enduit", [BX0 + .32, 0, BV1 - .04], [0, 0, .1], [0, H, 0], [1, 0, 0], 0xbab6ba);
  const M = [BX0 + .32, BX0 + 1.4, BX0 + 2.75, BX0 + 4.1, BX0 + 5.45, BX1 + .04]; for (const x of M) t.boite("laque", x - .03, 0, BV1 - .04, .06, H, .08, c, "bh"); for (const [y, h] of [[0, .07], [2.12, .07], [H - .06, .06]]) t.boite("laque", M[0], y, BV1 - .035, M[5] - M[0], h, .07, c, "h".repeat(y > 2.5)); glace(t).pan("voile", [M[0], .06, BV1], [M[5] - M[0], 0, 0], [0, H - .1, 0], FO, 0xb5b0b8);
  t.boite("laque", M[0] + .03, .07, BV1 - .03, .07, 2.06, .075, c, "b"); t.boite("laque", M[1] - .1, .07, BV1 - .03, .07, 2.06, .075, c, "b"); t.boite("laque", M[0] + .1, .07, BV1 - .03, .9, .1, .075, c, "b"); t.boite("laque", M[0] + .1, 2.03, BV1 - .03, .9, .1, .075, c, ""); t.boite("metal", M[1] - .2, 1.03, BV1 + .08, .14, .02, .02, 0xd6d6d8, ""); t.boite("metal", M[1] - .08, .98, BV1 + .045, .03, .16, .012, 0xd6d6d8, "f"); t.boite("uni", M[0] + .4, 1.55, BV1 + .008, .2, .07, .003, 0xf4f3f0, "f");
  for (const x of [-12.1, -9.7]) { t.dans(x, 0, BV0 + 1.9); MEUBLES.bureau(t, {l: 1.8, p: .75, c: 0xd6d5d6, chaise: false}, hasard(9)); t.fin(); t.dans(x + .3, 0, BV0 + 1.3); MEUBLES.siege(t, {c: 0x2f3034}); t.fin(); } t.boite("laque", -10.85, .0, BV1 - .75, .2, .42, .45, 0x1b1c1f, "b"); t.boite("laque", -8.95, .72, BV0 + 2.2, .4, .28, .06, 0x1b1c1f, "b"); for (const [x, c] of [[-11.6, 0xe8e6e2], [-10.3, 0x2a2b2f], [-12.6, 0xd8d060]]) t.tube("laque", [[x, .7, BV1 - .7], [x + .1, .3, BV1 - .5], [x + .02, .02, BV1 - .4], [x + .5, .015, BV1 - .3]], .006, c, 4); t.boite("laque", BX0 + .6, 0, BV0 + .02, .9, 1.9, .4, 0xc9c5c6, "b");
}
function mobilier(t, M) {
  const r = hasard(1730);
  RANGS.forEach((x, i) => { const n = Math.floor(V(x) - 1.45 - VR), v0 = V(x) - 1.45 - n, saute = COL.includes(COL.find(c => Math.abs(c - x) < .1)) ? [Math.floor(VC - v0)] : []; t.dans(x, 0, v0, Math.PI / 2); rayonnage(t, r, n, saute); t.fin(); M?.bloc(x, v0 + n / 2, n / 2, .28, Math.PI / 2, 0, 2.2); if (i % 3 === 1) for (let k = 0; k < 3; k++) t.boite("carton", x - .2 + .03 * k, 2.25, v0 + n - .5 - .42 * k, .34, .16 + .1 * r(), .34, 0xeceae6, "b"); });
  for (const [x, l, v] of [[BX1 + .1, 3.7, BV1 - .02], [-3.1, 4.2, BV1 - .1], [BX1 + .1, 8.6, 9.1]]) { t.dans(x, 0, v); archives(t, r, l); t.fin(); M?.bloc(x + l / 2, v - .18, l / 2, .19, 0, 0, 2.2); }
  for (const [x, d] of TABLES) { const v = V(x) - d; table(t, x, v, ANGLE); M?.bloc(x, v, .82, .42, ANGLE, 0, .75); for (const s of [-.42, .4]) { chaise(t, x + s + .05, v - .5 + s * PENTE, ANGLE + .1 * s); M?.bloc(x + s, v - .5, .2, .2, 0, 0, .9); } }
  chaiseGrise(t, -15.7, V(-15.7) - .7, 2.45); M?.bloc(-15.7, V(-15.7) - .7, .24, .24, 0, 0, .9);
  t.dans(BX0 - .02, 0, 10.2, Math.PI / 2); rouge(t, r); t.fin(); M?.bloc(BX0 - .24, 10.65, .23, .5, 0, 0, 1.4);
  // un cadre de couleurs au-dessus de l'étagère rouge
  t.boite("laque", BX0 - .015, 1.45, 10.2, .015, .52, .4, 0xe9e8e6, "d"); for (let i = 0; i < 40; i++) { const y = 1.5 + .38 * r(), v = 10.24 + .28 * r(); t.boite("uni", BX0 - .017 - i * 2e-5, y, v, .001, .04, .04, pris(r, [0xb04a5a, 0x6a5a8a, 0x4a7a9a, 0xd8a0a0, 0xe4e0dc]), "d"); }
  // la grande table de lecture, imaginée entre les rayonnages et le bureau
  for (const v of [8.7, 10.3]) { table(t, -19.3, v, 0, 2, .95); M?.bloc(-19.3, v, 1, .48, 0, 0, .75); for (const s of [-.5, .5]) for (const k of [-1, 1]) { chaise(t, -19.3 + s, v + k * .66, k > 0 ? Math.PI : 0); M?.bloc(-19.3 + s, v + k * .66, .18, .18, 0, 0, .9); } }
  // au bout de la salle : une chaise, un extincteur
  for (const [x, v] of [[2.5, 11.5], [-7.2, 7]]) { chaise(t, x, v, x > 0 ? Math.PI / 2 : 0); M?.bloc(x, v, .22, .22, 0, 0, .9); } t.dans(X1, 0, 11.3, Math.PI / 2); MEUBLES.extincteur(t); t.fin();
}

export default l => {
  propre("iea_plafond", 1024, .56, .9, trous); propre("iea_sol", 256, .8, 1, poil); const au = matiere("iea_auvent"); au.transparent = true; au.opacity = .82; au.side = THREE.DoubleSide; au.roughness = .2;
  G = new Tas(); const M = new Marche(), S = salle(X0, X1, VF, V(X0), 0, H, {lueur: 1.6}), L = [S], ca = Math.cos(ANGLE), sa = Math.sin(ANGLE);
  for (let i = 0; i < 9; i++) { const a = LG * (i + .5) / 9, x = X0 + a * ca, v = V(X0) + a * sa - .1; jour(S, [x, 1.5, v], [LG / 18 * ca, 0, LG / 18 * sa], [0, 1.35, 0], [sa, 0, -ca], .8, 3, 2); }
  for (const x of [-12, -9.6]) S.lampes.push({p: [x, H - .3, 9.4], f: .8, veille: true});
  M.forme([[[X0, VF], [X1, VF], [X1, V(X1) - .1], [X0, V(X0) - .1]]], 0); M.bloc((BX0 + BX1) / 2, (BV0 + BV1) / 2, (BX1 - BX0) / 2 + .08, (BV1 - BV0) / 2 + .08, 0, 0, H); let fait = false;
  return lieuDe(l, {M, L, top: 4.5, rayon: 90, vues: ["h"], sonde: () => [-14, V(-14) + 4], porte: {x: 0, w: 2, h: 2.4, v: 0}, boite: {x0: X0, x1: X1 + .5, v0: VF, v1: 21}, debuts: [[-18.4, 13.6, 0]], regards: [[1, .06]], objets: () => [verrerie()],
    mots: [[X0, X1 + 1, V(X1), 25, .3, 5, "La Loire et la terrasse", "La façade est toute en verre, derrière une terrasse à parapet de béton et un auvent vitré. La vue est celle de la maquette, depuis cet étage."],
      [X0, X1, VF, 21, H - .3, H + .2, "Le plafond rouge", "Il est percé de trous ronds de trois tailles, comme une pluie de points. Ici le motif est redessiné, pas copié."],
      [BX0 - .1, BX1 + .2, BV0 - .2, BV1 + .2, 0, H, "Le bureau vitré", "On travaille à vue, derrière une cloison vitrée. L'intérieur est simplifié et on n'y entre pas."],
      [BX1, X1, VF, 12, 0, 2.6, "Les boîtes d'archives", "Des rangées de boîtes de carton, vues sur une photo. Leur nombre et la longueur des rayons sont estimés."],
      [X0, -23.5, VF, 20, 0, 2.6, "La bibliothèque Julien-Gracq", "Elle porte le nom de l'écrivain de la Loire. Ses rayonnages regardent le fleuve ; leur nombre et leur place dans la salle sont supposés."],
      [X0, X1, VF - .3, VF + .4, 0, H, "Le mur du fond", "Supposé, avec ses portes. On arrive directement dans la bibliothèque : aucune photo ne montre l'entrée, l'escalier ni les bureaux de l'institut."],
      [X0, X1, VF, 20, -.1, .3, "La moquette rouge", "Sol cramoisi et plafond rouge se répondent d'un bout à l'autre. Le bâtiment date de 2009 ; cette version est simplifiée d'après trois photos."]],
    dessine(t, vitres) { t.piece = S; enveloppe(t, vitres); poteaux(t, fait ? null : M); facade(t, vitres); plafond(t, fait ? {lampes: []} : S); bureau(t); mobilier(t, fait ? null : M); fait = true; }});
};
