// Une rame de tramway Adtranz Incentro, arrêtée au quai ouest de Commerce (lignes 2 et 3), telle que la montrent quatre photos de 2012, avant la rénovation des rames.
// Repère : origine au milieu de la rame, x vers le quai, v vers l'avant (le sud-est), y depuis le plancher (6,92 m NGF). L'avant et l'arrière sont le même bout, retourné.
// Mesuré (LiDAR, OpenStreetMap) : l'axe de la voie, le bord et la hauteur du quai. Connu : 36,4 m de long, 2,40 m de large, cinq caisses, plancher bas d'un bout à l'autre.
// Vu sur photo : parois jaune pâle, plafond et rampe de lumière, soufflets, arceaux, sièges bleus, vitres de séparation, caissons au-dessus des portes, cloison du conducteur.
// Supposé : la longueur de chaque caisse, la place exacte des portes et des baies, le nombre de sièges, l'intérieur de la cabine. Aucune affiche ni aucun texte n'est repris.
// Cette rame n'existe que dans la visite : dehors, les tramways continuent de circuler à l'heure, sans elle.
import * as THREE from "three";
import {Marche, matiere} from "../moteur.js";
import {PLI, hasard, jour, lieuDe, mur, nappe, salle} from "./outils.js";

const {PI, abs, cos, hypot, max, min, sin} = Math, TO = 2 * PI, HA = [0, 1, 0], BA = [0, -1, 0], AV = [0, 0, 1], FO = [0, 0, -1];
const W = 1.10, YS = 2.05, PL = 2.235, XT = .22;                                       // demi-largeur, haut des parois, plafond, demi-largeur de la rampe de lumière
const Z1 = 2.15, Z2 = 2.95, Z3 = 9.95, Z4 = 10.75, Z5 = 16, Z6 = 18.15;                // bouts : caisse du milieu, soufflet, caisse suspendue, soufflet, caisse de bout, nez
const HP = .83, TP = 1.97, RP = .27;                                                   // le passage : demi-largeur, hauteur, arrondi
const JAUNE = 0xefe6ac, JAUNE2 = 0xf5eec0, OMBRE = 0xb5ae78, PLAF = 0xc3bab0, PLAF2 = 0xaaa29a, ACIER = 0xc6c7c6, NOIR = 0x141619, ALU = 0x868b91, ANTHR = 0x353c48, COQUE = 0x9c9ea8, VERT = 0x35b02c, SOL = 0x6a7a84;
const LA = "laque", ME = "metal", UN = "uni", TISSU = "incentro_tissu", BAIE = [.82, 1.93], HPORTE = 1.92;
// le long d'une moitié de rame : baies [début, fin] ; portes [milieu, largeur] ; paires de sièges dos à dos [milieu, places de chaque côté] ; sièges seuls [dossier, sens]
const BAIES_M = [[.08, 1.5]], BAIES_S = [[4.62, 6.4], [6.55, 8.32]], BAIES_B = [[10.98, 12.6], [12.75, 14.42]], PORTES_S = [[3.72, 1.3], [9.18, 1.3]], PORTES_B = [[15.2, .92]];
const PLACES = [[.25, .655], [.665, 1.07]], VITRES = [4.45, 8.45];

/** Le tissu bleu semé de petits traits turquoise. */
function tissu() {
  const m = matiere(TISSU); if (m.userData.fait) return; const n = 256, r = hasard(76), d = new Uint8Array(4 * n * n), v = new Float32Array(n * n), s = new Float32Array(n * n);
  const trace = (T, nb, l, e) => { for (let i = 0; i < nb; i++) { let x = r() * n, y = r() * n, a = r() * TO; const c = (r() - .5) * .34; for (let k = 0; k < l; k++) { for (let u = -4; u <= 4; u++) for (let w = -4; w <= 4; w++) { const q = hypot(u, w); if (q < e + 1) { const o = ((y + w | 0) + n) % n * n + ((x + u | 0) + n) % n; T[o] = max(T[o], min(1, e + 1 - q)); } } x += cos(a) * 1.6; y += sin(a) * 1.6; a += c * (.5 + r()); x = (x + n) % n; y = (y + n) % n; } } };
  trace(s, 60, 16, 3); trace(v, 105, 14, 1.9);
  for (let i = 0; i < n * n; i++) { const g = .9 + .16 * r(), a = [26, 62, 142], b = [16, 28, 80], c = [70, 168, 160]; for (let k = 0; k < 3; k++) d[4 * i + k] = min(255, (a[k] + (b[k] - a[k]) * s[i] * .8 + (c[k] - a[k]) * v[i]) * g); d[4 * i + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.repeat.setScalar(1 / .21); t.needsUpdate = true; m.map = t; m.roughness = 1; m.userData.fait = true;
}

/** Rectangle à coins ronds : n points par quart. */
export const arrondi = (a, b, y0, y1, r, n = 4) => { const L = []; for (const [cx, cy, d] of [[b - r, y1 - r, 0], [a + r, y1 - r, 1], [a + r, y0 + r, 2], [b - r, y0 + r, 3]]) for (let i = 0; i <= n; i++) { const w = (d + i / n) * PI / 2; L.push([cx + r * cos(w), cy + r * sin(w)]); } L.push(L[0]); return L; };
/** Le joint noir d'une vitre, coins ronds, posé sur la paroi (repère du mur). */
export function joint(t, a, b, y0, y1, v = .006, e = .05, r = .09, c = NOIR) {
  const D = arrondi(a - .03, b + .03, y0 - .03, y1 + .03, r + .02), I = arrondi(a - .03 + e, b + .03 - e, y0 - .03 + e, y1 + .03 - e, r), n = D.length - 1, P = (L, i, d) => [...L[i], d], m = [(a + b) / 2, (y0 + y1) / 2];
  nappe(t, LA, (s, k) => P(k < .5 ? D : I, Math.round(s * n), v), n, 1, c, AV, true); nappe(t, LA, (s, k) => P(I, Math.round(s * n), v - .06 * k), n, 1, c, p => [m[0] - p[0], m[1] - p[1], 0]); nappe(t, LA, (s, k) => P(D, Math.round(s * n), v * k - .001), n, 1, c, p => [p[0] - m[0], p[1] - m[1], 0]);
}
/** Une plaque aux coins ronds, bord compris, tournée vers +v. */
export function plaque(t, nom, a, b, y0, y1, v, c, r = .03, p = .01) { const L = arrondi(a, b, y0, y1, r, 3), n = L.length - 1, m = [(a + b) / 2, (y0 + y1) / 2]; nappe(t, nom, (s, k) => { const q = L[Math.round(s * n)]; return [m[0] + (q[0] - m[0]) * k, m[1] + (q[1] - m[1]) * k, v + p]; }, n, 1, c, AV, true); nappe(t, nom, (s, k) => [...L[Math.round(s * n)], v + p * k], n, 1, c, q => [q[0] - m[0], q[1] - m[1], 0]); }
/** Un tube d'acier qui passe par des points, avec des coudes arrondis de rayon r. */
export function acier(t, P, e = .0165, r = .07, n = 8) {
  const L = [P[0]]; for (let i = 1; i + 1 < P.length; i++) { const [a, b, c] = [P[i - 1], P[i], P[i + 1]], la = hypot(...a.map((x, k) => x - b[k])), lc = hypot(...c.map((x, k) => x - b[k])), q = min(r, la * .48, lc * .48), A = b.map((x, k) => x + (a[k] - x) * q / la), C = b.map((x, k) => x + (c[k] - x) * q / lc); for (let j = 0; j <= 4; j++) { const s = j / 4; L.push(A.map((x, k) => x * (1 - s) ** 2 + 2 * b[k] * s * (1 - s) + C[k] * s * s)); } }
  L.push(P[P.length - 1]); t.tube(ME, L, e, ACIER, n);
}
export const rosace = (t, x, z) => t.tour(ME, x, 0, z, [[.042, 0], [.042, .012], [.02, .022]], ACIER, 12);

/** Une place assise : dossier en z = 0, on regarde vers +z ; de x = a à b. Coque sombre, tissu, dos gris clair, poignée ajourée en haut. */
const PROFIL = [[.46, .39], [.47, .43], [.43, .455], [.25, .438], [.115, .445], [.06, .50], [.025, .66], [-.02, .84], [-.045, .95]], long = PROFIL.length - 1;
const profil = k => { const q = min(long - 1e-6, k * long), i = q | 0, f = q - i; return [PROFIL[i][0] + (PROFIL[i + 1][0] - PROFIL[i][0]) * f, PROFIL[i][1] + (PROFIL[i + 1][1] - PROFIL[i][1]) * f]; };
function place(t, a, b) {
  const m = (a + b) / 2, l = b - a; nappe(t, TISSU, (s, k) => { const [z, y] = profil(k), u = 1 - abs(2 * s - 1) ** 5; return [a + .018 + (l - .036) * s, y + (k < .5 ? .012 * u : 0), z + (k < .5 ? 0 : .016 * u)]; }, 6, 12, 0xffffff, [0, .7, .7]);
  for (const s of [-1, 1]) { const x = s < 0 ? a : b; nappe(t, LA, (u, k) => { const [z, y] = profil(u), h = u < .5; return [k < .34 ? x - s * .02 : x, y + (k > .8 ? (h ? -.09 : -.02) : k > .2 ? .004 : -.002), z + (k > .8 ? (h ? -.02 : -.055) : 0)]; }, 8, 3, ANTHR, [s, .4, .4]); }
  nappe(t, LA, (s, k) => { const [z, y] = profil(.5 + .5 * k); return [a + l * s, y - .012, z - .055]; }, 1, 4, COQUE, FO); nappe(t, LA, (s, k) => { const L = arrondi(.06, l - .06, .53, .84, .05, 2), i = Math.round(s * (L.length - 1)), [x, y] = L[i], q = (y - .5) / .45, z = .06 - .105 * q - .062; return [a + x + (k - .5) * .012 * Math.sign(x - l / 2), y + (k - .5) * .012 * Math.sign(y - .68), z - .003]; }, 12, 1, 0x7f818c, FO, true);
  t.pan(LA, [a, .385, 0], [l, 0, 0], [0, 0, .45], BA, COQUE); t.tube(LA, [[a + .018, .90, -.05], [a + .018, .99, -.073], [a + .026, 1.03, -.082], [a + .05, 1.06, -.088], [a + .09, 1.072, -.09], [m - .07, 1.066, -.09], [m + .07, 1.066, -.09], [b - .09, 1.072, -.09], [b - .05, 1.06, -.088], [b - .026, 1.03, -.082], [b - .018, .99, -.073], [b - .018, .90, -.05]], .021, ANTHR, 7); t.barre(LA, [a + .02, .95, -.055], [b - .02, .95, -.055], .035, ANTHR, .04);
}
/** Un rang de quatre places autour du couloir, sur son socle ; sens : 1 on regarde vers l'avant. */
function rang(t, z, sens, places) { t.dans(0, 0, z, sens > 0 ? 0 : PI); for (const c of [-1, 1]) { for (const [a, b] of places) place(t, c > 0 ? a : -b, c > 0 ? b : -a); const a = places[0][0] + .03, l = 1.08 - a; t.boite(LA, c > 0 ? a : -a - l, 0, -.10, l, .385, .44, 0x7c7a86, "bh"); t.boite(LA, c > 0 ? a - .01 : -a - .006, .06, .0, .016, .24, .26, 0x5f5d68, "b"); } t.fin(); }
/** Deux rangs dos à dos, avec l'arceau d'acier qui les coiffe du côté du couloir. */
function dosados(t, z0, places) { for (const s of [-1, 1]) rang(t, z0 + s * .17, s, places); for (const c of [-1, 1]) { const x = c * (places[0][0] + .012); for (const s of [-1, 1]) t.cylindre(LA, x, .80, z0 + s * .115, .026, .25, NOIR, 9); acier(t, [[x, 1.0, z0 - .115], [x, 1.29, z0 - .115], [x, 1.29, z0 + .115], [x, 1.0, z0 + .115]], .021, .10); } }

/** Une porte, vue du dedans, dans le repère du mur : vantaux gris, deux vitres chacun. */
function porte(t, m, l, vit) {
  const a = m - l / 2, nb = l > 1 ? 2 : 1, w = l / nb; t.pan(LA, [a, 0, -.05], [l, 0, 0], [0, 0, .05], HA, 0x55585c); t.pan(LA, [a, HPORTE, -.05], [l, 0, 0], [0, 0, .05], BA, 0x2a2c2f); for (const d of [-1, 1]) t.pan(LA, [m + d * l / 2, 0, -.05], [0, 0, .05], [0, HPORTE, 0], [-d, 0, 0], OMBRE);
  for (let i = 0; i < nb; i++) { const x = a + i * w, g = x + .075, d = x + w - .075, V = [[.13, .74], [.84, HPORTE - .1]]; mur(t, LA, x, x + w, 0, HPORTE, -.045, 1, V.map(([p, q]) => ({s: (g + d) / 2, w: d - g, y0: p, y1: q, f: 0})), ALU, 1); for (const [p, q] of V) { t.dans(0, 0, -.045, 0); joint(t, g + .025, d - .025, p + .025, q - .025, .004, .022, .025); t.fin(); vit(g, d, p, q, -.095); } for (const [p, q] of [[x + .01, .02], [x + w - .03, .02]]) t.boite(LA, p, 0, -.045, q, HPORTE, .014, 0x6d7278, "bhf"); }
  if (nb > 1) t.boite(UN, m - .014, 0, -.045, .028, HPORTE, .018, NOIR, "bhf");
}
/** Le caisson au-dessus d'une porte : une face galbée, un plan réduit à des traits, une veilleuse. */
function caisson(t, m, l) {
  const a = m - l / 2 - .1, L = l + .2, Q = [[.0, 1.925], [.17, 1.925], [.24, 1.94], [.285, 1.975], [.35, 2.06], [.42, 2.15], [.50, 2.205]], P = k => { const q = min(5.999, k * 6), i = q | 0, f = q - i; return [Q[i][0] + (Q[i + 1][0] - Q[i][0]) * f, Q[i][1] + (Q[i + 1][1] - Q[i][1]) * f]; }; nappe(t, LA, (s, k) => { const [v, y] = P(k); return [a + L * s, y, v]; }, 3, 12, PLAF, [0, -.7, .7]);
  for (const s of [0, 1]) { const x = a + L * s; t.tri(LA, Q.slice(1).flatMap((q, i) => [[x, YS + .16, .0], [x, Q[i][1], Q[i][0]], [x, q[1], q[0]]]), PLAF2, Array(18).fill([s ? 1 : -1, 0, 0])); }
  const n = [0, -.79, .61], sur = (p, q, u, w, c, e) => { const f = k => { const y = 1.985 + (2.14 - 1.985) * k, v = .293 + (.412 - .293) * k; return [y + n[1] * e, v + n[2] * e]; }, A = f(u), B = f(w); t.pan(UN, [p, A[0], A[1]], [q - p, 0, 0], [0, B[0] - A[0], B[1] - A[1]], n, c); }, o = a + .14, w = L - .5; sur(o, o + w, 0, 1, 0xf2f1ea, .006); sur(o + w + .01, o + w + .1, 0, 1, 0x26443f, .006); sur(o + w + .14, o + w + .24, .1, .8, 0x7ccf5a, .006);
  [[0xd23a2c, .82, .62], [0x2f5fae, .6, .8], [0x3f9a48, .4, .5], [0xe09a2c, .24, .9]].forEach(([c, u, k]) => { sur(o + .05, o + w * k, u - .02, u + .02, c, .009); for (let i = 0; i < 9 * k; i++) sur(o + .08 + i * w / 11, o + .092 + i * w / 11, u + .035, u + .10, 0x55585c, .009); });
  t.tour(LA, m, 1.914, .10, [[.001, 0], [.03, .003], [.052, .012]], 0xe9e6dc, 14);
}

/** La hauteur du plafond à la distance x de l'axe : presque plat au bord, puis une vague qui monte vers le milieu. */
const voute = x => { const k = min(1, max(0, (1.0 - abs(x)) / .48)); return YS + .02 + .025 * (W - abs(x)) + .15 * k * k * (3 - 2 * k); };
/** Un côté de caisse, du plancher au plafond. s : 1 côté x > 0 ; z0, z1 : les bouts ; baies et portes en z. */
function paroi(t, s, z0, z1, baies, portes, vit) {
  t.dans(s * W, 0, 0, s > 0 ? PLI.d : PLI.g); const L = (a, b) => s > 0 ? [a, b] : [-b, -a], B = baies.map(([a, b]) => L(a, b)), P = portes.map(([z, l]) => [s * z, l]).sort((p, q) => p[0] - q[0]), [a, b] = L(z0, z1), v = (p, q, y, h, d) => vit(s, s > 0 ? p : -q, s > 0 ? q : -p, y, h, d);
  mur(t, LA, a, b, 0, YS + .05, 0, 1, [...B.map(([p, q]) => ({s: (p + q) / 2, w: q - p, y0: BAIE[0], y1: BAIE[1], f: 0})), ...P.map(([m, l]) => ({s: m, w: l, y0: 0, y1: HPORTE, f: 0}))], JAUNE, .6); for (const [p, q] of B) { joint(t, p, q, ...BAIE); v(p, q, ...BAIE, -.05); }
  for (const [m, l] of P) { porte(t, m, l, v); caisson(t, m, l); for (const d of [-1, 1]) { const x = m + d * (l / 2 + .055), g = x - .055; t.boite(LA, g, .3, 0, .11, HPORTE - .3, .03, JAUNE2, "bf"); t.boite(LA, g, 0, 0, .11, .3, .034, 0x6c6a78, "bf"); if (d * s > 0) { plaque(t, UN, x - .024, x + .024, .2, .62, .031, NOIR, .01, .008); for (let i = 0; i < 9; i++) t.boite(UN, x - .017, .235 + i * .04, .039, .034, .012, .004, 0x3c3e42, "bf"); } else { plaque(t, LA, x - .032, x + .032, 1.42, 1.80, .03, ALU, .012, .008); t.barre(LA, [x, 1.52, .055], [x + .012, 1.7, .065], .026, 0xc22a22); t.coussin(LA, x, 1.49, .058, .05, .05, .045, .02, 0xc22a22); } } }
  // la plinthe et la baguette claire sous les vitres
  let x = a; for (const [m, l] of [...P, [1e3, 0]]) { const f = min(b, m - l / 2 - .11); if (f > x) { t.boite(LA, x, 0, 0, f - x, .15, .012, 0x6c6a78, "bf"); t.boite(LA, x, .74, 0, f - x, .022, .012, JAUNE2, "f"); } x = m + l / 2 + .11; } t.fin();
}
/** Le plafond : deux joues galbées, deux rainures sombres, un panneau plat et la rampe de lumière grillagée. */
function plafond(t, z0, z1) {
  const l = z1 - z0, nz = max(1, Math.round(l / .9)); for (const s of [-1, 1]) { nappe(t, LA, (u, k) => { const x = W - (W - .56) * k; return [s * x, voute(x), z0 + l * u]; }, nz, 10, PLAF, [-s * .3, -1, 0]); const g = (a, b, y, c) => t.pan(LA, [s > 0 ? a : -b, y, z0], [b - a, 0, 0], [0, 0, l], BA, c, .9); g(.545, .565, PL - .006, NOIR); g(.505, .545, PL - .008, ALU); g(.49, .505, PL - .006, NOIR); g(XT, .49, PL, PLAF); }
  for (const s of [-1, 1]) nappe(t, LA, (u, k) => [s * (XT + .02 - .035 * k), PL - .055 * k, z0 + .05 + (l - .1) * u], nz, 1, 0xd6d0c4, [s, -.6, 0], true); t.pan("veille", [-XT + .015, PL - .044, z0 + .05], [2 * XT - .03, 0, 0], [0, 0, l - .1], BA, 0xf6d79a); const n = Math.round(l / .042); for (let i = 0; i <= n; i++) t.pan(LA, [-XT + .015, PL - .055, z0 + .05 + (l - .1) * i / n - .004], [2 * XT - .03, 0, 0], [0, 0, .009], BA, 0xf0e4c4); for (let i = -4; i <= 4; i++) t.pan(LA, [i * .042 - .003, PL - .0565, z0 + .05], [.006, 0, 0], [0, 0, l - .1], BA, 0xf0e4c4); for (const z of [z0 + .05, z1 - .05]) t.pan(LA, [-XT, PL - .055, z], [2 * XT, 0, 0], [0, .06, 0], z < (z0 + z1) / 2 ? FO : AV, 0xd6d0c4);
}
/** Le bord du passage à la hauteur y. */
const bord = y => y <= TP - RP ? HP : HP - RP + Math.sqrt(max(0, RP * RP - (y - TP + RP) ** 2)), HAUTS = [0, .4, .8, 1.2, 1.5, ...[0, .2, .4, .6, .8, 1].map(k => TP - RP + RP * sin(k * PI / 2))];
const TOUR = [...HAUTS.map(y => [-bord(y), y]), [-.2, TP], [.2, TP], ...[...HAUTS].reverse().map(y => [bord(y), y])];
/** Le bout d'une caisse : panneau jaune percé du passage, bandeau galbé, congés dans les angles. Tourné vers +v, à v = 0. */
function portique(t) {
  const n = HAUTS.length - 1; for (const s of [-1, 1]) { nappe(t, LA, (u, k) => { const y = HAUTS[Math.round(u * n)]; return [s * (W + (bord(y) - W) * k), y, 0]; }, n, 2, JAUNE, AV, true); nappe(t, LA, (u, k) => { const a = u * PI / 2, r = .11; return [s * (W - r + r * cos(a)), k * YS, r - r * sin(a) + .001]; }, 5, 4, JAUNE2, [-s, 0, 1]); t.boite(LA, s > 0 ? .87 : -W, 0, 0, W - .87, .15, .012, 0x6c6a78, "bf"); }
  t.pan(LA, [-W, TP, 0], [2 * W, 0, 0], [0, .06, 0], AV, JAUNE); const h = x => abs(x) < .56 ? PL : voute(x); nappe(t, LA, (s, k) => { const x = (W - .01) * (2 * s - 1); return [x, k < .5 ? 2.012 : h(x), .07]; }, 28, 1, PLAF, AV, true); t.pan(LA, [-W, 2.012, 0], [2 * W, 0, 0], [0, 0, .07], BA, PLAF2); t.tube(UN, Array.from({length: 29}, (_, i) => { const x = (W - .02) * (i / 14 - 1); return [x, h(x) - .004, .074]; }), .009, NOIR, 5); for (const s of [-1, 1]) t.boite(LA, s * .47 - .002, 2.03, .069, .004, .19, .003, OMBRE, "bf");
  t.tube(LA, TOUR.map(([x, y]) => [x * 1.012, y + (y > 1 ? .01 : 0), .008]), .02, ALU, 6);
}
/** Le soufflet entre deux caisses, de z = 0 à l : des plis sombres aux arêtes claires, qui gondolent un peu. */
function soufflet(t, l) {
  const n = TOUR.length - 1, N = 13, p = l / N, onde = (y, z) => .016 * sin(y * 4.2 + z * 9) * sin(y * PI / TP), P = (i, z, e) => { const [x, y] = TOUR[i], h = y > TP - .02; return [x + (h ? 0 : Math.sign(x) * (e - onde(y, z))) + 0, y + (y > TP - RP ? e : 0), z]; }, vers = q => [-q[0], q[1] > TP - RP ? -1.2 : 0, 0];
  for (let j = 0; j < N; j++) { const z = j * p, A = [[0, .008], [.2, .0], [.34, .0], [.42, .045], [.92, .045], [1, .008]]; for (let k = 0; k + 1 < A.length; k++) { const c = k === 1 ? 0x98a2aa : k === 3 ? 0x323c43 : 0x59646c; nappe(t, LA, (s, u) => { const i = Math.round(s * n), q = A[k + u]; return P(i, z + q[0] * p, q[1]); }, n, 1, c, vers, k === 1); } }
  t.pan("lino", [-HP - .05, .001, 0], [2 * HP + .1, 0, 0], [0, 0, l], HA, SOL, .9);
}
/** L'arc de métal au sol, à l'entrée d'un soufflet, et les deux coulisses. */
function seuil(t) { nappe(t, ME, (s, k) => { const a = (s - .5) * 2.1, r = .92 + .022 * k; return [r * sin(a), .005, r * cos(a) - .42]; }, 18, 1, 0xa7adb0, HA, true); for (const x of [-.05, .028]) t.pan(ME, [x, .006, .02], [.022, 0, 0], [0, 0, .46], HA, 0xa7adb0); }

/** Le valideur : un boîtier vert accroché à une barre verticale. */
function valideur(t, x, y, z, a = 0) { t.dans(x, y, z, a); t.coussin(LA, 0, 0, .075, .13, .33, .10, .022, VERT); t.pan(UN, [-.035, .20, .1265], [.07, 0, 0], [0, .018, 0], AV, 0x222629); t.boite(LA, -.032, .115, .124, .064, .05, .006, 0xe3e5e0, "f"); t.pan(UN, [-.022, .13, .1305], [.044, 0, 0], [0, .012, 0], AV, 0x222629); t.fin(); }
/** L'afficheur suspendu : boîtier noir, quelques points rouges sans lettre. */
function afficheur(t, l, y, z) { t.boite(LA, -l / 2, y, z, l, .125, .07, 0x0c0d0f, ""); for (const e of [0, .118]) t.boite(LA, -l / 2 - .004, y + e, z - .003, l + .008, .009, .076, ALU, ""); const r = hasard(5); for (let i = 0; i < 26; i++) t.pan("veille", [-l * .38 + (i % 13) * .028, y + .035 + .03 * (i / 13 | 0), z + .0715], [.008 + .012 * r(), 0, 0], [0, .012, 0], AV, 0xc81810); }
/** Les poignées de plastique blanc, sur la barre de plafond. */
function anneau(t, x, y, z) { t.boite(LA, x - .012, y - .05, z - .016, .024, .06, .032, 0xdedbd0, ""); const L = [[0, -.05], [.03, -.054], [.042, -.07], [.062, -.135], [.062, -.152], [.05, -.165], [-.05, -.165], [-.062, -.152], [-.062, -.135], [-.042, -.07], [-.03, -.054], [0, -.05]]; t.tube(LA, L.map(([a, b]) => [x, y + b, z + a]), .0095, 0xe6e3d8, 6); }
/** Le poteau à trois branches, au milieu d'une plateforme. */
function trefle(t, z) { t.cylindre(ME, 0, 0, z, .0175, 1.79, ACIER, 10, false); rosace(t, 0, z); t.cylindre(ME, 0, 1.755, z, .026, .05, ACIER, 10); for (const s of [-1, 1]) { acier(t, [[s * .012, .72, z], [s * .078, .72, z], [s * .078, 1.62, z], [s * .012, 1.62, z]], .0145, .06); for (const y of [.72, 1.62]) t.cylindre(ME, 0, y - .025, z, .024, .05, ACIER, 9); } }
/** La vitre entre une porte et les sièges : poteau courbé vers le plafond, deux traverses, un verre teinté et une affiche abstraite. d : côté des sièges. */
function ecran(t, s, z, d, g) {
  const x = s * .575; acier(t, [[x, 0, z], [x, 1.62, z], [s * .50, 1.92, z], [s * .50, PL, z]], .017, .22); rosace(t, x, z); for (const y of [.33, 1.60]) { t.barre(ME, [x, y, z], [s * W, y, z], .024, ACIER); t.boite(ME, x - .03, y - .035, z - .03, .06, .07, .06, 0xb4b6b6, ""); } const a = min(s * .61, s * 1.085), l = .475; t.pan("voile", [a, .345, z], [l, 0, 0], [0, 1.24, 0], [0, 0, -d], 0x4f9488); t.boite(ME, x - .025, .93, z - .02, .05, .06, .04, 0xb4b6b6, "");
  const r = hasard(g), F = [[0x1d7f7c, 0xe8a83a, 0xd9e6d8], [0xe89a2c, 0xf3e2a8, 0x3f8f6a], [0x2b6f8c, 0x8cc7b0, 0xe6b54a]][g % 3]; for (const n of [-1, 1]) { const v = z + n * .006, N = [0, 0, n]; t.pan(UN, [a + .06, .98, v], [l - .12, 0, 0], [0, .56, 0], N, F[0]); t.pan(UN, [a + .06, 1.40, v + n * .002], [l - .12, 0, 0], [0, .05, 0], N, F[1]); t.dans(a + l / 2, 1.2, v + n * .003, 0); nappe(t, UN, (u, k) => [.11 * k * cos(u * TO), .11 * k * sin(u * TO), 0], 14, 1, F[2], N, true); t.fin(); for (let i = 0; i < 3; i++) t.pan(UN, [a + .10, 1.03 - .02 * i, v + n * .003], [.12 + .12 * r(), 0, 0], [0, .008, 0], N, F[2]); }
}
/** Les arceaux de part et d'autre d'un passage, côté sièges (grand) et côté porte (petit). */
function arceaux(t, grand) { for (const s of [-1, 1]) { if (grand) { acier(t, [[s * (W - .01), 1.40, .20], [s * .72, 1.40, .20], [s * .66, 1.36, .17], [s * .66, .56, .17], [s * .80, .52, .24]], .021, .09); t.dans(s * W, 1.40, .20, s > 0 ? PLI.d : PLI.g); nappe(t, ME, (u, k) => [.045 * k * cos(u * TO), .045 * k * sin(u * TO), .012], 14, 1, ACIER, AV, true); nappe(t, ME, (u, k) => [.045 * cos(u * TO), .045 * sin(u * TO), .012 * k], 14, 1, ACIER, p => [p[0], p[1], 0]); t.fin(); } else for (const e of [0, .055]) acier(t, [[s * (HP + .03), 1.42, .02], [s * (HP - .09), 1.42, .07 + e], [s * (HP - .09), .62, .07 + e], [s * (HP + .03), .62, .02]], .0155, .07); } }

/** La caisse du milieu, sur son bogie : des sièges, pas de porte. Une moitié, vers +v. */
function milieu(t, vit) { for (const s of [-1, 1]) paroi(t, s, 0, Z1, BAIES_M, [], vit); dosados(t, 1.24, PLACES); t.dans(0, 0, Z1, PI); portique(t); arceaux(t, true); t.fin(); }
/** Une caisse suspendue : deux larges portes de chaque côté, quelques sièges entre les vitres. */
function suspendue(t, vit) {
  t.pan("lino", [-W, 0, Z2], [2 * W, 0, 0], [0, 0, Z3 - Z2], HA, SOL, .9); for (const s of [-1, 1]) paroi(t, s, Z2, Z3, BAIES_S, PORTES_S, vit); plafond(t, Z2, Z3); const un = [[.64, 1.07]]; rang(t, VITRES[0] + .17, 1, un); dosados(t, 6.47, un); rang(t, VITRES[1] - .17, -1, un); VITRES.forEach((z, i) => { for (const s of [-1, 1]) ecran(t, s, z, i ? -1 : 1, i * 2 + (s > 0 ? 1 : 0)); });
  for (const [z, d] of [[Z2, 1], [Z3, -1]]) { t.dans(0, 0, z, d > 0 ? 0 : PI); portique(t); arceaux(t, false); seuil(t); afficheur(t, .78, 1.87, .09); t.fin(); } for (const [z] of PORTES_S) trefle(t, z);
  // la main courante du plafond : deux lisses et un demi-cercle à chaque bout
  const r = .36, y = 1.86, L = []; for (let i = 0; i <= 10; i++) { const a = PI * i / 10; L.push([-r * cos(a), y - .085 * sin(a), PORTES_S[0][0] + .34 - .34 * sin(a)]); } const haut = L[10], F = L.map(([x, h, z]) => [-x, h, PORTES_S[1][0] + PORTES_S[0][0] - z]); t.tube(ME, [...L, ...F, L[0]], .0165, ACIER, 8); for (const s of [-1, 1]) for (const z of [haut[2] + .1, 5.6, 7.3, PORTES_S[1][0] - .44]) t.cylindre(ME, s * r, y, z, .012, PL - y, ACIER, 8, false); for (const s of [-1, 1]) for (const z of [4.75, 5.15, 5.95, 6.45, 6.95, 7.75, 8.15]) anneau(t, s * r, y, z); valideur(t, -.575, .98, VITRES[0], PI); valideur(t, .575, .98, VITRES[1], 0);
}
/** La caisse de bout : des sièges sur le bogie, une porte simple, la cloison du conducteur. */
function bout(t, vit) {
  t.pan("lino", [-W, 0, Z4], [2 * W, 0, 0], [0, 0, Z5 - Z4], HA, SOL, .9); for (const s of [-1, 1]) paroi(t, s, Z4, Z5, BAIES_B, PORTES_B, vit); plafond(t, Z4, Z5); dosados(t, 11.72, PLACES); dosados(t, 13.62, PLACES); t.dans(0, 0, Z4, 0); portique(t); arceaux(t, true); t.fin();
  for (const s of [-1, 1]) { acier(t, [[s * .36, PL, 11.5], [s * .36, 1.87, 11.5], [s * .36, 1.87, 14.55], [s * .36, PL, 14.55]], .0165, .08); for (const z of [11.8, 12.3, 12.8, 13.3, 14.0]) anneau(t, s * .36, 1.87, z); acier(t, [[s * .62, PL - .02, 14.95], [s * .62, 1.93, 15.1], [s * .47, 1.82, 15.65], [s * .47, 1.95, 15.9], [s * .47, PL, 15.9]], .0165, .07); }
}
/** La cloison du conducteur, vue de la salle : une grande vitre, un store à bandes, une porte vitrée noire. Tournée vers +v, donc x retourné. */
function cloison(t) {
  t.dans(0, 0, Z5, PI); mur(t, LA, -W, W, 0, YS, 0, 1, [{s: .335, w: 1.23, y0: .92, y1: 1.94, f: 0}, {s: -.64, w: .60, y0: .16, y1: 1.94, f: 0}], JAUNE, .6); joint(t, -.28, .95, .92, 1.94, .008, .035, .05); joint(t, -.94, -.34, .16, 1.94, .008, .035, .05); t.pan("voile", [-.28, .92, -.02], [1.23, 0, 0], [0, 1.02, 0], AV, 0x4a544e); t.pan("voile", [-.94, .16, -.02], [.6, 0, 0], [0, 1.78, 0], AV, 0x1e2426);
  nappe(t, LA, (s, k) => { const x = W * (2 * s - 1), h = abs(x) < .56 ? PL : voute(x); return [x, k < .5 ? YS - .02 : h, .03]; }, 24, 1, PLAF, AV, true); t.pan(LA, [-W, YS - .02, 0], [2 * W, 0, 0], [0, 0, .03], BA, PLAF2);
  t.boite(LA, -.25, .955, -.012, .56, .97, .01, 0x97a39a, "f"); for (let i = 0; i < 10; i++) t.boite(LA, -.19, 1.03 + i * .091, -.003, .44, .026, .004, 0xd9dfd6, "f"); t.boite(ME, .63, .93, -.02, .045, 1.0, .03, ACIER, "f"); plaque(t, UN, .69, .88, 1.36, 1.68, -.012, 0x2a9a48, .008, .006); for (let i = 0; i < 6; i++) for (const c of [0, 1]) t.pan(UN, [.705 + c * .088, 1.39 + i * .042, -.0045], [.07, 0, 0], [0, .014, 0], AV, i % 3 ? 0x9ed8a4 : 0xe3f0de);
  t.boite(UN, -.315, .16, .004, .012, 1.80, .006, NOIR, "f"); plaque(t, LA, -1.06, -.93, 1.0, 1.32, .008, 0x1a1c1f, .03, .035); for (const y of [1.08, 1.22]) { t.dans(-.995, y, .044, 0); nappe(t, ME, (u, k) => [.024 * k * cos(u * TO), .024 * k * sin(u * TO), .008 * (1 - k)], 12, 1, ACIER, AV); t.fin(); }
  for (const [a, b, c, d] of [[.32, .325, .14, .80], [.93, .935, .14, .80], [.32, .935, .80, .805]]) t.boite(LA, a, c, 0, b - a, d - c, .003, OMBRE, "bf"); t.dans(.42, .66, .004, 0); nappe(t, ME, (u, k) => [.02 * k * cos(u * TO), .02 * k * sin(u * TO), .004], 12, 1, ACIER, AV, true); t.fin(); t.dans(-.20, .81, .006, 0); nappe(t, UN, (u, k) => [(.034 + .018 * k) * cos(u * TO), (.034 + .018 * k) * sin(u * TO), 0], 18, 1, 0xc92a22, AV, true); nappe(t, UN, (u, k) => [.034 * k * cos(u * TO), .034 * k * sin(u * TO), 0], 14, 1, 0xf2ece0, AV, true); t.boite(UN, -.008, -.02, .001, .016, .034, .002, 0xc92a22, "f"); t.fin();
  acier(t, [[W - .02, 1.42, .30], [.98, 1.42, .30], [.98, .52, .30], [W - .02, .52, .30]], .0175, .08); valideur(t, .97, .95, .30, 0); t.fin(); t.dans(0, 0, Z5, PI); afficheur(t, .96, 1.935, .05); t.fin();
}
/** Le poste de conduite, supposé : pupitre, siège bleu, pare-brise, rétroviseurs. */
function cabine(t, vit) {
  const F = 0x2c3136, C = 0xcbc48e, H = 2.12; t.pan("lino", [-W, 0, Z5], [2 * W, 0, 0], [0, 0, Z6 - Z5], HA, F); t.pan(LA, [-W, H, Z5], [2 * W, 0, 0], [0, 0, Z6 - Z5], BA, 0x8d8a82); t.dans(0, 0, Z5 + .012, 0); mur(t, UN, -W, W, 0, H, 0, 1, [{s: -.335, w: 1.23, y0: .92, y1: 1.94, f: 0}, {s: .64, w: .60, y0: .16, y1: 1.94, f: 0}], 0x5a5c58, .8); t.fin();
  for (const s of [-1, 1]) { t.dans(s * W, 0, 0, s > 0 ? PLI.d : PLI.g); const [a, b] = s > 0 ? [Z5, Z6] : [-Z6, -Z5], m = s * (Z5 + 1.05), y0 = .85, y1 = 1.9; mur(t, LA, a, b, 0, H, 0, 1, [{s: m, w: 1.2, y0, y1, f: 0}], C, .8); joint(t, m - .6, m + .6, y0, y1); vit(s, s > 0 ? m - .6 : -m - .6, s > 0 ? m + .6 : -m + .6, y0, y1, -.05); t.fin(); }
  t.dans(0, 0, Z6, PI); mur(t, LA, -W, W, 0, H, 0, 1, [{s: 0, w: 1.96, y0: .86, y1: 2.0, f: 0}], C, .8); joint(t, -.98, .98, .86, 2.0, .008, .06, .14); t.fin(); vit(0, -.98, .98, .86, 2.0, -.05); t.pan(UN, [-.9, 1.74, Z6 - .12], [1.8, 0, 0], [0, .26, 0], FO, 0x4c4b52);
  nappe(t, UN, (s, k) => [-W + 2 * W * s, k < .3 ? .72 * k / .3 : .74 + .16 * (k - .3) / .7, Z6 - .72 + .70 * max(0, (k - .3) / .7) - .06 * sin(s * PI)], 10, 6, 0x59636d, [0, .7, -.7]); for (let i = 0; i < 12; i++) t.cylindre(LA, -.42 + (i % 6) * .1, .775 + .045 * (i / 6 | 0), Z6 - .62 + .2 * (i / 6 | 0), .017, .022, [0xb03228, 0x39a5a0, 0x2f62b8, 0xe4e4de][i % 4], 9);
  t.coussin("tissu", .10, .42, Z6 - 1.32, .48, .12, .48, .05, 0x2c4672); t.coussin("tissu", .10, .55, Z6 - 1.58, .46, .66, .11, .05, 0x2c4672); t.cylindre(ME, .10, 0, Z6 - 1.32, .05, .42, 0x4a4d50, 10, false); for (const s of [-1, 1]) { t.tube(UN, [[s * .80, 1.98, Z6 - .10], [s * .80, 1.6, Z6 - .10], [s * .78, 1.52, Z6 - .12]], .01, NOIR, 6); t.coussin(LA, s * .78, 1.22, Z6 - .13, .17, .3, .03, .03, NOIR); t.pan("miroir", [s * .78 - .07, 1.235, Z6 - .148], [.14, 0, 0], [0, .27, 0], FO, 0xb8c4c8); }
}

export default l => {
  tissu(); const M = new Marche(), L = [], bas = BAIE[0], haut = BAIE[1], centre = salle(-W, W, -Z1, Z1, 0, PL);
  const fen = (p, a, b, y0 = bas, y1 = haut, f = .8) => { for (const s of [-1, 1]) jour(p, [s * W, (y0 + y1) / 2, (a + b) / 2], [0, 0, (b - a) / 2 - .02], [0, (y1 - y0) / 2, 0], [-s, 0, 0], f, 2, 2); }, passe = (a, b, z, sg) => { for (const [p, q, n] of [[a, b, -sg], [b, a, sg]]) jour(p, [0, 1, sg * z], [HP, 0, 0], [0, .95, 0], [0, 0, n], 1, 2, 2, q); };
  L.push(centre); const ST = [1, -1].map(sg => { const Q = (a, b) => sg > 0 ? [a, b] : [-b, -a], S = (x, a, b, h) => salle(-x, x, ...Q(a, b), 0, h), p = {sg, s1: S(HP, Z1, Z2, TP), susp: S(W, Z2, Z3, PL), s2: S(HP, Z3, Z4, TP), bout: S(W, Z4, Z5, PL), cabine: S(W, Z5, Z6, 2.12)};
    for (const [a, b] of BAIES_M) fen(centre, ...Q(a, b)); for (const [a, b] of BAIES_S) fen(p.susp, ...Q(a, b)); for (const [a, b] of BAIES_B) fen(p.bout, ...Q(a, b)); for (const [m, w] of PORTES_S) fen(p.susp, ...Q(m - w / 2 + .1, m + w / 2 - .1), .15, 1.8); for (const [m, w] of PORTES_B) fen(p.bout, ...Q(m - w / 2 + .1, m + w / 2 - .1), .15, 1.8);
    fen(p.cabine, ...Q(Z5 + .5, Z5 + 1.6), .85, 1.9); jour(p.cabine, [0, 1.43, sg * Z6], [.95, 0, 0], [0, .55, 0], [0, 0, -sg], .8, 2, 1); jour(p.bout, [0, 1.4, sg * Z5], [.8, 0, 0], [0, .5, 0], [0, 0, -sg], .5, 2, 1, p.cabine); passe(centre, p.s1, Z1, sg); passe(p.s1, p.susp, Z2, sg); passe(p.susp, p.s2, Z3, sg); passe(p.s2, p.bout, Z4, sg);
    for (const z of [3.9, 5.6, 7.3, 9]) p.susp.lampes.push({p: [0, PL - .07, sg * z], f: 1.2, veille: true}); for (const z of [11.6, 13.4, 15.2]) p.bout.lampes.push({p: [0, PL - .07, sg * z], f: 1.2, veille: true}); for (const [q, z] of [[p.s1, 2.55], [p.s2, 10.35]]) q.lampes.push({p: [0, 1.85, sg * z], f: 1.1, veille: true}); L.push(p.s1, p.susp, p.s2, p.bout, p.cabine); return p; });
  for (const z of [-1.2, .001, 1.2]) centre.lampes.push({p: [0, PL - .07, z], f: 1.2, veille: true});
  // où l'on marche : un seul plancher ; sièges, vitres, poteaux et bords des soufflets gênent
  M.zone(-W + .28, -Z5 + .28, W - .28, Z5 - .28, 0); for (const sg of [-1, 1]) { const b = (x, v, l, p, y0 = 0, y1 = 1.1) => { for (const c of [-1, 1]) M.bloc(c * x, sg * v, l, p, 0, y0, y1); }; for (const z of [1.24, 11.72, 13.62]) b(.68, z, .42, .60); for (const [z, p] of [[VITRES[0] + .32, .34], [6.47, .60], [VITRES[1] - .32, .34]]) b(.86, z, .22, p); for (const z of VITRES) b(.84, z, .27, .03, 0, 1.7); for (const z of [(Z1 + Z2) / 2, (Z3 + Z4) / 2]) b(HP + .25, z, .25, .5, 0, 2); for (const [z] of PORTES_S) M.bloc(0, sg * z, .06, .03, 0, 0, 1.8); }
  const deux = (a, b, y0, y1, ti, tx) => [[-2, 2, a, b, y0, y1, ti, tx], [-2, 2, -b, -a, y0, y1, ti, tx]];
  const F = lieuDe(l, {M, L, top: 2.6, lueur: 1.85, boite: {x0: -1.25, x1: 1.25, v0: -Z6 - .1, v1: Z6 + .1}, vues: ["g", "d"], sonde: c => [c === "g" ? -2.2 : 2.2, 0], rayon: 34, debuts: [[.05, 5.4, 0]], coques: [[-1.25, 1.25, 2.3, 2.42, -Z6, Z6], ...[-1, 1].flatMap(s => [[min(s * 1.16, s * 1.24), max(s * 1.16, s * 1.24), 1.96, 2.42, -Z6, Z6], [min(s * 1.16, s * 1.24), max(s * 1.16, s * 1.24), -.1, .06, -Z6, Z6]])],
    mots: [...deux(Z5 - .1, 20, -1, 4, "Le poste de conduite", "Il y en a un à chaque bout : la rame repart dans l'autre sens sans se retourner. Derrière la vitre, le pupitre et le siège sont supposés."), ...deux(Z1 - .05, Z2 + .05, -1, 4, "Le soufflet", "Des plis souples laissent les cinq caisses tourner l'une par rapport à l'autre dans les virages."), ...deux(Z3 - .05, Z4 + .05, -1, 4, "Le soufflet", "Des plis souples laissent les cinq caisses tourner l'une par rapport à l'autre dans les virages."),
      [-2, 2, -20, 20, PL - .08, 4, "La rampe de lumière", "Une grille claire court au milieu du plafond, d'un bout à l'autre de la rame."], ...deux(Z2, Z3, 1.9, 4, "Le caisson des portes", "Le plan des lignes est réduit à des traits de couleur, sans texte."), ...deux(Z2, Z3, -1, 4, "Une caisse suspendue", "Elle n'a pas de roues : ses voisines la portent. Ses larges portes s'ouvrent presque au niveau du quai. Les affiches sont remplacées par des formes simples."),
      [-2, 2, -Z1, Z1, -1, 1.1, "Les sièges", "Tissu bleu semé de traits turquoise, comme sur les photos de 2012. Le nombre de places est supposé."], [-2, 2, -20, 20, -1, 4, "Tramway Adtranz Incentro", "Un tramway à plancher bas intégral, en service à Nantes depuis 2000. Cette rame arrêtée n'existe que dans la visite. L'habillage suit des photos de 2012, avant rénovation ; la place des portes et des baies est supposée."]],
    dessine(t, vitres) {
      const vit = sg => (s, a, b, y0, y1, d) => { if (!s) { const m = (b - a) / 2; for (const [k, x] of [["g", -m], ["d", 0]]) (vitres[k] ||= []).push([[x, y0, sg * (Z6 - d)], [m, 0, 0], [0, y1 - y0, 0], [0, 0, -sg]]); return; }      // le pare-brise : une moitié pour chaque vue
        const S = s * sg, [p, q] = sg > 0 ? [a, b] : [-b, -a]; (vitres[S > 0 ? "d" : "g"] ||= []).push([[S * (W - d), y0, p], [0, 0, q - p], [0, y1 - y0, 0], [-S, 0, 0]]); };
      t.piece = centre; t.pan("lino", [-W, 0, -Z1], [2 * W, 0, 0], [0, 0, 2 * Z1], HA, SOL, .9); plafond(t, -Z1, Z1);
      for (const p of ST) { const v = vit(p.sg); t.dans(0, 0, 0, p.sg > 0 ? 0 : PI); t.piece = centre; milieu(t, v); t.dans(0, 0, Z1, PI); seuil(t); t.fin(); t.piece = p.s1; t.dans(0, 0, Z1, 0); soufflet(t, Z2 - Z1); t.fin(); t.piece = p.susp; suspendue(t, v); t.piece = p.s2; t.dans(0, 0, Z3, 0); soufflet(t, Z4 - Z3); t.fin(); t.piece = p.bout; bout(t, v); cloison(t); t.piece = p.cabine; cabine(t, v); t.fin(); }
    }}); F.regard = () => [0, -1]; return F;
};
