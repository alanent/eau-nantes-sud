// Une rame de tramway Alsthom TFS, arrêtée au quai nord de Chantiers Navals (ligne 1), telle que la montrent des photos de 2012 et de septembre 2026 : l'habillage est celui de 2012.
// Repère : origine au milieu de la caisse centrale, x vers le quai, v vers l'avant (l'ouest), y depuis le plancher bas (7,27 m NGF). L'avant et l'arrière sont la même caisse, retournée.
// Mesuré (LiDAR, OpenStreetMap) : l'axe de la voie, le bord et la hauteur du quai. Connu : 2,30 m de large, 39 m de long, trois caisses dont une centrale à plancher bas.
// Vu sur photo : lames du plafond, bandeau, baies à vasistas, sièges, cloisons, barres en boucle, valideurs, marches de la caisse centrale, passage entre les caisses, cloison du conducteur.
// Supposé : la place exacte des portes et des baies le long de la rame, le nombre de sièges, tout le poste de conduite. Aucune publicité ni aucun texte n'est repris.
// Cette rame n'existe que dans la visite : dehors, les tramways continuent de circuler à l'heure, sans elle.
import * as THREE from "three";
import {Marche, matiere} from "../moteur.js";
import {PLI, jour, lieuDe, mur, nappe, salle} from "./outils.js";

const {PI, abs, cos, hypot, max, min, sin} = Math, TO = 2 * PI, HA = [0, 1, 0], BA = [0, -1, 0], AV = [0, 0, 1], FO = [0, 0, -1];
const W = 1.07, H = .52, PL = 2.70, XB = .72, XS = .86, YS = 2.40;                       // demi-largeur, plancher haut, plafond, bord des lames, bas du bandeau et sa hauteur
const VM = 3.5, VC = 4.6, VP = 5.5, VF = 17, VN = 19.3, XP = .68;                      // marches, bout de la caisse centrale, début de la motrice, cloison de la cabine, nez ; demi-passage
const CREME = 0xe3d4aa, CREME2 = 0xece0bd, OMBRE = 0xb9aa84, GRIS = 0x878c92, VERT = 0x47b62c, BLEU = 0x3d9cb8, ORANGE = 0xe85a16, ACIER = 0xc4c6c6, NOIR = 0x141619, LAME = 0x14403e, LAME2 = 0x23706a, SOL = 0x67666a, BROSSE = 0xa4a7a8;
const SOLS = "tfs_sol", LA = "laque", ME = "metal", UN = "uni", PORTE = 1.3, BAIE = [1.3, 2.27];
// le long d'une motrice, en mètres depuis la cloison du conducteur : baies [début, fin], portes [milieu], rangs de sièges [dossier, sens]
const BAIES = [[.12, .62], [.78, 2.08], [3.95, 5.2], [5.35, 6.6], [8.5, 9.75], [9.9, 11.05]], PORTES = [3, 7.55], RANGS = [[.12, 1], [2.12, -1], [3.98, 1], [5.16, -1], [5.38, 1], [6.58, -1], [8.53, 1], [9.7, -1], [9.92, 1], [11.12, -1]], CLOISONS = [2.265, 3.835, 6.725, 8.385];
const BAIES_C = [[.95, 2.2], [2.35, 3.35]], RANGS_C = [[1.0, 1], [3.36, -1]];
// un rang : deux places d'un côté du couloir, une de l'autre
const PLACES = [[.17, .60], [.615, 1.045], [-1.045, -.615]];

/** Le caoutchouc à pastilles du plancher. */
function pastilles() {
  const m = matiere(SOLS); if (m.userData.fait) return; const n = 256, k = 8, d = new Uint8Array(4 * n * n);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const j = Math.floor(y / n * k), u = (x / n * k + (j % 2) / 2) % 1 - .5, w = y / n * k % 1 - .5, r = hypot(u, w), c = r < .33 ? 200 : r < .42 ? (u + w < 0 ? 250 : 105) : 168; d.set([c, c, c, 255], 4 * (y * n + x)); }
  const t = new THREE.DataTexture(d, n, n); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.repeat.setScalar(1 / (k * .03)); t.needsUpdate = true; m.map = t; m.roughness = .38; m.userData.fait = true;
}

/** Rectangle à coins ronds : n points par quart. */
const arrondi = (a, b, y0, y1, r, n = 4) => { const L = []; for (const [cx, cy, d] of [[b - r, y1 - r, 0], [a + r, y1 - r, 1], [a + r, y0 + r, 2], [b - r, y0 + r, 3]]) for (let i = 0; i <= n; i++) { const w = (d + i / n) * PI / 2; L.push([cx + r * cos(w), cy + r * sin(w)]); } L.push(L[0]); return L; };
/** Le joint noir d'une vitre, coins ronds, posé sur la paroi (repère du mur). */
function joint(t, a, b, y0, y1, v = .008, e = .058, r = .1) {
  const D = arrondi(a - .042, b + .042, y0 - .042, y1 + .042, r + .03), I = arrondi(a - .042 + e, b + .042 - e, y0 - .042 + e, y1 + .042 - e, r), n = D.length - 1, P = (L, i, d) => [...L[i], d];
  nappe(t, LA, (s, k) => { const i = Math.round(s * n); return k < .5 ? P(D, i, v) : P(I, i, v); }, n, 1, NOIR, AV, true); nappe(t, LA, (s, k) => P(I, Math.round(s * n), v - .06 * k), n, 1, NOIR, p => [(a + b) / 2 - p[0], (y0 + y1) / 2 - p[1], 0]); nappe(t, LA, (s, k) => P(D, Math.round(s * n), v * k - .001), n, 1, NOIR, p => [p[0] - (a + b) / 2, p[1] - (y0 + y1) / 2, 0]);
}
/** Une plaque aux coins ronds, bord compris, tournée vers +v. */
function plaque(t, nom, a, b, y0, y1, v, c, r = .03, p = .01) { const L = arrondi(a, b, y0, y1, r, 3), n = L.length - 1, m = [(a + b) / 2, (y0 + y1) / 2]; nappe(t, nom, (s, k) => { const q = L[Math.round(s * n)]; return [m[0] + (q[0] - m[0]) * k, m[1] + (q[1] - m[1]) * k, v + p]; }, n, 1, c, AV, true); nappe(t, nom, (s, k) => [...L[Math.round(s * n)], v + p * k], n, 1, c, q => [q[0] - m[0], q[1] - m[1], 0]); }

/** Une place assise : coque verte en S, coussin et dossier bleus. Dossier en z = 0, on regarde vers +z ; de x = a à b, plancher à y = 0. */
const PROFIL = [[.47, .37], [.475, .435], [.44, .458], [.25, .432], [.115, .438], [.065, .50], [.035, .66], [.0, .86], [-.022, .985], [-.045, 1.0]], long = PROFIL.length - 1;
const profil = k => { const q = min(long - 1e-6, k * long), i = q | 0, f = q - i; return [PROFIL[i][0] + (PROFIL[i + 1][0] - PROFIL[i][0]) * f, PROFIL[i][1] + (PROFIL[i + 1][1] - PROFIL[i][1]) * f]; };
function place(t, a, b) {
  const m = (a + b) / 2, l = b - a; nappe(t, LA, (s, k) => { const [z, y] = profil(k), e = abs(2 * s - 1) ** 6 * .012; return [a + l * s, y + (k < .5 ? e : 0), z + (k >= .5 ? e : 0)]; }, 4, long, VERT, [0, .7, .7]);
  const tissu = (k0, k1, w) => nappe(t, "tissu", (s, k) => { const q = k0 + (k1 - k0) * k, [z, y] = profil(q), [z0, y0] = profil(q - .03), [z1, y1] = profil(q + .03), n = hypot(z1 - z0, y1 - y0), g = .009 + .012 * (1 - abs(2 * s - 1) ** 4) * (1 - abs(2 * k - 1) ** 6), o = w * (1 - .1 * abs(2 * k - 1) ** 8); return [m + (s - .5) * o, y + g * (z0 - z1) / n, z + g * (y1 - y0) / n]; }, 6, 9, BLEU, [0, .7, .7]); tissu(.238, .455, l - .055); tissu(.53, .93, l - .055);
  for (const x of [a, b]) { nappe(t, LA, (s, k) => { const [z, y] = profil(s); return [x, y - (s < .5 ? .075 * k : 0), z - (s < .5 ? .02 : .055) * k]; }, long, 1, VERT, [x - m, 0, 0], true); }
  nappe(t, LA, (s, k) => { const [z, y] = profil(.5 + .5 * k); return [a + l * s, y, z - .055]; }, 1, 4, GRIS, FO); t.pan(LA, [a, .36, 0], [l, 0, 0], [0, 0, .455], BA, GRIS);
}
/** Un rang : trois places, la console grise qui les porte, la poignée d'acier côté couloir. */
function rang(t, z, sens) { t.dans(0, 0, z, sens > 0 ? 0 : PI); for (const [a, b] of PLACES) { const [p, q] = sens > 0 ? [a, b] : [-b, -a]; place(t, p, q); } for (const [a, b, bord] of [[.17, 1.06, .17], [-1.06, -.61, -.615]]) { const [p, q] = sens > 0 ? [a, b] : [-b, -a], e = sens * bord, i = e > (p + q) / 2 ? -1 : 1; t.boite(LA, p, .325, -.05, q - p, .04, .5, GRIS, ""); t.boite(UN, p + (i > 0 ? .3 : 0), 0, .02, q - p - .3, .325, .3, 0x232427, "bh"); t.tube(ME, [[e, .74, -.075], [e, .96, -.075], [e + i * .02, 1.06, -.075], [e + i * .07, 1.09, -.075], [e + i * .28, 1.09, -.075], [e + i * .33, 1.06, -.075], [e + i * .34, .98, -.07]], .014, ACIER, 7); } t.fin(); }
/** Une cloison basse, crème, cerclée de gris, entre les sièges et la plateforme. */
function cloison(t, a, b, z) { t.boite(LA, a, .13, z - .016, b - a, .76, .032, CREME, "b"); for (const [x, y, l, h] of [[a, .87, b - a, .055], [a, .11, b - a, .03], [abs(a) < abs(b) ? a : b - .055, .11, .055, .8]]) t.boite(LA, x - .004, y, z - .028, l + .008, h, .056, GRIS, ""); for (const k of [.22, .8]) t.boite(LA, a + (b - a) * k - .025, .925, z - .012, .05, .045, .024, GRIS, "b"); }
/** Barre d'appui ouverte en longue boucle, du plafond au plancher. */
function lyre(t, x, z, y0, y1) { const a = y0 + .82, b = y1 - .38, r = .075, L = [[x + r, (a + b) / 2, z]]; for (let i = 0; i <= 10; i++) L.push([x + r * cos(i / 10 * PI), b - r + r * sin(i / 10 * PI), z]); for (let i = 0; i <= 10; i++) L.push([x - r * cos(i / 10 * PI), a + r - r * sin(i / 10 * PI), z]); L.push(L[0]); t.tube(ME, L, .016, ACIER, 10); t.cylindre(ME, x, y0, z, .017, a - y0 + .01, ACIER, 10, false); t.cylindre(ME, x, b - .01, z, .017, y1 - b + .02, ACIER, 10, false); t.cylindre(ME, x, b - .012, z, .027, .05, BROSSE, 10); t.cylindre(ME, x, y0, z, .04, .02, BROSSE, 12); }
function poteau(t, x, z, y0, y1) { t.cylindre(ME, x, y0, z, .017, y1 - y0, ACIER, 10, false); t.cylindre(ME, x, y0, z, .04, .02, BROSSE, 12); }
/** Le valideur : un boîtier de couleur accroché à une barre. */
function valideur(t, x, y, z, c) { t.coussin(LA, x + .1, y, z, .13, .34, .17, .03, c); t.boite(LA, x + .06, y - .035, z - .05, .07, .04, .1, GRIS, "h"); for (const k of [.06, .27]) t.boite(LA, x - .025, y + k, z - .02, .07, .035, .04, GRIS, ""); t.dans(x + .1, y, z, 0); t.pan(UN, [-.04, .2, .0865], [.08, 0, 0], [0, .08, 0], AV, 0x202326); t.pan(UN, [-.04, .07, .0865], [.08, 0, 0], [0, .05, 0], AV, 0xe9e6dc); t.fin(); }

/** Une porte à deux battants d'acier brossé, vue du dedans, dans le repère du mur ; m : milieu, y0 : son pied. */
function porte(t, m, y0, vit) {
  const a = m - PORTE / 2, v = -.045, y1 = 2.3; for (const s of [0, 1]) { const x = a + s * PORTE / 2, l = PORTE / 2, g = x + (s ? .1 : .055), d = x + l - (s ? .055 : .1), yb = y0 + (y0 ? .72 : .86); mur(t, ME, x, x + l, y0, y1, v, 1, [{s: (g + d) / 2, w: d - g, y0: yb, y1: y1 - .1, f: 0}], BROSSE, 1); t.dans(0, 0, v, 0); joint(t, g, d, yb, y1 - .1, .008, .055, .07); t.fin(); vit(g, d, yb, y1 - .1, v - .055); }
  t.boite(UN, m - .035, y0, v, .07, y1 - y0, .012, NOIR, "bhf"); t.cylindre(ME, m, y0, .10, .019, 1.02, ACIER, 10, false); t.cylindre(ME, m, y0, .10, .04, .02, BROSSE, 12); t.coussin(LA, m, y0 + .96, .10, .065, .2, .085, .02, GRIS); t.dans(m, y0 + 1.08, .1435, 0); nappe(t, UN, (s, k) => [.017 * k * cos(s * TO), .017 * k * sin(s * TO), .002], 12, 1, 0xe8907c, AV, true); t.fin();
}
/** Une baie : joint noir, vasistas en haut, vitre sur la ville. */
function baie(t, a, b, vit, vasistas = true) { const [y0, y1] = BAIE; joint(t, a, b, y0, y1); if (vasistas) { const y = y1 - .32; t.boite(LA, a, y - .02, -.05, b - a, .04, .065, NOIR, ""); for (const x of [a + .05, b - .075]) t.barre(ME, [x, y + .03, .02], [x, y + .11, .035], .018, BROSSE); } vit(a, b, y0, y1, -.05); }
/** Le bandeau penché au-dessus des vitres et le retour laqué vers la paroi, de z0 à z1 ; portes : là où sont les alarmes et les plans. */
function bandeau(t, z0, z1, portes) {
  for (const s of [-1, 1]) { const n = [-s * .9, -.42, 0]; nappe(t, LA, (k, q) => [s * (XB + .01 + (XS - XB - .01) * (1 - q)), YS + (PL - YS) * q, z0 + (z1 - z0) * k], Math.max(1, Math.round((z1 - z0) / 1.2)), 1, CREME, n, true); t.pan(LA, [min(s * XS, s * W), YS, z0], [W - XS, 0, 0], [0, 0, z1 - z0], BA, CREME2, 1.2); t.boite(LA, s > 0 ? XS - .012 : -XS - .008, YS - .025, z0, .02, .03, z1 - z0, OMBRE, "af");
    const P = (z, q, e = .004) => [s * (XB + .01 + (XS - XB - .01) * (1 - q) - .92 * e), YS + (PL - YS) * q - .43 * e, z], bande = (a, b, p, q, c, e = .004, m = UN) => { const A = P(a, p, e), B = P(a, q, e); t.pan(m, A, [0, 0, b - a], [B[0] - A[0], B[1] - A[1], 0], n, c); };
    for (const z of portes) { bande(z + .74, z + .86, .3, .78, 0xc3251c); bande(z + .755, z + .845, .56, .72, 0x24211f, .006); for (let i = 0; i < 6; i++) bande(z - .92 + i * .03, z - .905 + i * .03, .3 + .04 * abs(i - 2.5), .78 - .04 * abs(i - 2.5), 0x1b1c1c);
      const a = z - .55, b = z + .55; bande(a, b, .14, .86, 0xf4f3ee, .004, LA); bande(b + .012, b + .16, .14, .86, 0x1f3634, .004, LA); [[0x4aa53a, .72], [0xd8322a, .5], [0x2a63b0, .28]].forEach(([c, q], k) => { bande(a + .06, b - .08 * (k + 1), q - .02, q + .02, c, .006); for (let i = 0; i < 14 - 2 * k; i++) bande(a + .1 + i * .07, a + .118 + i * .07, q - .013, q + .013, 0xf4f3ee, .008); }); } }
}
/** Le plafond : lames vertes en travers, deux rampes de lumière derrière, une latte au milieu. */
function plafond(t, z0, z1) {
  t.pan(UN, [-XB, PL + .07, z0], [2 * XB, 0, 0], [0, 0, z1 - z0], BA, 0x0b1413, 1.2); for (const s of [-1, 1]) t.pan(UN, [s * XB, PL - .005, z0], [0, 0, z1 - z0], [0, .075, 0], [-s, 0, 0], 0x0f1f1e); const n = Math.round((z1 - z0) / .055), e = (z1 - z0) / n;
  for (let i = 0; i < n; i++) { const z = z0 + (i + .5) * e; for (const s of [-1, 1]) for (const [a, b, c] of [[.045, .43, LAME], [.43, .67, LAME2], [.67, XB, LAME]]) { const x = s > 0 ? a : -b, l = b - a; t.pan(LA, [x, PL, z - .006], [l, 0, 0], [0, 0, .012], BA, c); t.pan(LA, [x, PL, z + .006], [l, 0, 0], [0, .035, 0], AV, c); t.pan(LA, [x, PL, z - .006], [l, 0, 0], [0, .035, 0], FO, c); } }
  for (const s of [-1, 1]) for (let z = z0 + .15; z + .9 < z1; z += 1.25) t.pan("veille", [s > 0 ? .5 : -.6, PL + .055, z], [.1, 0, 0], [0, 0, 1.05], BA, 0xb9d8d0); t.boite(LA, -.045, PL - .004, z0, .09, .03, z1 - z0, LAME, "h"); for (let z = z0 + .3; z < z1; z += .55) for (const d of [-.05, .05]) t.cylindre(ME, d * .4, PL - .008, z + d, .009, .005, BROSSE, 6, false);
}
/** La barre du plafond, avec ses attaches. */
function rampe(t, z0, z1, y = PL - .19) { t.tube(ME, [[0, PL, z0], [0, y + .05, z0], [0, y + .015, z0 + sgn(z1 - z0) * .02], [0, y, z0 + sgn(z1 - z0) * .07], [0, y, z1 - sgn(z1 - z0) * .07], [0, y + .015, z1 - sgn(z1 - z0) * .02], [0, y + .05, z1], [0, PL, z1]], .02, ACIER, 9); }
const sgn = x => x < 0 ? -1 : 1;

/** Un côté de caisse, du plancher au bandeau. s : 1 côté x > 0 ; z0, z1 : les bouts ; baies et portes en z ; y0 : le plancher. */
function paroi(t, s, z0, z1, baies, portes, y0, pied, vit) {
  t.dans(s * W, 0, 0, s > 0 ? PLI.d : PLI.g); const L = (a, b) => s > 0 ? [a, b] : [-b, -a], B = baies.map(([a, b]) => L(a, b)), P = portes.map(z => s * z), [a, b] = L(z0, z1), v = (p, q, y, h, d) => vit(s, s > 0 ? p : -q, s > 0 ? q : -p, y, h, d);
  mur(t, LA, a, b, y0, YS, 0, 1, [...B.map(([p, q]) => ({s: (p + q) / 2, w: q - p, y0: BAIE[0], y1: BAIE[1], f: 0})), ...P.map(m => ({s: m, w: PORTE, y0: pied, y1: 2.3, f: 0}))], CREME, .7); for (const [p, q] of B) baie(t, p, q, v, q - p > .6); for (const m of P) { porte(t, m, pied, v); for (const d of [-1, 1]) { const x = m + d * PORTE / 2; t.pan(LA, [x, pied, -.05], [0, 0, .05], [0, 2.3 - pied, 0], [-d, 0, 0], OMBRE); t.boite(LA, x + (d > 0 ? 0 : -.05), y0, 0, .05, YS - y0, .02, CREME2, "bh"); } t.pan(LA, [m - PORTE / 2, 2.3, -.05], [PORTE, 0, 0], [0, 0, .05], BA, OMBRE); }
  // plinthe de caoutchouc et baguette
  let x = a; for (const m of [...P].sort((p, q) => p - q).concat(1e3)) { const f = min(b, m - PORTE / 2 - .05); if (f > x) { t.pan(SOLS, [x, y0, .006], [f - x, 0, 0], [0, .17, 0], AV, 0x55555a, .8); t.boite(LA, x, y0 + .17, 0, f - x, .018, .012, CREME2, "f"); t.boite(LA, x, 1.12, 0, f - x, .006, .003, OMBRE, "f"); } x = m + PORTE / 2 + .05; } t.fin();
}

/** Une motrice, l'avant vers +v. vit(côté, z0, z1, y0, y1, retrait) pose une vitre. */
function motrice(t, vit, sg, p) {
  const z = s => VF - s, bz = BAIES.map(([a, b]) => [z(b), z(a)]), pz = PORTES.map(z); t.piece = p.salle;
  // plancher et emmarchements
  const bords = [VP, ...[...pz].sort((a, b) => a - b).flatMap(q => [q - PORTE / 2, q + PORTE / 2]), VF], XE = .76; bords.slice(1).forEach((b, i) => { const a = bords[i], l = i % 2 ? XE : W; t.pan(SOLS, [-l, H, a], [2 * l, 0, 0], [0, 0, b - a], HA, SOL, .9); if (i % 2) for (const s of [-1, 1]) { const x = min(s * XE, s * W); t.pan(SOLS, [x, H / 2, a], [W - XE, 0, 0], [0, 0, b - a], HA, SOL); t.pan(SOLS, [s * XE, H / 2, a], [0, 0, b - a], [0, H / 2, 0], [s, 0, 0], 0x4b4b50); t.boite(ME, s > 0 ? XE - .045 : -XE, H, a, .045, .004, b - a, 0xb9a23c, "b"); for (const [q, n] of [[a, AV], [b, FO]]) t.pan(SOLS, [x, H / 2, q], [W - XE, 0, 0], [0, H / 2, 0], n, 0x4b4b50); } });
  for (const s of [-1, 1]) paroi(t, s, VP, VF, bz, pz, H, H / 2, vit); bandeau(t, VP, VF, pz, sg); plafond(t, VP, VF);
  t.dans(0, H, 0, 0); for (const [d, k] of RANGS) rang(t, z(d), -k); for (const d of CLOISONS) { cloison(t, .16, 1.06, z(d)); cloison(t, -1.06, -.6, z(d)); } t.fin();
  rampe(t, VP + .35, VF - .35); for (const q of pz) { lyre(t, 0, q - .42, H, PL - .19); lyre(t, 0, q + .42, H, PL - .19); for (const s of [-1, 1]) for (const d of [-.72, .72]) poteau(t, s * .80, q + d * .93, H, YS); } valideur(t, 0, H + .82, pz[1] + .42, sg > 0 ? ORANGE : VERT); valideur(t, 0, H + .82, pz[0] - .42, VERT);
  for (const q of pz) for (const s of [-1, 1]) t.tour(LA, s * .96, YS - .05, q - .95, [[.001, 0], [.05, .012], [.07, .05]], 0xe9e6dc, 12); for (const q of [z(4.9), z(9.1)]) t.boite(LA, .1, PL - .03, q, .42, .035, .16, 0x12302e, "h");
  // cloison du conducteur : une vitre à gauche, un panneau, une porte vitrée à droite
  t.dans(0, 0, VF, PI); mur(t, LA, -W, W, H, YS, 0, 1, [{s: .66, w: .56, y0: 1.38, y1: 2.24, f: 0}, {s: -.62, w: .56, y0: .74, y1: 2.24, f: 0}], CREME, .7); joint(t, .38, .94, 1.38, 2.24, .008, .04, .03); joint(t, -.9, -.34, .74, 2.24, .008, .04, .05); t.pan(LA, [-XS, YS, 0], [2 * XS, 0, 0], [0, PL - YS, 0], AV, CREME2, .6); t.boite(LA, -XS, YS - .02, 0, 2 * XS, .03, .012, OMBRE, "f"); t.boite(LA, -.28, H, 0, W + .28, .16, .012, GRIS, "bf"); t.boite(LA, -.3, H, 0, .012, YS - H, .01, OMBRE, "bf"); t.boite(ME, -.4, 1.5, .012, .03, .14, .03, ACIER, "f"); plaque(t, LA, -.1, .24, 1.5, 1.98, 0, GRIS, .012, .012); plaque(t, UN, -.08, .22, 1.52, 1.96, .012, 0xe9e5d8, .008, .003); t.boite(UN, -.3, YS + .05, .012, .6, .13, .02, 0x101312, "f"); t.fin();
  cabine(t, vit, p.cabine);
  // cloison du fond, percée du passage
  t.piece = p.salle; t.dans(0, 0, VP, 0); portique(t, H); t.fin();
}
/** Le bout d'une caisse : le passage, son linteau galbé, les panneaux de part et d'autre avec un cadre vide. Tourné vers +v. */
function portique(t, y0) {
  mur(t, LA, -W, W, y0, YS, 0, 1, [{s: 0, w: 2 * XP, y0, y1: 2.2, f: 0}], CREME, .7); nappe(t, LA, (s, k) => { const x = XS * (2 * s - 1), u = 1 - (x / XS) ** 2; return [x, k < .5 ? 2.12 + .1 * u : k < .9 ? 2.3 + .12 * u : PL, .09 - .09 * (k > .9)]; }, 16, 2, CREME2, [0, .1, 1]); nappe(t, LA, (s, k) => { const x = XS * (2 * s - 1); return [x, 2.12 + .1 * (1 - (x / XS) ** 2), .09 * k]; }, 16, 1, CREME, BA); for (const s of [-1, 1]) t.pan(LA, [s * XS, 2.12, 0], [0, 0, .09], [0, .28, 0], [s, 0, 0], CREME);
  for (const s of [-1, 1]) { t.boite(LA, s > 0 ? XP : -XP - .05, y0, 0, .05, 2.15 - y0, .03, OMBRE, "bf"); const m = s * .9; plaque(t, LA, m - .14, m + .14, 1.42, 1.95, 0, GRIS, .012, .012); plaque(t, UN, m - .12, m + .12, 1.44, 1.93, .012, 0xe9e5d8, .008, .003); }
}
/** Le poste de conduite, supposé : pupitre, siège, pare-brise. */
function cabine(t, vit, p) {
  t.piece = p; const F = 0x2c2f31; t.pan("lino", [-W, H, VF], [2 * W, 0, 0], [0, 0, VN - VF], HA, F); t.pan(LA, [-W, 2.45, VF], [2 * W, 0, 0], [0, 0, VN - VF], BA, 0x9c988a); t.pan(UN, [-W, H, VF + .01], [2 * W, 0, 0], [0, .86, 0], AV, F); t.pan(UN, [-W, 2.24, VF + .01], [2 * W, 0, 0], [0, .3, 0], AV, F);
  for (const s of [-1, 1]) { t.dans(s * W, 0, 0, s > 0 ? PLI.d : PLI.g); const [a, b] = s > 0 ? [VF, VN] : [-VN, -VF], m = s * (VF + 1.05); mur(t, LA, a, b, H, 2.45, 0, 1, [{s: m, w: 1.1, y0: 1.35, y1: 2.25, f: 0}], 0xb5ad96, .8); joint(t, m - .55, m + .55, 1.35, 2.25); const q = [s > 0 ? m - .55 : -m - .55, s > 0 ? m + .55 : -m + .55]; vit(s, ...q, 1.35, 2.25, -.05); t.fin(); }
  t.dans(0, 0, VN, PI); mur(t, LA, -W, W, H, 2.45, 0, 1, [{s: 0, w: 1.9, y0: 1.32, y1: 2.34, f: 0}], 0xb5ad96, .8); joint(t, -.95, .95, 1.32, 2.34, .008, .06, .14); t.fin(); vit(0, -.95, .95, 1.32, 2.34, -.05);
  nappe(t, UN, (s, k) => [-W + 2 * W * s, k < .3 ? H + .78 * k / .3 : 1.3 + .1 * (k - .3) / .7, VN - .62 + .62 * max(0, (k - .3) / .7) - .06 * sin(s * PI)], 10, 6, 0x24272a, [0, .7, -.7]); for (let i = 0; i < 9; i++) t.boite(UN, -.2 + i * .1, 1.33, VN - .42 + .03 * (i % 2), .05, .02, .05, [0xb03228, 0xd9b233, 0x3a8a4a, 0xe4e4de][i % 4], "b"); t.boite(UN, .5, 1.34, VN - .35, .3, .2, .04, 0x101213, "b");
  t.coussin("tissu", .35, H + .42, VN - 1.25, .46, .12, .46, .05, 0x2a3440); t.coussin("tissu", .35, H + .55, VN - 1.5, .44, .62, .1, .05, 0x2a3440); t.cylindre(ME, .35, H, VN - 1.25, .05, .42, 0x4a4d50, 10, false);
}
/** Le passage entre deux caisses : panneaux crème qui coulissent, soufflet noir dans les joints, poignées. */
function passage(t, z0, z1, p) {
  t.piece = p; const y1 = 2.24, l = z1 - z0; t.pan(SOLS, [-W, H, z0], [2 * W, 0, 0], [0, 0, l], HA, SOL, .9); t.pan(LA, [-XP, y1, z0], [2 * XP, 0, 0], [0, 0, l], BA, CREME, .45); for (const z of [z0 + .02, z0 + l / 2, z1 - .05]) t.boite(ME, -XP, H, z, 2 * XP, .006, .03, BROSSE, "b"); for (const z of [z0 + l * .33, z0 + l * .66]) t.boite(LA, -XP, y1 - .03, z - .012, 2 * XP, .03, .024, OMBRE, "h");
  for (const s of [-1, 1]) { t.dans(s * XP, 0, (z0 + z1) / 2, s > 0 ? PLI.d : PLI.g); t.pan(UN, [-l / 2, H, 0], [l, 0, 0], [0, y1 - H, 0], AV, 0x17181a); for (let i = 0; i < 4; i++) { const a = -l / 2 + i * l / 4 + .008, d = .012 + .03 * (i % 2 ? 0 : 1); t.boite(LA, a, H + .01, 0, l / 4 - .016, y1 - H - .02, d, i % 2 ? CREME : CREME2, "bf"); if (i === 1 || i === 2) { t.dans(0, 0, d, 0); plaque(t, LA, a + .05, a + .16, 1.62, 2.02, 0, OMBRE, .012, .008); plaque(t, UN, a + .065, a + .145, 1.64, 2.0, .008, 0x33393a, .008, .002); t.tube(ME, [[a + .1, H + .28, 0], [a + .1, H + .28, .05], [a + .1, H + .33, .07], [a + .1, H + .75, .07], [a + .1, H + .8, .05], [a + .1, H + .8, 0]], .012, ACIER, 7); t.fin(); } } t.fin(); }
}
/** La caisse centrale : plancher bas, trois marches à chaque bout, une porte de chaque côté, les arceaux du plafond. */
function centrale(t, vit, p) {
  t.piece = p; t.pan(SOLS, [-W, 0, -VM], [2 * W, 0, 0], [0, 0, 2 * VM], HA, SOL, .9); for (const s of [-1, 1]) paroi(t, s, -VC, VC, BAIES_C.flatMap(([a, b]) => [[a, b], [-b, -a]]), [0], 0, 0, vit); bandeau(t, -VC, VC, [0], 1); plafond(t, -VC, VC); poteau(t, 0, .55, 0, PL); poteau(t, 0, -.55, 0, PL); valideur(t, 0, .85, .55, ORANGE);
  for (const sg of [-1, 1]) { t.dans(0, 0, 0, sg > 0 ? 0 : PI); for (const [d, k] of RANGS_C) rang(t, d, k); cloison(t, .16, 1.06, .85); cloison(t, -1.06, -.6, .85); for (const s of [-1, 1]) poteau(t, s * .84, .74, 0, YS);
    for (let i = 0; i < 3; i++) { const z = VM + i * .28, y = i * H / 3; t.pan(SOLS, [-W, y, z], [2 * W, 0, 0], [0, H / 3, 0], FO, 0x4b4b50); t.pan(SOLS, [-W, y + H / 3, z], [2 * W, 0, 0], [0, 0, i < 2 ? .28 : VC - z], HA, SOL); t.boite(ME, -W, y + H / 3, z - .004, 2 * W, .005, .045, 0xb9a23c, "b"); }
    for (let i = 0; i < 5; i++) { const z = .95 + i * .55, x = .42, y = 2.12; t.tube(ME, [[-.7, PL + .02, z], [-.62, PL - .16, z], [-x - .03, y + .06, z], [-x + .05, y, z], [x - .05, y, z], [x + .03, y + .06, z], [.62, PL - .16, z], [.7, PL + .02, z]], .015, ACIER, 7); } for (const s of [-1, 1]) t.tube(ME, [[s * .36, 2.12, .9], [s * .36, 2.12, 3.2]], .015, ACIER, 7);
    for (const s of [-1, 1]) t.tube(ME, [[s * (W - .06), .72, VM - .1], [s * (W - .1), .9, VM + .02], [s * (W - .1), 1.38, VC - .3], [s * (W - .06), 1.38, VC - .12]], .015, ACIER, 7); t.dans(0, 0, VC, PI); portique(t, H); t.fin(); t.fin(); }
}

export default l => {
  pastilles(); const M = new Marche(), L = [], centre = salle(-W, W, -VC, VC, 0, PL), ST = [1, -1].map(sg => { const q = (a, b) => sg > 0 ? [a, b] : [-b, -a]; return {sg, salle: salle(-W, W, ...q(VP, VF), H, PL), cabine: salle(-W, W, ...q(VF, VN), H, 2.45), pass: salle(-XP, XP, ...q(VC, VP), H, 2.24)}; }), h = (BAIE[1] - BAIE[0]) / 2, ym = (BAIE[0] + BAIE[1]) / 2;
  const fen = (p, a, b, y0 = ym - h, y1 = ym + h) => { for (const s of [-1, 1]) jour(p, [s * W, (y0 + y1) / 2, (a + b) / 2], [0, 0, (b - a) / 2 - .02], [0, (y1 - y0) / 2, 0], [-s, 0, 0], .8, 2, 2); }; L.push(centre); for (const [a, b] of BAIES_C) { fen(centre, a, b); fen(centre, -b, -a); } fen(centre, -.55, .55, .9, 2.2); for (const v of [-2.4, 0, 2.4]) centre.lampes.push({p: [0, PL - .08, v], f: 1.5, veille: true});
  for (const {sg, salle: s, cabine: c, pass} of ST) { const Z = (a, b) => sg > 0 ? [VF - b, VF - a] : [a - VF, b - VF]; for (const [a, b] of BAIES) fen(s, ...Z(a, b)); for (const m of PORTES) fen(s, ...Z(m - .55, m + .55), 1, 2.2); for (const d of [1.2, 4, 6.8, 9.6]) s.lampes.push({p: [0, PL - .08, sg * (VF - d)], f: 1.5, veille: true}); fen(c, ...(sg > 0 ? [VF + .5, VF + 1.6] : [-VF - 1.6, -VF - .5])); jour(c, [0, 1.83, sg * VN], [.9, 0, 0], [0, .5, 0], [0, 0, -sg], .8, 2, 1);
    for (const [p, q, v, n] of [[pass, centre, VC, sg], [centre, pass, VC, -sg], [pass, s, VP, -sg], [s, pass, VP, sg]]) jour(p, [0, (H + 2.2) / 2, sg * v], [XP, 0, 0], [0, .84, 0], [0, 0, n], 1, 2, 2, q); pass.lampes.push({p: [0, 2.14, sg * (VC + VP) / 2], f: 1.1, veille: true}); L.push(s, c, pass); }
  // où l'on marche : le plancher bas, les marches, les passages, les couloirs ; tout le reste gêne
  const r = .28; M.zone(-W + r, -VM + .05, W - r, VM - .05, 0); for (const sg of [-1, 1]) { const z = (x0, a, x1, b, y) => M.zone(x0, min(sg * a, sg * b), x1, max(sg * a, sg * b), y), b = (x, v, l, p, y0, y1) => M.bloc(sg * x, sg * v, l, p, 0, y0, y1); z(-W + r, VM - .1, W - r, VM + .58, ["v", sg * (VM - .1), 0, sg * (VM + .56), H]); z(-XP + r, VM + .5, XP - r, VP + .4, H); z(-W + r, VM + .5, W - r, VC - .3, H); z(-W + r, VP + .3, W - r, VF - .3, H);
    for (const m of PORTES) for (const s of [-1, 1]) z(min(s * .7, s * .82), VF - m - .3, max(s * .7, s * .82), VF - m + .3, H / 2); const siege = (d, k, y) => { for (const [x0, x1] of [[.17, 1.07], [-1.07, -.61]]) b((x0 + x1) / 2, d + k * .19, (x1 - x0) / 2, .27, y, y + 1.05); }; for (const [d, k] of RANGS) siege(VF - d, -k, H); for (const [d, k] of RANGS_C) siege(d, k, 0);
    for (const [L_, y] of [[CLOISONS.map(d => VF - d), H], [[.85], 0]]) for (const v of L_) { b(.61, v, .45, .03, y, y + .95); b(-.83, v, .23, .03, y, y + .95); } for (const m of PORTES) for (const d of [-.42, .42]) b(0, VF - m + d, .03, .03, H, 2.7); b(0, .55, .03, .03, 0, 2.7); for (const s of [-1, 1]) b(s * (XP + .3), (VC + VP) / 2, .3, .5, H, 2.4); }
  const F = lieuDe(l, {M, L, top: 2.9, lueur: 1.85, boite: {x0: -1.2, x1: 1.2, v0: -VN - .1, v1: VN + .1}, vues: ["g", "d"], sonde: c => [c === "g" ? -2.2 : 2.2, 0], rayon: 34, debuts: [[-.18, -.05, 0]],
    mots: [[-2, 2, VF - .1, 20, -1, 4, "Le poste de conduite", "Il y en a un à chaque bout : la rame repart dans l'autre sens sans se retourner. L'intérieur de la cabine est supposé."], [-2, 2, -20, -VF + .1, -1, 4, "Le poste de conduite", "Il y en a un à chaque bout : la rame repart dans l'autre sens sans se retourner. L'intérieur de la cabine est supposé."],
      [-2, 2, VC - .05, VP + .1, -1, 4, "Le passage entre les caisses", "Des panneaux coulissants et un soufflet laissent la rame plier dans les virages."], [-2, 2, -VP - .1, -VC + .05, -1, 4, "Le passage entre les caisses", "Des panneaux coulissants et un soufflet laissent la rame plier dans les virages."],
      [-2, 2, -20, 20, PL - .06, 4, "Le plafond à lames", "Des lames vertes cachent les rampes de lumière et l'arrivée d'air."], [-2, 2, -20, 20, YS + .01, PL, "Le bandeau", "Les plans de lignes sont réduits à des traits de couleur. Les publicités n'ont pas été reprises."],
      [-2, 2, -VC, VC, -1, 4, "La caisse centrale", "Son plancher bas est presque au niveau du quai, sans marche à la porte. Trois marches, à chaque bout, mènent aux deux autres caisses."],
      [-2, 2, -20, 20, -1, 4, "Tramway Alsthom TFS", "Le premier modèle du tramway moderne de Nantes, en service depuis 1985. Cette rame arrêtée n'existe que dans la visite. L'habillage suit des photos de 2012 ; le nombre de sièges et la place des portes sont supposés."]],
    dessine(t, vitres) {
      const vit = sg => (s, a, b, y0, y1, d) => { if (!s) { (vitres.d ||= []).push([[-b, y0, sg * (VN - d)], [b - a, 0, 0], [0, y1 - y0, 0], [0, 0, -sg]]); return; } const S = s * sg, [p, q] = sg > 0 ? [a, b] : [-b, -a]; (vitres[S > 0 ? "d" : "g"] ||= []).push([[S * (W - d), y0, p], [0, 0, q - p], [0, y1 - y0, 0], [-S, 0, 0]]); };
      centrale(t, vit(1), centre); for (const p of ST) { t.dans(0, 0, 0, p.sg > 0 ? 0 : PI); motrice(t, vit(p.sg), p.sg, p); passage(t, VC, VP, p.pass); t.fin(); }
    }}); F.regard = () => [-.1, 1]; return F;
};
