// Les grands ponts hors de la maquette détaillée : Cheviré, Bellevue, Thouaré, Mauves, l'Erdre et la Sèvre. Écrits par cartes/jumeau/ponts_metropole.py (tuiles/metropole/ponts.bin et ponts.json), qui dit ce qui est mesuré, publié ou supposé.
// Deux finesses par pont : la forme, toujours là, et le détail (garde-corps, marques au sol, treillis secondaires), dessiné à moins de 1 200 m. À brancher ainsi, dans scene.js :
//   etat.ajouts.push(ponts({etat, demande, ombre, fiche, lignes}));
import * as THREE from "three";
import {PONTS, VILLE, arbresPres, batis, sols, tablier} from "./carres.js";
import {ton} from "./formes.js";
import {json} from "./outils.js";
import {RENDU} from "./rendu.js";

const VER = new URL(import.meta.url).search, RACINE = new URL("tuiles/metropole/", import.meta.url).href, TEL = Math.min(innerWidth, innerHeight) < 600;
const PRES = () => RENDU.econome ? 300 : RENDU.leger || TEL ? 600 : 1200;      // jusqu'où le détail est dessiné, en mètres depuis le bord du pont

/** Un lot du fichier : colonnes d'écarts ; chaque triangle a sa teinte et sa normale, donc trois sommets à lui. */
function geometrie(b, o, l, T) {
  const X = [0, 1, 2].map(() => { const a = new Int16Array(b, o, l.n); o += 2 * l.n; for (let i = 1; i < l.n; i++) a[i] += a[i - 1]; return a; }), I = new Uint16Array(b, o, 3 * l.nt); o += 6 * l.nt; for (let i = 1; i < I.length; i++) I[i] += I[i - 1]; const K = new Uint8Array(b, o, l.nt); o += l.nt + (l.nt & 1);
  const P = new Float32Array(9 * l.nt), C = new Uint8Array(9 * l.nt); for (let i = 0; i < I.length; i++) { const s = I[i], c = T[K[i / 3 | 0]]; P[3 * i] = l.o[0] + X[0][s] * l.pas; P[3 * i + 1] = l.o[2] + X[2][s] * l.pas; P[3 * i + 2] = -l.o[1] - X[1][s] * l.pas; C[3 * i] = c[0]; C[3 * i + 1] = c[1]; C[3 * i + 2] = c[2]; }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(P, 3)); g.setAttribute("color", new THREE.BufferAttribute(C, 3, true)); g.computeVertexNormals(); g.computeBoundingSphere(); g.computeBoundingBox(); return [g, o];
}

/** Le module, à ranger dans etat.ajouts. fiche et lignes : ceux de scene.js ; sans eux, les ponts sont dessinés mais ne répondent pas au clic. */
export function ponts({etat, demande, ombre, fiche, lignes}) {
  const {sc, cam} = etat, mat = new THREE.MeshStandardMaterial({vertexColors: true, roughness: .82, metalness: 0, side: THREE.DoubleSide}), GROS = [], FINS = [], rayon = new THREE.Raycaster(), pt = new THREE.Vector2(); let D = null, voir = true, marche = false;
  const pret = (async () => {
    const [d, r] = await Promise.all([json(RACINE + "ponts.json" + VER), fetch(RACINE + "ponts.bin" + VER)]); if (!r.ok) throw new Error("ponts.bin"); const b = await new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
    const t = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, t))), T = d.teintes.map(c => ton(...c, 255).map(Math.round)); let o = 4 + t, g; D = d;
    for (const l of h.lots) { [g, o] = geometrie(b, o, l, T); const m = new THREE.Mesh(g, mat); m.name = `pont_${l.pont}${l.fin ? "_detail" : ""}`; m.userData.pont = l.pont; m.castShadow = !l.fin; m.receiveShadow = true; m.visible = voir && !l.fin; if (l.fin) m.layers.set(1); sc.add(m); (l.fin ? FINS : GROS).push(m); if (!l.fin) PONTS.push(m); }      // dans PONTS : le double-clic y descend, et « Mesurer » les touche
    finesse(); ombre(); demande(); })().catch(e => console.info("ponts de la métropole :", e.message));
  /** Le détail suit la caméra ; et dès que la ville a son index, on marche sur ces tabliers comme sur les autres. */
  function finesse() {
    if (!marche && D && VILLE.index) { marche = true; (VILLE.index.tabliers ??= []).push(...D.tabliers); }
    let c = false; for (const m of FINS) { const v = voir && m.geometry.boundingBox.distanceToPoint(cam.position) < PRES(); if (m.visible !== v) { m.visible = v; c = true; } } if (c) demande(); }
  /** Les ponts posés dans l'emprise détaillée (la Beaujoire, la Jonelière, deux ponts de la Sèvre) : la circulation ne les connaît pas. Altitude du tablier si l'on roule dans son sens, sinon null : la rue du dessous reste dessous. */
  let DEDANS = null; function porte(x, z, dx, dz) {
    if (!voir || !D) return null; DEDANS ||= D.tabliers.filter(t => t.some(p => p[0] > -3300 && p[0] < 5700 && p[1] > -3350 && p[1] < 5650)); for (const t of DEDANS) { const h = tablier(x, z, [t]); if (h === null) continue; let k = 0, m = 1e9; const mx = i => (t[i][0] + t[i][2]) / 2, my = i => (t[i][1] + t[i][3]) / 2; for (let i = 0; i + 1 < t.length; i++) { const d = Math.hypot((mx(i) + mx(i + 1)) / 2 - x, (my(i) + my(i + 1)) / 2 + z); if (d < m) { m = d; k = i; } }
      const u = mx(k + 1) - mx(k), v = my(k + 1) - my(k); if (Math.abs(u * dx - v * dz) > .8 * Math.hypot(u, v) * Math.hypot(dx, dz)) return h; } return null; }
  function clic(px, py) {
    if (!voir || etat.monde || !fiche || !D) return false; pt.set(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2); rayon.setFromCamera(pt, cam); rayon.far = Infinity; const h = rayon.intersectObjects(GROS, false)[0]; if (!h) return false;
    rayon.far = h.distance - .4; if (rayon.intersectObjects([...batis(), ...sols(), ...PONTS.filter(p => !GROS.includes(p))], false).some(q => q.object.visible) || arbresPres(rayon.ray, Math.min(rayon.far, 1500))) return false;
    const f = D.ponts[h.object.userData.pont]; fiche(f.nom, f.lignes.flatMap(([t, v]) => lignes(t, v)), f.note); return true; }
  return {nom: "ponts de la métropole", pret, clic, get liste() { return D?.ponts || []; }, get visible() { return voir; }, porte, get la() { return voir && !!D; }, montre(v) { voir = v; for (const m of GROS) m.visible = v; finesse(); ombre(); demande(); }, anime() { finesse(); return false; }};
}
