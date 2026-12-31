// Trottoirs, passages piétons, bancs, arceaux, abris, voitures garées : mobilier/<carré>.bin (Nantes Métropole, IGN) et <carré>_osm.bin (OpenStreetMap, ODbL), écrits par app/scripts/jumeau_mobilier.py.
// Rien n'est chargé ni dessiné loin de la caméra : un modèle par sorte d'objet, répété autour du visiteur.
import {adr} from "./adresses.js";
import * as THREE from "three";
import {matiere} from "./matieres.js";
import {VILLE, batis, sols, PONTS, EMBLEMES, arbresPres} from "./carres.js";
import {RENDU} from "./rendu.js";

const DOS = new URL("mobilier/", import.meta.url).href, TEL = Math.min(innerWidth, innerHeight) < 600;
const POSE = () => RENDU.econome ? 170 : RENDU.leger || TEL ? 260 : 600, PRES = () => RENDU.leger || TEL ? 1 : 2.2;      // en mètres : jusqu'où un carré reçoit ses trottoirs ; multiplicateur de la portée des objets

// ------------------------------------------------------------------ lecture
async function lit(nom) {
  const r = await fetch(adr(DOS + nom + ".bin"), {signal: AbortSignal.timeout(60000)}); if (!r.ok) { if (r.status === 404) return null; throw new Error(nom); }
  const b = await new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(), t = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, t))), c = {types: h.types, osm: h.osm}; let o = 4 + t;
  for (const [k, ty, m] of h.cols) { if (ty === "d") { const a = new Uint8Array(b, o, 3 * m), d = new Int32Array(m); let v = 0; for (let i = 0; i < m; i++) { const q = a[i] | a[m + i] << 8 | a[2 * m + i] << 16; d[i] = v += q >> 1 ^ -(q & 1); } c[k] = d; o += 3 * m; } else { c[k] = new (ty === "u1" ? Uint8Array : Int16Array)(b, o, m); o += c[k].byteLength; } o += -o & 3; } return c;
}
function maille(x, y, z, f) { const n = x.length, p = new Float32Array(3 * n); for (let i = 0; i < n; i++) { p[3 * i] = x[i] / 100; p[3 * i + 1] = y[i] / 100; p[3 * i + 2] = z[i] / 100; }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(p, 3)); g.setAttribute("jour", new THREE.BufferAttribute(new Uint8Array(n).fill(255), 1, true)); g.setIndex(new THREE.BufferAttribute(n > 65535 ? Uint32Array.from(f) : Uint16Array.from(f), 1)); return g; }
const TON = [[.33, .32, .30], [.25, .245, .235], [.62, .62, .60]];      // bordure de granit, chant, peinture blanche

// ------------------------------------------------------------------ les modèles : quelques boîtes et cylindres, colorés par sommet
const G = {}; function modele(l) { // [forme, couleur, x, y, z, rotation x, y, z]
  const P = [], N = [], C = [], m = new THREE.Matrix4(), e = new THREE.Euler(), q = new THREE.Quaternion(), un = new THREE.Vector3(1, 1, 1);
  for (const [g0, c, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0] of l) { const g = (g0.index ? g0.toNonIndexed() : g0.clone()).applyMatrix4(m.compose(new THREE.Vector3(x, y, z), q.setFromEuler(e.set(rx, ry, rz)), un)); P.push(...g.attributes.position.array); N.push(...g.attributes.normal.array); const n = g.attributes.position.count; for (let i = 0; i < n; i++) C.push(...c); }
  const g = new THREE.BufferGeometry(); for (const [k, a] of [["position", P], ["normal", N], ["color", C]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(a), 3)); g.computeBoundingSphere(); return g; }
const B = (a, b, c) => new THREE.BoxGeometry(a, b, c), Y = (r, h, n = 8, r2 = r) => new THREE.CylinderGeometry(r2, r, h, n), ARC = (r, t) => new THREE.TorusGeometry(r, t, 4, 8, Math.PI);
const bois = [.17, .095, .045], vert = [.03, .07, .05], gris = [.16, .17, .18], clair = [.45, .46, .46], verre = [.10, .15, .17], noir = [.02, .02, .022], pierre = [.38, .35, .30], jaune = [.60, .38, .01], blanc = [.8, .8, .8], rouge = [.5, .03, .02], bleu = [.02, .055, .14];
/** Une voiture : sa silhouette de profil, donnée en points et resserrée vers le toit, avec vitres, roues, feux. Le blanc prend la teinte de chaque voiture. */
function auto() {
  const W = .87, bas = [[-2.02, .34], [-2.08, .62], [-2.02, .93], [-1.85, .98], [.86, .95], [1.62, .84], [1.98, .70], [2.06, .48], [2.02, .26], [-1.7, .24]], haut = [[-1.98, .95], [-1.66, 1.38], [-1.2, 1.47], [-.1, 1.46], [.98, .93]], P = [], N = [], C = [];
  const tri = (a, b, c, co) => { const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1; for (const p of [a, b, c]) { P.push(...p); N.push(n[0] / l, n[1] / l, n[2] / l); C.push(...co); } }, quad = (a, b, c, d, co) => { tri(a, b, c, co); tri(a, c, d, co); };
  const la = y => W - .05 - .32 * (y - .93), plat = () => W, corps = [1, 1, 1], vitre = [.035, .045, .055];      // les flancs rentrent vers le toit
  const flanc = (l, k, la) => { for (const s of [1, -1]) { const q = l.map(([x, y]) => [x, y, s * la(y)]), t = THREE.ShapeUtils.triangulateShape(l.map(([x, y]) => new THREE.Vector2(x, y)), []); for (const [a, b, c] of t) s > 0 ? tri(q[a], q[b], q[c], k) : tri(q[c], q[b], q[a], k); } };
  flanc([...bas].reverse(), corps, plat); for (let i = 0; i < bas.length; i++) { const a = bas[i], b = bas[(i + 1) % bas.length]; quad([a[0], a[1], W], [b[0], b[1], W], [b[0], b[1], -W], [a[0], a[1], -W], i > 7 ? noir : corps); }
  flanc([...haut].reverse(), corps, la); for (let i = 0; i + 1 < haut.length; i++) { const a = haut[i], b = haut[i + 1]; quad([a[0], a[1], la(a[1])], [b[0], b[1], la(b[1])], [b[0], b[1], -la(b[1])], [a[0], a[1], -la(a[1])], corps); }
  const v = (p, q, r, t) => quad(p, q, r, t, vitre), e = .012, z = y => la(y) - .07;      // pare-brise, lunette, vitres latérales
  v([.93, .985, z(.98)], [-.02, 1.445, z(1.44)], [-.02, 1.445, -z(1.44)], [.93, .985, -z(.98)]); v([-1.7, 1.365, z(1.36)], [-1.985, .99, z(.99)], [-1.985, .99, -z(.99)], [-1.7, 1.365, -z(1.36)]);
  for (const s of [1, -1]) for (const [a, b, c, d] of [[[-1.62, 1.0], [-.47, 1.0], [-.47, 1.38], [-1.42, 1.36]], [[-.39, 1.0], [.76, 1.0], [-.06, 1.38], [-.39, 1.38]]]) { const q = [a, b, c, d].map(([x, y]) => [x, y, s * (la(y) + e)]); s > 0 ? quad(...q, vitre) : quad(...q.reverse(), vitre); }
  const r = modele([...[[1.28, .78], [1.28, -.78], [-1.26, .78], [-1.26, -.78]].flatMap(([x, zz]) => [[Y(.315, .2, 12), noir, x, .315, zz, Math.PI / 2], [Y(.19, .21, 8), [.32, .33, .34], x, .315, zz, Math.PI / 2]]), ...[.62, -.62].flatMap(zz => [[B(.1, .12, .34), [.75, .73, .66], 1.95, .68, zz], [B(.08, .16, .26), rouge, -2.03, .80, zz]]), [B(.04, .1, .5), blanc, -2.075, .52], [B(.04, .1, .5), blanc, 2.05, .42]]);
  const f = new THREE.BufferGeometry(); for (const [k, a, c] of [["position", P, r.attributes.position.array], ["normal", N, r.attributes.normal.array], ["color", C, r.attributes.color.array]]) { const t = new Float32Array(a.length + c.length); t.set(a); t.set(c, a.length); f.setAttribute(k, new THREE.BufferAttribute(t, 3)); } f.computeBoundingSphere(); return f; }
const FAIT = {
  banc: () => modele([[B(1.8, .05, .13), bois, 0, .45, -.16], [B(1.8, .05, .13), bois, 0, .45, 0], [B(1.8, .05, .13), bois, 0, .45, .16], [B(1.8, .12, .04), bois, 0, .64, .27, -.2], [B(1.8, .12, .04), bois, 0, .80, .30, -.2], [B(.06, .45, .44), vert, -.7, .22], [B(.06, .45, .44), vert, .7, .22], [B(.05, .5, .05), vert, -.7, .62, .28, -.2], [B(.05, .5, .05), vert, .7, .62, .28, -.2]]),
  corbeille: () => modele([[Y(.22, .72, 10, .25), vert, 0, .48], [Y(.26, .05, 10), gris, 0, .86], [Y(.05, .15, 6), gris, 0, .07]]),
  potelet: () => modele([[Y(.045, 1, 7), gris, 0, .5], [new THREE.SphereGeometry(.065, 7, 5), blanc, 0, 1.03]]),
  arceau: () => modele([[Y(.027, .55, 6), clair, -.33, .27], [Y(.027, .55, 6), clair, .33, .27], [ARC(.33, .027), clair, 0, .55]]),
  abri: () => modele([[B(3.6, .1, 1.6), gris, 0, 2.5], [B(3.5, 1.9, .03), verre, 0, 1.3, .7], [B(.03, 1.9, 1.1), verre, 1.72, 1.3, .15], ...[[-1.7, .7], [0, .7], [1.7, .7]].map(([x, z]) => [B(.07, 2.45, .07), gris, x, 1.22, z]), [B(.08, 1.8, 1.15), blanc, -1.72, 1.3, .12], [B(2, .05, .35), bois, .3, .48, .45]]),
  abri_velos: () => modele([[B(5, .08, 2.2), gris, 0, 2.2, 0, .06], [B(4.9, 1.7, .03), verre, 0, 1.2, 1], ...[[-2.4, 1], [2.4, 1], [-2.4, -1], [2.4, -1]].map(([x, z]) => [B(.08, 2.2, .08), gris, x, 1.1, z]), ...[-1.6, -.8, 0, .8, 1.6].map(x => [ARC(.33, .027), clair, x, .55, 0, 0, Math.PI / 2])]),
  toilettes: () => modele([[B(3.2, 2.5, 2), gris, 0, 1.25], [B(3.4, .14, 2.2), noir, 0, 2.57], [B(.95, 2, .04), clair, -.6, 1.02, -1.01]]),
  fontaine: () => modele([[Y(2.2, .55, 20), pierre, 0, .27], [Y(1.95, .06, 20), [.06, .13, .16], 0, .54], [Y(.35, 1.5, 10, .22), pierre, 0, .95], [Y(.3, .18, 14, .8), pierre, 0, 1.7]]),
  /** La fontaine Wallace, grand modèle de fonte (2,7 m) : soubassement à pans, quatre cariatides, dôme à écailles et pointe. */
  wallace: () => { const f = [.012, .036, .027], c = [.02, .052, .039]; return modele([[Y(.52, .12, 8), pierre, 0, .06], [Y(.42, .16, 8), f, 0, .2], [Y(.33, .78, 8, .29), f, 0, .67], [Y(.30, .12, 8, .40), c, 0, 1.12], [Y(.40, .05, 12), c, 0, 1.2],
    ...[0, 1, 2, 3].flatMap(i => { const a = (i + .5) * Math.PI / 2, x = .25 * Math.cos(a), z = .25 * Math.sin(a); return [[Y(.085, .42, 6, .055), c, x, 1.43, z], [Y(.055, .2, 6, .07), c, x, 1.73, z], [new THREE.SphereGeometry(.05, 6, 5), c, x, 1.88, z]]; }),
    [Y(.42, .07, 12), f, 0, 1.97], [Y(.44, .05, 12), c, 0, 2.03], [Y(.35, .16, 10, .31), f, 0, 2.13], [Y(.31, .17, 10, .12), c, 0, 2.29], [Y(.11, .1, 8, .08), f, 0, 2.42], [Y(.05, .24, 6, .005), c, 0, 2.58]]); },
  borne_fontaine: () => modele([[B(.24, .95, .24), vert, 0, .48], [B(.14, .05, .14), clair, .16, .7]]),
  boite: () => modele([[B(.4, .75, .5), jaune, 0, 1.05], [B(.12, .7, .12), gris, 0, .35]]),
  feu: () => modele([[Y(.055, 3.2, 7), gris, 0, 1.6], [B(.2, .85, .26), noir, .05, 2.85], ...[[3.12, [.6, .04, .02]], [2.86, [.25, .14, .01]], [2.6, [.02, .22, .10]]].map(([y, c]) => [Y(.085, .03, 8), c, .16, y, 0, 0, 0, Math.PI / 2])]),
  arret: () => modele([[Y(.045, 2.6, 7), gris, 0, 1.3], [B(.05, .5, .42), blanc, 0, 2.4], [B(.055, .12, .42), bleu, 0, 2.6], [B(.05, .6, .36), clair, 0, 1.4]]),
  conteneur: () => modele([[B(1.3, 1.35, 1.2), [.05, .13, .09], 0, .7], [B(1.35, .12, 1.25), noir, 0, 1.42], [Y(.13, .06, 10), noir, .66, 1.05, 0, 0, 0, Math.PI / 2]]),
  colonne: () => modele([[Y(.62, 3, 14), [.42, .40, .33], 0, 1.7], [Y(.7, .25, 14), vert, 0, .12], [Y(.78, .16, 14), vert, 0, 3.25], [new THREE.SphereGeometry(.6, 12, 5, 0, 7, 0, Math.PI / 2), vert, 0, 3.3]]),
  table: () => modele([[B(1.8, .06, .75), bois, 0, .74], [B(1.8, .05, .28), bois, 0, .44, .72], [B(1.8, .05, .28), bois, 0, .44, -.72], [B(.08, .74, 1.4), bois, -.65, .37], [B(.08, .74, 1.4), bois, .65, .37]]),
  voiture: auto,
  terrasse: () => modele([...[-1.5, 1.5].flatMap(x => [[Y(1.45, .5, 8, .06), [.62, .55, .42], x, 2.35], [Y(.03, 2.3, 6), gris, x, 1.15], [Y(.38, .04, 10), clair, x, .74], [Y(.04, .72, 6), gris, x, .37], ...[[-.62, 0], [.62, 0], [0, .62], [0, -.62]].flatMap(([a, b]) => [[B(.4, .04, .4), noir, x + a, .45, b], [B(.4, .4, .04), noir, x + a * 1.3, .65, b * 1.3, 0, a ? Math.PI / 2 : 0]])])]),
  quai: () => modele([[B(6, .08, 2.6), [.33, .32, .30], 0, .04], [B(6, .02, .3), [.62, .60, .52], 0, .09, 1.1], [B(6, .02, .3), [.62, .60, .52], 0, .09, -1.1]]),
  manege: () => modele([[Y(4.4, .3, 18), rouge, 0, .15], [Y(.45, 4.2, 10), [.78, .70, .45], 0, 2.4], [Y(4.7, 1.5, 18, .25), [.72, .12, .08], 0, 4.75], [Y(4.72, .35, 18), [.80, .72, .46], 0, 3.85], ...Array.from({length: 9}, (_, i) => [Y(.05, 3.5, 6), [.80, .72, .46], 3.6 * Math.cos(i * .698), 2, 3.6 * Math.sin(i * .698)]), ...Array.from({length: 6}, (_, i) => [B(.9, .7, .3), i % 2 ? blanc : [.62, .45, .20], 2.7 * Math.cos(i * 1.047), 1.1, 2.7 * Math.sin(i * 1.047), 0, -i * 1.047 + Math.PI / 2])]),
  kiosque: () => modele([[B(2.2, 2.4, 2.2), vert, 0, 1.2], [B(2.9, .14, 2.9), noir, 0, 2.5], [B(1.6, .9, .05), verre, 0, 1.5, 1.11], [B(2.3, .5, .06), [.75, .73, .66], 0, 2.15, 1.12]]),
  station_velo: () => modele([[B(7, .06, .4), gris, 0, .03], ...[-3, -2, -1, 0, 1, 2, 3].map(x => [B(.12, .75, .2), clair, x, .4]), [B(.35, 1.9, .3), bleu, 3.9, .95]])
};
const PORTEE = {potelet: 90, corbeille: 110, arceau: 110, banc: 130, boite: 130, borne_fontaine: 110, table: 130, feu: 200, arret: 170, conteneur: 170, station_velo: 200, fontaine: 260, wallace: 200, colonne: 260, abri: 280, abri_velos: 280, toilettes: 280, voiture: 210, terrasse: 230, quai: 300, manege: 380, kiosque: 280}, CAP = {voiture: 1000, arceau: 900, potelet: 400}, SOMBRE = new Set(["potelet", "arceau", "corbeille", "borne_fontaine"]);
const TEINTES = [[.62, .62, .61], [.62, .62, .61], [.03, .03, .035], [.03, .03, .035], [.16, .17, .18], [.16, .17, .18], [.33, .34, .35], [.02, .06, .16], [.28, .03, .03], [.07, .10, .09], [.36, .31, .24]];

const NM = "Nantes Métropole", OSM = "© les contributeurs d'OpenStreetMap (ODbL)", NOMS = {banc: "Banc", corbeille: "Corbeille", potelet: "Potelet", arceau: "Arceau à vélos", abri: "Abri", abri_velos: "Abri à vélos", toilettes: "Toilettes publiques", fontaine: "Fontaine", wallace: "Fontaine Wallace", boite: "Boîte aux lettres", feu: "Feux tricolores", arret: "Arrêt de transport", conteneur: "Conteneur de tri", colonne: "Colonne d'affichage", table: "Table de pique-nique", voiture: "Voiture garée", station_velo: "Station de vélos", borne_fontaine: "Eau potable", terrasse: "Terrasse de café", quai: "Quai de tram", manege: "Manège", kiosque: "Kiosque"};

// ------------------------------------------------------------------ dans la scène
/** Branche le mobilier : à ajouter à etat.ajouts. */
export function mobilier({etat, demande, ombre, fiche, lignes}) {
  const {sc, cam} = etat, faits = new Map(), IM = {}, der = new THREE.Vector3(1e9, 0, 0), M = new THREE.Matrix4(), mat = new THREE.MeshStandardMaterial({vertexColors: true, roughness: .62, metalness: .05, side: THREE.DoubleSide}); let occupe = false, refaire = true, leger = null, voir = true, tour = 0, prets = 0;
  async function charge(c) { occupe = true; const e = {g: c.g, l: [], o: [], t: performance.now()}; faits.set(c, e);
    try { const a = await lit(c.nom), b = a?.osm ? await lit(c.nom + "_osm") : null; if (faits.get(c) !== e || c.g !== e.g) return;
      if (a?.tf.length) { const g = maille(a.tx, a.ty, a.tz, a.tf), n = a.tx.length, uv = new Float32Array(2 * n); for (let i = 0; i < n; i++) { uv[2 * i] = a.tx[i] / 5e4 + .5; uv[2 * i + 1] = a.tz[i] / 5e4 + .5; } g.setAttribute("uv", new THREE.BufferAttribute(uv, 2)); g.computeVertexNormals(); e.pave = matiere({map: c.sol.material.map, roughness: .94, metalness: 0, color: new THREE.Color(1.17, 1.12, 1.04)}, "sol", c.propres); e.l.push(new THREE.Mesh(g, e.pave)); }
      if (a?.bf.length) { const g = maille(a.bx, a.by, a.bz, a.bf), n = a.bx.length, co = new Float32Array(3 * n); for (let i = 0; i < n; i++) co.set(TON[a.bc[i]], 3 * i); g.setAttribute("color", new THREE.BufferAttribute(co, 3)); g.computeVertexNormals(); const m = matiere({vertexColors: true, roughness: .85, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1}, "rue", c.propres); e.l.push(new THREE.Mesh(g, m)); e.m = m; }
      for (const m of e.l) { m.receiveShadow = true; m.visible = voir; e.g.add(m); m.updateMatrixWorld(true); }
      for (const q of [a, b]) if (q) for (let i = 0; i < q.k.length; i++) { const an = q.a[i] / 128 * Math.PI, X = q.x[i] / 100 + c.x, Z = q.z[i] / 100 + c.z; e.o.push({b: q === b, k: q.types[q.k[i]], x: X, y: q.y[i] / 100, z: Z, c: Math.cos(an), s: Math.sin(an), t: Math.abs(q.x[i] * 7 + q.z[i] * 13) % TEINTES.length}); }
    } catch (x) { console.info("mobilier", c.nom, ":", x.message); e.rate = true; setTimeout(() => { refaire = true; demande(); }, 21000); } finally { occupe = false; refaire = true; demande(); } }
  const libere = e => { for (const m of e.l) { e.g.remove(m); m.geometry.dispose(); } e.m?.dispose(); e.pave?.dispose(); refaire = true; };
  function pose() { // autour de la caméra seulement
    const n = {}, f = PRES(), p = cam.position, co = new THREE.Color();
    if (voir) for (const e of faits.values()) for (const o of e.o) { const r = PORTEE[o.k] * f, dx = o.x - p.x, dy = o.y - p.y, dz = o.z - p.z; if (dx * dx + dy * dy + dz * dz > r * r) continue;
      let im = IM[o.k]; if (!im) { im = IM[o.k] = new THREE.InstancedMesh(FAIT[o.k](), mat, CAP[o.k] || 260); im.frustumCulled = false; im.receiveShadow = true; im.castShadow = !SOMBRE.has(o.k); im.name = "mobilier_" + o.k; if (o.k === "voiture") im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(3 * im.count), 3); im.userData.cap = im.count; sc.add(im); }
      const i = n[o.k] = n[o.k] ?? 0; if (i >= im.userData.cap) continue; M.set(o.c, 0, o.s, o.x, 0, 1, 0, o.y, -o.s, 0, o.c, o.z, 0, 0, 0, 1); im.setMatrixAt(i, M); if (im.instanceColor) im.setColorAt(i, co.setRGB(...TEINTES[o.t])); n[o.k]++; }
    for (const [k, im] of Object.entries(IM)) { im.count = n[k] || 0; im.visible = im.count > 0; im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; }
  }
  const rayon = new THREE.Raycaster(), pt = new THREE.Vector2();
  function clic(px, py) { // l'objet sous le doigt, s'il est devant les murs
    if (!voir || etat.monde || !fiche) return false; pt.set(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2); rayon.setFromCamera(pt, cam); rayon.far = 160; const l = Object.values(IM).filter(i => i.visible); for (const i of l) i.computeBoundingSphere(); const h = rayon.intersectObjects(l, false)[0]; if (!h) return false; rayon.far = h.distance - .4; if (rayon.intersectObjects([...batis(), ...sols(), ...PONTS, ...EMBLEMES], false).some(q => q.object.visible) || arbresPres(rayon.ray, rayon.far)) return false;
    const k = h.object.name.slice(9); let m = null, d = 9; h.object.getMatrixAt(h.instanceId, M); for (const e of faits.values()) for (const o of e.o) if (o.k === k) { const q = Math.hypot(o.x - M.elements[12], o.z - M.elements[14]); if (q < d) { d = q; m = o; } }
    if (k === "voiture") fiche("Voiture garée", lignes([["Place", "position réelle, relevée par Nantes Métropole"], ["Voiture", "illustration"]]), "La place existe. La voiture est tirée au sort : aucune donnée ne dit si la place est occupée.");
    else if (k === "terrasse") fiche(NOMS[k], lignes([["Relevé", OSM]]), "L'établissement déclare une terrasse. Quand le relevé n'en donne pas le contour, elle est posée devant sa façade : son emplacement exact, sa taille et ses parasols sont supposés.");
    else if (k === "quai") fiche(NOMS[k], lignes([["Position", OSM]]), "Le quai est à sa place. Sa largeur et son abri sont des modèles types.");
    else if (k === "wallace") fiche(NOMS[k], lignes([["Position", OSM], ["Hauteur", "2,7 m, celle du grand modèle"]]), "La fontaine est à sa place. Son dessin reprend le grand modèle de fonte verte, simplifié : la hauteur n'est pas mesurée sur place.");
    else fiche(NOMS[k], lignes([["Position", m?.b ? OSM : NM]]), "L'objet est à sa place. Son dessin est un modèle type, pas une copie."); return true; }
  return {nom: "mobilier", faits, IM, clic,
    get visible() { return voir; },
    montre(v) { voir = v; for (const e of faits.values()) for (const m of e.l) m.visible = v; refaire = true; demande(); },
    anime() { if (leger !== RENDU.niveau) { leger = RENDU.niveau; refaire = true; }
      for (const [c, e] of faits) if (e.pave && c.sol && e.pave.map !== c.sol.material.map) e.pave.map = c.sol.material.map;      // la photo du sol s'affine quand on s'approche : le trottoir suit
      let n = 0; for (const c of VILLE.carres.values()) if (c.etat === 2) n++; if (n !== prets) { prets = n; refaire = true; }      // un quartier vient d'arriver, même si rien ne bouge
      if (++tour % 6 === 0 || refaire) { const d = POSE(); for (const [c, e] of faits) if (c.g !== e.g || c.etat !== 2 || c.d > d * 1.3) { libere(e); faits.delete(c); } else if (e.rate && performance.now() - e.t > 2e4) faits.delete(c);
        if (voir && !occupe) { let m = null; for (const c of VILLE.carres.values()) if (c.etat === 2 && !faits.has(c) && c.d < d && (!m || c.d < m.d)) m = c; if (m) charge(m); } }
      if (refaire || der.distanceTo(cam.position) > 10) { if (refaire) ombre(); refaire = false; der.copy(cam.position); pose(); } return false; }};
}
