// Bateaux et pontons, trains, poteaux des voies, statues et œuvres d'art, terrains de sport (couches/objets.json), monuments des cimetières (couches/tombes.bin) : écrits par app/scripts/jumeau_objets.py.
// La place et les dimensions sont réelles (LiDAR HD de l'IGN, OpenStreetMap) ; la forme est un modèle type, et chaque fiche le dit.
// Tout tient en trois maillages : ce qui flotte sur la Loire (monte avec la marée), ce qui flotte sur la Sèvre, et le reste.
import * as THREE from "three";
import {batis, sols, PONTS, EMBLEMES, arbresPres} from "./carres.js";

const VER = new URL(import.meta.url).search, URL_ = new URL("couches/objets.json", import.meta.url).href;
const fmt = (v, n = 0) => v.toLocaleString("fr-FR", {minimumFractionDigits: n, maximumFractionDigits: n});
const COQUES = [[.03, .035, .04], [.03, .05, .11], [.04, .09, .07], [.16, .04, .035], [.10, .10, .10], [.30, .30, .29]], VITRE = [.03, .045, .055], BRONZE = [.10, .14, .11], PIERRE = [.45, .42, .36], ACIER = [.20, .21, .21], CORTEN = [.24, .11, .06], BOIS = [.33, .22, .12];
const GENRES = {statue: "Statue", bust: "Buste", sculpture: "Sculpture", installation: "Installation", war_memorial: "Monument aux morts", memorial: "Monument commémoratif", stele: "Stèle", stone: "Pierre commémorative", inscription: "Inscription", architecture: "Œuvre", lacquerware: "Œuvre", plant: "Œuvre", fountain: "Fontaine", monument: "Monument", attraction: "Lieu remarquable"};
const TYPE = {statue: 4.2, bust: 2.4, sculpture: 3, installation: 2.5, war_memorial: 4, memorial: 3, stele: 1.8, stone: 1.2, inscription: 1.2, monument: 6, attraction: 1.8, fountain: .5};      // hauteur supposée, socle compris, quand le LiDAR n'a rien mesuré

/** Un maillage qu'on remplit pièce par pièce ; `debut` et `fin` encadrent un objet, pour retrouver sous le doigt celui qu'on touche. */
function tas() {
  const P = [], N = [], C = [], objets = [], m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), un = new THREE.Vector3(1, 1, 1), nm = new THREE.Matrix3(); let base = new THREE.Matrix4(), cours = null;
  return {P, objets,
    debut(o, x, y, z, cap) { base = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, cap, 0)), un); cours = {o, a: P.length / 9}; },
    fin() { cours.b = P.length / 9; objets.push(cours); },
    /** Une forme de three.js, posée dans le repère de l'objet : x vers l'avant, y vers le haut, z vers la droite. */
    pose(g0, c, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) { const g = g0.index ? g0.toNonIndexed() : g0; m.compose(new THREE.Vector3(x, y, z), q.setFromEuler(e.set(rx, ry, rz)), un).premultiply(base); nm.getNormalMatrix(m); const p = g.attributes.position, n = g.attributes.normal, v = new THREE.Vector3();
      for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m); P.push(v.x, v.y, v.z); v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize(); N.push(v.x, v.y, v.z); C.push(c[0], c[1], c[2]); } g0.dispose(); },
    maille(mat) { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute("normal", new THREE.BufferAttribute(new Float32Array(N), 3)); g.setAttribute("color", new THREE.BufferAttribute(new Float32Array(C), 3)); g.computeBoundingSphere(); g.computeBoundingBox(); const o = new THREE.Mesh(g, mat); o.castShadow = o.receiveShadow = true; o.userData.objets = objets; return o; }};
}
const B = (a, b, c) => new THREE.BoxGeometry(a, b, c), Y = (r, h, n = 8, r2 = r) => new THREE.CylinderGeometry(r2, r, h, n), S = (r, n = 8) => new THREE.SphereGeometry(r, n, Math.max(4, n - 2));
/** Un prisme droit : contour [[x, z]…] (x vers l'avant, z vers la droite), de y0 à y1. */
function prisme(l, y0, y1) { const f = new THREE.Shape(l.map(([x, z]) => new THREE.Vector2(x, -z))), g = new THREE.ExtrudeGeometry(f, {depth: y1 - y0, bevelEnabled: false}); g.rotateX(-Math.PI / 2); g.translate(0, y0, 0); return g; }
const lin = v => { const c = v / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4; }, ton = (r, g, b, k = 1) => [lin(r) * k, lin(g) * k, lin(b) * k];

// ------------------------------------------------------------------ les formes
function bateau(T, b, i) {
  const [ponton, , , , L, l, h, , , t] = b, n = t.length / 6, tr = []; for (let e = 0; e < n; e++) if (t[6 * e + 1] > 0) tr.push({u: (e + .5) / n * L - L / 2, c: -t[6 * e] / 10, w: t[6 * e + 1] / 10, h: t[6 * e + 2] / 10, k: ton(t[6 * e + 3], t[6 * e + 4], t[6 * e + 5])}); if (tr.length < 2) return;
  const hs = tr.map(q => q.h).sort((a, b) => a - b), pas = L / n, moy = (l, f) => l.reduce((s, q) => s + f(q), 0) / l.length, teinte = l => [0, 1, 2].map(k => moy(l, q => q.k[k]));
  if (ponton) { const c = [...tr.map(q => [q.u, q.c + q.w]), ...tr.map(q => [q.u, q.c - q.w]).reverse()]; c.unshift([tr[0].u - pas / 2, tr[0].c + tr[0].w]); c.push([tr[0].u - pas / 2, tr[0].c - tr[0].w]); c.splice(tr.length + 1, 0, [tr.at(-1).u + pas / 2, tr.at(-1).c + tr.at(-1).w], [tr.at(-1).u + pas / 2, tr.at(-1).c - tr.at(-1).w]); T.pose(prisme(c, -.15, Math.max(.35, hs[hs.length >> 1])), teinte(tr).map(v => v * .8 + .02)); return; }
  const pont = Math.min(1.6, Math.max(.5, hs[Math.floor(hs.length * .25)])), grand = L >= 12, coque = grand ? COQUES[i % COQUES.length] : teinte(tr).map(v => Math.min(.7, v * 1.1 + .05)), a = tr[0], z = tr.at(-1);
  const bord = [[a.u - pas / 2, a.c + a.w * .75], ...tr.map(q => [q.u, q.c + q.w]), [z.u + pas * .2, z.c + z.w * .55], [z.u + pas * (grand ? .9 : .7), z.c], [z.u + pas * .2, z.c - z.w * .55], ...tr.map(q => [q.u, q.c - q.w]).reverse(), [a.u - pas / 2, a.c - a.w * .75]];
  T.pose(prisme(bord, -.45, pont), coque); T.pose(prisme(bord.map(([x, y]) => [x * .985, a.c + (y - a.c) * .9]), pont, pont + .06), teinte(tr.filter(q => q.h < pont + .8).length ? tr.filter(q => q.h < pont + .8) : tr).map(v => v * .85));      // la coque, puis le pont, un peu en retrait
  let run = []; const ferme = () => { if (!run.length) return; const u0 = run[0].u - pas / 2 + .25, u1 = run.at(-1).u + pas / 2 - .25, w = Math.min(...run.map(q => q.w)) * 1.56, c = moy(run, q => q.c), hh = Math.min(moy(run, q => q.h), pont + 4.2), k = teinte(run); if (u1 - u0 > .6 && w > .7 && hh - pont > .5) { T.pose(B(u1 - u0, hh - pont, w), k.map(v => Math.min(.85, v * 1.05 + .03)), (u0 + u1) / 2, (hh + pont) / 2, c); T.pose(B(u1 - u0 + .16, .09, w + .16), k.map(v => v * .7), (u0 + u1) / 2, hh + .04, c); if (hh - pont > 1.5) T.pose(B(u1 - u0 - .5, Math.min(.7, (hh - pont) * .3), w + .05), VITRE, (u0 + u1) / 2, pont + (hh - pont) * .62, c); } run = []; };
  for (const q of tr) { const mat = q.h > pont + 5.5; if (mat) T.pose(B(.14, q.h - pont, .14), [.5, .5, .5], q.u, (q.h + pont) / 2, q.c); if (mat || q.h < pont + .8 || (run.length && Math.abs(q.h - run.at(-1).h) > .9)) ferme(); if (!mat && q.h >= pont + .8) run.push(q); } ferme();
}
function train(T, q) {
  const p = q.p, s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); const L = s.at(-1), n = Math.max(1, Math.round(L / 26)), lc = L / n, en = d => { let i = 1; while (i < p.length - 1 && s[i] < d) i++; const f = (d - s[i - 1]) / Math.max(1e-6, s[i] - s[i - 1]); return [p[i - 1][0] + (p[i][0] - p[i - 1][0]) * f, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * f, Math.atan2(p[i][1] - p[i - 1][1], p[i][0] - p[i - 1][0])]; };
  for (let e = 0; e < n; e++) { const [x, y, a] = en((e + .5) * lc), c = q.c[Math.min(q.c.length - 1, Math.floor((e + .5) * lc / L * q.c.length))], toit = ton(c[0], c[1], c[2]), flanc = toit.map(v => Math.min(.8, v * .9 + .12)), h = q.h;
    T.debut({train: q}, x, q.z, -y, a); T.pose(B(lc - .7, h - 1.05, 2.85), flanc, 0, .95 + (h - 1.05) / 2); T.pose(B(lc - 1.1, .12, 2.6), toit.map(v => v * .8), 0, h + .02); T.pose(B(lc - 3, .75, 2.89), VITRE, 0, .95 + (h - 1.05) * .62); for (const u of [-lc / 2 + 3.2, lc / 2 - 3.2]) T.pose(B(3.4, .85, 2.3), [.03, .03, .03], u, .5); T.fin(); }
}
function poteau(T, [x, y, z, h, a, d]) { T.debut({poteau: true}, x, z, -y, a); T.pose(B(.26, h, .3), ACIER, 0, h / 2); T.pose(B(d + .3, .1, .1), ACIER, d / 2, h - .9); T.pose(B(d * .8, .07, .07), ACIER, d * .4, h - 1.9, 0, 0, 0, .22); T.fin(); }
function portique(T, [x1, y1, x2, y2, z, h]) { const L = Math.hypot(x2 - x1, y2 - y1); T.debut({portique: true}, (x1 + x2) / 2, z, -(y1 + y2) / 2, Math.atan2(y2 - y1, x2 - x1)); for (const u of [-L / 2, L / 2]) T.pose(B(.32, h, .32), ACIER, u, h / 2); T.pose(B(L, .55, .4), ACIER, 0, h - .3); T.fin(); }

const HAUTES = {"Lunar Tree": 12, "Résolution des forces en présence": 7};      // hauteurs connues de ces œuvres, que le LiDAR n'a pas isolées
/** Une construction que le LiDAR voit et que la carte n'a pas : son contour, son toit plat à la hauteur relevée, la teinte de la photo aérienne. */
function abri(T, q) { const [z, h, r, g, b, c] = q, l = []; for (let i = 0; i < c.length; i += 2) l.push([c[i], -c[i + 1]]); const toit = ton(r, g, b); T.debut({abri: q}, 0, z, 0, 0); T.pose(prisme(l, -.3, h - .08), [.5, .48, .44]); T.pose(prisme(l, h - .08, h), toit.map(v => v * .9)); T.fin(); }
const GRANIT = [.34, .34, .35], MARBRE = [.76, .75, .70], EAU = [.05, .11, .13], NOIR = [.06, .06, .06];
/** Une silhouette debout de hauteur h, les pieds en (x, y, z), penchée de `p` vers l'avant. */
function debout(T, c, x, y, z, h, p = 0) { T.pose(Y(h * .1, h * .5, 6, h * .08), c, x, y + h * .25, z); T.pose(Y(h * .12, h * .32, 8, h * .1), c, x + p * h * .3, y + h * .66, z, 0, 0, -p); T.pose(S(h * .07, 8), c, x + p * h * .55, y + h * .9, z); }
/** Une figure assise, tournée vers l'angle a. */
function assise(T, c, x, y, z, h, a) { T.pose(B(h * .5, h * .3, h * .42), c, x, y + h * .15, z, 0, a); T.pose(Y(h * .16, h * .42, 8, h * .13), c, x, y + h * .5, z); T.pose(S(h * .11, 8), c, x, y + h * .8, z); }
/** Le contour relevé d'un objet, ramené autour de sa place : [[x, z]…]. */
const tour = q => { const l = []; for (let i = 0; i < q.c.length - 2; i += 2) l.push([q.c[i] - q.x, -(q.c[i + 1] - q.y)]); return l; };
const PROPRES = {      // quelques œuvres et lieux connus ont un dessin à eux, simplifié
  // la fontaine de la place Royale : trois bassins de granit, la Ville de Nantes en marbre au sommet, la Loire et ses affluents en bronze
  "La Loire et ses Affluents": (T, H) => { const k = H / 8;
    T.pose(Y(8.2 * k, .9 * k, 28), GRANIT, 0, .45 * k); T.pose(Y(7.7 * k, .04, 28), EAU, 0, .92 * k); T.pose(Y(4.1 * k, .5 * k, 16), GRANIT, 0, 1.15 * k); T.pose(Y(3.1 * k, 1.75 * k, 12), GRANIT, 0, 1.78 * k);
    T.pose(Y(3 * k, .5 * k, 20, 4.3 * k), GRANIT, 0, 2.9 * k); T.pose(Y(4.05 * k, .04, 20), EAU, 0, 3.17 * k); T.pose(Y(1.3 * k, 1.9 * k, 10, 1 * k), GRANIT, 0, 4.1 * k); T.pose(Y(1.1 * k, .35 * k, 16, 2.1 * k), GRANIT, 0, 5.2 * k); T.pose(Y(1.9 * k, .04, 16), EAU, 0, 5.39 * k);
    T.pose(Y(.6 * k, .7 * k, 8), MARBRE, 0, 5.72 * k); debout(T, MARBRE, 0, 6.05 * k, 0, 1.95 * k);
    for (let i = 0; i < 5; i++) { const a = i * 1.2566 + .3; assise(T, BRONZE, 3.65 * k * Math.cos(a), 1.4 * k, 3.65 * k * Math.sin(a), 1.7 * k, -a); }
    for (let i = 0; i < 8; i++) { const a = i * .7854; T.pose(Y(.28 * k, .7 * k, 6), BRONZE, 6.3 * k * Math.cos(a), 1.25 * k, 6.3 * k * Math.sin(a)); T.pose(S(.3 * k, 6), BRONZE, 6.3 * k * Math.cos(a), 1.8 * k, 6.3 * k * Math.sin(a)); } },
  // la colonne de la place Maréchal-Foch : un socle, un fût dorique, la statue de Louis XVI au sommet
  "Colonne Louis XVI": (T, H, q) => { const k = H / 28, a = q.c ? Math.atan2(q.c[3] - q.c[1], q.c[2] - q.c[0]) : 0, P = [.52, .50, .44];
    T.pose(B(6.4 * k, .5 * k, 6.4 * k), GRANIT, 0, .25 * k, 0, 0, a); T.pose(B(4.2 * k, 5 * k, 4.2 * k), P, 0, 3 * k, 0, 0, a); T.pose(B(4.8 * k, .4 * k, 4.8 * k), P, 0, 5.7 * k, 0, 0, a);
    T.pose(Y(1.3 * k, 16.8 * k, 18, 1.1 * k), P, 0, 14.3 * k); T.pose(Y(1.1 * k, .5 * k, 18, 1.7 * k), P, 0, 22.95 * k); T.pose(B(3.2 * k, .45 * k, 3.2 * k), P, 0, 23.42 * k, 0, 0, a); T.pose(Y(.8 * k, .9 * k, 10), P, 0, 24.1 * k); debout(T, P, 0, 24.55 * k, 0, 3.45 * k); },
  // le monument de la place du Pont-Morand : une flèche de bronze entre deux grandes figures
  "Monument aux Cinquante Otages et à la Résistance": (T, H) => { T.pose(B(11, .6, 5.5), PIERRE, 0, .3); T.pose(B(2, 1.4, 2), PIERRE, 0, 1.3); T.pose(Y(.75, H - 2, 4, .05), BRONZE, 0, 2 + (H - 2) / 2, 0, 0, Math.PI / 4);
    for (const x of [-3.6, 3.6]) { T.pose(B(1.6, 1.5, 1.6), PIERRE, x, 1.35); debout(T, BRONZE, x, 2.1, 0, Math.min(4.8, H * .36)); } },
  // place du Bouffay : un homme en costume sur un socle, un pied dans le vide
  "Éloge du pas de côté": (T, H) => { const s = H * .56, f = H - s; T.pose(B(1.25, s, 1.25), PIERRE, 0, s / 2); T.pose(B(1.45, .14, 1.45), PIERRE, 0, s - .07); T.pose(Y(f * .05, f * .5, 6), NOIR, .42, s + f * .25); T.pose(Y(f * .05, f * .46, 6), NOIR, .42 + f * .2, s + f * .4, 0, 0, 0, -1.15); T.pose(Y(f * .12, f * .32, 8, f * .1), NOIR, .46, s + f * .66, 0, 0, 0, -.1); T.pose(S(f * .07, 8), NOIR, .5, s + f * .9); },
  // cours Cambronne : une écolière grimpe sur un socle vide
  "Éloge de la transgression": (T, H) => { const s = Math.max(1.5, H); T.pose(B(1.1, s, 1.1), PIERRE, 0, s / 2); T.pose(B(1.3, .12, 1.3), PIERRE, 0, s - .06); T.pose(Y(.12, .5, 8, .1), NOIR, .68, s - .12); T.pose(S(.1, 8), NOIR, .66, s + .26); for (const z of [-.16, .16]) T.pose(B(.5, .07, .07), NOIR, .42, s + .05, z); T.pose(Y(.05, .6, 6), NOIR, .7, s - .68, .08); T.pose(Y(.05, .45, 6), NOIR, .74, s - .5, -.1, 0, 0, .5); },
  // devant le château : une lame d'eau de 2 cm sur du granit, et ses jets
  "Miroir d'eau": (T, H, q) => { if (!q.c) return; const l = tour(q); T.pose(prisme(l, -.3, .03), GRANIT); T.pose(prisme(l.map(([x, z]) => [x * .985, z * .985]), .03, .05), EAU);
    if (l.length === 4) for (let i = 0; i < 4; i++) for (let j = 0; j < 8; j++) { const u = (i + .5) / 4, v = (j + .5) / 8, x = (1 - u) * (1 - v) * l[0][0] + u * (1 - v) * l[1][0] + u * v * l[2][0] + (1 - u) * v * l[3][0], z = (1 - u) * (1 - v) * l[0][1] + u * (1 - v) * l[1][1] + u * v * l[2][1] + (1 - u) * v * l[3][1]; T.pose(Y(.06, .8, 5, .02), [.62, .70, .72], x, .45, z); } },
  // au pied du château : le dragon de bois de l'aire de jeux, suivant son contour
  "Le Dragon": (T, H, q) => { if (!q.c) return; const l = tour(q), bois = [.36, .24, .13]; T.pose(prisme(l, 0, H * .7), bois); T.pose(prisme(l.map(([x, z]) => [x * .93, z * .93]), H * .7, H), bois.map(v => v * 1.25)); },
  // devant l'école d'architecture : un volume bleu aux formes molles
  "L'absence": (T, H, q) => { const l = q.c ? tour(q) : [[-4, -3], [4, 3]], X = l.map(p => p[0]), Z = l.map(p => p[1]), a = (Math.max(...X) - Math.min(...X)) / 2, b = (Math.max(...Z) - Math.min(...Z)) / 2, bleu = [.03, .15, .45], g = S(1, 14); g.scale(a, 2.3, b); T.pose(g, bleu, 0, 1.6); const h = S(1, 10); h.scale(a * .35, 1.2, b * .4); T.pose(h, bleu, -a * .3, 3.7); },
  "Lunar Tree": (T, H) => { const blanc = [.82, .82, .80], br = (x, y, z, l, r, ax, az, n) => { T.pose(Y(r, l, 6, r * .6), blanc, x + Math.sin(az) * Math.cos(ax) * l / 2, y + Math.cos(az) * l / 2, z + Math.sin(az) * Math.sin(ax) * l / 2, 0, -ax, -az); if (n > 0) { const X = x + Math.sin(az) * Math.cos(ax) * l, Yh = y + Math.cos(az) * l, Z = z + Math.sin(az) * Math.sin(ax) * l; for (const k of [0, 1, 2]) br(X, Yh, Z, l * .68, r * .6, ax + 2.1 * k + n, az * .6 + .55, n - 1); } }; br(0, 0, 0, H * .38, H * .04, 0, 0, 3); },
  "Résolution des forces en présence": (T, H) => { const r = Math.max(2.6, H / 2), g = 2.399963; for (let i = 0; i < 120; i++) { const t = Math.acos(1 - 2 * (i + .5) / 120), f = g * i; T.pose(Y(.24, r * 1.95, 5, .05), BOIS.map(v => v * (.75 + .5 * (i % 3) / 2)), 0, r + .4, 0, 0, f, t); } T.pose(S(r * .5, 10), BOIS, 0, r + .4); },
  "Le Pendule": (T, H) => { T.pose(B(.12, 7, .12), ACIER, 0, H - 3.5, 0, 0, 0, .12); T.pose(Y(.5, .18, 14), ACIER, .42, H - 7, 0, Math.PI / 2); },
  "On va marcher sur la lune": T => { const g = new THREE.SphereGeometry(9, 20, 6, 0, 7, 0, .62); T.pose(g, [.42, .42, .40], 0, -7.3); for (const [x, z, r] of [[1.5, 1, 1.1], [-2, -1.2, 1.4], [.2, -3, .9], [-1, 2.6, 1]]) T.pose(Y(r, .08, 14), [.12, .12, .12], x, 1.72 - (x * x + z * z) / 18, z); }
};
function oeuvre(T, q) {
  const H = q.h || HAUTES[q.n] || TYPE[q.s] || 3, pierre = /pierre|stone|granit|marbre|marble|calcaire|tuffeau/i.test(q.m || "") || /stele|stone|inscription|memorial/.test(q.s), k = pierre ? PIERRE : /acier|steel|corten|metal|métal|fer|alumin/i.test(q.m || "") ? CORTEN : BRONZE;
  T.debut({oeuvre: q}, q.x, q.z, -q.y, 0);
  if (PROPRES[q.n]) PROPRES[q.n](T, H, q);
  else if (/équestre/i.test(q.n)) { const s = H * .5; T.pose(B(s * .95, s, s * .45), PIERRE, 0, s / 2); T.pose(B(s * .62, s * .26, s * .2), k, 0, s * 1.42); for (const [x, z] of [[-.24, -.07], [-.24, .07], [.24, -.07], [.24, .07]]) T.pose(B(s * .06, s * .32, s * .06), k, x * s, s * 1.16, z * s); T.pose(B(s * .12, s * .3, s * .12), k, s * .32, s * 1.62, 0, 0, 0, -.5); T.pose(S(s * .09, 6), k, s * .42, s * 1.78); T.pose(Y(s * .09, s * .34, 6, s * .07), k, -.02 * s, s * 1.7); T.pose(S(s * .07, 6), k, -.02 * s, s * 1.93); }
  else if (q.s === "statue") { const s = H * .45, f = H - s; T.pose(B(Math.max(.7, s * .5), s, Math.max(.7, s * .5)), PIERRE, 0, s / 2); T.pose(Y(f * .14, f * .62, 8, f * .1), k, 0, s + f * .31); T.pose(Y(f * .1, f * .2, 8, f * .13), k, 0, s + f * .72); T.pose(S(f * .085, 8), k, 0, s + f * .915); }
  else if (q.s === "bust") { const s = H * .72; T.pose(Y(.28, s, 8, .22), PIERRE, 0, s / 2); T.pose(Y(.3, (H - s) * .45, 8, .16), k, 0, s + (H - s) * .22); T.pose(S((H - s) * .3, 8), k, 0, s + (H - s) * .7); }
  else if (/stele|stone|inscription/.test(q.s)) T.pose(B(Math.min(1.4, H * .6), H, .28), PIERRE, 0, H / 2);
  else if (/memorial/.test(q.s)) { T.pose(B(Math.min(3, H * .5), H * .2, Math.min(3, H * .5)), PIERRE, 0, H * .1); T.pose(Y(Math.min(1.1, H * .16), H * .8, 4, Math.min(.6, H * .08)), PIERRE, 0, H * .6, 0, 0, Math.PI / 4); }
  else { const s = Math.min(.5, H * .12); T.pose(B(Math.min(1.6, H * .5), s, Math.min(1.6, H * .5)), PIERRE, 0, s / 2); for (let i = 0; i < 3; i++) T.pose(B(H * (.3 - .06 * i), (H - s) / 3, H * (.22 - .04 * i)), k, 0, s + (H - s) * (i + .5) / 3, 0, 0, .7 * i + (q.x % 3)); }      // une forme libre, à la bonne hauteur
  T.fin();
}

// ------------------------------------------------------------------ les terrains de sport, les pistes, les gradins, les bassins
const TRAIT = [.80, .80, .77], FILET = [.05, .05, .055], BETON = [.42, .41, .39], PL = (a, b) => { const g = new THREE.PlaneGeometry(a, b); g.rotateX(-Math.PI / 2); return g; };
const NOMS_T = {soccer: "Terrain de football", tennis: "Court de tennis", basketball: "Terrain de basket", multi: "Terrain multisports", handball: "Terrain de handball", rugby_union: "Terrain de rugby", boules: "Terrain de boules", table_tennis: "Table de ping-pong", skateboard: "Skatepark", american_football: "Terrain de football américain", athletics: "Aire d'athlétisme", gymnastics: "Aire de gymnastique"};
const SOLS_T = {grass: "herbe", artificial_turf: "gazon synthétique", asphalt: "enrobé", concrete: "béton", tartan: "sol souple", clay: "terre battue", acrylic: "résine", compacted: "stabilisé", gravel: "gravier", fine_gravel: "sable stabilisé", sand: "sable", dirt: "terre", paving_stones: "pavés", wood: "bois", metal: "métal"};
/** Un prisme droit troué : contours en coordonnées de la page (x est, y nord), de y0 à y1. */
function dalle(t, trous, y0, y1) { const pts = c => { const l = []; for (let i = 0; i < c.length; i += 2) l.push(new THREE.Vector2(c[i], c[i + 1])); return l; }, f = new THREE.Shape(pts(t)); for (const h of trous || []) f.holes.push(new THREE.Path(pts(h))); const g = new THREE.ExtrudeGeometry(f, {depth: y1 - y0, bevelEnabled: false}); g.rotateX(-Math.PI / 2); g.translate(0, y0, 0); return g; }
/** Un terrain : sa dalle à la teinte du revêtement, 6 cm au-dessus du sol relevé, puis ses lignes et son matériel aux dimensions réglementaires (dessin type). */
function terrain(T, q) {
  const c = ton(...q.c, .78), e = .06, y = e + .012;
  if (q.t) { T.debut({terrain: q}, 0, q.z, 0, 0); if (q.g === "bleachers") { T.pose(dalle(q.t, q.tr, -.4, q.h * .5), BETON); } else T.pose(dalle(q.t, q.tr, -.5, q.g === "swimming_pool" ? .03 : e), c); T.fin(); return; }
  const L = q.L, l = q.l, a = L / 2, b = l / 2; T.debut({terrain: q}, q.x, q.z, -q.y, q.a);
  const tr = (x0, z0, x1, z1, w = .1, col = TRAIT) => T.pose(PL(Math.hypot(x1 - x0, z1 - z0) + w, w), col, (x0 + x1) / 2, y, (z0 + z1) / 2, 0, Math.atan2(z0 - z1, x1 - x0)),
    arc = (cx, cz, r, a0, a1, w = .1) => { const n = Math.max(6, Math.ceil(Math.abs(a1 - a0) * r / .9)); for (let i = 0; i < n; i++) { const u = a0 + (a1 - a0) * i / n, v = a0 + (a1 - a0) * (i + 1) / n; tr(cx + r * Math.cos(u), cz + r * Math.sin(u), cx + r * Math.cos(v), cz + r * Math.sin(v), w); } },
    cadre = (a, b, w = .1) => { tr(-a, -b, a, -b, w); tr(-a, b, a, b, w); tr(-a, -b, -a, b, w); tr(a, -b, a, b, w); },
    but = (x, s, lg, h) => { for (const z of [-lg / 2, lg / 2]) T.pose(B(.1, h, .1), TRAIT, x, h / 2, z); T.pose(B(.1, .1, lg + .1), TRAIT, x, h, 0); T.pose(B(.04, .04, lg), TRAIT, x + s * h * .45, .02, 0); for (const z of [-lg / 2, lg / 2]) T.pose(B(h * .5, .04, .04), TRAIT, x + s * h * .225, h * .5, z, 0, 0, s * 1.11); },
    panier = (x, s) => { T.pose(Y(.07, 3.6, 6), ACIER, x + s * .9, 1.8); T.pose(B(1.5, .08, .08), ACIER, x + s * .2, 3.45); T.pose(B(.05, 1.05, 1.8), TRAIT, x - s * .5, 3.4); const g = new THREE.TorusGeometry(.23, .02, 4, 10); g.rotateX(Math.PI / 2); T.pose(g, [.55, .12, .05], x - s * .78, 3.05); },
    poteaux = (x, ec, h, barre) => { for (const z of [-ec / 2, ec / 2]) T.pose(Y(.07, h, 6), TRAIT, x, h / 2, z); T.pose(B(.08, .08, ec), TRAIT, x, barre, 0); };
  if (q.g === "bleachers") { const n = Math.max(2, Math.min(12, Math.round(q.h / .42))), s = q.d * Math.sign(q.nb[0] * Math.sin(q.a) - q.nb[1] * Math.cos(q.a)) || 1; for (let i = 0; i < n; i++) { const w = l * (n - i) / n; T.pose(B(L, q.h / n + (i ? 0 : .4), w), BETON.map(v => v * (1 + .06 * (i % 2))), 0, q.h * (i + .5) / n - (i ? 0 : .2), s * (b - w / 2)); } T.fin(); return; }
  if (q.s === "table_tennis") { if (L < 6) { const k = [.10, .16, .20]; T.pose(B(2.74, .06, 1.525), k, 0, .73); for (const x of [-.9, .9]) T.pose(B(.14, .7, 1.1), BETON, x, .35); T.pose(B(.03, .15, 1.6), ACIER, 0, .835); for (const z of [-.76, .76]) T.pose(PL(2.74, .03), TRAIT, 0, .762, z); T.pose(PL(2.74, .02), TRAIT, 0, .762, 0); } else T.pose(B(L, .5 + e, l), c, 0, (e - .5) / 2); T.fin(); return; }
  T.pose(B(L, .5 + e, l), c, 0, (e - .5) / 2);
  if (q.s === "soccer") { const g = L >= 85, k = g ? 1 : L / 105, A = a - (g ? .5 : .15), Bb = b - (g ? .5 : .15), d1 = g ? 16.5 : L * .14, l1 = Math.min(Bb * .85, g ? 20.16 : l * .3), r = g ? 9.15 : Math.min(Bb * .4, 9.15 * k + 1), lb = g ? 7.32 : L > 55 ? 6 : 3, hb = g ? 2.44 : 2;
    cadre(A, Bb, g ? .12 : .08); tr(0, -Bb, 0, Bb); arc(0, 0, r, 0, 2 * Math.PI);
    for (const s of [-1, 1]) { tr(s * A, -l1, s * (A - d1), -l1); tr(s * A, l1, s * (A - d1), l1); tr(s * (A - d1), -l1, s * (A - d1), l1); if (g) { tr(s * A, -9.16, s * (A - 5.5), -9.16); tr(s * A, 9.16, s * (A - 5.5), 9.16); tr(s * (A - 5.5), -9.16, s * (A - 5.5), 9.16); arc(s * (A - 11), 0, 9.15, s > 0 ? Math.PI - .92 : -.92, s > 0 ? Math.PI + .92 : .92); } but(s * A, s, lb, hb); } }
  else if (q.s === "rugby_union" || q.s === "american_football") { const am = q.s !== "rugby_union", d = am ? 9.14 : L > 104 ? (L - 100) / 2 : L * .05, A = a - .5, Bb = b - .5, k = (A - d) / 50; cadre(A, Bb, .12);
    for (const x of am ? Array.from({length: 21}, (_, i) => (i - 10) * (A - d) / 10) : [0, -50 * k, 50 * k, -28 * k, 28 * k, -10 * k, 10 * k]) tr(x, -Bb, x, Bb, .1);
    for (const s of [-1, 1]) am ? (T.pose(Y(.09, 3.05, 6), [.75, .62, .1], s * (A + .3), 1.52), T.pose(B(.1, .1, 5.64), [.75, .62, .1], s * (A + .3), 3.05), [-2.82, 2.82].forEach(z => T.pose(Y(.06, 6, 6), [.75, .62, .1], s * (A + .3), 6.05, z))) : poteaux(s * (A - d), 5.6, 11, 3); }
  else if (q.s === "tennis") { const k = L >= 30 && l >= 14 ? 1 : Math.min(L / 36, l / 18), A = 11.885 * k, Bd = 5.485 * k, Bs = 4.115 * k, sv = 6.4 * k; cadre(A, Bd, .06); tr(-A, -Bs, A, -Bs, .05); tr(-A, Bs, A, Bs, .05); tr(-sv, -Bs, -sv, Bs, .05); tr(sv, -Bs, sv, Bs, .05); tr(-sv, 0, sv, 0, .05);
    T.pose(B(.03, .9, 2 * Bd + 1.8), FILET, 0, .5); T.pose(B(.04, .06, 2 * Bd + 1.8), TRAIT, 0, .97); for (const z of [-Bd - .91, Bd + .91]) T.pose(Y(.05, 1.07, 6), ACIER, 0, .53, z); }
  else if (q.s === "basketball" || q.s === "handball" || q.s === "multi") { const regle = L >= 18 && l / L < .8 && L <= 46;
    if (!regle) cadre(a - .2, b - .2, .06);
    else if (q.s === "basketball") { const A = Math.min(a - .3, 14), Bb = Math.min(b - .3, 7.5), k = A / 14; cadre(A, Bb, .06); tr(0, -Bb, 0, Bb, .06); arc(0, 0, 1.8 * k, 0, 2 * Math.PI, .06);
      for (const s of [-1, 1]) { tr(s * A, -2.45 * k, s * (A - 5.8 * k), -2.45 * k, .06); tr(s * A, 2.45 * k, s * (A - 5.8 * k), 2.45 * k, .06); tr(s * (A - 5.8 * k), -2.45 * k, s * (A - 5.8 * k), 2.45 * k, .06); arc(s * (A - 5.8 * k), 0, 1.8 * k, s > 0 ? Math.PI / 2 : -Math.PI / 2, s > 0 ? 1.5 * Math.PI : Math.PI / 2, .06); if (Bb > 6.9) arc(s * (A - 1.575), 0, 6.75, s > 0 ? Math.PI - 1.36 : -1.36, s > 0 ? Math.PI + 1.36 : 1.36, .06); panier(s * A, s); } }
    else { const A = a - .3, Bb = b - .3, k = Math.min(1, A / 20), r = Math.min(6 * k, Bb - 1.6); cadre(A, Bb, .06); tr(0, -Bb, 0, Bb, .06);
      for (const s of [-1, 1]) { tr(s * (A - r), -1.5, s * (A - r), 1.5, .06); arc(s * A, -1.5, r, s > 0 ? Math.PI : 0, s > 0 ? 1.5 * Math.PI : -Math.PI / 2, .06); arc(s * A, 1.5, r, s > 0 ? Math.PI : 0, s > 0 ? Math.PI / 2 : Math.PI / 2, .06); but(s * A, s, 3, 2); if (q.s === "multi") panier(s * A, s); } } }
  else if (q.s === "boules") { for (const z of [-b, b]) T.pose(B(L, .14, .08), BOIS, 0, e + .04, z); for (const x of [-a, a]) T.pose(B(.08, .14, l), BOIS, x, e + .04, 0); }
  T.fin();
}

/** Un jeu d'enfants : rectangle et hauteur relevés au LiDAR, forme type choisie d'après ses dimensions (tour à toboggan, balançoire, petit jeu), teinte de la photo aérienne avivée. */
function jeu(T, q) {
  const [x, y, z, a, L, l, h, r, g, b] = q, m = Math.max(r, g, b, 1), c = ton(r, g, b).map((v, i) => Math.min(.8, v * 1.25 + ([r, g, b][i] === m ? .12 : 0))), bois = [.30, .21, .13];
  T.debut({jeu: q}, x, z, -y, a);
  if (h >= 1.5 && h < 3.3 && L / l >= 1.8 && l <= 2.4) { for (const s of [-1, 1]) for (const t of [-1, 1]) T.pose(Y(.05, h * 1.04, 6), ACIER, s * (L / 2 - .15), h / 2, t * l * .22, t * Math.atan2(l * .44, h)); T.pose(Y(.05, L, 6), ACIER, 0, h, 0, 0, 0, Math.PI / 2); const n = Math.max(1, Math.min(4, Math.round((L - .8) / 1.1))); for (let i = 0; i < n; i++) { const u = (i + .5) / n * (L - .8) - (L - .8) / 2; for (const d of [-.2, .2]) T.pose(B(.02, h - .5, .02), ACIER, u + d, h / 2 + .25); T.pose(B(.45, .05, .2), c, u, .5); } }
  else if (h >= 2 && L >= 2.2) { const p = Math.min(l, L * .55, 2.4), u0 = -L / 2 + p / 2, hp = Math.min(h * .5, 1.8); for (const s of [-1, 1]) for (const t of [-1, 1]) T.pose(B(.1, h * .78, .1), bois, u0 + s * (p / 2 - .05), h * .39, t * (p / 2 - .05)); T.pose(B(p, .1, p), bois, u0, hp);
    const toit = new THREE.ConeGeometry(p * .78, h * .26, 4); toit.rotateY(Math.PI / 4); T.pose(toit, c, u0, h * .87); for (const t of [-1, 1]) T.pose(B(p, .5, .04), c, u0, hp + .35, t * (p / 2 - .03));
    const lg = L - p - .1; if (lg > .8) { const pt = Math.atan2(hp, lg), ln = Math.hypot(hp, lg); T.pose(B(ln, .05, .5), [.62, .62, .6], u0 + p / 2 + lg / 2, hp / 2, 0, 0, 0, -pt); for (const t of [-.27, .27]) T.pose(B(ln, .16, .04), c, u0 + p / 2 + lg / 2, hp / 2 + .08, t, 0, 0, -pt); } }
  else if (h < 1.7 && L < 2.4) { T.pose(Y(.07, h * .35, 6), ACIER, 0, h * .18); T.pose(B(L * .7, h * .38, Math.min(.3, l * .4)), c, 0, h * .55); T.pose(S(Math.min(.2, h * .15), 6), c, L * .28, h * .8); T.pose(B(.04, .04, Math.min(.6, l)), ACIER, L * .12, h * .7); }
  else { T.pose(B(L, .1, l), bois, 0, Math.min(h * .45, 1)); for (const s of [-1, 1]) for (const t of [-1, 1]) T.pose(B(.1, h, .1), bois, s * (L / 2 - .05), h / 2, t * (l / 2 - .05)); for (const t of [-1, 1]) T.pose(B(L, .45, .04), c, 0, Math.min(h * .45, 1) + .3, t * (l / 2 - .03)); T.pose(B(L, .06, .06), bois, 0, h - .03, l / 2 - .05); T.pose(B(L, .06, .06), bois, 0, h - .03, -l / 2 + .05); }
  T.fin();
}

// ------------------------------------------------------------------ dans la scène
/** Branche les objets : à ajouter à etat.ajouts. `eau()` rend {loire, sevre} : les niveaux du moment. */
export function objets({etat, demande, ombre, fiche, lignes, eau}) {
  const {sc, cam} = etat, mat = new THREE.MeshStandardMaterial({vertexColors: true, roughness: .7, metalness: .05, side: THREE.DoubleSide}), M = []; let voir = true, D = null, niv = [null, null];
  fetch(URL_ + VER).then(r => r.ok ? r.json() : Promise.reject(new Error(r.status))).then(d => { D = d; const T = [tas(), tas(), tas()];
    d.bateaux.forEach((b, i) => { const t = T[b[7]]; t.debut({bateau: b}, b[1], b[7] === 2 ? b[8] : 0, -b[2], b[3]); bateau(t, b, i); t.fin(); });
    for (const q of d.trains) train(T[2], q); for (const q of d.poteaux) poteau(T[2], q); for (const q of d.portiques) portique(T[2], q); for (const q of d.oeuvres) oeuvre(T[2], q); for (const q of d.abris || []) abri(T[2], q); for (const q of d.terrains || []) terrain(T[2], q); for (const q of d.jeux || []) jeu(T[2], q);
    T.forEach((t, i) => { if (!t.P.length) return; const m = t.maille(mat); m.name = ["objets_loire", "objets_sevre", "objets"][i]; m.userData.nappe = i; m.visible = voir; sc.add(m); M.push(m); }); ombre(); demande(); }).catch(e => console.info("objets :", e.message));
  let tombes = null;      // les monuments des cimetières : une boîte par volume relevé, à sa place, à sa hauteur, à la teinte de la photo aérienne
  fetch(new URL("couches/tombes.bin", import.meta.url).href + VER).then(r => r.ok ? new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer() : Promise.reject(new Error(r.status))).then(b => { const n = new Uint32Array(b, 0, 2)[1], x = new Int16Array(b, 8, n), y = new Int16Array(b, 8 + 2 * n, n), z = new Int16Array(b, 8 + 4 * n, n), u = new Uint8Array(b, 8 + 6 * n, 7 * n), im = new THREE.InstancedMesh(B(1, 1, 1), new THREE.MeshStandardMaterial({roughness: .9, metalness: 0}), n), m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), co = new THREE.Color();
    for (let i = 0; i < n; i++) { const h = u[3 * n + i] / 10 + .1; m.compose(new THREE.Vector3(x[i] / 5, z[i] / 100 - .1 + h / 2, -y[i] / 5), q.setFromEuler(e.set(0, u[i] / 256 * Math.PI, 0)), new THREE.Vector3(u[n + i] / 10, h, u[2 * n + i] / 10)); im.setMatrixAt(i, m); im.setColorAt(i, co.setRGB(.5 * lin(u[4 * n + i]) + .2, .5 * lin(u[5 * n + i]) + .19, .5 * lin(u[6 * n + i]) + .17)); }
    im.name = "tombes"; im.receiveShadow = true; im.castShadow = false; im.visible = voir; im.computeBoundingSphere(); sc.add(im); tombes = im; demande(); }).catch(e => console.info("tombes :", e.message));
  const rayon = new THREE.Raycaster(), pt = new THREE.Vector2(), L = l => l.flatMap(([a, b]) => lignes(a, b)), VOL = () => `le jour du vol LiDAR (${D.vol})`;
  function clic(px, py) {
    if (!voir || etat.monde || !fiche || !M.length) return false; pt.set(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2); rayon.setFromCamera(pt, cam); rayon.far = 2500; const h = rayon.intersectObjects(tombes ? [...M, tombes] : M, false)[0]; if (!h) return false; rayon.far = h.distance - .4; if (rayon.intersectObjects([...batis(), ...sols(), ...PONTS, ...EMBLEMES], false).some(q => q.object.visible) || arbresPres(rayon.ray, rayon.far)) return false;
    if (h.object === tombes) { fiche("Monument funéraire", [], "Chapelle, stèle ou tombe haute relevée au LiDAR de l'IGN : la place et la hauteur sont réelles, le volume est une simple boîte à la teinte de la photo aérienne. Les dalles plates ne ressortent pas."); return true; }
    const i = h.faceIndex, o = h.object.userData.objets.find(q => i >= q.a && i < q.b)?.o; if (!o) return false;
    if (o.bateau && o.bateau[10]) { const b = o.bateau; fiche(b[11] ? `Ponton ${b[11]}`.replace(/^Ponton (Ponton|Quai|Promenade)/, "$1") : "Ponton", L([["Longueur", `${fmt(b[4], 1)} m`], ["Largeur", `${fmt(b[5], 1)} m${b[10] === 1 ? ", supposée" : ""}`], ["Hauteur au-dessus de l'eau", `${fmt(b[6], 1)} m`]]), `Le tracé vient d'OpenStreetMap (© les contributeurs, ODbL) ; la hauteur au-dessus de l'eau est celle du LiDAR de l'IGN ${VOL()}. ${b[10] === 1 ? "La largeur n'est pas relevée : 2 m par défaut. " : ""}Le dessin est une simple passerelle.`); }
    else if (o.bateau) { const b = o.bateau, nappe = ["la Loire", "la Sèvre", "une eau calme"][b[7]]; fiche(b[0] ? "Ponton" : b[4] >= 15 ? "Péniche ou grand bateau" : "Bateau", L([["Longueur", `${fmt(b[4], 1)} m`], ["Largeur", `${fmt(b[5], 1)} m`], ["Hauteur au-dessus de l'eau", `${fmt(b[6], 1)} m`], ["Sur", nappe]]), `Mesuré au LiDAR de l'IGN : ${b[0] ? "ce ponton" : "ce bateau"} était là ${VOL()}. Sa silhouette vient du relevé et ses teintes de la photo aérienne ; le détail est dessiné.`); }
    else if (o.train) fiche("Train", L([["Longueur", `${fmt(o.train.L)} m`], ["Hauteur", `${fmt(o.train.h, 1)} m`]]), `Ce train était à cet endroit ${VOL()} : le LiDAR de l'IGN l'a vu. Ce n'est pas la circulation du moment. Les voitures sont un modèle type.`);
    else if (o.abri) fiche("Construction absente de la carte", L([["Hauteur", `${fmt(o.abri[1], 1)} m`]]), "Abri, auvent, hangar ou tribune : le LiDAR de l'IGN voit ici un toit qu'aucun bâtiment de la carte ne couvre. Le volume est simple, à toit plat ; on ne sait pas s'il est ouvert dessous.");
    else if (o.terrain) { const q = o.terrain, g = q.g, dessin = g === "pitch" && /^(soccer|tennis|basketball|handball|multi|rugby_union|american_football|boules|table_tennis)$/.test(q.s);
      fiche(q.n || (g === "track" ? "Piste de course" : g === "bleachers" ? "Gradins" : g === "swimming_pool" ? "Pataugeoire ou bassin" : NOMS_T[q.s] || "Terrain de sport"), L([["Genre", q.n && g === "pitch" ? NOMS_T[q.s] : null], ["Longueur", q.L && !q.pt ? `${fmt(q.L, 1)} m` : null], ["Largeur", q.l && !q.pt ? `${fmt(q.l, 1)} m` : null], ["Hauteur", g === "bleachers" ? `${fmt(q.h, 1)} m, mesurée au LiDAR` : null], ["Revêtement", SOLS_T[q.sol]]]),
        `${q.pt ? "La place" : "L'emprise"} vient d'OpenStreetMap (© les contributeurs, ODbL) et le niveau du sol du LiDAR de l'IGN. ${g === "bleachers" ? "Les marches sont un dessin type." : q.pt ? "Le sens de la table n'est pas connu : elle est dessinée d'est en ouest." : q.s === "skateboard" ? "Les modules ne sont pas dessinés." : dessin ? "Les lignes, les buts, les filets et les paniers sont un dessin type aux dimensions réglementaires, pas un relevé." : "Seule la surface est dessinée."}`); }
    else if (o.jeu) fiche("Jeu d'enfants", L([["Longueur", `${fmt(o.jeu[4], 1)} m`], ["Largeur", `${fmt(o.jeu[5], 1)} m`], ["Hauteur", `${fmt(o.jeu[6], 1)} m`]]), "Sa place, son emprise et sa hauteur sont relevées au LiDAR de l'IGN, dans une aire de jeux d'OpenStreetMap (© les contributeurs, ODbL). Sa forme est un modèle type, choisi d'après ses dimensions : tour à toboggan, balançoire ou petit jeu. Les jeux cachés sous les arbres manquent.");
    else if (o.poteau || o.portique) fiche(o.poteau ? "Poteau de caténaire" : "Portique de caténaire", [], "Position et hauteur relevées au LiDAR de l'IGN. La forme est un modèle type ; les fils ne sont pas dessinés.");
    else { const q = o.oeuvre; fiche(q.n, L([["Genre", GENRES[q.s] || "Œuvre"], ["De", q.de], ["Date", q.an], ["Hauteur", q.h ? `${fmt(q.h, 1)} m, ${q.hs ? "d'après OpenStreetMap" : "mesurée au LiDAR"}` : null]]), `L'œuvre est à sa place (© les contributeurs d'OpenStreetMap, ODbL). ${PROPRES[q.n] ? "Son dessin est simplifié." : "Sa forme est un modèle type, pas une copie."}`); }
    return true; }
  return {nom: "objets", clic, get visible() { return voir; }, montre(v) { voir = v; for (const m of M) m.visible = v; if (tombes) tombes.visible = v; ombre(); demande(); },
    anime() { const e = eau?.(); if (!e) return false; for (const m of M) { const y = [e.loire, e.sevre][m.userData.nappe]; if (y != null && Math.abs(y - m.position.y) > .001) { m.position.y = y; m.updateMatrixWorld(); } } return false; }};
}
