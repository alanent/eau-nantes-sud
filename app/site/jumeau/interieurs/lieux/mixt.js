// Mixt, l'ancien Grand T, rue du Général-Buat : la cour et sa charpente de bois, le hall aux lustres d'ampoules, la grande salle et sa cage de scène.
// Mesuré : l'emprise (BD TOPO de 2026, après travaux) ; au LiDAR, le volume de la salle (25 m sur 25, toit à 32,3 m NGF) et celui de la cage de scène
// (30 m sur 12,5, toit à 39 m), les sols dehors (23,3 m côté hall, 20,2 m derrière la scène). Ce relevé du ciel date d'avant les travaux : le hall n'y figure pas.
// Vu sur les photos publiées en octobre 2025, avant la réouverture de décembre : fauteuils bordeaux à coque de bois en rangs courbes, plateau de bois sombre, mur de briques noires,
// guides des contrepoids, mur de bois brun près du cadre ; baies à montants sombres, béton, poutres de bois, deux lustres d'ampoules à six anneaux ; mur blanc et charpente dehors.
// Supposé : le plan du hall et de la cour, le nombre de rangs, les allées, la pente, le niveau du plateau (celui du sol à l'arrière), le plafond, la régie, les passerelles et les perches.
import * as THREE from "three";
import {Marche, lin} from "../moteur.js";
import {garde, hasard, jour, lieuDe, mur, nappe, salle, tableau} from "./outils.js";

const {sin, cos, min, max, sqrt, hypot, asin, acos, abs, ceil, floor, PI} = Math;
const HA = [0, 1, 0], BAS = [0, -1, 0], AV = [0, 0, 1], AR = [0, 0, -1], GD = [-1, 1];
const NOIR = 0x1b1a1b, CADRE = 0x26292b, BETON = 0x8d8f8e, BLANC = 0xe9e7e0, BOIS = 0xc08a54, BRUN = 0x5c3a29, BORDEAUX = 0x7f343c, COQUE = 0x4c2d1f, ACCOUDOIR = 0xa9835c, GRIS = 0x8f9498, PLATEAU = 0x4a3a2d;

// la cour, puis le hall ; XP : la porte vitrée du hall
const CX0 = -16.5, CX1 = 12, VH = 5, HX0 = -22, HX1 = 12, HV1 = 15.8, HH = 5.95, HC = 6.4, XP = -9.02, LP = 1.85, HL = 4.2, OUV = 4.3;
// la salle, d'axe X = A0 ; les rangs tournent autour de (A0, VF)
const A0 = -10.5, DL = 12.5, SV0 = 17.3, VCAD = 42, VF = 50, R0 = 12.1, PAS = .9, N = 22, BASSE = -4.2, MONTE = 4.2 / (N - 1), PLAF = 8, ALLEE = .2, PORTE = 6;
// la scène : cadre, nez, cage
const YS = -3.2, NEZ = 40.9, DC = 8.6, HCAD = 5.2, GX0 = -26, GX1 = 4, GV1 = 54.5, GH = 15.1;

const RANGS = Array.from({length: N}, (_, i) => ({R: R0 + PAS * i, y: BASSE + MONTE * max(0, i - 1)}));
const lim = R => min(asin(min(1, (DL - .35) / R)), acos(min(1, (VF - 38.9) / R)));
const Q = (R, p) => [A0 + R * sin(p), VF - R * cos(p)];
/** Altitude du gradin en un point, en pente douce d'un rang à l'autre. */
const gradin = (x, v) => min(0, max(BASSE, BASSE + MONTE * ((hypot(x - A0, VF - v) - R0) / PAS - 1)));
/** Un rang : trois blocs de fauteuils entre les deux allées ; [angle du centre, demi-angle, nombre]. */
function blocs({R}) { const L = lim(R), g = .62 / R, w = .53 / R, B = []; for (const [a, b] of [[-L, -ALLEE - g], [-ALLEE + g, ALLEE - g], [ALLEE + g, L]]) { const n = floor((b - a) / w + 1e-6); if (n > 1) B.push([a < -ALLEE ? b - n * w / 2 : b > ALLEE ? a + n * w / 2 : 0, n * w / 2, n]); } return B; }
const PLACES = RANGS.reduce((s, g) => s + blocs(g).reduce((u, b) => u + b[2], 0), 0);

// un fauteuil : coque de bois, dossier et assise bordeaux ; [matière, teinte (0 velours, 1 coque, 2 accoudoir), éclat, normale, quatre points]
const DOS = [[-.24, 0], [0, .035], [.24, 0]]; // le dossier est creusé : son milieu recule de 3,5 cm
const FAUTEUIL = [
  ...[0, 1].flatMap(i => { const [[a, e], [b, f]] = [DOS[i], DOS[i + 1]], n = i ? -.14 : .14; return [
    ["velours", 0, 1, [n, .18, .97], [a, .42, -.15 - e], [b, .42, -.15 - f], [b, .95, -.25 - f], [a, .95, -.25 - e]],
    ["bois", 1, .9, [-n, -.18, -.97], [a, .22, -.18 - e], [b, .22, -.18 - f], [b, .945, -.30 - f], [a, .945, -.30 - e]],
    ["velours", 0, .9, [-n, .3, -.94], [a, .945, -.30 - e], [b, .945, -.30 - f], [b, .965, -.29 - f], [a, .965, -.29 - e]],
    ["velours", 0, 1.25, HA, [a, .965, -.29 - e], [b, .965, -.29 - f], [b, .95, -.25 - f], [a, .95, -.25 - e]]]; }),
  ["bois", 1, 1, [-1, 0, 0], [-.24, .22, -.18], [-.24, .42, -.15], [-.24, .95, -.25], [-.24, .965, -.29]],
  ["bois", 1, 1, [1, 0, 0], [.24, .22, -.18], [.24, .42, -.15], [.24, .95, -.25], [.24, .965, -.29]],
  ["velours", 0, 1.1, [0, .97, -.2], [-.22, .43, -.18], [.22, .43, -.18], [.215, .52, .27], [-.215, .52, .27]],
  ["bois", 1, 1.1, [0, .3, .95], [-.215, .52, .27], [.215, .52, .27], [.215, .45, .285], [-.215, .45, .285]],
  ["bois", 1, .7, [0, -.97, .2], [-.22, .36, -.13], [.22, .36, -.13], [.215, .45, .285], [-.215, .45, .285]]];
const joue = x => [[x, 0, -.2], [x, 0, .1], [x, .63, .2], [x, .63, -.24]], JG = joue(-.29), JD = joue(-.24);
const JOUE = [[1, 1, [-1, 0, 0], ...JG], [1, 1, [1, 0, 0], ...JD], [1, 1.1, AV, JG[1], JD[1], JD[2], JG[2]], [2, 1, HA, JG[3], JD[3], JD[2], JG[2]]];
/** Un quadrilatère tourné vers n. */
function facette(t, q, n, p, c) { const o = q.n; for (const [x, y, v] of p) t.som(q, x, y, v, n[0], n[1], n[2], x + v, y, c); const [a, b, d] = p, u = b.map((w, i) => w - a[i]), e = d.map((w, i) => w - a[i]), s = (u[1] * e[2] - u[2] * e[1]) * n[0] + (u[2] * e[0] - u[0] * e[2]) * n[1] + (u[0] * e[1] - u[1] * e[0]) * n[2] < 0; s ? q.I.push(o, o + 1, o + 2, o, o + 2, o + 3) : q.I.push(o, o + 2, o + 1, o, o + 3, o + 2); }

/** Une ampoule de verre, lisse, accrochée par son col : rayon b, hauteur h. Le verre clair a des reflets en bandes ; le col est toujours plus sombre. */
const GALBE = [[.05, 0, -1], [.66, .1, -.72], [1, .38, 0], [.74, .7, .5], [.34, .97, .35]], COTES = 8;
function ampoule(t, m, x, y, v, b, h, c) {
  const q = t.de(m), o = q.n; c = lin(c); GALBE.forEach(([k, z, ny], j) => { const e = sqrt(1 - ny * ny); for (let i = 0; i <= COTES; i++) { const a = i / COTES * 2 * PI, g = m === "voile" ? [.35, 1.5, .5, .8][(i + j) % 4] : m === "veille" ? 1 : [.82, 1.1, 1.05, .74, .38][j] * (1 + .16 * cos(a - 2)); t.som(q, x + b * k * cos(a), y + h * z, v + b * k * sin(a), e * cos(a), ny, e * sin(a), a, z, c.map(w => w * g)); } });
  for (let j = 0; j + 1 < GALBE.length; j++) for (let i = 0; i < COTES; i++) { const a = o + j * (COTES + 1) + i, d = a + COTES + 1; q.I.push(a, a + 1, d + 1, a, d + 1, d); }
}
const LUSTRES = [[-10.9, 7.4], [-11.8, 11.6]], BAS_LUSTRE = 2.12;
/** Un lustre : six anneaux empilés, chacun couvert de trois cercles d'ampoules claires, laiteuses ou allumées. */
function lustre(t, r, x, v, halos) {
  for (let k = 0; k < 6; k++) { const R = .47 + .042 * k, y = BAS_LUSTRE + .2 + .335 * k;
    for (const q of [1, .74, .45]) t.tube("laque", Array.from({length: 25}, (_, i) => [x + R * q * cos(i / 24 * 2 * PI), y, v + R * q * sin(i / 24 * 2 * PI)]), q === 1 ? .013 : .008, NOIR, 4);
    for (let i = 0; i < 6; i++) { const a = i / 6 * PI + k; t.barre("laque", [x - R * cos(a), y, v - R * sin(a)], [x + R * cos(a), y, v + R * sin(a)], .014, NOIR); }
    for (const [q, n, bas] of [[1.04, 30, .03], [.97, 26, .13], [.8, 20, .07], [.55, 13, .1]]) for (let i = 0; i < n; i++) { // quatre cercles d'ampoules, à des hauteurs différentes
      const a = (i + .7 * r()) / n * 2 * PI + k, d = R * q + .04 * (r() - .5), X = x + d * cos(a), V = v + d * sin(a), b = r() < .2 ? .052 + .012 * r() : .036 + .012 * r(), h = b * (r() < .3 ? 2 : 2.6), Y = y - bas - .04 * r() - h, s = r();
      const allumee = s < .13, chaud = s < .085, [m, c] = allumee ? ["veille", chaud ? 0xffe2b0 : 0xffffff] : s < .56 ? ["laque", s < .28 ? 0xf2ece0 : s < .42 ? 0xe2cfae : 0xa9a59c] : ["voile", 0xffffff];
      ampoule(t, m, X, Y, V, b, h, c); t.barre("laque", [X, Y + h * .97, V], [X, y, V], .022, 0x5d5852); if (allumee) halos.push([X, Y + h * .4, V, chaud]); } }
  const haut = BAS_LUSTRE + .2 + .335 * 5; for (let i = 0; i < 4; i++) { const a = i * PI / 2 + .4; t.barre("laque", [x + .66 * cos(a), haut, v + .66 * sin(a)], [x, 4.75, v], .014, NOIR); } t.barre("laque", [x, 4.7, v], [x, HH, v], .02, NOIR);
}

export default l => {
  const M = new Marche(), r = hasard(1984), haut = M.haut; M.haut = (z, x, v) => typeof z.h === "function" ? z.h(x, v) : haut.call(M, z, x, v);
  const cour = salle(CX0, CX1, 0, VH, 0, HC, {lueur: 2.2}), hall = salle(HX0, HX1, VH, HV1, 0, HH, {lueur: 2.3}), sas = GD.map(s => salle(A0 + s * PORTE - 1, A0 + s * PORTE + 1, HV1, SV0, 0, 2.5)), grande = salle(A0 - DL, A0 + DL, SV0, NEZ, BASSE, PLAF, {lueur: 2.1}), cage = salle(GX0, GX1, NEZ, GV1, YS, GH, {lueur: 2.2});
  const eclats = LUSTRES.map(([x, v]) => salle(x - 1, x + 1, v - 1, v + 1, 2.05, 5)), L = [cour, hall, ...sas, grande, cage, ...eclats], lampe = (p, f, x, y, v) => p.lampes.push({p: [x, y, v], f, veille: true});
  // jour : la cour s'ouvre au ciel, le hall sur la cour ; lampes : lustres, projecteurs du hall, éclairage de service de la salle et du plateau
  jour(cour, [-2.2, HC, 3.8], [14, 0, 0], [0, 0, 1.2], BAS, 1, 5, 1); jour(cour, [0, 2.4, 0], [OUV, 0, 0], [0, 2.4, 0], AV, 1, 2, 2); jour(hall, [0, 2.1, VH], [11.4, 0, 0], [0, 2.1, 0], AV, .75, 6, 1);
  LUSTRES.forEach(([x, v], i) => { lampe(hall, 9, x, 3.1, v); jour(eclats[i], [x, 3, v - 1.4], [1, 0, 0], [0, 1.2, 0], AV, .3, 1, 1); for (let k = 0; k < 3; k++) lampe(eclats[i], .34, x + 1.6 * cos(k * 2.1), 2.6 + .5 * k, v + 1.6 * sin(k * 2.1)); }); for (const x of [-19, -4, 3, 9]) lampe(hall, 5, x, 4.5, 10.5); for (const p of sas) lampe(p, 1.6, (p.x0 + p.x1) / 2, 2.3, (HV1 + SV0) / 2); for (const s of GD) lampe(cour, 1.2, s > 0 ? 7 : -8, 3, 1.2);
  for (const d of [-8, 0, 8]) for (const [v, f] of [[21.5, 15], [30, 19]]) lampe(grande, f, A0 + d, 7, v); for (const s of GD) lampe(grande, 9, A0 + s * 9, 5, 38);
  for (const d of [-10, 0, 10]) lampe(cage, 52, A0 + d, 5.6, 47.5); lampe(cage, 16, A0 + 11, 1.2, 45); lampe(cage, 24, A0, 13.2, 49);

  // où l'on marche
  M.zone(CX0 + .3, .35, CX1 - .3, VH - .35, 0); M.zone(XP - LP / 2 + .32, VH - .6, XP + LP / 2 - .32, VH + .6, 0); M.zone(HX0 + .3, VH + .4, HX1 - .3, HV1 - .3, 0); for (const s of GD) M.zone(A0 + s * PORTE - .62, HV1 - .5, A0 + s * PORTE + .62, SV0 + .5, 0);
  M.forme([[[A0 - DL, SV0], [A0 + DL, SV0], [A0 + DL, VCAD], [A0 + 9, VCAD], [A0 + 9, NEZ], [A0 - 9, NEZ], [A0 - 9, VCAD], [A0 - DL, VCAD]]], gradin);
  for (const g of RANGS) for (const [a, d] of blocs(g)) { const n = ceil(d * g.R / 1.6); for (let i = 0; i < n; i++) { const p = a - d + (2 * i + 1) * d / n; M.bloc(...Q(g.R, p), d * g.R / n, .27, p, g.y - .1, g.y + 1); } }
  M.zone(GX0 + .4, VCAD + .75, GX1 - .75, GV1 - .3, YS); M.zone(A0 - DC + .3, NEZ + .25, A0 + DC - .3, VCAD + 1, YS);
  const MX = A0 - 5.6; M.zone(MX - 1.6, 40.27, MX + .3, 40.63, ["x", MX, BASSE, MX - 1.6, YS]); M.zone(MX - 2.4, 40.27, MX - 1.5, 41.5, YS); for (let i = 0; i < 6; i++) M.bloc(MX - .267 * (i + .5) - (i > 4 ? .45 : 0), 40.45, i > 4 ? .58 : .13, .42, 0, BASSE, BASSE + (i + 1) / 6 - .12);
  for (const x of [-16.3, -4.45, 4.45, 11.8]) M.bloc(x, 2.7, .12, .12, 0, 0, 4); M.bloc(-10.6, .75, .25, .25, 0, 0, .9); M.bloc(8.4, 13.4, 2.1, .4, 0, 0, 1.1); for (const [x, v] of [[0, 15.3], [-20.5, 15.3], [-10.5, 15.3]]) M.bloc(x, v, 1.1, .24, 0, 0, .5); for (const [x, v] of [[1.5, 8], [5, 7.6], [-18.5, 8.4]]) M.bloc(x, v, .36, .36, 0, 0, 1.1);
  for (let d = -8; d <= 6; d += 14) M.bloc(A0 + d, 53.9, 1.2, .35, 0, YS, YS + 1.1);

  // le halo doux des ampoules allumées, et le verre des baies : à peine un reflet, pour ne pas cacher la cour
  const halos = []; let ephemeres = []; const muet = o => { Object.defineProperty(o, "raycast", {get: () => () => {}, set() {}}); return o; };
  const objets = () => {
    const n = 32, D = new Uint8Array(4 * n * n); for (let i = 0; i < n * n; i++) { const d = hypot(i % n - 15.5, floor(i / n) - 15.5) / 15.5, k = max(0, 1 - d) ** 2.4 * 255; D.set([k, k, k, 255], 4 * i); } const rond = new THREE.DataTexture(D, n, n); rond.needsUpdate = true;
    const O = [true, false].map(chaud => { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(halos.filter(h => h[3] === chaud).flatMap(([x, y, v]) => [x, y, -v]), 3)); const m = new THREE.PointsMaterial({map: rond, color: chaud ? 0xd98a3a : 0x9fb0c4, size: chaud ? .42 : .36, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false}); ephemeres.push(g, m); return muet(new THREE.Points(g, m)); });
    const g = new THREE.PlaneGeometry(CX1 - XP - LP / 2, HL), m = new THREE.MeshBasicMaterial({color: 0xcfe2e6, transparent: true, opacity: .05, depthWrite: false, side: THREE.DoubleSide}), verre = muet(new THREE.Mesh(g, m)); verre.position.set((CX1 + XP + LP / 2) / 2, HL / 2, -VH); ephemeres.push(rond, m); return [...O, verre]; };

  return lieuDe(l, {M, L, top: GH, rayon: 45, vues: ["b"], sonde: () => [0, -3], boite: {x0: GX0, x1: CX1, v0: 0, v1: GV1}, debuts: [[-8.9, 5.75, 0]], objets, quitte() { for (const e of ephemeres) e.dispose(); ephemeres = []; },
    coques: [[HX0 - .5, HX1 + .5, HH + .2, HH + .6, VH + .1, SV0], [A0 - DL - .6, A0 + DL + .6, PLAF + .5, PLAF + .9, SV0 - 1, VCAD], [GX0 - .5, GX1 + .5, GH + .2, GH + .7, VCAD - .5, GV1 + .5], [GX0 - .7, GX0 - .2, BASSE, GH, VCAD - .5, GV1 + .5], [GX1 + .2, GX1 + .7, BASSE, GH, VCAD - .5, GV1 + .5], [GX0, GX1, BASSE, GH, GV1 + .2, GV1 + .7], [A0 - DL - .7, A0 - DL - .2, BASSE, PLAF + .5, SV0, VCAD], [A0 + DL + .2, A0 + DL + .7, BASSE, PLAF + .5, SV0, VCAD], [HX1 + .1, HX1 + .5, 0, HH, VH, SV0], [HX0 - .5, HX0 - .1, 0, HH, VH, SV0]],
    mots: [[-13, -9.6, 6, 13, 1.9, 4.9, "Les lustres d'ampoules", "Une multitude d'ampoules et de globes de verre, claires, laiteuses ou allumées, sur six anneaux empilés. Deux lustres sont visibles sur la photo ; leur place exacte est supposée."],
      [HX0, HX1, VH - .3, HV1 + .5, -1, 7, "Le hall", "Grandes baies à montants sombres, béton et poutres de bois, comme sur une photo publiée en octobre 2025. Le plan, le comptoir et les meubles sont supposés ; le restaurant et la salle Nova ne sont pas montrés. Le relevé aérien date d'avant les travaux et ne montre pas ce hall."],
      [CX0 - 1, CX1 + 1, -1, VH, -1, 7, "La cour et sa charpente", "Dehors, des galeries couvertes en bois relient les bâtiments. On n'en montre qu'un morceau, simplifié, devant le mur blanc vu sur la photo."],
      [GX1 - 1.6, GX1 + 1.5, NEZ, GV1, YS - .5, GH, "Le mur des contrepoids", "Ces rails guident des charges qui équilibrent les décors suspendus. Ils sont dessinés d'après une photo."],
      [GX0 - 1, GX1 + 1, NEZ - .2, GV1 + 1, YS + 4, GH + 1, "La cage de scène", "C'est le plus haut volume du bâtiment : son toit est à 19 mètres au-dessus du plateau supposé. Les passerelles et les perches sont simplifiées."],
      [GX0 - 1, GX1 + 1, NEZ - .2, GV1 + 1, YS - 1.2, YS + 4, "Le plateau", "Un grand plancher de bois sombre, usé par les spectacles, devant un mur de briques noires. Son niveau est supposé."],
      [A0 - DL - 1, A0 + DL + 1, SV0 - .3, VCAD + .1, -5, 9, "La grande salle", `La salle Super compte environ 850 places ; ici, ${PLACES} fauteuils. Le bordeaux, les coques de bois et les rangs courbes viennent d'une photo publiée en octobre 2025, avant la réouverture de décembre. La pente, les allées et le plafond sont supposés.`]],
    dessine(t, vitres) {
      const vue = (vitres.b ||= []), bo = t.boite.bind(t), pan = t.pan.bind(t), ba = t.barre.bind(t), de = p => { t.piece = p; };

      // ------------------------------------------------ la cour : la ville et le ciel autour, le mur blanc, la galerie de bois
      de(cour); const LC = CX1 - CX0; pan("beton", [CX0, 0, -.1], [LC, 0, 0], [0, 0, VH + .1], HA, 0xc3beb4, 2);
      vue.push([[CX0, 0, -.1], [LC, 0, 0], [0, HC, 0], AV], [[CX0, HC, -.1], [LC, 0, 0], [0, 0, VH + .1], BAS]); for (const [x, s] of [[CX0, 1], [CX1, -1]]) { pan("enduit", [x, 0, 0], [0, 0, VH], [0, HL, 0], [s, 0, 0], BLANC, 1.5); vue.push([[x, HL, -.1], [0, 0, VH + .1], [0, HC - HL, 0], [s, 0, 0]]); }
      for (const [a, b] of [[CX0, -OUV], [OUV, CX1]]) { const T = a < 0 ? [{s: -7, w: 1.3, y0: 0, y1: 2.12}, {s: -10, w: .65, y0: 1.15, y1: 2.05}] : [{s: 8.2, w: 1.8, y0: .9, y1: 2.12}]; mur(t, "enduit", a, b, 0, HL, .3, 1, T, BLANC, 1.5); for (const o of T) { tableau(t, "enduit", o, .12, .3, 0xd4d2cb, o.y0 > 0); pan("uni", [o.s - o.w / 2, o.y0, .12], [o.w, 0, 0], [0, o.y1 - o.y0, 0], AV, 0x55646a); for (const x of [o.s - o.w / 2, o.s - .03, o.s + o.w / 2 - .06]) bo("laque", x, o.y0, .12, .06, o.y1 - o.y0, .05, GRIS, "f"); for (const y of [o.y0, o.y1 - .07]) bo("laque", o.s - o.w / 2, y, .12, o.w, .07, .05, GRIS, "f"); }
        bo("metal", a, HL, -.06, b - a, .09, .42, 0xd8dad8, ""); const x = a < 0 ? b : a; pan("enduit", [x, 0, -.1], [0, 0, .4], [0, HL, 0], [a < 0 ? 1 : -1, 0, 0], BLANC); }
      { const corde = x => 3.2 + .09 * max(0, -7 - x), toit = v => 4.98 - .16 * (2.9 - v), VT = 2.7, X = [-16.3, -4.45, 4.45, 11.8]; // poutre treillis et toit léger
        for (const x of X) { bo("bois", x - .11, 0, VT - .11, .22, 4.86, .22, BOIS); bo("metal", x - .13, 0, VT - .13, .26, .12, .26, 0x4a4d4f, "b"); }
        for (const [a, b] of [[-16.3, -7], [-7, 11.8]]) ba("bois", [a, corde(a), VT], [b, corde(b), VT], .13, BOIS, .3); ba("bois", [CX0, 4.76, VT], [CX1, 4.76, VT], .13, BOIS, .24);
        for (let x = -15.6; x < 11.4; x += 1.62) { ba("bois", [x, corde(x) + .1, VT], [x, 4.68, VT], .13, BOIS); ba("bois", [x + .95, 4.68, VT], [x + .08, corde(x) + .14, VT], .1, BOIS, .15); }
        for (let x = -16; x < 12; x += .81) ba("bois", [x, toit(.35) - .06, .32], [x, toit(2.9) - .06, 2.95], .07, BOIS, .13); nappe(t, "planches", (s, k) => [CX0 + LC * s, toit(.3 + 2.7 * k) + .01, .3 + 2.7 * k], 12, 2, 0xd2a470, BAS); nappe(t, "tole", (s, k) => [CX0 + LC * s, toit(.3 + 2.7 * k) + .07, .3 + 2.7 * k], 12, 1, 0xe6e8e6, HA); bo("metal", CX0, 4.88, 2.98, LC, .13, .05, 0xb9bdbd, ""); }
      { const c = NOIR; t.dans(-10.6, 0, .75, .5); bo("laque", -.2, .43, -.2, .4, .03, .4, c, ""); bo("laque", -.2, .62, -.22, .4, .22, .02, c, ""); for (const x of [-.18, .18]) { ba("metal", [x, 0, .18], [x, .44, .1], .02, c); ba("metal", [x, 0, -.24], [x, .84, -.2], .02, c); } t.fin(); }

      // ------------------------------------------------ le hall
      const FV = {s: (CX1 + XP - LP / 2 - 1.55) / 2, w: CX1 - (XP - LP / 2 - 1.55), y0: 0, y1: HL}; // toute la partie vitrée, en un seul percement
      mur(t, "enduit", CX0, CX1, 0, HC, VH - .15, -1, [FV], BLANC, 1.6); de(hall); mur(t, "beton", HX0, HX1, 0, HH, VH + .15, 1, [FV], 0x6f7272, 1.6); tableau(t, "uni", FV, VH - .15, VH + .15, CADRE);
      { const X = [FV.s - FV.w / 2 + .04, XP - LP / 2, XP + LP / 2, -6.78], b0 = -6.2; for (let i = 0; i <= 10; i++) X.push(b0 + (CX1 - .04 - b0) * i / 10); bo("beton", -6.74, 0, VH - .2, .5, HL, .42, 0x9a9c9a, "b"); // un pilier de béton après la porte, puis dix travées
        for (const x of X) bo("laque", x - .04, 0, VH - .09, .08, HL, .18, CADRE, "b"); for (const [a, b] of [[X[0], X[3]], [b0, CX1]]) { bo("laque", a, 2.3, VH - .08, b - a, .1, .16, CADRE, ""); bo("laque", a, HL - .1, VH - .08, b - a, .1, .16, CADRE, "h"); } for (let i = 0; i + 1 < X.length; i++) if (i !== 1 && i !== 3) bo("laque", X[i], 0, VH - .06, X[i + 1] - X[i], .09, .12, CADRE, "b");
        for (const s of GD) { t.dans(XP + s * (LP / 2 - .04), 0, VH + .1, 0); const w = .86, k = (y, z, h, p) => bo("laque", -.025, y, z, .05, h, p, 0x7d8284, ""); k(.03, 0, .1, w); k(2.16, 0, .08, w); k(.03, 0, 2.2, .07); k(.03, w - .07, 2.2, .07); bo("metal", -s * .05 - .015, .85, w - .12, .03, .5, .03, GRIS, ""); t.fin(); garde(M, XP + s * (LP / 2 - .02), VH + .1, XP + s * (LP / 2 - .02), VH + .96, 0, 2.2, .03); }
        bo("veille", XP - .16, 2.38, VH + .06, .32, .15, .04, 0x66c58a, "f"); }
      const PT = GD.map(s => ({s: A0 + s * PORTE, w: 1.9, y0: 0, y1: 2.4})); pan("beton", [HX0, 0, VH - .15], [HX1 - HX0, 0, 0], [0, 0, HV1 - VH + .15], HA, 0xa9aaa7, 1.3);
      mur(t, "beton", HX0, HX1, 0, HH, HV1, -1, PT, BETON, 1.3); for (const [x, s] of [[HX0, 1], [HX1, -1]]) pan("beton", [x, 0, VH], [0, 0, HV1 - VH], [0, HH, 0], [s, 0, 0], 0x7f8281, 1.4); pan("enduit", [HX0, HH, VH], [HX1 - HX0, 0, 0], [0, 0, HV1 - VH], BAS, 0x4b4845, 2);
      for (let x = HX0 + 1.2; x < HX1; x += 2.44) if (!PT.some(o => abs(x - o.s) < 1.96)) pan("uni", [x, 0, HV1 - .003], [.012, 0, 0], [0, HH, 0], AR, 0x6d6f6e, 2); // joints des banches de béton
      for (const v of [VH + .5, 10.2, HV1 - .45]) { for (const y of [4.72, 5.5]) ba("bois", [HX0, y, v], [HX1, y, v], .16, BOIS, .24); for (let x = HX0 + .9; x < HX1 - .5; x += 2.1) { ba("bois", [x, 4.8, v], [x, 5.42, v], .14, BOIS); ba("bois", [x + .12, 4.84, v], [x + 1.95, 5.4, v], .1, BOIS, .13); } }
      for (let x = HX0 + .5; x < HX1; x += 1.05) ba("bois", [x, 5.76, VH + .15], [x, 5.76, HV1], .08, 0xb07c48, .26);
      { for (const v of [6.5, 13.8]) for (let x = -20.6; x < 11.5; x += 3.1) { t.cylindre("laque", x, 4.22, v, .07, .3, NOIR, 10); t.tour("veille", x, 4.215, v, [[0, 0], [.055, .001]], 0xffe6c0, 10); ba("laque", [x, 4.5, v], [x, HH, v], .015, NOIR); } t.tube("metal", [[HX0, 5.2, 12.4], [HX1, 5.2, 12.4]], .11, 0x8f9392, 12); }
      LUSTRES.forEach(([x, v], i) => { de(eclats[i]); lustre(t, r, x, v, halos); }); de(hall);
      bo("planches", 6.3, 0, 13.05, 4.2, 1.02, .7, BOIS, "b"); bo("bois", 6.2, 1.02, 12.95, 4.4, .05, .9, 0x3a2c22, ""); bo("laque", 9.3, 1.07, 13.3, .45, .3, .03, NOIR, ""); // comptoir d'accueil
      for (const [x, v] of [[0, 15.3], [-20.5, 15.3], [-10.5, 15.3]]) { bo("bois", x - 1.1, .4, v - .22, 2.2, .07, .44, BOIS, ""); for (const d of [-.9, .82]) bo("metal", x + d, 0, v - .18, .08, .4, .36, NOIR, "b"); }
      for (const [x, v] of [[1.5, 8], [5, 7.6], [-18.5, 8.4]]) { t.tour("bois", x, 1.03, v, [[0, 0], [.35, .001], [.35, .035], [0, .036]], BOIS, 20); t.cylindre("metal", x, 0, v, .03, 1.03, NOIR, 8, false); t.cylindre("metal", x, 0, v, .24, .02, NOIR, 16); }
      // les deux entrées de la salle
      PT.forEach((o, i) => { de(sas[i]); tableau(t, "bois", o, HV1, SV0, 0x3a2219); pan("moquette", [o.s - .95, 0, HV1], [1.9, 0, 0], [0, 0, SV0 - HV1], HA, 0x3b3233, 1); bo("veille", o.s - .3, 2.385, 16.4, .6, .02, .1, 0xffdfae, "h"); de(hall); for (const [a, b, c, d] of [[-1.05, 0, .1, 2.5], [.95, 0, .1, 2.5], [-1.05, 2.4, 2.1, .1]]) bo("bois", o.s + a, b, HV1 - .05, c, d, .06, BRUN, "a"); for (const s of GD) bo("bois", o.s + s * 1.48 - .46, .02, HV1 - .06, .92, 2.34, .05, BRUN, "a"); });

      // ------------------------------------------------ la grande salle : gradins, murs, plafond
      de(grande); const SOL = 0x3f3835, au = (R, x) => min(VCAD + .05, VF - sqrt(max(0, R * R - x * x))), arc = (nom, Ra, Rb, ya, yb, c, n, pas) => nappe(t, nom, (s, k) => { const x = (2 * s - 1) * DL; return [A0 + x, ya + (yb - ya) * k, au(Ra + (Rb - Ra) * k, x)]; }, 30, pas, c, n, true);
      nappe(t, "planches", (s, k) => { const x = (2 * s - 1) * DL, a = au(R0 + PAS * 1.5, x); return [A0 + x, BASSE, a + (VCAD + .05 - a) * k]; }, 30, 5, 0x9a8468, HA, true); // le parterre, en vieux plancher clair
      RANGS.forEach((g, i) => { if (!i) return; const a = g.R - PAS / 2, b = g.R + PAS / 2, y1 = RANGS[i + 1]?.y ?? 0; if (i > 1) arc("moquette", b, a, g.y, g.y, SOL, HA, 1); arc("bois", b, b, g.y, y1, 0x35241c, AV, 1); arc("metal", b + .025, b - .004, y1 + .004, y1 + .004, 0x6d6259, HA, 1); });
      nappe(t, "moquette", (s, k) => { const x = (2 * s - 1) * DL, a = au(R0 + PAS * (N - .5), x); return [A0 + x, 0, SV0 + (a - SV0) * k]; }, 24, 4, SOL, HA, true);
      const TEINTES = [lin(BORDEAUX), lin(COQUE), lin(ACCOUDOIR)]; for (const g of RANGS) for (const [a, d, n] of blocs(g)) for (let i = 0; i <= n; i++) {
        const p = a - d + (i + .5) * 2 * d / n, [x, v] = Q(g.R, p), e = .88 + .24 * r(); t.dans(x, g.y, v, p); if (i < n) for (const [m, c, k, no, ...P] of FAUTEUIL) facette(t, t.de(m), no, P, TEINTES[c].map(z => z * k * e)); for (const [c, k, no, ...P] of JOUE) facette(t, t.de("bois"), no, P, TEINTES[c].map(z => z * k)); t.fin(); }
      for (const g of RANGS.slice(1)) for (const s of GD) { const [x, v] = Q(g.R + .4, s * ALLEE); t.dans(x, g.y, v, s * ALLEE); bo("veille", -.05, .06, .055, .1, .03, .01, 0xffc98a, "f"); t.fin(); } // petites lampes des marches
      const FR = {s: A0, w: 6, y0: 3, y1: 4.5}; mur(t, "planches", A0 - DL, A0 + DL, 0, PLAF, SV0, 1, [...PT, FR], 0x4a3026, 1.6); tableau(t, "uni", FR, SV0 - .5, SV0, NOIR, true); pan("veille", [FR.s - 3, 3, SV0 - .5], [6, 0, 0], [0, 1.5, 0], AV, 0x2a2119); for (let i = 0; i < 4; i++) bo("laque", FR.s - 2.6 + 1.4 * i, 3, SV0 - .4, .8, .42, .06, 0x111214, "b"); // la régie
      for (const o of PT) bo("veille", o.s - .2, 2.55, SV0, .4, .16, .04, 0x66c58a, "f");
      for (const [x, s] of [[A0 - DL, 1], [A0 + DL, -1]]) { pan("planches", [x, BASSE, SV0], [0, 0, VCAD - SV0], [0, 6.4, 0], [s, 0, 0], BRUN, 1.7); pan("tissu", [x, 2.2, SV0], [0, 0, VCAD - SV0], [0, PLAF - 2.2, 0], [s, 0, 0], 0x2b2423, 2.2); const e = s > 0 ? x : x - .06; bo("bois", e, 2.16, SV0, .06, .08, VCAD - SV0, 0x2c1a13, ""); for (let v = SV0 + 2.4; v < VCAD - .5; v += 2.4) bo("bois", e, BASSE, v, .06, 6.36, .05, 0x2c1a13, "b"); for (let i = 0; i < 4; i++) { const v = 21 + 5 * i; bo("laque", s > 0 ? x : x - .12, 2.9, v, .12, .42, .16, NOIR, ""); pan("veille", [x + s * .05, 2.895, v + .03], [.06 * s, 0, 0], [0, 0, .1], BAS, 0xffc98a); } }
      pan("enduit", [A0 - DL, PLAF, SV0], [2 * DL, 0, 0], [0, 0, VCAD - SV0], BAS, 0x262325, 3);
      for (const [a, b, y] of [[19, 23.2, 7.3], [25.6, 29.8, 7.1], [32.2, 36.4, 6.9]]) { nappe(t, "planches", (s, k) => [A0 + (2 * s - 1) * 10.8, y + .45 * (2 * s - 1) ** 2 + .25 * k, a + (b - a) * k], 14, 3, 0x6b4430, BAS); nappe(t, "uni", (s, k) => [A0 + (2 * s - 1) * 10.8, y + .45 * (2 * s - 1) ** 2 - .001 + .1 * k + .25, b], 14, 1, 0x2c1a13, AV); for (const d of [-8, 0, 8]) ba("metal", [A0 + d, y + .5, (a + b) / 2], [A0 + d, PLAF, (a + b) / 2], .02, NOIR); }
      /** Un projecteur pendu, tourné vers (dy, dv). */
      const projecteur = (x, y, v, s, on) => { bo("laque", x - .13, y - .42, v - .17, .26, .27, .36, NOIR, ""); ba("metal", [x, y, v], [x, y - .16, v], .03, 0x3a3c3e); pan(on ? "veille" : "uni", [x - .1, y - .39, v + (s > 0 ? .195 : -.175)], [.2, 0, 0], [0, .2, 0], [0, 0, s], on ? 0xfff0d2 : 0x34383c); };
      for (const v of [24.4, 31]) { for (const q of [6.55, 7.35]) ba("metal", [A0 - 11.6, q, v], [A0 + 11.6, q, v], .05, 0x3a3c3e); for (let d = -11.2; d < 11.5; d += 1.4) { ba("metal", [A0 + d, 6.55, v], [A0 + d, PLAF, v], .03, 0x3a3c3e); projecteur(A0 + d + .7, 6.5, v, 1, abs(d) < 8.5 && (d * 10 | 0) % 3 === 0); } }

      // ------------------------------------------------ le cadre et le nez de scène
      const CAD = {s: A0, w: 2 * DC, y0: YS, y1: HCAD}; mur(t, "planches", A0 - DL, A0 + DL, BASSE - .02, PLAF, VCAD, -1, [{...CAD, y0: BASSE - .02}], BRUN, 1.5); de(cage); tableau(t, "uni", CAD, VCAD, VCAD + .5, NOIR); mur(t, "beton", GX0, GX1, YS, GH, VCAD + .5, 1, [CAD], 0x242223, 2.5); de(grande);
      for (const s of GD) { bo("laque", s > 0 ? A0 + DC : A0 - DC - .55, BASSE, VCAD - .12, .55, HCAD - BASSE + .4, .13, NOIR, "ba"); for (let i = 1; i < 3; i++) bo("bois", A0 + s * (DC + .55 + 1.15 * i) - .025, BASSE, VCAD - .05, .05, PLAF - BASSE, .05, 0x2c1a13, "ba"); } bo("laque", A0 - DC - .55, HCAD, VCAD - .12, 2 * DC + 1.1, .4, .13, NOIR, "a");
      pan("uni", [A0 - 9, BASSE, NEZ], [18, 0, 0], [0, YS - BASSE - .08, 0], AR, 0x161516, 2); bo("bois", A0 - 9, YS - .08, NEZ - .04, 18, .078, .12, 0x3d322b, ""); for (const s of GD) pan("uni", [A0 + s * 9, BASSE, NEZ], [0, 0, VCAD - NEZ], [0, YS - BASSE, 0], [s, 0, 0], 0x161516); de(cage); pan("planches", [A0 - 9, YS, NEZ + .05], [18, 0, 0], [0, 0, VCAD - NEZ - .05], HA, PLATEAU, 1); de(grande);
      for (let i = 0; i < 6; i++) bo("planches", MX - .267 * (i + 1) - (i > 4 ? .9 : 0), BASSE, 40, i > 4 ? 1.167 : .267, (i + 1) / 6 - .002, .895, 0x5a4a3c, "b"); { const y = BASSE + .95; t.tube("metal", [[MX, BASSE, 40.03], [MX, y, 40.03], [MX - 1.6, YS + .95, 40.03], [MX - 2.45, YS + .95, 40.03], [MX - 2.45, YS, 40.03]], .02, 0x3a3c3e, 6); ba("metal", [MX - 1.6, YS, 40.03], [MX - 1.6, YS + .95, 40.03], .03, 0x3a3c3e); garde(M, MX - 2.5, 40, MX - .6, 40, BASSE, YS + .95, .02); garde(M, MX - 2.5, 40, MX - 2.5, NEZ, BASSE, YS + .95, .02); }

      // ------------------------------------------------ la cage de scène : plancher, briques, contrepoids, passerelles, perches, gril
      de(cage); pan("planches", [GX0, YS, VCAD], [GX1 - GX0, 0, 0], [0, 0, GV1 - VCAD], HA, PLATEAU, 1.2); { const q = hasard(77); for (let i = 0; i < 46; i++) { const x = GX0 + 2 + 25 * q(), v = 42.6 + 11 * q(); pan("planches", [x, YS + .004 + i * .00006, v], [.4 + 2.2 * q(), 0, 0], [0, 0, .15], HA, i % 3 ? 0x5b4f45 : 0x382f29); } } // lames usées
      mur(t, "brique", GX0, GX1, YS, GH, GV1, -1, [], 0x39464d, 2.2); pan("brique", [GX0, YS, VCAD], [0, 0, GV1 - VCAD], [0, GH - YS, 0], [1, 0, 0], 0x354148, 2.2); pan("enduit", [GX0, GH, VCAD], [GX1 - GX0, 0, 0], [0, 0, GV1 - VCAD], BAS, 0x1c1b1c, 3);
      for (const x of [GX1 - 3.6, GX1 - 4.3]) { bo("laque", x - .25, YS + 1.5, GV1 - .02, .5, .55, .02, 0x0d0d0d, "a"); bo("beton", x - .29, YS + 1.44, GV1 - .05, .58, .06, .05, 0x5a5552, "a"); } bo("laque", GX1 - 2.3, YS + .02, GV1 - .3, 1.1, .85, .3, 0x2a1512, "a"); pan("veille", [GX1 - 2.25, YS + .8, GV1 - .305], [1, 0, 0], [0, .07, 0], AR, 0xc23a1e); ba("bois", [GX1 - 2.6, YS, GV1 - .5], [GX1 - 2.55, YS + 1.4, GV1 - .06], .03, ACCOUDOIR);
      { const x = GX1, VP = 53.25, trou = [{s: VP, w: 1, y0: YS, y1: YS + 2.1}]; t.dans(x, 0, 0, PI / 2); mur(t, "beton", VCAD, GV1, YS, GH, 0, 1, trou, 0x3b3531, 2.2); tableau(t, "enduit", trou[0], -.9, 0, 0xe0c79a); pan("veille", [VP - .5, YS, -.9], [1, 0, 0], [0, 2.1, 0], AV, 0xd9a45c); pan("planches", [VP - .5, YS + .002, -.9], [1, 0, 0], [0, 0, .9], HA, PLATEAU); t.fin(); // la porte éclairée du fond, côté cour
        for (let v = 43.4; v < 52.4; v += .2) { bo("metal", x - .14, YS + 1.1, v, .06, 13.5, .045, 0x6d5f50, "bdh"); } for (const y of [1.05, 3.3, 7, 11]) bo("metal", x - .16, YS + y, 43.3, .06, .09, 9.1, 0x2b2826, "d"); // guides et lisses
        bo("laque", x - .6, YS + .55, 43.3, .6, .1, 9.1, 0x222021, "d"); bo("laque", x - .42, YS, 43.3, .42, .55, 9.1, 0x191819, "bd"); for (let v = 43.4; v < 52.3; v += .2) { const h = .5 + .9 * r() * r(); bo("laque", x - .3, YS + 1.1 + (r() < .2 ? 1.6 : 0), v - .02, .14, h, .1, 0x242122, "d"); if (r() < .45) bo("laque", x - .56, YS + .65, v, .16, .16, .1, 0x121112, "bd"); ba("tissu", [x - .24, YS + .6, v + .1], [x - .24, YS + 12, v + .1], .018, 0x8a7a64); } }
      const passerelle = (s, y) => { const xm = s > 0 ? GX1 - .36 : GX0, a = s > 0 ? xm - 1.15 : xm, b = a + 1.15, bord = s > 0 ? a : b; bo("tole", a, y, VCAD + .5, 1.15, .07, GV1 - VCAD - .5, 0x4c4f52, "a"); bo("metal", bord - .04, y - .2, VCAD + .5, .08, .27, GV1 - VCAD - .5, 0x2c2e30, "a"); for (const h of [.45, .8, 1.1]) ba("metal", [bord, y + h, VCAD + .5], [bord, y + h, GV1], h > 1 ? .05 : .025, h > 1 ? 0x6a6d70 : 0x4c4f52); for (let v = VCAD + .7; v < GV1; v += 1.45) { ba("metal", [bord, y, v], [bord, y + 1.1, v], .04, 0x4c4f52); ba("metal", [bord, y - .1, v], [s > 0 ? GX1 : GX0, y - .8, v], .05, 0x2c2e30); } };
      for (const y of [3.4, 7.6, 11.4]) for (const s of GD) passerelle(s, y); bo("tole", GX0, 7.6, GV1 - .9, GX1 - GX0, .07, .9, 0x4c4f52, "a"); for (const h of [.45, .8, 1.1]) ba("metal", [GX0, 7.6 + h, GV1 - .9], [GX1, 7.6 + h, GV1 - .9], .035, 0x5a5d60);
      for (const s of GD) for (const v of [45, 50]) { const x = s > 0 ? GX1 - 1.62 : GX0 + 1.26; bo("laque", x - .1, 3.05, v - .2, .2, .26, .4, 0x2c2e30, ""); pan("veille", [x - s * .105, 3.08, v - .17], [0, 0, .34], [0, .2, 0], [-s, 0, 0], 0xfff2d8); } // éclairage de service
      const PV = Array.from({length: 13}, (_, i) => 43.35 + .78 * i), HP = [6.1, 11.9, 9.2, 6.3, 12.4, 12.1, 6.7, 10.2, 12.6, 7.1, 12.2, 11.6, 9.8];
      PV.forEach((v, i) => { const y = HP[i]; t.tube("metal", [[A0 - 11.3, y, v], [A0 + 11.3, y, v]], .026, 0x9a9da0, 6); for (const d of [-10, -5, 0, 5, 10]) ba("metal", [A0 + d, y, v], [A0 + d, 14.1, v], .012, 0x5a5d60); if (i === 0 || i === 3 || i === 6) for (let d = -9.6; d < 10; d += 1.6) projecteur(A0 + d, y - .02, v, i ? -1 : 1, i === 3 && abs(d) < 7 && (d * 10 | 0) % 2 === 0); if (i === 2 || i === 7 || i === 12) nappe(t, "velours", (s, k) => [A0 - 10.8 + 21.6 * s, y - 2.3 * k, v + .05 * sin(s * 190)], 90, 1, 0x232124, AR); if (i === 9) t.tube("tissu", [[A0 - 9, y - .16, v], [A0 + 9, y - .16, v]], .13, 0xd8d4c8, 8); });
      for (let x = GX0 + 1.2; x < GX1; x += 1.9) bo("metal", x, 14.1, VCAD + .5, .12, .22, GV1 - VCAD - .5, 0x3a3c3e, "a"); for (let v = VCAD + .8; v < GV1; v += .42) bo("metal", GX0, 14.32, v, GX1 - GX0, .05, .09, 0x46494c, "gd"); // le gril
      for (let d = -8; d <= 6; d += 14) { bo("laque", A0 + d - 1.2, YS + .1, 53.55, 2.4, .95, .7, 0x1f2022, "b"); for (const x of [-1.215, 1.155]) bo("metal", A0 + d + x, YS + .09, 53.53, .06, .98, .74, GRIS, ""); for (const x of [-1, .9]) t.cylindre("uni", A0 + d + x, YS, 53.7, .05, .1, NOIR, 8); } // deux caisses de tournée
    }});
};
