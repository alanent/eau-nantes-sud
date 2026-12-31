// Cinq places du centre : terrasses du Bouffay, bornes de Saint-Pierre, quais et grille de Foch, bordures, rosace et fontaine de l'Écluse, ouverture, ganivelles et pavillons d'Aristide-Briand. Données et sources : app/scripts/ajouts/places_est.py.
// Chargé seulement près de ces places (PRES dans liste.js).
const TEINTES = {granit: [.30, .30, .295], granit_clair: [.46, .44, .40], granit_sombre: [.13, .13, .135], dalle: [.315, .305, .285], blanc: [.72, .72, .70], metal: [.17, .155, .135], metal_clair: [.36, .34, .30], pierre: [.40, .36, .30]};
const FER = [.022, .026, .026], ACIER = [.16, .16, .16], VERT = [.026, .060, .046], CLAIR = [.50, .465, .40], JOINT = [.27, .25, .215], SOUBASSEMENT = [.36, .355, .34], CHATAIGNIER = [.165, .135, .105], VERRE = [.115, .15, .155], BLANC = [.66, .66, .64], ROTIN = [.20, .17, .13], TOILE = [[.72, .70, .64], [.05, .052, .055]];
const rad = d => d * Math.PI / 180;

/** Un tube carré de a à b (points [x, y, z] dans le repère de l'objet). */
function tige(T, F, c, a, b, e, e2 = e) { const d = b.map((v, i) => v - a[i]), l = Math.hypot(...d), h = Math.hypot(d[0], d[2]); T.pose(F.B(l, e2, e), c, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, 0, h > 1e-6 ? Math.atan2(-d[2], d[0]) : 0, Math.atan2(d[1], h)); }
function nappe(T, F, [, c, o, v, t]) { const {THREE} = F, g = new THREE.BufferGeometry(), P = new Float32Array(t.length * 3); t.forEach((i, k) => { P[3 * k] = o[0] + v[3 * i] / 100; P[3 * k + 1] = o[2] + v[3 * i + 2] / 100; P[3 * k + 2] = -o[1] - v[3 * i + 1] / 100; }); g.setAttribute("position", new THREE.BufferAttribute(P, 3)); g.computeVertexNormals(); T.pose(g, TEINTES[c]); }
/** Un tour de cercle ou de cadre, en plaques fines, dans le plan x-y à la profondeur z. */
function anneau(T, F, c, r, y, z, e, n = 12) { for (let i = 0; i < n; i++) { const a = i / n * 2 * Math.PI, b = (i + 1) / n * 2 * Math.PI; tige(T, F, c, [r * Math.cos(a), y + r * Math.sin(a), z], [r * Math.cos(b), y + r * Math.sin(b), z], .03, e); } }

const DESSIN = {
  parasol(T, F, [toile]) { const c = TOILE[toile]; T.pose(F.Y(.03, 2.45, 5), FER, 0, 1.22); T.pose(F.B(.5, .06, .5), FER, 0, .03); T.pose(F.Y(1.45, .42, 4, .06), c, 0, 2.48, 0, 0, Math.PI / 4); T.pose(F.B(2.04, .14, 2.04), c, 0, 2.22); DESSIN.table(T, F); },
  table(T, F) { T.pose(F.Y(.34, .035, 8), ROTIN, 0, .73); T.pose(F.Y(.035, .7, 5), FER, 0, .36); T.pose(F.Y(.2, .03, 6), FER, 0, .02); for (const a of [.4, 2.5, 4.5]) { const c = Math.cos(a), n = Math.sin(a); T.pose(F.B(.38, .035, .38), ROTIN, .68 * c, .45, .68 * n, 0, -a); T.pose(F.B(.025, .36, .38), ROTIN, .88 * c, .68, .88 * n, 0, -a); for (const r of [.52, .86]) for (const w of [-.16, .16]) T.pose(F.B(.025, .45, .025), ACIER, r * c - w * n, .22, r * n + w * c); } },
  borne_basse(T, F) { T.pose(F.Y(.185, .26, 10, .14), FER, 0, .17); T.pose(F.Y(.21, .06, 10), FER, 0, .05); T.pose(F.Y(.12, .03, 10), [.06, .06, .06], 0, .31); },
  borne_ronde(T, F) { const g = F.S(.18, 8); g.scale(1, 1.15, 1); T.pose(g, [.075, .078, .085], 0, .1); },
  bloc(T, F, [h]) { T.pose(F.B(1.5, h + .15, .55), BLANC, 0, h / 2 - .075); },
  /** La grille de fer au pied de la colonne : un barreau tous les 16 cm, deux lisses, des poteaux. */
  grille(T, F, [P], x, y, z) { P.forEach((a, i) => { const b = P[(i + 1) % 4], l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.round(l / .16), p = (t, h) => [a[0] + (b[0] - a[0]) * t - x, a[2] + (b[2] - a[2]) * t - z + h, -(a[1] + (b[1] - a[1]) * t - y)]; tige(T, F, FER, p(0, .16), p(1, .16), .035); tige(T, F, FER, p(0, 1.08), p(1, 1.08), .04); T.pose(F.B(.09, 1.35, .09), FER, ...p(0, .67)); for (let k = 1; k < n; k++) T.pose(F.B(.022, 1.2, .022), FER, ...p(k / n, .6)); }); },
  /** Un abri de bus : quatre poteaux, un toit plat, des montants et un banc ; le verre, transparent, n'est pas dessiné. */
  abri(T, F) { for (const x of [-1.9, -.63, .63, 1.9]) T.pose(F.B(.07, 2.35, .07), FER, x, 1.17, .72); for (const x of [-1.9, 1.9]) { T.pose(F.B(.07, 2.35, .07), FER, x, 1.17, -.62); T.pose(F.B(.04, .04, 1.3), FER, x, .3, .05); T.pose(F.B(.04, .04, 1.3), FER, x, 2.05, .05); } T.pose(F.B(4.05, .1, 1.72), FER, 0, 2.4); T.pose(F.B(3.85, .02, 1.5), VERRE, 0, 2.46); for (const y of [.3, 2.05]) T.pose(F.B(3.8, .05, .04), FER, 0, y, .72); T.pose(F.B(.85, 1.35, .05), [.42, .44, .45], -1.27, 1.2, .72); T.pose(F.B(2.2, .05, .36), CHATAIGNIER, .6, .48, .45); for (const x of [-.3, 1.5]) T.pose(F.B(.05, .46, .3), FER, x, .23, .45); },
  bord(T, F, [, l, h, P], x, y, z) { for (let i = 0; i + 1 < P.length; i++) { const p = q => [q[0] - x, q[2] - z + h - .15, y - q[1]]; tige(T, F, TEINTES.granit, p(P[i]), p(P[i + 1]), l, .3); } },
  coffre(T, F) { T.pose(F.B(1.75, 1.25, .75), FER, 0, .62); },
  /** Le grand luminaire des quais : un mât, une potence au-dessus de la voie, un tube couché. */
  lampe(T, F, [p, h]) { T.pose(F.B(.24, h, .24), FER, 0, h / 2); T.pose(F.B(.16, .16, p), FER, 0, h - .1, -p / 2); T.pose(F.Y(.2, 2.4, 10), BLANC, 0, h - .1, -p, 0, 0, Math.PI / 2); for (const x of [-1.21, 1.21]) T.pose(F.Y(.215, .05, 10), FER, x, h - .1, -p, 0, 0, Math.PI / 2); },
  totem(T, F) { T.pose(F.B(.16, 2.9, .2), FER, 0, 1.45); T.pose(F.B(.1, 1.15, .42), FER, 0, 3.35); T.pose(F.B(.09, .32, 1.15), FER, 0, 2.6, -.65); },
  lisse(T, F, [l]) { const n = Math.round(l / 1.1); for (let i = 0; i <= n; i++) T.pose(F.B(.05, .95, .05), FER, -l / 2 + i * l / n, .47); tige(T, F, FER, [-l / 2, .8, 0], [l / 2, .8, 0], .014); tige(T, F, FER, [-l / 2, .4, 0], [l / 2, .4, 0], .014); },
  /** La fontaine sèche : une dalle sombre presque au ras du sol, un bouquet de jets. */
  fontaine(T, F) { T.pose(F.B(5.7, .5, 6.5), [.10, .10, .105], 0, .06); T.pose(F.B(5.4, .02, 6.2), [.035, .045, .05], 0, .315); const eau = [.74, .79, .82]; T.pose(F.Y(.75, .05, 14, .5), eau.map(v => v * .8), 0, .34); for (let i = 0; i < 14; i++) { const a = i * 2.399, r = .15 * Math.sqrt(i), h = 2.05 - .1 * i; T.pose(F.Y(.055, h, 5, .018), eau, r * Math.cos(a), .3 + h / 2, r * Math.sin(a), .05 * Math.sin(a), 0, -.05 * Math.cos(a)); T.pose(F.Y(.045, h * .4, 5, .02), eau, r * 1.9 * Math.cos(a), .3 + h * .2, r * 1.9 * Math.sin(a)); } },
  /** L'ouverture sur la cour du parking : quatre murs vus du dedans, le fond, le garde-corps à croisillons. */
  puits(T, F, [l, p, fond, zs], x, y, z) { const {THREE} = F, C = [[-l, p], [l, p], [l, -p], [-l, -p]], b = fond - z - .1, P = [], Q = [[-l, p], [l, p], [l, -p], [-l, -p]].map((q, i) => [q[0], zs[i] - z + .05, q[1]]);
    Q.forEach((a, i) => { const c = Q[(i + 1) % 4], a0 = [a[0], b, a[2]], c0 = [c[0], b, c[2]]; P.push(...a, ...c0, ...a0, ...a, ...c, ...c0); }); const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3)); g.computeVertexNormals(); const c = new THREE.Vector3().fromBufferAttribute(g.attributes.normal, 0); if (c.z > 0) { for (let i = 0; i < P.length; i += 9) for (let k = 0; k < 3; k++) [P[i + 3 + k], P[i + 6 + k]] = [P[i + 6 + k], P[i + 3 + k]]; g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3)); g.computeVertexNormals(); } T.pose(g, [.36, .35, .33]);
    T.pose(F.B(2 * l, .2, 2 * p), [.085, .095, .05], 0, b); for (const h of [-2.9, -5.8]) for (const [u, w, a, e] of [[0, p - .06, 2 * l, .12], [0, -p + .06, 2 * l, .12]]) T.pose(F.B(a, .28, e), SOUBASSEMENT, u, h, w); for (const h of [-2.9, -5.8]) for (const u of [l - .06, -l + .06]) T.pose(F.B(.12, .28, 2 * p), SOUBASSEMENT, u, h, 0);
    const l2 = l + .14, p2 = p + .14, G = [[-l2, p2], [l2, p2], [l2, -p2], [-l2, -p2]].map((q, i) => [q[0], zs[i] - z + .06, q[1]]); G.forEach((a, i) => { const c = G[(i + 1) % 4], n = 4, e = (t, h) => [a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t + h, a[2] + (c[2] - a[2]) * t]; tige(T, F, VERT, e(0, 1.2), e(1, 1.2), .09, .07); tige(T, F, VERT, e(0, 1.02), e(1, 1.02), .05); tige(T, F, VERT, e(0, .14), e(1, .14), .05);
      for (let k = 0; k < n; k++) { T.pose(F.B(.09, 1.2, .09), VERT, ...e(k / n, .6)); const u = k / n, w = (k + 1) / n, m = (u + w) / 2; tige(T, F, VERT, e(u, .16), e(w, 1.), .045); tige(T, F, VERT, e(u, 1.), e(w, .16), .045); T.pose(F.B(.035, .86, .035), VERT, ...e(m, .58)); } }); },
  /** Un panneau de ganivelle : des lattes de châtaignier fendues, inégales, entre deux piquets, sous une traverse. */
  ganivelle(T, F, [P], x, y, z) { const [a, b] = P, l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.round(l / .085), cap = Math.atan2(b[1] - a[1], b[0] - a[0]), p = (t, h) => [a[0] + (b[0] - a[0]) * t - x, a[2] + (b[2] - a[2]) * t - z + h, -(a[1] + (b[1] - a[1]) * t - y)]; tige(T, F, CHATAIGNIER, p(-.03, .8), p(1.03, .84), .075); tige(T, F, CHATAIGNIER.map(v => v * .7), p(0, .25), p(1, .25), .03);
    for (let k = 0; k <= n; k++) { const s = Math.abs(Math.sin((k + 1) * 12.9898 + x) * 43758.5) % 1, gros = k === 0 || k === n, h = gros ? 1. : .74 + .08 * s; T.pose(F.B(gros ? .11 : .045, h, gros ? .11 : .025), CHATAIGNIER.map(v => v * (.75 + .5 * s)), ...p(k / n, h / 2), 0, cap); } },
  /** Un pavillon d'accès au parking souterrain : pierre à refends, soubassement de granit, baies carrées à grille verte, toit de verre à quatre pignons sur une charpente métallique verte. */
  pavillon(T, F, [porte]) { const {THREE} = F, L = 5.2, l = 4.5, H = 4.05; T.pose(F.B(L + .14, 1.2, l + .14), SOUBASSEMENT, 0, .4); T.pose(F.B(L - .06, H - 1, l - .06), JOINT, 0, 1 + (H - 1) / 2); for (let i = 0; i < 6; i++) T.pose(F.B(L, .4, l), CLAIR, 0, 1.23 + i * .44); T.pose(F.B(L + .12, .16, l + .12), CLAIR, 0, 3.72); T.pose(F.B(L + .3, .22, l + .3), CLAIR, 0, 3.92);
    for (let k = 0; k < 4; k++) { const d = (k % 2 ? l : L) / 2 + .015, a = k * Math.PI / 2, face = (g, c, u, y, e, rz = 0) => { const q = new THREE.Matrix4().makeRotationZ(rz); g.applyMatrix4(q); g.translate(u, y, d + e); g.rotateY(a + Math.PI / 2); T.pose(g, c); }, ouvre = k === (porte > 0 ? 0 : 2), bas = ouvre ? .05 : 1.05, y = (bas + 3.0) / 2, h = 3. - bas, w = 1.95;
      face(F.B(w + .1, h + .1, .02), [.12, .145, .14], 0, y, 0); const barre = (x0, y0, x1, y1, e) => { const L_ = Math.hypot(x1 - x0, y1 - y0); face(F.B(L_, e, .05), VERT, (x0 + x1) / 2, (y0 + y1) / 2, .03, Math.atan2(y1 - y0, x1 - x0)); };
      for (const s of [1, .84]) { const x = w / 2 * s, u = y - h / 2 + w / 2 * (1 - s), v = y + h / 2 - w / 2 * (1 - s); barre(-x, u, x, u, .06); barre(-x, v, x, v, .06); barre(-x, u, -x, v, .06); barre(x, u, x, v, .06); }
      if (ouvre) { barre(0, bas, 0, 3, .08); for (const t of [.9, 1.9]) barre(-w / 2, t, w / 2, t, .05); } else { for (let i = 0; i < 12; i++) { const p = i * Math.PI / 6, q = p + Math.PI / 6, r = .74; barre(r * Math.cos(p), y + r * Math.sin(p), r * Math.cos(q), y + r * Math.sin(q), .05); } for (let i = 0; i < 4; i++) { const p = i * Math.PI / 4, r = .8; barre(-r * Math.cos(p), y - r * Math.sin(p), r * Math.cos(p), y + r * Math.sin(p), .035); } }
      const cle = new THREE.ExtrudeGeometry(new THREE.Shape([[-.17, 0], [.17, 0], [.27, .6], [-.27, .6]].map(q => new THREE.Vector2(...q))), {depth: .07, bevelEnabled: false}); face(cle, CLAIR, 0, 3.02, 0); }
    // le toit : deux combles qui se croisent
    const e0 = 4.08, e1 = 5.05, A = L / 2 + .33, D = l / 2 + .33; for (const [a, d, ry] of [[A, D, 0], [D, A, Math.PI / 2]]) { const s = new THREE.Shape([[-d, 0], [d, 0], [0, e1 - e0]].map(q => new THREE.Vector2(...q))), g = new THREE.ExtrudeGeometry(s, {depth: 2 * a, bevelEnabled: false}); g.translate(0, 0, -a); g.rotateY(Math.PI / 2 + ry); T.pose(g, VERRE, 0, e0);
      const w = (u, v, h) => ry ? [v, e0 + h, -u] : [u, e0 + h, v]; for (const u of [-a, a]) { tige(T, F, VERT, w(u, -d, 0), w(u, 0, e1 - e0 + .02), .08); tige(T, F, VERT, w(u, d, 0), w(u, 0, e1 - e0 + .02), .08); tige(T, F, VERT, w(u, -d, 0), w(u, d, 0), .1); tige(T, F, VERT, w(u, -d / 2, .02), w(u, 0, (e1 - e0) * .95), .05); tige(T, F, VERT, w(u, d / 2, .02), w(u, 0, (e1 - e0) * .95), .05); } tige(T, F, VERT, w(-a, 0, e1 - e0 + .03), w(a, 0, e1 - e0 + .03), .08); } }
};

/** Un maillage par place, montré seulement près d'elle ; `puits` : une fois cette part dessinée, le sol de Briand s'ouvre (uPuits, creux.js) sur les murs dessinés ici. */
const LIEUX = [[1084, 962, 450], [1258, 1340, 400], [1360, 1465, 450], [848, 1145, 450], [376, 1286, 450]];
export function parts(d) { const o = LIEUX.map((lieu, i) => ({lieu, puits: i === 4, nappes: [], objets: []})), ou = (x, y) => o[LIEUX.reduce((a, l, i) => Math.hypot(l[0] - x, l[1] - y) < Math.hypot(LIEUX[a][0] - x, LIEUX[a][1] - y) ? i : a, 0)]; for (const n of d.nappes) ou(n[2][0], n[2][1]).nappes.push(n); for (const q of d.objets) ou(q[1], q[2]).objets.push(q); return o; }

export function dessine(T, d, F) {
  const G = new Map(); for (const n of d.nappes) { if (!G.has(n[0])) G.set(n[0], []); G.get(n[0]).push(n); }      // une fiche par ouvrage
  for (const [g, l] of G) { T.debut({g}, 0, 0, 0, 0); for (const n of l) nappe(T, F, n); T.fin(); }
  for (const [g, x, y, z, cap, ...p] of d.objets) { T.debut(g === "bord" ? {g: p[0]} : {g, p}, x, z, -y, rad(cap)); DESSIN[g](T, F, p, x, y, z); T.fin(); }
}

const OSM = "© les contributeurs d'OpenStreetMap, ODbL", LID = "LiDAR HD de l'IGN, 2024", AER = "photo aérienne de l'IGN", RUE = "photos de rue Panoramax", FICHES = {
  parasol: ["Parasol de terrasse", "Place du Bouffay", "terrasse vue sur la " + AER, "Le nombre de rangs et l'étendue de la terrasse viennent de la photo aérienne. La place exacte de chaque parasol, sa taille et sa teinte sont supposées."],
  table: ["Table de terrasse", "Place du Bouffay", "terrasse vue sur la " + AER, "L'étendue de la terrasse vient de la photo aérienne. La place exacte de chaque table et ses chaises sont supposées ; les terrasses changent au fil de l'année."],
  borne_basse: ["Borne basse", "Place Saint-Pierre", OSM, "La ligne des bornes vient d'OpenStreetMap. Leur forme, un cône tronqué d'environ 30 cm, est dessinée d'après les photos de rue ; leur nombre est estimé, une tous les deux mètres."],
  borne_ronde: ["Borne ronde", "Place de l'Écluse", AER, "Dessinée d'après les photos de rue. La ligne suit la bordure ; la place de chaque borne, une tous les 2,6 m, est estimée."],
  bloc: ["Bloc de béton", "Place Maréchal-Foch", LID + ", " + AER, "Onze blocs sont placés et mesurés au LiDAR. Les autres, au sud de la colonne, sont lus sur la photo aérienne : leur place est approchée."],
  grille: ["Grille de la colonne", "Place Maréchal-Foch", OSM, "Tracé et hauteur (1,20 m) d'OpenStreetMap. Le dessin des barreaux est simplifié d'après les photos."],
  pelouse_foch: ["Bordure de la pelouse", "Place Maréchal-Foch", AER, "Contour de la pelouse lu sur la photo aérienne. Largeur de la bordure supposée."],
  quai: ["Quai des bus", "Place Maréchal-Foch", LID + ", " + AER, "Position et longueur lues au LiDAR et sur la photo aérienne. Matière d'après les photos de rue."],
  abri: ["Abri de bus", "Place Maréchal-Foch", LID, "Place, taille du toit (4 m sur 1,70 m) et hauteur (2,45 m) mesurées au LiDAR. Le dessin est simplifié et le verre n'est pas montré."],
  coffre: ["Local technique", "Place Maréchal-Foch", LID, "Place et taille mesurées au LiDAR (1,25 m de haut). Sa fonction n'est pas connue."],
  lampe: ["Luminaire des quais", "Place Maréchal-Foch", LID, "Place et hauteur du tube (5 m) mesurées au LiDAR. Forme d'après les photos de rue."],
  totem: ["Poteau d'arrêt", "Place Maréchal-Foch", LID + ", " + RUE, "Celui du quai central est vu au LiDAR. L'autre est placé d'après les photos de rue, à un mètre près."],
  lisse: ["Garde-corps", "Place Maréchal-Foch", RUE, "Vu sur les photos de rue ; longueur et place approchées."],
  bordure: ["Bordure de granit", "Place de l'Écluse", AER, "Tracé lu sur la photo aérienne, largeur (0,9 m) d'après les photos de rue."],
  rosace: ["Rosace du carrefour", "Place de l'Écluse", AER, "Cercles et plaque de métal relevés sur la photo aérienne. Le dessin de la plaque est simplifié d'après les photos de rue."],
  bande: ["Bandes claires du dallage", "Place de l'Écluse", AER, "Leur pas (3 m) et leur direction viennent de la photo aérienne ; elles sont prolongées au même pas là où l'ombre ou les arbres cachent le sol."],
  fontaine: ["Fontaine", "Place de l'Écluse", AER + ", " + OSM, "Place et taille du bassin lues sur la photo aérienne. Les jets sont dessinés d'après les photos de rue : leur hauteur (2 m) est estimée, et ils ne coulent pas toute l'année."],
  puits: ["Ouverture sur le parking souterrain", "Place Aristide-Briand", OSM + ", " + LID, "Contour d'OpenStreetMap recalé sur le LiDAR ; profondeur mesurée au LiDAR. Garde-corps d'après les photos de rue. L'intérieur des murs est supposé.", ["Profondeur", "8 m environ"]],
  ganivelle: ["Clôture de châtaignier", "Place Aristide-Briand", RUE + ", " + AER, "Panneaux courts vus sur les photos de rue de 2025, placés d'après leur ombre sur la photo aérienne, à un mètre près. Hauteur estimée."],
  pelouse_briand: ["Bordure des pelouses", "Place Aristide-Briand", OSM, "Contour d'OpenStreetMap, recalé sur la photo aérienne. Hauteur et largeur d'après les photos de rue."],
  pavillon: ["Pavillon d'accès au parking", "Place Aristide-Briand"]
};
export function fiche(q) {
  const [titre, lieu, src, note, plus] = FICHES[q.g] || ["Objet", "", null, "Dessin simplifié."];
  if (q.g === "pavillon") return {titre, lignes: [["Lieu", lieu], ["Hauteur", "5 m environ"], ["Relevé", q.p[1] ? LID : RUE]], note: (q.p[1] ? "Place et hauteur mesurées au LiDAR. " : "Placé à un mètre près, par symétrie avec les deux autres et d'après les photos de rue : des arbres le cachent au LiDAR. ") + "Pierre, baies et toit dessinés d'après les photos de rue, simplifiés."};
  return {titre, lignes: [["Lieu", lieu], ...(plus ? [plus] : []), ["Relevé", src]], note};
}
