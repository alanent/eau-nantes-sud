// Bateaux et pontons, trains, poteaux des voies, statues et œuvres d'art (couches/objets.json), monuments des cimetières (couches/tombes.bin) : écrits par app/scripts/jumeau_objets.py.
// La place et les dimensions sont réelles (LiDAR HD de l'IGN, OpenStreetMap) ; la forme est un modèle type, et chaque fiche le dit.
// Tout tient en trois maillages : ce qui flotte sur la Loire (monte avec la marée), ce qui flotte sur la Sèvre, et le reste.
import * as THREE from "three";
import {batis, sols, PONTS, EMBLEMES, arbresPres} from "./carres.js";

const VER = new URL(import.meta.url).search, URL_ = new URL("couches/objets.json", import.meta.url).href;
const fmt = (v, n = 0) => v.toLocaleString("fr-FR", {minimumFractionDigits: n, maximumFractionDigits: n});
const COQUES = [[.03, .035, .04], [.03, .05, .11], [.04, .09, .07], [.16, .04, .035], [.10, .10, .10], [.30, .30, .29]], VITRE = [.03, .045, .055], BRONZE = [.10, .14, .11], PIERRE = [.45, .42, .36], ACIER = [.20, .21, .21], CORTEN = [.24, .11, .06], BOIS = [.33, .22, .12];
const GENRES = {statue: "Statue", bust: "Buste", sculpture: "Sculpture", installation: "Installation", war_memorial: "Monument aux morts", memorial: "Monument commémoratif", stele: "Stèle", stone: "Pierre commémorative", inscription: "Inscription", architecture: "Œuvre", lacquerware: "Œuvre", fountain: "Fontaine"};
const TYPE = {statue: 4.2, bust: 2.4, sculpture: 3, installation: 2.5, war_memorial: 4, memorial: 3, stele: 1.8, stone: 1.2, inscription: 1.2};      // hauteur supposée, socle compris, quand le LiDAR n'a rien mesuré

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
const PROPRES = {      // quelques œuvres ont un dessin à elles, simplifié
  "Lunar Tree": (T, H) => { const blanc = [.82, .82, .80], br = (x, y, z, l, r, ax, az, n) => { T.pose(Y(r, l, 6, r * .6), blanc, x + Math.sin(az) * Math.cos(ax) * l / 2, y + Math.cos(az) * l / 2, z + Math.sin(az) * Math.sin(ax) * l / 2, 0, -ax, -az); if (n > 0) { const X = x + Math.sin(az) * Math.cos(ax) * l, Yh = y + Math.cos(az) * l, Z = z + Math.sin(az) * Math.sin(ax) * l; for (const k of [0, 1, 2]) br(X, Yh, Z, l * .68, r * .6, ax + 2.1 * k + n, az * .6 + .55, n - 1); } }; br(0, 0, 0, H * .38, H * .04, 0, 0, 3); },
  "Résolution des forces en présence": (T, H) => { const r = Math.max(2.6, H / 2), g = 2.399963; for (let i = 0; i < 120; i++) { const t = Math.acos(1 - 2 * (i + .5) / 120), f = g * i; T.pose(Y(.24, r * 1.95, 5, .05), BOIS.map(v => v * (.75 + .5 * (i % 3) / 2)), 0, r + .4, 0, 0, f, t); } T.pose(S(r * .5, 10), BOIS, 0, r + .4); },
  "Le Pendule": (T, H) => { T.pose(B(.12, 7, .12), ACIER, 0, H - 3.5, 0, 0, 0, .12); T.pose(Y(.5, .18, 14), ACIER, .42, H - 7, 0, Math.PI / 2); },
  "On va marcher sur la lune": T => { const g = new THREE.SphereGeometry(9, 20, 6, 0, 7, 0, .62); T.pose(g, [.42, .42, .40], 0, -7.3); for (const [x, z, r] of [[1.5, 1, 1.1], [-2, -1.2, 1.4], [.2, -3, .9], [-1, 2.6, 1]]) T.pose(Y(r, .08, 14), [.12, .12, .12], x, 1.72 - (x * x + z * z) / 18, z); }
};
function oeuvre(T, q) {
  const H = q.h || HAUTES[q.n] || TYPE[q.s] || 3, pierre = /pierre|stone|granit|marbre|marble|calcaire|tuffeau/i.test(q.m || "") || /stele|stone|inscription|memorial/.test(q.s), k = pierre ? PIERRE : /acier|steel|corten|metal|métal|fer|alumin/i.test(q.m || "") ? CORTEN : BRONZE;
  T.debut({oeuvre: q}, q.x, q.z, -q.y, 0);
  if (PROPRES[q.n]) PROPRES[q.n](T, H);
  else if (/équestre/i.test(q.n)) { const s = H * .5; T.pose(B(s * .95, s, s * .45), PIERRE, 0, s / 2); T.pose(B(s * .62, s * .26, s * .2), k, 0, s * 1.42); for (const [x, z] of [[-.24, -.07], [-.24, .07], [.24, -.07], [.24, .07]]) T.pose(B(s * .06, s * .32, s * .06), k, x * s, s * 1.16, z * s); T.pose(B(s * .12, s * .3, s * .12), k, s * .32, s * 1.62, 0, 0, 0, -.5); T.pose(S(s * .09, 6), k, s * .42, s * 1.78); T.pose(Y(s * .09, s * .34, 6, s * .07), k, -.02 * s, s * 1.7); T.pose(S(s * .07, 6), k, -.02 * s, s * 1.93); }
  else if (q.s === "statue") { const s = H * .45, f = H - s; T.pose(B(Math.max(.7, s * .5), s, Math.max(.7, s * .5)), PIERRE, 0, s / 2); T.pose(Y(f * .14, f * .62, 8, f * .1), k, 0, s + f * .31); T.pose(Y(f * .1, f * .2, 8, f * .13), k, 0, s + f * .72); T.pose(S(f * .085, 8), k, 0, s + f * .915); }
  else if (q.s === "bust") { const s = H * .72; T.pose(Y(.28, s, 8, .22), PIERRE, 0, s / 2); T.pose(Y(.3, (H - s) * .45, 8, .16), k, 0, s + (H - s) * .22); T.pose(S((H - s) * .3, 8), k, 0, s + (H - s) * .7); }
  else if (/stele|stone|inscription/.test(q.s)) T.pose(B(Math.min(1.4, H * .6), H, .28), PIERRE, 0, H / 2);
  else if (/memorial/.test(q.s)) { T.pose(B(Math.min(3, H * .5), H * .2, Math.min(3, H * .5)), PIERRE, 0, H * .1); T.pose(Y(Math.min(1.1, H * .16), H * .8, 4, Math.min(.6, H * .08)), PIERRE, 0, H * .6, 0, 0, Math.PI / 4); }
  else { const s = Math.min(.5, H * .12); T.pose(B(Math.min(1.6, H * .5), s, Math.min(1.6, H * .5)), PIERRE, 0, s / 2); for (let i = 0; i < 3; i++) T.pose(B(H * (.3 - .06 * i), (H - s) / 3, H * (.22 - .04 * i)), k, 0, s + (H - s) * (i + .5) / 3, 0, 0, .7 * i + (q.x % 3)); }      // une forme libre, à la bonne hauteur
  T.fin();
}

// ------------------------------------------------------------------ dans la scène
/** Branche les objets : à ajouter à etat.ajouts. `eau()` rend {loire, sevre} : les niveaux du moment. */
export function objets({etat, demande, ombre, fiche, lignes, eau}) {
  const {sc, cam} = etat, mat = new THREE.MeshStandardMaterial({vertexColors: true, roughness: .7, metalness: .05, side: THREE.DoubleSide}), M = []; let voir = true, D = null, niv = [null, null];
  fetch(URL_ + VER).then(r => r.ok ? r.json() : Promise.reject(new Error(r.status))).then(d => { D = d; const T = [tas(), tas(), tas()];
    d.bateaux.forEach((b, i) => { const t = T[b[7]]; t.debut({bateau: b}, b[1], b[7] === 2 ? b[8] : 0, -b[2], b[3]); bateau(t, b, i); t.fin(); });
    for (const q of d.trains) train(T[2], q); for (const q of d.poteaux) poteau(T[2], q); for (const q of d.portiques) portique(T[2], q); for (const q of d.oeuvres) oeuvre(T[2], q); for (const q of d.abris || []) abri(T[2], q);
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
    if (o.bateau) { const b = o.bateau, nappe = ["la Loire", "la Sèvre", "une eau calme"][b[7]]; fiche(b[0] ? "Ponton" : b[4] >= 15 ? "Péniche ou grand bateau" : "Bateau", L([["Longueur", `${fmt(b[4], 1)} m`], ["Largeur", `${fmt(b[5], 1)} m`], ["Hauteur au-dessus de l'eau", `${fmt(b[6], 1)} m`], ["Sur", nappe]]), `Mesuré au LiDAR de l'IGN : ${b[0] ? "ce ponton" : "ce bateau"} était là ${VOL()}. Sa silhouette vient du relevé et ses teintes de la photo aérienne ; le détail est dessiné.`); }
    else if (o.train) fiche("Train", L([["Longueur", `${fmt(o.train.L)} m`], ["Hauteur", `${fmt(o.train.h, 1)} m`]]), `Ce train était à cet endroit ${VOL()} : le LiDAR de l'IGN l'a vu. Ce n'est pas la circulation du moment. Les voitures sont un modèle type.`);
    else if (o.abri) fiche("Construction absente de la carte", L([["Hauteur", `${fmt(o.abri[1], 1)} m`]]), "Abri, auvent, hangar ou tribune : le LiDAR de l'IGN voit ici un toit qu'aucun bâtiment de la carte ne couvre. Le volume est simple, à toit plat ; on ne sait pas s'il est ouvert dessous.");
    else if (o.poteau || o.portique) fiche(o.poteau ? "Poteau de caténaire" : "Portique de caténaire", [], "Position et hauteur relevées au LiDAR de l'IGN. La forme est un modèle type ; les fils ne sont pas dessinés.");
    else { const q = o.oeuvre; fiche(q.n, L([["Genre", GENRES[q.s] || "Œuvre"], ["De", q.de], ["Date", q.an], ["Hauteur", q.h ? `${fmt(q.h, 1)} m, mesurée au LiDAR` : null]]), `L'œuvre est à sa place (© les contributeurs d'OpenStreetMap, ODbL). ${PROPRES[q.n] ? "Son dessin est simplifié." : "Sa forme est un modèle type, pas une copie."}`); }
    return true; }
  return {nom: "objets", clic, get visible() { return voir; }, montre(v) { voir = v; for (const m of M) m.visible = v; if (tombes) tombes.visible = v; ombre(); demande(); },
    anime() { const e = eau?.(); if (!e) return false; for (const m of M) { const y = [e.loire, e.sevre][m.userData.nappe]; if (y != null && Math.abs(y - m.position.y) > .001) { m.position.y = y; m.updateMatrixWorld(); } } return false; }};
}
