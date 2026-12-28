// Stade Pascal Laporte, à Nantes : le club de tennis, son couloir orange et vert, son bar, un vestiaire et deux courts couverts en terre battue.
// Repère : origine au coin ouest du couloir ; v suit le couloir vers l'est, x vers le sud, y depuis le sol. Les halles sont donc du côté des x négatifs.
// Mesuré (LiDAR) : les deux halles jumelles (37 m de long, faîtages à 19 m l'un de l'autre, à 10,4 m du sol, noue à 6,7 m), le toit en pente du couloir adossé (de 3,6 à 4,5 m) et le toit bas du club.
// Vu sur les cinq photos (sports.gouv.fr, non datées) : arcs en lamellé-collé, toile blanche, bâche verte, pignon et ses montants, filets brise-vue, court, bancs, chaises d'arbitre ; bar, poteau, lave-mains, couloir et baie du bout ; carreaux et colonne de la douche.
// Calé sur la photo du bar : le comptoir, le poteau, les portes et la baie, à 10 cm près si l'objectif est bien celui supposé.
// Supposé : que la terre battue soit dans ces deux halles-ci (le stade a huit courts couverts, dont deux en terre), le nombre d'arcs, le mur nord du couloir, le fond du club, le plan du vestiaire.
import * as THREE from "three";
import {Marche, matiere} from "../moteur.js";
import {MEUBLES} from "../meubles.js";
import {garde, hasard, jour, lieuDe, mur, nappe, salle} from "./outils.js";

const HA = [0, 1, 0], BAS = [0, -1, 0], PI = Math.PI;
const TERRE = 0xdd9a0c, BOIS = 0xa97c34, PIN = 0xe0b777, TOILE = 0xf6ebd4, BACHE = 0x1b6370, PIGNON = 0x1a464c, VERT = 0x24481e, BLANC = 0xf4f1ea, MUR = 0xfcebdc, PLAFOND = 0xffdfc6, ORANGE = 0xe6821a, NOIR = 0x1c1d1f, GRIS = 0x9a9d9e, BRUN = 0xa07c34;
// ------------------------------------------------ les mesures
const NORD = -42.3, SUD = -5.2, NET = (NORD + SUD) / 2, BAIES = 12, PAS = (SUD - NORD) / BAIES;                      // halles : x des pignons, x du filet, travées
const HALLES = [{c: 10.65, s: 1}, {c: 29.75, s: -1}], ARC = {a: 9.35, e: .55};                    // s : côté fermé vers les v négatifs (1) ou positifs (-1)
const CO = {x0: -4.95, x1: .2, v0: .7, v1: 37.6}, PLAF = x => 2.67 + (CO.x1 - x) * .307, BAS_ = 2.5;                 // couloir et son plafond en pente ; plafond bas du club
const PORTE = 3.9, NICHES = [[3.4, 4.6], [6.6, 8]], VE = {x0: .75, x1: 5.2, v0: 5, v1: 10.8}, CLUB = {x1: 4.7, v1: 26}, BAR = {x0: 1.7, x1: 5.3, v0: 12.4, v1: 17.1};
/** Profil de l'arc, de l'axe vers le pied : [écart à l'axe, hauteur]. Le haut suit la pente mesurée du toit, le bas la photo du pignon. */
const PROFIL = [[0, 9.5], [1.3, 9.2], [2.65, 8.7], [4.65, 7.85], [6.3, 6.8], [7.5, 5.55], [8.4, 4.05], [9, 2.5], [9.3, 1.1], [9.35, 0]];
const lisse = u => { const n = PROFIL.length - 1, i = Math.min(n - 1, Math.floor(u * n)), f = u * n - i, p = j => PROFIL[Math.max(0, Math.min(n, j))], q = z => .5 * (2 * p(i)[z] + (p(i + 1)[z] - p(i - 1)[z]) * f + (2 * p(i - 1)[z] - 5 * p(i)[z] + 4 * p(i + 1)[z] - p(i + 2)[z]) * f * f + (3 * p(i)[z] - p(i - 1)[z] - 3 * p(i + 1)[z] + p(i + 2)[z]) * f ** 3); return [q(0), q(1)]; };
/** Point de l'arc : k de 0 (pied du côté fermé) à 1 (pied du côté ouvert), d vers l'intérieur. */
const arc = (H, k, d = 0) => { const c = 2 * k - 1, u = Math.min(1, Math.abs(c)), P = lisse(u), A = lisse(Math.max(0, u - .02)), B = lisse(Math.min(1, u + .02)), l = Math.hypot(B[0] - A[0], B[1] - A[1]); return [H.c + H.s * (c < 0 ? -1 : 1) * Math.max(0, P[0] + (B[1] - A[1]) / l * d), Math.max(0, P[1] - (B[0] - A[0]) / l * d)]; };
const hauteur = (y, ouvert) => { let a = 0, b = 1; for (let i = 0; i < 24; i++) { const m = (a + b) / 2; lisse(m)[1] > y ? a = m : b = m; } return ouvert ? .5 + a / 2 : .5 - a / 2; };
const sous = d => { const i = Math.max(1, PROFIL.findIndex(p => p[0] >= d)), [p, q] = [PROFIL[i - 1], PROFIL[i]]; return p[1] + (q[1] - p[1]) * (d - p[0]) / (q[0] - p[0]); }, FEUX = [hauteur(7.25), hauteur(7.25, 1)];
const COLONNES = Array.from({length: BAIES + 1}, (_, i) => NORD + .12 + i * (SUD - NORD - .24) / BAIES), PASSAGE = [5, 6];// les travées laissées libres entre les deux courts

export default l => {
  const M = new Marche(), g = salle(NORD, SUD, .9, 39.5, 0, 9.4, {lueur: 2.2}), c = salle(CO.x0, CLUB.x1, CO.v0, CO.v1, 0, 3.3, {lueur: 3.5}), b = salle(.8, BAR.x1, BAR.v0, BAR.v1, 0, BAS_, {lueur: 3.1}), w = salle(VE.x0, VE.x1, VE.v0, VE.v1, 0, BAS_, {lueur: 2.1});
  for (const H of HALLES) { for (const i of [1, 4, 7, 10]) for (const k of FEUX) { const [v, y] = arc(H, k, 1); g.lampes.push({p: [COLONNES[i], y, v], f: 17, veille: true}); } jour(g, [NET, 9, H.c], [17, 0, 0], [0, 0, 5], [0, -1, 0], .16, 4, 2); }
  for (let v = 4; v < 37; v += 5.5) c.lampes.push({p: [-2.2, 3, v], f: 2.4, veille: true}); for (const v of [19, 23]) c.lampes.push({p: [2.6, 2.3, v], f: 2, veille: true}); for (const [x, v] of [[2.8, 14], [4.4, 14], [3.4, 16]]) b.lampes.push({p: [x, 2.35, v], f: 1.2, veille: true}); for (const [x, v] of [[2, 7], [4, 7], [4.4, 9.8]]) w.lampes.push({p: [x, 2.35, v], f: 1.1, veille: true});
  jour(c, [-2.4, 1.6, CO.v0 + .1], [2.4, 0, 0], [0, 1.5, 0], [0, 0, 1], 1.1, 3, 2);

  // ------------------------------------------------ où l'on marche
  const zone = (x0, x1, v0, v1) => M.zone(x0 + .3, v0 + .3, x1 - .3, v1 - .3, 0), bl = (x0, x1, v0, v1, h) => M.bloc((x0 + x1) / 2, (v0 + v1) / 2, (x1 - x0) / 2, (v1 - v0) / 2, 0, 0, h);
  zone(CO.x0, CO.x1, CO.v0, CO.v1); M.zone(-.3, 16.9, CLUB.x1 - .3, CLUB.v1 - .3, 0); M.zone(-.3, 11.7, 1.4, 14.5, 0); M.zone(1.05, 14, 1.45, 17.3, 0); zone(NORD, SUD, 1.9, 38.5); M.zone(SUD - .5, PORTE - .22, CO.x0 + .5, PORTE + .22, 0);
  zone(VE.x0, VE.x1, VE.v0, VE.v1); M.zone(-.2, 7.05, VE.x0 + .5, 7.55, 0);
  for (const H of HALLES) { for (const x of COLONNES) for (const s of [-1, 1]) M.bloc(x, H.c + s * 9.05, .14, .32, 0, 0, 3); garde(M, NET, H.c - 6.4, NET, H.c + 6.4, 0, 1.1); for (const [x, v, p, q] of mobilier(H)) M.bloc(x, v, p, q, 0, 0, 1.2); }
  for (let i = 0; i < BAIES; i++) if (!PASSAGE.includes(i)) garde(M, COLONNES[i], 20.2, COLONNES[i + 1], 20.2, 0, 2.2, .2);
  bl(.2, .8, 14.7, 16.3, 2.5); for (const [x, v] of TABLES) M.bloc(x, v, .55, .55, 0, 0, .8); bl(2.6, 3.3, 5.3, 8, .9); bl(3.8, 3.9, 8.6, 10.8, 2); bl(VE.x0, VE.x0 + .5, 8.4, 10.6, 1); bl(1, 1.4, 16.3, 16.75, 1); bl(CO.x0, CO.x0 + .5, 9, 12.4, 1); bl(CO.x0, CO.x0 + .5, 22, 25.6, 1);

  return lieuDe(l, {M, L: [g, c, b, w], top: 10.2, rayon: 30, vues: ["b"], sonde: () => [-2.5, -1.2], boite: {x0: NORD - .3, x1: 5.6, v0: .4, v1: 39.6},
    mots: [[NORD, SUD, NET - 1e3, 20.2, -.1, 10, "Un court en terre battue", "Le filet, les lignes, les bancs et la chaise d'arbitre suivent les photos. Les dimensions du terrain sont celles des règles du tennis."],
      [NORD, SUD, 20.2, 40, -.1, 10, "Le court voisin", "Les photos le montrent derrière les filets brise-vue. Il est dessiné comme le premier, en miroir."],
      [BAR.x0 - .1, BAR.x1, BAR.v0 - .1, 17.2, -.1, 2.6, "Le bar du club", "Comptoir vert et bois clair, placé d'après la photo. Le club-house a été rénové en 2019."],
      [.3, VE.x1 + .1, VE.v0 - .1, VE.v1 + .1, -.1, 2.6, "Vestiaire et douche", "Les carreaux orange et blancs et la colonne de douche viennent d'une photo. Le reste de la pièce est supposé."],
      [CO.x0 - .1, 5, 0, CO.v1 + .1, -.1, 4.5, "Le couloir du club", "Sol orange, bas de mur vert, plafond en pente. Le relevé laser confirme la pente du toit ; le mur côté courts est supposé."],
      [-60, 10, -1, 45, -1, 12, "Tennis du stade Pascal Laporte", "Intérieur simplifié d'après cinq photos. Le stade a huit courts couverts, dont deux en terre battue ; qu'ils soient dans ce bâtiment-ci est supposé."]],
    dessine(t, vitres) { propres(t); vitres.b = []; const r = hasard(2019); t.piece = g; halles(t, r); t.piece = c; couloir(t, vitres); club(t); t.piece = b; bar(t); t.piece = w; vestiaire(t); }});
};
const TABLES = [[2.9, 20.4], [2.9, 23.6]];
/** Ce qui est posé au bord d'un court : [x, v, demi-longueur, demi-largeur]. Côté fermé : bancs et chaise blanche ; côté ouvert : bancs, échelle verte, coffre. */
const mobilier = H => [[NET - 3.2, H.c - H.s * 8, .75, .3], [NET + 3.2, H.c - H.s * 8, .75, .3], [NET, H.c - H.s * 7.6, .4, .45], [NET + 4.6, H.c + H.s * 8.15, 1.1, .2], [NET - 4.2, H.c + H.s * 8.15, .6, .3], [NET - 1.6, H.c + H.s * 8.1, .35, .4]];

// ------------------------------------------------ matières du lieu : terre balayée, filets, carreaux de la douche, dalles du plafond
const G = (i, j, p) => { const a = ((i % p) + p) % p, b = ((j % p) + p) % p, s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
const bruit = (x, y, p) => { const i = Math.floor(x), j = Math.floor(y), l = k => k * k * (3 - 2 * k), a = l(x - i), b = l(y - j); return (G(i, j, p) * (1 - a) + G(i + 1, j, p) * a) * (1 - b) + (G(i, j + 1, p) * (1 - a) + G(i + 1, j + 1, p) * a) * b; };
const ORANGES = [[1, 5], [3, 7], [0, 4], [2, 6], [1, 4], [6], [0, 3], [2, 7]];                                       // colonnes orange de chaque rang de carreaux
const IMAGES = {
  terre: ["enduit", 512, 6, (x, y) => { const g = bruit(x * 2, y * 2, 12), f = bruit(x * 24, y * 24, 144), b = bruit(x + .6 * Math.sin(y * PI / 3), y * 14, 84); return [.80 + .10 * g + .05 * f + .07 * b - (f > .93 ? .07 : 0), 1]; }],
  carreaux: ["laque", 256, 1.6, (x, y) => { const i = Math.floor(x / .2), j = Math.floor(y / .2), u = x % .2, w = y % .2; return Math.min(u, .2 - u, w, .2 - w) < .004 ? [.80, 1] : ORANGES[j % 8].includes(i % 8) ? [[.90, .50, .10], 1] : [.97, 1]; }],
  dalle: ["enduit", 128, 1.2, (x, y) => [x < .012 || x > 1.19 ? 1 : (y % .3) < .012 ? .80 : .92, 1]],
  brise: ["feuille", 64, .16, (x, y) => (x % .04 < .012 || y % .04 < .012) ? [.8, .92] : [.6, .34]],
  mailles: ["feuille", 64, .2, (x, y) => (x % .05 < .006 || y % .05 < .006) ? [1, 1] : [1, 0]]}, CACHE = {};
function propre(nom) {
  if (CACHE[nom]) return CACHE[nom]; const [mere, n, m, f] = IMAGES[nom], d = new Uint8Array(4 * n * n); for (let i = 0; i < n * n; i++) { const [k, a] = f((i % n + .5) / n * m, ((i / n | 0) + .5) / n * m), c = typeof k === "number" ? [k, k, k] : k; d.set([...c.map(z => Math.min(255, 255 * z)), 255 * a], 4 * i); }
  const x = new THREE.DataTexture(d, n, n), a = matiere(mere), b = a.clone(); x.colorSpace = THREE.SRGBColorSpace; x.wrapS = x.wrapT = THREE.RepeatWrapping; x.magFilter = THREE.LinearFilter; x.minFilter = THREE.LinearMipmapLinearFilter; x.generateMipmaps = true; x.anisotropy = 8; x.repeat.setScalar(1 / m); x.needsUpdate = true;
  b.map = x; b.onBeforeCompile = a.onBeforeCompile; b.customProgramCacheKey = a.customProgramCacheKey; if (mere === "feuille") { b.transparent = true; b.depthWrite = false; } return CACHE[nom] = b;
}
function propres(t) { const maille = t.maille.bind(t); t.maille = () => { const e = maille(); for (const o of e.l) if (IMAGES[o.name]) { o.material = propre(o.name); if (o.material.transparent) o.castShadow = false; } return e; }; }
/** Pose le repère le long d'un mur [A → C] : s court de A vers C, la salle est du côté v positif. */
const long = (t, A, C, f) => { t.dans(A[0], 0, A[1], Math.atan2(C[1] - A[1], C[0] - A[0])); f(Math.hypot(C[0] - A[0], C[1] - A[1])); t.fin(); };

// ------------------------------------------------ les deux halles
function halles(t, r) {
  t.pan("terre", [NORD, 0, .9], [SUD - NORD, 0, 0], [0, 0, 38.6], HA, TERRE, 2);
  for (const H of HALLES) { charpente(t, H); court(t, H.c); bords(t, H, r); }
  // entre les halles : le dessous de la noue, puis les filets brise-vue et les poteaux jumeaux
  const y = 2.95, va = arc(HALLES[0], hauteur(y, 1))[0], vb = arc(HALLES[1], hauteur(y, 1))[0]; t.pan("uni", [NORD, y, va], [SUD - NORD, 0, 0], [0, 0, vb - va], BAS, 0x24403c, 3);
  for (let i = 0; i < BAIES; i++) { if (PASSAGE.includes(i)) continue; const a = COLONNES[i], L = COLONNES[i + 1] - a; nappe(t, "brise", (s, k) => { const fl = .16 * Math.sin(PI * s) * k; return [a + L * s, .02 + (2.25 - fl) * k, 20.2 + .05 * Math.sin(s * 23 + i) * (1 - k * .6)]; }, 14, 3, BRUN, [0, 0, 1]); t.tube("metal", Array.from({length: 7}, (_, j) => [a + L * j / 6, 2.27 - .16 * Math.sin(PI * j / 6), 20.2]), .008, NOIR, 4); }
  for (const [x0, n] of [[NORD, 1], [SUD, -1]]) for (const H of HALLES) pignon(t, H, x0, n);
}
function charpente(t, H) {
  const n = 26, centre = p => [0, 2.2 - p[1], H.c - p[2]], ka = hauteur(2.95, 1), kb = hauteur(4.45, 1), bande = (k0, k1, nu, c, m = "uni") => nappe(t, m, (s, k) => { const [v, y] = arc(H, k0 + (k1 - k0) * k); return [NORD + (SUD - NORD) * s, y, v]; }, BAIES * 2, nu, c, centre);
  bande(0, hauteur(2.4), 4, 0x86713f, "tissu"); bande(hauteur(2.4), kb, n, TOILE); bande(kb, ka, 3, BACHE);
  // les arcs : intrados, extrados et deux joues, un peu plus épais au pied
  for (const x of COLONNES) { const w = .09, ep = k => ARC.e + .12 * Math.abs(2 * k - 1) ** 6; nappe(t, "bois", (s, k) => { const [v, y] = arc(H, k, ep(k)); return [x - w + 2 * w * s, y, v]; }, 1, n + 8, BOIS, centre); nappe(t, "bois", (s, k) => { const [v, y] = arc(H, ka + (1 - ka) * k, .01); return [x - w + 2 * w * s, y, v]; }, 1, 4, BOIS, [0, 0, H.s]); for (const e of [-1, 1]) nappe(t, "bois", (s, k) => { const [v, y] = arc(H, k, .01 + (ep(k) - .01) * s); return [x + e * w, y, v]; }, 1, n + 8, BOIS, [e, 0, 0], true); for (const k of [0, 1]) { const v = arc(H, k, .34)[0]; t.boite("metal", x - .11, 0, v - .37, .22, .05, .74, 0x7a6038, "b"); } }
  // pannes et lisses, câbles de contreventement dans deux travées
  for (const [k, e, d] of [[.5, .09, .12], [.36, .07, .1], [.64, .07, .1], [hauteur(4.45), .1, .12], [kb, .16, .1], [ka, .07, .1], [hauteur(2.4), .1, .08]]) { const [v, y] = arc(H, k, d); t.barre("bois", [NORD, y, v], [SUD, y, v], e, 0x9a7030); }
  for (const i of [2, 9]) for (const [p, q] of [[.12, .34], [.34, .12], [.66, .88], [.88, .66]]) { const [v, y] = arc(H, p, .6), [z, u] = arc(H, q, .6); t.barre("metal", [COLONNES[i], y, v], [COLONNES[i + 1], u, z], .012, GRIS); }
  // projecteurs par paires
  for (const i of [1, 4, 7, 10]) for (const k of FEUX) { const [v, y] = arc(H, k, .72), x = COLONNES[i]; t.barre("metal", [x, y + .2, v], [x, y, v], .04, NOIR); t.barre("metal", [x - .32, y, v], [x + .32, y, v], .04, NOIR); for (const s of [-.24, .24]) { t.boite("metal", x + s - .14, y - .1, v - .11, .28, .08, .22, 0x4a4d50, "b"); t.pan("veille", [x + s - .12, y - .101, v - .09], [.24, 0, 0], [0, 0, .18], BAS, [1.5, 1.42, 1.25]); } }
}
/** Le pignon : bas voilé d'un filet, haut vert sombre, montants et traverse de bois, porte blanche vers le côté fermé. */
function pignon(t, H, x0, n) {
  t.dans(x0, 0, H.c, n > 0 ? -PI / 2 : PI / 2); const sg = n > 0 ? -H.s : H.s, passe = n < 0 && H.s > 0, P = {s: -sg * 6.75, w: 1, y0: 0, y1: 2.15}, haut = s => sous(Math.abs(s)) - .3;
  mur(t, "tissu", -9.55, 9.55, 0, 2.4, 0, 1, passe ? [P] : [], 0x86713f, 2.4); mur(t, "tissu", -9.55, 9.55, 2.4, 9.8, 0, 1, [], PIGNON, 2.4); for (const s of [-5.8, -2.35, 2.35, 5.8]) t.boite("bois", s - .08, 2.4, 0, .16, haut(s) - 2.4, .14, BOIS, "bh"); t.boite("bois", -9.3, 2.34, 0, 18.6, .14, .12, BOIS, ""); t.boite("bois", -2.27, 6.05, 0, 4.54, .14, .12, BOIS, "");
  for (const s of [-1, 1]) { t.boite("bois", s * 1.3 - .06, 6.19, 0, .12, haut(1.3) - 6.19, .1, BOIS, "bh"); t.boite("bois", Math.min(s * 1.36, s * 2.27), 7.45, 0, .91, .1, .1, BOIS, ""); t.boite("tole", Math.min(s * 1.38, s * 2.25), 7.57, .02, .87, .78, .06, 0x5e2c22, "f"); for (let i = 0; i < 6; i++) t.pan("uni", [Math.min(s * 1.42, s * 2.21), 7.63 + i * .115, .085], [.79, 0, 0], [0, .03, 0], [0, 0, 1], 0x33170f); }
  // le filet brise-vue, coupé devant la porte
  const bords = [-9, P.s - .62, P.s + .62, 9]; for (const [a, b] of [[bords[0], bords[1]], [bords[2], bords[3]]]) if (b - a > .3) nappe(t, "brise", (s, k) => [a + (b - a) * s, .02 + 2.2 * k, .3 + .05 * Math.sin(s * (b - a) * 5)], Math.ceil((b - a) * 3), 1, 0xa89468, [0, 0, 1]);
  for (const s of [-.56, .5]) t.boite("bois", P.s + s, 0, 0, .06, 2.24, .08, PIN, "b"); t.boite("bois", P.s - .56, 2.15, 0, 1.12, .09, .08, PIN, ""); if (!passe) { t.boite("laque", P.s - .5, .02, .01, 1, 2.13, .05, BLANC, "b"); t.boite("laque", P.s - .42, 1.02, .06, .84, .09, .06, 0xb63a2a, "f"); } t.fin();
}
/** Le court : 23,77 m sur 10,97 m, carrés de service à 6,40 m du filet ; lignes un peu effacées. */
function court(t, c) {
  const Y = .006, L = 11.885, D = 5.485, S = 4.115, li = (x0, x1, v0, v1, k = 0xf2e6c8) => t.pan("terre", [x0, Y, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], HA, k, 3); for (const s of [-1, 1]) { li(NET - L, NET + L, c + s * D - .03, c + s * D + .03, 0xecd9ae); li(NET - L, NET + L, c + s * S - .03, c + s * S + .03); li(NET + s * L - .04, NET + s * L + .04, c - D + .03, c + D - .03); li(NET + s * 6.4 - .025, NET + s * 6.4 + .025, c - S + .03, c + S - .03); li(NET + s * (L - .16) - .06, NET + s * (L - .16) + .06, c - .025, c + .025); } li(NET - 6.37, NET + 6.37, c - .025, c + .025);
  // le filet, sa bande blanche, ses poteaux et ses piquets de simple
  for (const s of [-1, 1]) { const A = [NET, 1.07, c + s * 6.4], B = [NET, .914, c]; t.tri("mailles", [[NET, .05, A[2]], A, B, [NET, .05, A[2]], B, [NET, .05, c]], 0x2a2a26, Array(6).fill([1, 0, 0])); for (const z of [0, 1]) t.tri("tissu", [[A[0] + (z ? -.012 : .012), A[1] - .07, A[2]], [A[0] + (z ? -.012 : .012), A[1], A[2]], [B[0] + (z ? -.012 : .012), B[1], B[2]], [A[0] + (z ? -.012 : .012), A[1] - .07, A[2]], [B[0] + (z ? -.012 : .012), B[1], B[2]], [B[0] + (z ? -.012 : .012), B[1] - .07, B[2]]], BLANC, Array(6).fill([z ? -1 : 1, 0, 0])); t.barre("tissu", A, B, .024, BLANC, .012); t.boite("laque", NET - .05, 0, c + s * 6.4 - .05, .1, 1.12, .1, BLANC, "b"); t.boite("laque", NET - .02, 0, c + s * 5.03 - .02, .04, 1.07, .04, BLANC, "b"); }
  t.boite("tissu", NET - .016, .02, c - .025, .032, .9, .05, BLANC, "b");
}
function bords(t, H, r) {
  const {c, s} = H, ferme = d => c - s * d, ouvert = d => c + s * d, dos = s > 0 ? 0 : PI;                          // un repère posé par « dos » regarde le court depuis le côté fermé
  for (const x of [NET - 3.2, NET + 3.2]) { t.dans(x, 0, ferme(8.25), dos); for (const z of [.08, .2, .32]) t.boite("laque", -.75, .43, z, 1.5, .03, .1, BLANC, ""); for (const y of [.58, .74]) t.boite("laque", -.75, y, 0, 1.5, .1, .03, BLANC, ""); for (const p of [-.55, .55]) { t.barre("laque", [p, 0, .4], [p, .45, .3], .04, BLANC); t.barre("laque", [p, 0, .02], [p, .84, -.03], .04, BLANC); t.barre("laque", [p, .42, .02], [p, .42, .4], .035, BLANC); } t.fin(); }
  // la chaise d'arbitre blanche, l'échelle verte en face
  t.dans(NET, 0, ferme(7.7), dos); for (const p of [-.3, .3]) { t.barre("laque", [p, 0, -.4], [p * .8, 1.75, .1], .045, BLANC); t.barre("laque", [p, 0, .5], [p * .8, 1.75, .2], .045, BLANC); t.barre("laque", [p * .8, 1.75, .3], [p * .8, 2.35, -.05], .04, BLANC); } for (let i = 1; i < 5; i++) t.barre("laque", [-.29 + i * .012, i * .34, .5 - i * .058], [.29 - i * .012, i * .34, .5 - i * .058], .035, BLANC); t.boite("laque", -.27, 1.74, -.05, .54, .04, .42, BLANC, ""); t.boite("laque", -.27, 2, -.06, .54, .32, .03, BLANC, ""); t.boite("laque", -.3, 2.34, -.12, .6, .04, .7, BLANC, ""); t.fin();
  t.dans(NET - 1.6, 0, ouvert(8.4), dos + PI); const V = 0x2c7a5c; for (const p of [-.3, .3]) { t.tube("laque", [[p, 0, .62], [p * .75, 2.05, .2], [p * .75, 2.5, .1]], .02, V, 6); t.tube("laque", [[p, 0, -.25], [p * .75, 2.05, .1]], .02, V, 6); } for (let i = 1; i < 6; i++) t.barre("laque", [-.29 + i * .012, i * .36, .62 - i * .074], [.29 - i * .012, i * .36, .62 - i * .074], .035, V); t.boite("laque", -.24, 1.86, 0, .48, .04, .32, V, ""); t.fin();
  // côté ouvert : bancs blancs, coffre rouge, balai, traîne enroulée, pendule sur un poteau
  t.boite("laque", NET + 3.5, .42, ouvert(8.15) - .17, 2.2, .06, .34, BLANC, ""); for (const p of [3.65, 4.6, 5.55]) t.boite("laque", NET + p - .03, 0, ouvert(8.15) - .12, .06, .42, .24, BLANC, "bh"); t.boite("bois", NET - 4.8, 0, ouvert(8.15) - .3, 1.2, .42, .6, 0x8e3a22, "b"); t.boite("bois", NET - 4.84, .42, ouvert(8.15) - .33, 1.28, .05, .66, 0x7a2f1b, "");
  { const x = COLONNES[7], v = ouvert(8.33); t.dans(x, 0, v, dos + PI); t.boite("laque", -.16, 2.3, .02, .32, .44, .05, 0xe9ecee, "f"); nappe(t, "laque", (a, k) => [.12 * k * Math.cos(a * 2 * PI), 2.55 + .12 * k * Math.sin(a * 2 * PI), .075], 18, 1, BLANC, [0, 0, 1], true); t.barre("uni", [0, 2.55, .08], [.05, 2.62, .08], .012, NOIR); t.barre("uni", [0, 2.55, .08], [-.01, 2.65, .08], .008, NOIR); t.boite("carton", -.08, 1.35, -.26, .16, .24, .01, 0xf0e6b8, "f"); t.fin(); }
  { const x = COLONNES[9] - .35, v = ouvert(8.3); t.barre("bois", [x, .1, v], [x - .15, 1.5, ouvert(8.5)], .03, PIN); t.boite("bois", x - .3, .02, v - .05, .6, .1, .1, 0x6d4a2a, "b"); } for (const [i, d] of [[3, 8.2], [10, 8.3]]) { const x = COLONNES[i] + .5; t.tube("tissu", [[x, .1, ferme(d)], [x + 1.9, .1, ferme(d)]], .1, 0x4b5a3c, 10); t.barre("bois", [x, .1, ferme(d)], [x + 2, .1, ferme(d)], .05, PIN); }
  for (let i = 0; i < 9; i++) { const x = NET + (i < 5 ? 14 : -14) + 3 * r(), v = c - 7 + 14 * r(), P = Array.from({length: 7}, (_, j) => [.033 * Math.sin(j / 6 * PI) + 1e-4, .033 - .033 * Math.cos(j / 6 * PI)]); t.tour("tissu", x, .003, v, P, 0xd9e04a, 9); }
}

// ------------------------------------------------ le couloir : sol orange, bas de mur vert, plafond en pente
/** Mur blanc à soubassement vert et plinthe blanche, dans un repère posé par « long ». */
function peint(t, l, h, trous = [], v = 0) { mur(t, "enduit", 0, l, .92, h, v, 1, trous, MUR, 1.6); mur(t, "laque", 0, l, .12, .92, v, 1, trous, VERT, 1.6); let a = 0; for (const o of [...trous.filter(o => o.y0 < .1).sort((p, q) => p.s - q.s), {s: l + 1, w: 2}]) { const b = o.s - o.w / 2; if (b - a > .02) t.boite("laque", a, 0, v, b - a, .12, .015, BLANC, "bf"); a = o.s + o.w / 2; } }
const spot = (t, x, y, v, c = [1.2, 1.15, 1.05]) => { t.cylindre("laque", x, y - .012, v, .1, .012, BLANC, 16, false); nappe(t, "veille", (s, k) => [x + .085 * k * Math.cos(s * 2 * PI), y - .012, v + .085 * k * Math.sin(s * 2 * PI)], 16, 1, c, BAS, true); };
function porte(t, s, w, c = 0xe9e4da, v = .01) { t.boite("laque", s - w / 2 + .01, .01, v, w - .02, 2.08, .04, c, "b"); t.boite("metal", s + w / 2 - .2, 1.02, v + .04, .13, .03, .05, GRIS, ""); }
function couloir(t, vitres) {
  const {x0, x1, v0, v1} = CO, w = x1 - x0; t.pan("enduit", [x0, 0, v0], [w, 0, 0], [0, 0, v1 - v0], HA, ORANGE, 1.4); t.pan("enduit", [x1, 0, 16.3], [CLUB.x1 - x1, 0, 0], [0, 0, CLUB.v1 - 16.3], HA, ORANGE, 1.4); t.pan("enduit", [x1, 0, 11.4], [BAR.x0 - x1, 0, 0], [0, 0, 4.9], HA, ORANGE, 1.4);
  t.pan("dalle", [x0, PLAF(x0), v0], [w, PLAF(x1) - PLAF(x0), 0], [0, 0, v1 - v0], [.28, -.96, 0], PLAFOND, 1.8); for (let v = 4; v < 37; v += 5.5) { const x = -2.2; t.boite("laque", x - .1, PLAF(x) - .1, v - .7, .2, .06, 1.4, BLANC, "b"); t.pan("veille", [x - .09, PLAF(x) - .101, v - .69], [.18, 0, 0], [0, 0, 1.38], BAS, [1, .98, .92]); }
  // le mur des halles : une porte ouverte sur le premier court, une autre fermée, panneaux et bancs
  long(t, [x0, v1], [x0, v0], l => { const s = v => v1 - v, h = PLAF(x0) + .03; peint(t, l, h, [{s: s(PORTE), w: 1, y0: 0, y1: 2.15}, {s: s(30), w: 1, y0: 0, y1: 2.1}]); porte(t, s(30), 1, 0xe9e4da, -.06); for (const p of [PORTE, 30]) { for (const z of [-.56, .5]) t.boite("bois", s(p) + z, 0, 0, .06, 2.2, .03, PIN, "bf"); t.boite("bois", s(p) - .56, 2.13, 0, 1.12, .07, .03, PIN, ""); }
    for (const v of [11, 24]) { t.boite("bois", s(v) - 1.6, 1.25, .01, 3.2, 1.15, .03, PIN, "f"); t.boite("tissu", s(v) - 1.54, 1.31, .03, 3.08, 1.03, .015, 0x6f8f6a, "f"); for (let i = 0; i < 12; i++) t.pan("uni", [s(v) - 1.4 + (i % 6) * .5, 1.4 + (i / 6 | 0) * .47, .05], [.3, 0, 0], [0, .38, 0], [0, 0, 1], [BLANC, 0xf0c98a, 0xcfe0d2, 0xf4efe0][(i * 5) % 4]); } });
  for (const v of [10.7, 23.8]) { t.dans(x0 + .02, 0, v, -PI / 2); MEUBLES.banc(t, {l: 3.2, c: PIN}); t.fin(); } for (const [v, n] of [[PORTE - .5, 1], [PORTE + .5, -1]]) t.pan("enduit", [SUD, 0, v], [x0 - SUD, 0, 0], [0, 2.15, 0], [0, 0, n], MUR); t.pan("enduit", [SUD, 2.15, PORTE - .5], [x0 - SUD, 0, 0], [0, 0, 1], BAS, MUR); t.pan("enduit", [SUD, .002, PORTE - .5], [x0 - SUD, 0, 0], [0, 0, 1], HA, 0x5a4a30);
  // le mur du club, à l'ouest : fenêtre étroite, deux niches de porte
  long(t, [x1, v0], [x1, 11.4], l => { const s = v => v - v0, T = NICHES.map(([a, b]) => ({s: s((a + b) / 2), w: b - a, y0: 0, y1: 2.25})); peint(t, l, 2.67, [...T, {s: s(9.6), w: .6, y0: .92, y1: 2.15}]); t.boite("laque", s(9.3), .92, -.06, .6, 1.23, .05, NOIR, "bf"); t.pan("laque", [s(9.36), .98, -.005], [.48, 0, 0], [0, 1.11, 0], [0, 0, 1], 0x3a4a4c);
    for (const [i, [a, b]] of NICHES.entries()) { const A = s(a), B = s(b), d = VE.x0 - x1 - .06; for (const [p, n] of [[A, 1], [B, -1]]) { t.pan("enduit", [p, .92, -d], [0, 0, d], [0, 1.33, 0], [n, 0, 0], MUR); t.pan("laque", [p, .12, -d], [0, 0, d], [0, .8, 0], [n, 0, 0], VERT); t.pan("laque", [p, 0, -d], [0, 0, d], [0, .12, 0], [n, 0, 0], BLANC); } t.pan("enduit", [A, 2.25, -d], [B - A, 0, 0], [0, 0, d], BAS, MUR); t.pan("enduit", [A, .001, -d], [B - A, 0, 0], [0, 0, d + .03], HA, ORANGE, 1.4); t.dans(A, 0, -d, 0); const m = (B - A) / 2, O = {s: m, w: 1, y0: 0, y1: 2.1}; mur(t, "enduit", 0, B - A, 0, 2.25, 0, 1, [O], MUR); if (i) { t.pan("laque", [m + .5, .02, .01], [0, 0, .5], [0, 2.05, 0], [-1, 0, 0], VERT); t.pan("laque", [m + .53, .02, .01], [0, 0, .5], [0, 2.05, 0], [1, 0, 0], VERT); t.pan("laque", [m + .5, .02, .51], [.03, 0, 0], [0, 2.05, 0], [0, 0, 1], VERT); } else porte(t, m, 1, VERT, -.05); t.fin(); } });
  // à l'est : le mur du club continue, puis le mur du bout
  long(t, [x1, CLUB.v1], [x1, v1], l => { peint(t, l, 2.67, [{s: 3, w: 1, y0: 0, y1: 2.1}, {s: 7.5, w: 1, y0: 0, y1: 2.1}]); for (const s of [3, 7.5]) porte(t, s, 1, VERT, -.05); }); const bout = (v, n) => { t.tri("enduit", [[x1, 2.67, v], [x0, 2.67, v], [x0, PLAF(x0), v]], MUR, Array(3).fill([0, 0, n])); }; long(t, [x1, v1], [x0, v1], l => { peint(t, l, 2.67); porte(t, 2.1, .95, 0x2f6f4a); porte(t, 3.08, .95, 0x2f6f4a); t.boite("veille", 2.35, 2.25, .01, .5, .18, .04, [.03, .32, .12]); }); bout(v1, -1);
  // au-dessus des ouvertures du club : retombée blanche du plafond bas
  t.pan("enduit", [x1, BAS_, 11.4], [0, 0, CLUB.v1 - 11.4], [0, .17, 0], [-1, 0, 0], MUR, 2);
  // la baie de l'ouest : montants noirs, imposte pleine, triangle vitré
  vitres.b.push([[x0, 0, v0 - .02], [w, 0, 0], [0, 2.1, 0], [0, 0, 1]]); const n = 6; for (let i = 0; i < n; i++) { const a = x0 + w * i / n; vitres.b.push([[a, 2.45, v0 - .02], [w / n, 0, 0], [0, PLAF(a) - 2.44, 0], [0, 0, 1]]); } t.boite("metal", x0, 2.1, v0, w, .35, .06, 0x26292b, "bf"); t.barre("metal", [x0, PLAF(x0) - .03, v0 + .03], [x1, PLAF(x1) - .03, v0 + .03], .07, NOIR);
  for (const x of [x0 + .04, -3.5, -1.66, x1 - .04]) t.boite("metal", x - .04, 0, v0, .08, PLAF(x) - .03, .08, NOIR, "bh"); for (const x of [-2.58]) t.boite("metal", x - .03, 0, v0, .06, 2.1, .06, NOIR, "bh"); t.boite("metal", x0, 0, v0, w, .06, .05, NOIR, "b"); for (const x of [-2.5, -2.7, -1.54]) t.boite("metal", x, .95, v0 + .06, .04, .3, .05, 0xd8dada, ""); t.boite("uni", x0, .06, v0 - .4, w, .001, .37, 0x777468, "bgdaf");
  t.cylindre("laque", -.12, 0, 1.9, .16, .02, NOIR, 16); t.barre("metal", [-.12, 0, 1.9], [-.12, 1.35, 1.9], .035, NOIR); t.boite("laque", -.21, 1.2, 1.84, .18, .34, .12, 0x5b6063, ""); t.tour("laque", -.12, 0, 2.6, [[.11, 0], [.15, .32], [.14, .32], [.1, .04], [0, .04]], 0x3b2b20, 16);
  t.dans(x0 + .4, 0, 1.5, 0); MEUBLES.ficus(t, {h: 1.7}, hasard(5)); t.fin();
}

// ------------------------------------------------ le club : salle, poteau, comptoir, lave-mains
function club(t) {
  const {x1, v1} = CLUB, X = CO.x1; t.pan("dalle", [X, BAS_, 11.4], [BAR.x1 - X, 0, 0], [0, 0, v1 - 11.4], BAS, PLAFOND, 1.8); for (const [x, v] of [[2.2, 18.4], [2.2, 21.4], [2.2, 24.4], [.9, 13]]) spot(t, x, BAS_, v);
  long(t, [x1, 16.8], [x1, v1], l => { peintBlanc(t, l); t.dans(1.1, .16, 0, 0); MEUBLES.radiateur(t, {l: 1.3, h: .8}); t.fin(); t.boite("uni", .5, 1.5, .005, .32, .42, .01, 0xe8e4dc, "f"); t.pan("uni", [.54, 1.62, .017], [.24, 0, 0], [0, .16, 0], [0, 0, 1], 0x5c5a56); t.boite("bois", 3, 1.2, .01, 2.6, 1.1, .03, PIN, "f"); for (let i = 0; i < 8; i++) t.pan("uni", [3.12 + (i % 4) * .62, 1.3 + (i / 4 | 0) * .48, .045], [.42, 0, 0], [0, .36, 0], [0, 0, 1], [0xe7a25a, BLANC, 0x87a98a, 0xd8cdb8][(i * 3) % 4]); });
  long(t, [x1, v1], [X, v1], l => peint(t, l, BAS_)); t.pan("enduit", [X, 0, v1], [0, 0, .001], [0, BAS_, 0], [-1, 0, 0], MUR);
  // le poteau large, blanc et vert, avec ses interrupteurs et son affichette
  for (const [A, C] of [[[.8, 16.3], [.2, 16.3]], [[.2, 16.3], [.2, 14.7]], [[.2, 14.7], [.8, 14.7]], [[.8, 14.7], [.8, 16.3]]].map(([A, C]) => [C, A])) long(t, A, C, l => peint(t, l, BAS_)); t.boite("uni", .36, 1.5, 16.3, .22, .3, .006, 0xf7f7f3, "f"); t.boite("uni", .42, 1.62, 16.306, .1, .05, .002, 0x4a7f96, "f"); for (const v of [16.1, 15.7]) t.boite("laque", .185, 1.18, v - .04, .015, .08, .08, 0xe4e0d6, "d");
  // le renfoncement du lave-mains
  long(t, [X, 11.4], [BAR.x0, 11.4], l => { peint(t, l, BAS_); t.boite("metal", .3, .96, .01, .42, .3, .03, 0xb9bdbe, "f"); t.boite("metal", .28, .78, .01, .46, .2, .36, 0xb3b7b8, "b"); t.pan("metal", [.32, .981, .05], [.38, 0, 0], [0, 0, .28], HA, 0x6f7476); t.tube("metal", [[.51, 1.06, .04], [.51, 1.14, .1], [.51, 1.1, .2]], .014, GRIS, 8); t.tube("metal", [[.51, .78, .16], [.51, .56, .16], [.51, .5, .1], [.51, .56, .03]], .02, 0x8d9092, 8); });
  long(t, [BAR.x0, 11.4], [BAR.x0, BAR.v0], l => peint(t, l, BAS_)); comptoir(t);
  // deux tables et leurs chaises, un tabouret haut noir devant le bar
  for (const [x, v] of TABLES) { t.cylindre("bois", x, .72, v, .45, .035, PIN, 28); t.cylindre("metal", x, .02, v, .035, .7, NOIR, 10); t.cylindre("metal", x, 0, v, .24, .02, NOIR, 20); for (const a of [.6, 2.7, 4.8]) { t.dans(x + .8 * Math.sin(a), 0, v + .8 * Math.cos(a), PI - a); coque(t, .44); t.fin(); } } for (const [x, v, a] of [[1.15, 16.55, -1.2]]) { t.dans(x, 0, v, a); coque(t, .74); t.fin(); }
}
const peintBlanc = (t, l) => { mur(t, "enduit", 0, l, 0, BAS_, 0, 1, [], MUR, 1.6); t.boite("laque", 0, 0, 0, l, .12, .015, BLANC, "bf"); };
/** Chaise ou tabouret à coque noire, assise à la hauteur h ; le dossier est du côté v négatif. */
function coque(t, h) { const P = [[-.22, .27], [-.205, .12], [-.15, .02], [0, 0], [.17, .01], [.21, -.02]]; nappe(t, "feuille", (s, k) => { const i = k * (P.length - 1), a = Math.min(P.length - 2, i | 0), f = i - a, q = 2 * s - 1; return [q * .215 * (1 - .25 * Math.max(0, .3 - k)), h + P[a][1] + (P[a + 1][1] - P[a][1]) * f + .05 * q * q * (k < .5 ? 1 : .4), P[a][0] + (P[a + 1][0] - P[a][0]) * f + (k < .4 ? .05 * q * q : 0)]; }, 8, 10, 0x2b2a2b, [0, .8, .6]); for (const x of [-1, 1]) for (const v of [-1, 1]) t.tube("metal", [[x * .12, h - .01, v * .11], [x * .21, 0, v * .2]], .011, NOIR, 6); if (h > .6) { const e = .172; t.tube("metal", [[-e, .3, -e], [e, .3, -e], [e, .3, e], [-e, .3, e], [-e, .3, -e]], .009, NOIR, 6); } }
function comptoir(t) {
  const {x0, v0, v1} = BAR, face = (A, C) => long(t, A, C, l => { t.pan("laque", [0, 0, 0], [l, 0, 0], [0, .12, 0], [0, 0, 1], BLANC); t.pan("laque", [0, .12, 0], [l, 0, 0], [0, .8, 0], [0, 0, 1], VERT, 1.5); t.boite("uni", 0, .92, -.02, l, .21, .03, PIN, "b"); for (const y of [.985, 1.065]) t.pan("uni", [0, y, .011], [l, 0, 0], [0, .004, 0], [0, 0, 1], 0xc79b5c); });
  face([x0, v0], [x0, v1]); face([x0, v1], [2.42, v1]); t.boite("uni", x0 - .06, 1.13, v0, .56, .045, v1 - v0 + .06, PIN, ""); t.boite("uni", x0 + .5, 1.13, v1 - .5, .24, .045, .56, PIN, ""); t.pan("enduit", [x0 + .3, 0, v0], [0, 0, v1 - v0 - .3], [0, 1.13, 0], [1, 0, 0], 0xe6dccb, 2); t.pan("enduit", [x0 + .3, 0, v1 - .3], [.42, 0, 0], [0, 1.13, 0], [0, 0, -1], 0xe6dccb); t.pan("enduit", [2.42, 0, v1 - .3], [0, 0, .3], [0, 1.13, 0], [1, 0, 0], 0xe6dccb);
  t.boite("laque", 2.46, .02, v1 - .05, .6, 1.14, .04, VERT, ""); t.tube("metal", [[2.56, .98, v1], [2.56, .98, v1 + .05], [2.7, .98, v1 + .05]], .011, 0xc9cccd, 8); t.boite("uni", 3.07, 0, v1 - .12, .05, 1.2, .17, PIN, ""); t.boite("uni", 3.78, 0, v1 - .3, .05, 1.2, .35, PIN, ""); t.boite("uni", 3.02, 1.2, v1 - .3, .9, .045, .39, PIN, "");
  long(t, [3.3, 16.8], [CLUB.x1, 16.8], l => peintBlanc(t, l)); long(t, [3.3, 15.75], [3.3, 16.8], l => peintBlanc(t, l)); long(t, [3.55, 15.75], [3.3, 15.75], l => peintBlanc(t, l)); t.boite("bois", x0 + .02, 1.176, 16.3, .3, .004, .22, 0xf0ede4, "b");
}
function bar(t) {
  const {x1, v0} = BAR, C = 0xf4eee4; t.pan("enduit", [BAR.x0, 0, v0], [x1 - BAR.x0, 0, 0], [0, 0, 4.7], HA, ORANGE, 1.4); long(t, [BAR.x0, v0], [x1, v0], l => { mur(t, "enduit", 0, l, 0, BAS_, 0, 1, [], C, 1.4); const n = 2.2; nappe(t, "uni", (s, k) => [n + .17 * k * Math.cos(s * 2 * PI), 1.98 + .17 * k * Math.sin(s * 2 * PI), .03], 28, 1, NOIR, [0, 0, 1], true); t.tube("laque", Array.from({length: 25}, (_, i) => [n + .17 * Math.cos(i / 12 * PI), 1.98 + .17 * Math.sin(i / 12 * PI), .025]), .012, 0x26282a, 6); for (let i = 0; i < 12; i++) t.barre("uni", [n + .13 * Math.cos(i / 6 * PI), 1.98 + .13 * Math.sin(i / 6 * PI), .034], [n + .155 * Math.cos(i / 6 * PI), 1.98 + .155 * Math.sin(i / 6 * PI), .034], .008, BLANC); t.barre("uni", [n, 1.98, .036], [n + .08, 1.94, .036], .012, BLANC); t.barre("uni", [n, 1.98, .036], [n - .06, 2.09, .036], .009, BLANC);
    // le plan du fond : machine à café, cafetière, four, bouteilles
    t.boite("laque", 0, 0, 0, l, .9, .58, 0xeceae4, "bf"); for (let i = 0; i < 6; i++) { t.pan("laque", [i * l / 6 + .01, .1, .582], [l / 6 - .02, 0, 0], [0, .76, 0], [0, 0, 1], 0xf6f4ef); t.boite("metal", i * l / 6 + .2, .78, .584, .16, .015, .02, GRIS, ""); } t.pan("laque", [0, .1, .578], [l, 0, 0], [0, .8, 0], [0, 0, 1], 0xc9c6be); t.boite("bois", 0, .9, 0, l, .04, .62, PIN, ""); t.coussin("laque", 2.95, .94, .3, .2, .32, .28, .05, NOIR); t.coussin("laque", 3.35, .94, .3, .16, .3, .22, .03, NOIR); t.boite("laque", 1.5, .94, .1, .5, .3, .38, 0xf0f0ec, "b"); t.pan("uni", [1.54, .98, .485], [.32, 0, 0], [0, .22, 0], [0, 0, 1], 0x2a2d30); for (let i = 0; i < 5; i++) t.tour("laque", .3 + i * .16, .94, .25, [[.035, 0], [.035, .17], [.012, .22], [.012, .27]], [0x2f5a35, 0x7a3a1e, 0x2f5a35, 0xc9a23a, 0x5a1e22][i], 10); });
  long(t, [x1, v0], [x1, 16.8], l => mur(t, "enduit", 0, l, 0, BAS_, 0, 1, [], C, 1.4)); long(t, [x1, 16.8], [3.3, 16.8], l => mur(t, "enduit", 0, l, 0, BAS_, 0, 1, [], C, 1.4)); t.pan("enduit", [3.55, 0, 15.75], [0, 0, 1.05], [0, BAS_, 0], [1, 0, 0], C, 1.4);
  // le téléviseur dans l'angle, les spots, le réfrigérateur
  t.dans(x1 - .4, 1.72, v0 + .42, -PI / 4 + PI / 8); t.boite("laque", -.42, 0, 0, .84, .5, .05, NOIR, ""); t.pan("uni", [-.39, .03, .052], [.78, 0, 0], [0, .44, 0], [0, 0, 1], 0x17191c); t.barre("metal", [0, .25, 0], [.1, .25, -.38], .04, NOIR); t.fin(); for (const [x, v] of [[2.5, 13.4], [3.6, 13.4], [4.6, 13.4], [2.6, 15.2], [4.6, 15.4]]) spot(t, x, BAS_, v); t.dans(x1 - .02, 0, 15.2, PI / 2); MEUBLES.frigo(t); t.fin();
}

// ------------------------------------------------ le vestiaire et sa douche carrelée
function vestiaire(t) {
  const {x0, x1, v0, v1} = VE, H = BAS_, C = 0xffffff; t.pan("carrelage", [x0, 0, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], HA, 0xa9a59c, 1.2); t.pan("enduit", [x0, H, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], BAS, 0xf2ece2, 1.2); for (const [x, v] of [[2, 7], [4, 7], [4.4, 9.8], [2, 9.8]]) spot(t, x, H, v);
  const M = [[[x0, v0], [x1, v0], []], [[x1, v0], [x1, v1], []], [[x1, v1], [x0, v1], []], [[x0, v1], [x0, v0], [{s: v1 - 7.3, w: 1, y0: 0, y1: 2.1}]]]; for (const [i, [A, B, T]] of M.entries()) long(t, A, B, l => { mur(t, "carreaux", 0, l, 0, i === 1 || i === 2 ? H : 2.1, 0, 1, T, C, 1); if (!i || i === 3) mur(t, "enduit", 0, l, 2.1, H, 0, 1, [], MUR); });
  for (const [v, n] of [[6.8, 1], [7.8, -1]]) t.pan("enduit", [x0 - .06, 0, v], [.06, 0, 0], [0, 2.1, 0], [0, 0, n], MUR); t.pan("carrelage", [x0 - .06, .001, 6.8], [.06, 0, 0], [0, 0, 1], HA, 0xa9a59c);
  // bancs et patères
  long(t, [x0, v0], [x1, v0], l => { t.boite("bois", .2, .42, .05, l - .4, .04, .36, PIN, ""); for (const s of [.4, 1.6, 2.8, 4]) t.boite("metal", s, 0, .1, .04, .42, .26, GRIS, "bh"); t.boite("bois", .2, 1.6, 0, l - .4, .1, .025, PIN, "f"); for (let i = 0; i < 12; i++) t.tube("metal", [[.4 + i * .32, 1.65, .02], [.4 + i * .32, 1.62, .09], [.4 + i * .32, 1.68, .11]], .009, NOIR, 6); }); t.boite("bois", 2.6, .42, 5.9, .7, .04, 2, PIN, ""); for (const v of [6.1, 7.7]) t.boite("metal", 2.7, 0, v, .5, .42, .04, GRIS, "bh");
  long(t, [x0, 10.7], [x0, 8.3], () => { t.boite("laque", .2, .78, .01, 2, .12, .46, 0xf5f5f1, ""); for (const s of [.7, 1.7]) { t.pan("laque", [s - .2, .901, .1], [.4, 0, 0], [0, 0, .28], HA, 0xb9bdbd); t.tube("metal", [[s, .9, .06], [s, 1.02, .08], [s, 1, .18]], .012, 0xc9cccd, 8); } t.pan("miroir", [.3, 1.1, .008], [1.8, 0, 0], [0, .85, 0], [0, 0, 1], 0xffffff); });
  // la douche : cloison, colonne grise, flexible, barre d'appui coudée, siège rabattu
  for (const [x, n] of [[3.8, -1], [3.9, 1]]) t.pan("carreaux", [x, 0, 8.6], [0, 0, v1 - 8.6], [0, 2.1, 0], [n, 0, 0], C, 1); t.pan("laque", [3.8, 0, 8.6], [.1, 0, 0], [0, 2.1, 0], [0, 0, -1], BLANC); t.pan("laque", [3.8, 2.1, 8.6], [.1, 0, 0], [0, 0, v1 - 8.6], HA, BLANC); t.boite("metal", 4.4, .004, 9.9, .16, .004, .16, 0xb9bdbd, "b");
  long(t, [x1, v1], [3.9, v1], () => { const s = .62; t.boite("metal", s - .12, 1.05, 0, .24, .95, .07, 0xa9a9a4, ""); t.boite("laque", s - .045, 1.16, .07, .09, .42, .006, 0x55585a, "f"); for (const y of [1.24, 1.38, 1.76]) t.coussin("metal", s, y - .025, .095, .05, .05, .05, .02, 0xe0e2e2); t.tube("metal", [[s - .04, 1.96, .13], [s - .1, 1.9, .1], [s - .14, 1.7, .08], [s - .17, 1.4, .07], [s - .19, 1.1, .07], [s - .18, .86, .08], [s - .13, .71, .09], [s - .05, .67, .09], [s + .03, .74, .08], [s + .075, .9, .06], [s + .08, 1.05, .04]], .009, 0xc4c7c7, 8); t.tour("metal", s + .05, 1.93, .16, [[.0, 0], [.055, .01], [.04, .04], [0, .05]], 0xd5d8d8, 14);
    t.tube("laque", [[s + .22, 2.05, .03], [s + .22, 2.05, .08], [s + .22, .98, .08], [s + .18, .92, .08], [s - .3, .92, .08], [s - .3, .92, .02]], .018, BLANC, 10); for (const p of [[s + .22, 2.05], [s - .3, .92]]) t.boite("laque", p[0] - .035, p[1] - .035, 0, .07, .07, .015, BLANC, "f"); });
  t.boite("laque", x1 - .42, .46, 9.75, .38, .035, .45, BLANC, ""); for (const v of [9.8, 10.12]) t.barre("metal", [x1 - .01, .2, v], [x1 - .36, .46, v], .025, GRIS);
}
