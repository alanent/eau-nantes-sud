// La ville par carrés de 500 m : au loin une version légère de toute l'île, et autour de la caméra les carrés détaillés,
// chargés du plus proche au plus lointain, avec des images de plus en plus fines quand on s'approche. Les fichiers viennent de cartes/jumeau/assembler*.py.
import {adr} from "./adresses.js";
import * as THREE from "three";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
import {clip, json} from "./outils.js";
import {FAITS, U, noir, matiere} from "./matieres.js";
import {RENDU} from "./rendu.js";
import * as SERRE from "./serre.js";

const TEL = Math.min(innerWidth, innerHeight) < 600, RACINE = "tuiles/", C = 500;
const RAYON = () => RENDU.econome ? 260 : RENDU.leger ? 380 : TEL ? 420 : 900;                                       // en mètres, jusqu'où un carré est montré en détail
// [taille d'image, jusqu'à quelle distance] ; la dernière sert partout ailleurs
const ECONOME = {sol: [[2048, 80], [1024, 1e9]], bord: [[2048, 120], [1024, 1e9]], revet: [[1024, 1e9]], toits: [[1024, 1e9]], facades: [[2048, 40], [1024, 1e9]]}, LEGER = {sol: [[2048, 140], [1024, 1e9]], bord: [[2048, 250], [1024, 1e9]], revet: [[TEL ? 1024 : 2048, 1e9]], toits: [[2048, 90], [1024, 1e9]], facades: [[2048, 60], [1024, 1e9]]}, FINESSE = TEL ? {sol: [[2048, 160], [1024, 1e9]], bord: [[2048, 160], [1024, 1e9]], revet: [[1024, 1e9]], toits: [[2048, 120], [1024, 1e9]], facades: [[2048, 90], [1024, 1e9]]}
  : {sol: [[4096, 230], [2048, 600], [1024, 1e9]], bord: [[2048, 600], [1024, 1e9]], revet: [[2048, 600], [1024, 1e9]], toits: [[4096, 170], [2048, 600], [1024, 1e9]], facades: [[4096, 110], [2048, 380], [1024, 1e9]]};
export const VILLE = {arrive: null, carres: new Map(), index: null, loin: new Map(), total: 0, prets: 0};
/** 1 : les bords de la maquette détaillée se perdent dans la brume. 0 : la métropole est là (metropole.js), rien à cacher. */
export const BORD = {value: 1};
const bordee = m => { const f = m.onBeforeCompile, k = m.customProgramCacheKey; m.onBeforeCompile = s => { f(s); s.uniforms.uBord = BORD; s.fragmentShader = s.fragmentShader.replace("uniform sampler2D uGrain,", "uniform float uBord; uniform sampler2D uGrain,").replace("fogColor, .96 *", "fogColor, uBord * .96 *"); }; m.customProgramCacheKey = () => k() + "bord"; return m; };
let sc, R, cam, demande, ombre;

// ------------------------------------------------------------------ fichiers
async function gz(u) { const r = await fetch(adr(RACINE + u)); if (!r.ok) throw new Error(u); return new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(); }
/** Un maillage ou un monument, dans sa version mieux rangée (sol_r.bin, ponts_r.glb.bin : écrites par app/scripts/jumeau_ranger.py, lues par serre.js) ; si elle manque, l'original. */
const mieux = async u => { try { return await gz(u.replace(/(\.glb)?\.bin$/, "_r$&")); } catch { return gz(u); } };
const glb = async f => { const b = await mieux(f + ".bin"); return new GLTFLoader().parseAsync(new DataView(b).getUint32(0, true) === 0x46546C67 ? b : SERRE.glb(b), ""); };
/** Lit un maillage de cartes/jumeau/fichiers.py : colonnes en écarts, indices comptés depuis le dernier sommet vu. */
async function maillage(u) {
  const b = await mieux(u), t = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, t))), n = h.n, g = new THREE.BufferGeometry(); if (h.g) { const m = SERRE.maillage(b); if (m.plat) planes(m.P, m.N, m.ix); return monte(g, m); } let o = 4 + t; const col = T => { const a = new T(b, o, n); o += a.byteLength; return a; };
  const P = new Float32Array(3 * n); for (const [k, e] of [[0, h.pas], [2, -h.pas], [1, h.pasz]]) { let v = 0; if (h.s) { const a = new Uint8Array(b, o, 2 * n); o += 2 * n; for (let i = 0; i < n; i++) { const d = a[i] | a[n + i] << 8; v = (v + (d >> 1 ^ -(d & 1))) << 16 >> 16; P[3 * i + k] = v * e; } continue; } const a = col(Int16Array); for (let i = 0; i < n; i++) { v = (v + a[i]) << 16 >> 16; P[3 * i + k] = v * e; } }
  const uv = new Uint16Array(2 * n); for (const k of [0, 1]) { const a = col(Uint16Array); let v = 0; for (let i = 0; i < n; i++) uv[2 * i + k] = v = (v + a[i]) & 65535; } const num = col(Uint16Array); for (let i = 1; i < n; i++) num[i] += num[i - 1];
  const N = new Int8Array(4 * n); if (!h.plat) for (const [k, e] of [[0, 1], [2, -1], [1, 1]]) { const a = col(Int8Array); for (let i = 0; i < n; i++) N[4 * i + k] = e * a[i]; } const J = col(Uint8Array); o += -o & 3;
  let ix; if (h.s) { const a = new Uint8Array(b, o, 4 * h.ni), m = h.ni; ix = new Uint32Array(m); for (let i = 0; i < m; i++) ix[i] = a[i] | a[m + i] << 8 | a[2 * m + i] << 16 | a[3 * m + i] << 24; } else ix = new Uint32Array(b, o, h.ni); for (let i = 0, vus = 0; i < h.ni; i++) { const c = ix[i]; ix[i] = vus - c; if (!c) vus++; }
  if (h.plat) planes(P, N, ix); return monte(g, {P, uv, N, J, ix, num, morceaux: h.morceaux});
}
function monte(g, {P, uv, N, J, ix, num, morceaux}) { g.setIndex(new THREE.BufferAttribute(ix, 1)); g.setAttribute("position", new THREE.BufferAttribute(P, 3)); g.setAttribute("uv", new THREE.BufferAttribute(uv, 2, true)); g.setAttribute("normal", new THREE.BufferAttribute(N, 4, true)); g.setAttribute("jour", new THREE.BufferAttribute(J, 1, true)); g.userData = {num, morceaux, uv}; return g; }
/** Normales de faces planes, d'après leurs triangles : les sommets ne sont jamais partagés entre deux orientations. */
function planes(P, N, ix) {
  const F = new Float32Array(P.length); for (let i = 0; i < ix.length; i += 3) { const a = 3 * ix[i], b = 3 * ix[i + 1], c = 3 * ix[i + 2], ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; for (const k of [a, b, c]) { F[k] += x; F[k + 1] += y; F[k + 2] += z; } }
  for (let i = 0, k = 0; i < F.length; i += 3, k += 4) { const l = 127 / (Math.hypot(F[i], F[i + 1], F[i + 2]) || 1); N[k] = Math.round(F[i] * l); N[k + 1] = Math.round(F[i + 1] * l); N[k + 2] = Math.round(F[i + 2] * l); }
}
const absent = p => p.catch(e => { console.info("pièce absente :", e.message || e); return null; });
const REVET = {1024: "revet_1024.webp", 2048: "revet.webp"};
/** Une image, décodée hors du fil principal ; elle est libérée dès qu'elle est sur la carte graphique. */
const LUES = new Set(); /** Une image déjà lue en plus grand est encore dans la mémoire du navigateur : on la relit et on la réduit, au lieu de télécharger la petite. */
function dejaLue(u) { const m = LUES.has(u) ? null : u.match(/^(.+)_(1024|2048)\.webp$/), g = m && ["_2048", "_4096", ""].find(s => (s !== "_2048" || m[2] === "1024") && LUES.has(m[1] + s + ".webp")); return g == null ? [u, 0] : [m[1] + g + ".webp", +m[2]]; }
async function photo(u, srgb = true, aniso = 4) {
  let cote; [u, cote] = dejaLue(u);
  const lis = async o => { const r = await fetch(adr(RACINE + u), o); if (!r.ok) throw new Error(u); return createImageBitmap(await r.blob(), {premultiplyAlpha: "none", colorSpaceConversion: "none", ...(cote && {resizeWidth: cote, resizeQuality: "medium"})}); };
  let im; try { im = await lis(); } catch (e) { await new Promise(ok => setTimeout(ok, 900)); im = await lis({cache: "reload"}); }      // image coupée ou mémoire pleine un instant : un second essai suffit presque toujours
  LUES.add(u); const t = new THREE.Texture(im); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = false; t.anisotropy = aniso; t.needsUpdate = true; t.onUpdate = () => { t.onUpdate = null; im.close(); }; await envoie(t); return t;
}
const file = []; let occupe = false;                                 // une image envoyée à la carte par tour de boucle : pas d'à-coup
function envoie(t) { return new Promise(ok => { file.push([t, ok]); if (!occupe) { occupe = true; setTimeout(vide, 0); } }); }
function vide() { const e = file.shift(); if (!e) { occupe = false; return; } R.initTexture(e[0]); e[1](); setTimeout(vide, 24); }

// ------------------------------------------------------------------ un carré
/** Ombre des murs et des toits : three.js y accrocherait l'image de la surface, inutile ici, et la relirait parfois après qu'on l'a libérée. */
const OMBRE = Object.defineProperty(new THREE.MeshDepthMaterial(), "map", {get: () => null, set() {}});
/** Sur une image de moins de 1080 points de haut, la 1024 suffit un peu plus tôt : au-delà, un point de la 2048 est plus petit qu'un point d'écran. */
const FINE_ECRAN = () => RENDU.leger ? 1 : clip(R.domElement.height / 1080, .8, 1);
const choix = (genre, d, act) => { for (const [t, m0] of (RENDU.econome ? ECONOME : RENDU.leger ? LEGER : FINESSE)[genre]) { const m = t === 2048 ? m0 * FINE_ECRAN() : m0; if (d < (act >= t ? m * 1.25 : m)) return t; } };      // on ne revient à une image plus floue qu'un peu plus loin : pas de va-et-vient
/** Un carré hors de l'emprise centrale se pose par-dessus la version légère de la métropole : son sol et ses arbres légers s'effacent là où FAITS le dit, ses bâtiments par metropole.js. */
function couvre(c, v) { if (!c.i.hors) return; const i = Math.round((c.i.o[0] + 500) / 500) + 60, j = Math.round((c.i.o[1] + 500) / 500) + 60; FAITS.image.data[128 * j + i] = v ? 255 : 0; FAITS.needsUpdate = true; VILLE.metropole?.couvre?.(); }
/** Là où le relief léger passe au-dessus du carré, une bande monte jusqu'à lui : sans elle, on verrait dessous, à travers la coupe. Pas dans le fleuve : là, le relief léger est au moins à la surface de l'eau, et la bande dépasserait. Refaite quand un voisin ou le relief léger change. */
function leve(c) {
  if (c.leve) { c.g?.remove(c.leve); c.leve.geometry.dispose(); c.leve = null; } if (!c.i.hors || c.etat !== 2) return; const P = [], T = [], J = [], D = C / 2;
  for (const [ax, az, dx, dz, ex, ez] of [[-D, -D, 1, 0, 0, -1], [-D, D, 1, 0, 0, 1], [-D, -D, 0, 1, -1, 0], [D, -D, 0, 1, 1, 0]]) { let v = null; for (let k = 0; k <= C; k++) { const x = ax + k * dx, z = az + k * dz, X = c.x + x + ex * .2, Z = c.z + z + ez * .2, n = carreEn(X, Z), y = c.altitude(c.x + x, c.z + z), l = n && n !== c ? -1e3 : altitudeLoin(X, Z), h = y < -3 ? -1e3 : l, w = [x, z, y - .3, Math.max(h + .02, y - .3), h > y + .02]; if (v && (v[4] || w[4])) { const o = P.length / 3; for (const q of [v, w]) for (const y of [q[2], q[3]]) { P.push(q[0], y, q[1]); T.push(q[0] / C + .5, q[1] / C + .5); } J.push(o, o + 1, o + 3, o, o + 3, o + 2, o, o + 3, o + 1, o, o + 2, o + 3); } v = w; } }
  if (!J.length) return; const g = new THREE.BufferGeometry(), n = P.length / 3, N = new Float32Array(3 * n); for (let i = 0; i < n; i++) N[3 * i + 1] = 1; g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(T, 2)); g.setAttribute("normal", new THREE.BufferAttribute(N, 3)); g.setAttribute("jour", new THREE.BufferAttribute(new Float32Array(n).fill(1), 1)); g.setIndex(J);
  c.leve = new THREE.Mesh(g, c.sol.material); c.leve.name = "leve"; c.g.add(c.leve); c.leve.updateMatrixWorld(true); }
/** Les bandes à refaire : celles des carrés qui touchent c, ou toutes. Un peu plus tard, pour ne les refaire qu'une fois. */
const aLever = new Set(); export function releve(c) { const vide = !aLever.size; for (const q of VILLE.carres.values()) if (q.i.hors && q.etat === 2 && (!c || Math.abs(q.x - c.x) < C + 1 && Math.abs(q.z - c.z) < C + 1)) aLever.add(q); if (vide && aLever.size) setTimeout(() => { const l = [...aLever]; aLever.clear(); l.forEach(leve); demande(); }, 60); }
/** Un sol léger touché par un rayon là où la page l'efface : à ignorer. */
export const efface = q => !!q.object.userData.solLeger && !!carreEn(q.point.x, q.point.z)?.i.hors;
/** La jupe d'un tel carré : une bande qui descend de son bord et ferme le jour laissé par l'écart des deux reliefs. */
function jupe(g, m) {
  const p = g.attributes.position.array, ix = g.index.array, E = [], B = C / 2 - .02, cote = i => [p[3 * i] < -B, p[3 * i] > B, p[3 * i + 2] < -B, p[3 * i + 2] > B]; for (let t = 0; t < ix.length; t += 3) for (let k = 0; k < 3; k++) { const a = ix[t + k], b = ix[t + (k + 1) % 3]; if (Math.abs(p[3 * a]) < B && Math.abs(p[3 * a + 2]) < B) continue; const u = cote(a), v = cote(b); if (u.some((q, i) => q && v[i])) E.push(a, b); }
  const h = new THREE.BufferGeometry(), n = E.length, J = []; for (const k of ["position", "uv", "normal", "jour"]) { const q = g.attributes[k], s = q.itemSize, r = new q.array.constructor(2 * n * s); for (let i = 0; i < n; i++) for (let e = 0; e < 2; e++) for (let c = 0; c < s; c++) r[(2 * i + e) * s + c] = q.array[E[i] * s + c] - (k === "position" && c === 1 && e ? 5 : 0); h.setAttribute(k, new THREE.BufferAttribute(r, s, q.normalized)); }
  for (let i = 0; i < n; i += 2) { const a = 2 * i; J.push(a, a + 1, a + 3, a, a + 3, a + 2, a, a + 3, a + 1, a, a + 2, a + 3); } h.setIndex(J); const o = new THREE.Mesh(h, m); o.name = "jupe"; return o; }
const SOMBRES = new Set(); let lampadaires = null, arbres = null;      // les carrés montés de jour, sans leurs images de nuit
/** S'il fait sombre : les lampadaires du lointain, puis les fenêtres et les lampes des carrés déjà là. Le jour, ces images ne servent à rien. */
function allume() { if (!(U.uNuit.value > 0)) return; lampadaires ||= absent(lampes()); for (const c of SOMBRES) { SOMBRES.delete(c); c.allume(); } }
class Carre {
  constructor(nom, i) { Object.assign(this, {nom, i, x: i.o[0], z: -i.o[1], etat: 0, g: null, im: {}, info: null, arbres: null, alt: null, d: 1e9}); }
  distance(p) { return Math.hypot(Math.max(Math.abs(p.x - this.x) - C / 2, 0), Math.max(Math.abs(p.z - this.z) - C / 2, 0), Math.max(p.y - 25, 0)); }
  async charge() {
    this.etat = 1; arbres ||= lesArbres().then(() => { if (!modeles) setTimeout(() => { arbres = null; }, 21000); }); const f = this.nom + "/", mort = () => this.etat !== 1, nuit = U.uNuit.value > 0, T = {}; for (const g of ["sol", "toits", "bord", "revet", "facades"]) T[g] = choix(g, this.d, 0) === 2048 ? 2048 : 1024;      // tout près, la 1024 d'abord : le carré paraît plus vite, la 4096 suit
    try {
      const [inf, gs, gb, tj, tm, arb, tl, tv] = await Promise.all([json(adr(RACINE + f + "info.json")), maillage(f + "sol.bin"), maillage(f + "bati.bin"), photo(f + "jour.webp", false), absent(photo(f + "matiere.webp", false)), absent(json(adr(RACINE + f + "arbres.json"))), this.i.lampes && nuit ? absent(photo(f + "lampes.webp", false)) : null, this.i.revet ? absent(photo(f + REVET[T.revet], false)) : null]);
      const pages = inf.pages || [], [ts, tt, tb, ...tf] = await Promise.all([photo(f + `sol_${T.sol}.webp`), photo(f + `toits_${T.toits}.webp`), this.i.bord ? absent(photo(f + `toits_bord_${T.bord}.webp`).catch(() => { T.bord = 2048; return photo(f + "toits_bord_2048.webp"); })) : null, ...pages.map(k => photo(f + `facades_${k}_${T.facades}.webp`)), ...pages.map(k => nuit ? photo(f + `nuit_${k}_1024.webp`, false) : noir)]);
      if (mort()) { for (const t of [tj, tm, tl, tv, ts, tt, tb, ...tf]) if (t !== noir) t?.dispose(); return; }
      const P = {uJour: {value: tj}, uMat: {value: tm || tj}, uLampes: {value: tl || noir}, uRevet: {value: tv || noir}, uBati: {value: noir}}, mats = {}; this.propres = P; gb.setAttribute("num", new THREE.BufferAttribute(gb.userData.num, 1)); this.fixes = [tj, tm, tl, ...tf.slice(pages.length)].filter(t => t && t !== noir); if (tv) this.im.revet = {genre: "revet", nom: t => f + REVET[t], t: T.revet, u: P.uRevet};
      const solM = new THREE.Mesh(gs, matiere({map: ts, roughness: .96, metalness: 0}, "sol", P)); solM.receiveShadow = true; this.im.sol = {genre: "sol", f: f + "sol", t: T.sol, m: solM.material};
      mats.toit = matiere({map: tt, roughness: .82, side: THREE.DoubleSide}, "toit", P); this.im.toits = {genre: "toits", f: f + "toits", t: T.toits, m: mats.toit}; mats.toit_pres = tb ? matiere({map: tb, roughness: .85, side: THREE.DoubleSide}, "toit", P) : matiere({color: 0x8d8a84, roughness: .85, side: THREE.DoubleSide}, "mur", P); if (tb) this.im.bord = {genre: "bord", f: f + "toits_bord", t: T.bord, m: mats.toit_pres}; mats.mur = matiere({color: 0xb9b2a6, roughness: .9, side: THREE.DoubleSide}, "mur", P);
      pages.forEach((k, j) => { const n = "facades_" + k; mats[n] = matiere({map: tf[j], emissiveMap: tf[pages.length + j], emissive: 0xffffff, roughness: .86}, "facade", P); this.im[n] = {genre: "facades", f: f + n, t: T.facades, m: mats[n]}; });
      const l = gb.userData.morceaux.map((m, j) => { gb.addGroup(m.a, m.n, j); return mats[m.m] || mats.mur; }); const bati = new THREE.Mesh(gb, l); bati.castShadow = bati.receiveShadow = true; bati.customDepthMaterial = OMBRE; bati.userData.carre = this;
      Object.assign(this, {info: inf, sol: solM, bati, arbres: arb, g: new THREE.Group()}); this.g.position.set(this.x, 0, this.z); this.g.add(solM, bati); if (this.i.hors) this.g.add(this.jupe = jupe(gs, solM.material)); this.g.updateMatrixWorld(true); sc.add(this.g); this.etat = 2; if (!nuit) SOMBRES.add(this); couvre(this, true); releve(this); for (const m of VILLE.loin.get(this.nom) || []) m.visible = false; VILLE.prets++; VILLE.arrive?.(this); rebat(); affine(); ombre(); der.x = 1e9; demande();
    } catch (e) { console.info("carré", this.nom, "pas chargé :", e.message); this.etat = 3; this.essai = performance.now(); der.x = 1e9; demande(); setTimeout(() => { der.x = 1e9; demande(); }, 21000); }      // au repos, aucune image ne relancerait le chargement
  }
  async allume() { const g = this.g, f = this.nom + "/", p = this.info.pages || []; try { const [tl, ...tn] = await Promise.all([this.i.lampes ? absent(photo(f + "lampes.webp", false)) : null, ...p.map(k => photo(f + `nuit_${k}_1024.webp`, false))]); if (this.g !== g) { for (const t of [tl, ...tn]) t?.dispose(); return; }
    if (tl) { this.propres.uLampes.value = tl; this.fixes.push(tl); } p.forEach((k, j) => { this.im["facades_" + k].m.emissiveMap = tn[j]; this.fixes.push(tn[j]); }); demande(); } catch (e) { console.info("nuit :", this.nom, e.message); setTimeout(() => { if (this.g === g) { SOMBRES.add(this); demande(); } }, 21000); } }
  enleve() {
    const la = this.etat === 2; SOMBRES.delete(this); if (la) { for (const e of Object.values(this.im)) if (e.u) { e.u.value.dispose(); } else e.m.map?.dispose(); this.jupe?.geometry.dispose(); this.leve?.geometry.dispose(); this.jupe = this.leve = null; sc.remove(this.g); for (const m of [this.sol, this.bati]) { m.geometry.dispose(); for (const q of [m.material].flat()) { q.map?.dispose(); q.dispose(); } } for (const t of this.fixes) t.dispose(); if (this.propres.uBati.value.image.width > 1) this.propres.uBati.value.dispose(); for (const m of VILLE.loin.get(this.nom) || []) m.visible = true; VILLE.prets--; }
    Object.assign(this, {etat: 0, g: null, im: {}, sol: null, bati: null, arbres: null, alt: null}); if (la) { couvre(this, false); releve(this); } rebat(); ombre(); demande();
  }
  altitude(x, z) { // sol tous les mètres, tiré du maillage au premier besoin
    if (!this.alt) this.alt = hauteurs(this.sol.geometry); const n = 501, d = this.alt, u = clip(x - this.x + 250, 0, n - 1.001), v = clip(z - this.z + 250, 0, n - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * n + i; return (d[k] * (1 - a) + d[k + 1] * a) * (1 - b) + (d[k + n] * (1 - a) + d[k + n + 1] * a) * b;
  }
}
function hauteurs(g) {
  const n = 501, d = new Float32Array(n * n).fill(NaN), p = g.attributes.position.array, ix = g.index.array;
  for (let t = 0; t < ix.length; t += 3) { const [a, b, c] = [ix[t] * 3, ix[t + 1] * 3, ix[t + 2] * 3], ax = p[a] + 250, az = p[a + 2] + 250, bx = p[b] + 250, bz = p[b + 2] + 250, cx = p[c] + 250, cz = p[c + 2] + 250, D = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (Math.abs(D) < 1e-6) continue;
    for (let j = Math.max(0, Math.ceil(Math.min(az, bz, cz) - 1e-4)); j <= Math.min(n - 1, Math.max(az, bz, cz) + 1e-4); j++) for (let i = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - 1e-4)); i <= Math.min(n - 1, Math.max(ax, bx, cx) + 1e-4); i++) { const u = ((bz - cz) * (i - cx) + (cx - bx) * (j - cz)) / D, v = ((cz - az) * (i - cx) + (ax - cx) * (j - cz)) / D; if (u >= -1e-4 && v >= -1e-4 && u + v <= 1.0002) { const h = u * p[a + 1] + v * p[b + 1] + (1 - u - v) * p[c + 1]; if (!(d[j * n + i] > h)) d[j * n + i] = h; } } }
  for (let k = 0; k < n * n; k++) if (isNaN(d[k])) d[k] = k ? d[k - 1] : 5; return d;
}
export const carreEn = (x, z) => { for (const c of VILLE.carres.values()) if (c.etat === 2 && Math.abs(x - c.x) <= C / 2 && Math.abs(z - c.z) <= C / 2) return c; return null; };
/** Altitude du sol : au plus fin dans un carré chargé, sinon dans le relief à 8 m de tout l'alentour, sinon dans celui de la métropole (metropole.js). */
export function altitude(x, z) {
  const c = carreEn(x, z); return c ? c.altitude(x, z) : altitudeLoin(x, z); }
function altitudeLoin(x, z) {
  const r = VILLE.relief; if (!r) return 6; if (VILLE.metropole && (x < r.x0 || z < r.z0 || x > r.x0 + r.l * r.pas || z > r.z0 + r.h * r.pas)) { const h = VILLE.metropole.altitude(x, z); if (h !== null) return h; }
  const u = clip((x - r.x0) / r.pas - .5, 0, r.l - 1.001), v = clip((z - r.z0) / r.pas - .5, 0, r.h - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * r.l + i; return ((r.d[k] * (1 - a) + r.d[k + 1] * a) * (1 - b) + (r.d[k + r.l] * (1 - a) + r.d[k + r.l + 1] * a) * b) * r.dz + r.z;
}
export const PONTS = [], EMBLEMES = [];
/** Altitude du tablier de pont au-dessus d'un point, ou null ; l : les tabliers où chercher. */
export function tablier(x, z, l = VILLE.index?.tabliers || []) {
  const y = -z; let h = null; for (const t of l) { const b = t.b ??= [0, 1].flatMap(k => { const l = t.flatMap(c => [c[k], c[k + 2]]); return [Math.min(...l), Math.max(...l)]; }); if (x < b[0] || x > b[1] || y < b[2] || y > b[3]) continue;
    for (let i = 0; i + 1 < t.length; i++) { const p = t[i], q = t[i + 1], P = [[p[0], p[1], p[4]], [p[2], p[3], p[4]], [q[2], q[3], q[4]], [q[0], q[1], q[4]]]; for (const [A, B, C] of [[P[0], P[1], P[2]], [P[0], P[2], P[3]]]) { const D = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1]); if (Math.abs(D) < 1e-6) continue; const u = ((B[1] - C[1]) * (x - C[0]) + (C[0] - B[0]) * (y - C[1])) / D, v = ((C[1] - A[1]) * (x - C[0]) + (A[0] - C[0]) * (y - C[1])) / D; if (u >= -1e-3 && v >= -1e-3 && u + v <= 1.001) h = Math.max(h ?? -99, u * A[2] + v * B[2] + (1 - u - v) * C[2]); } } }
  return h; }
export const batis = () => [...VILLE.carres.values()].filter(c => c.etat === 2).map(c => c.bati), sols = () => [...VILLE.carres.values()].filter(c => c.etat === 2).map(c => c.sol);

// ------------------------------------------------------------------ que montrer, et à quelle finesse
const der = new THREE.Vector3(1e9, 0, 0), av = new THREE.Vector3(), vers = new THREE.Vector3(); let tour = 0;
/** À appeler à chaque image : ne travaille que si la caméra a bougé, ou de temps en temps. */
const derQ = new THREE.Quaternion(), troncC = new THREE.Frustum(), projC = new THREE.Matrix4(), boiteC = new THREE.Box3(); let ouverte = false, auRepos = false, minuteur = 0, enAttente = false;
/** Un carré se demande s'il est dans l'image, s'il touche le point visé, ou s'il est tout contre la caméra. L'image est un peu élargie, davantage en mouvement : le détail part avant d'entrer dans le cadre. */
function cadre(oeil, marge) { projC.copy(oeil.projectionMatrix); const e = projC.elements; for (const k of [0, 4, 8, 12]) { e[k] /= marge; e[k + 1] /= marge; } troncC.setFromProjectionMatrix(projC.multiply(oeil.matrixWorldInverse)); }
const ecarte = (c, x, z) => Math.hypot(Math.max(Math.abs(x - c.x) - C / 2, 0), Math.max(Math.abs(z - c.z) - C / 2, 0));
const dedansC = (x, z, h) => { boiteC.min.set(x - C / 2, -5, z - C / 2); boiteC.max.set(x + C / 2, h, z + C / 2); return troncC.intersectsBox(boiteC); };
const utile = (c, cible, p) => ecarte(c, cible.x, cible.z) < 60 || p.y < 150 && ecarte(c, p.x, p.z) < 150 || dedansC(c.x, c.z, 60);
/** oeil : la caméra ou, pendant un vol, celle de l'arrivée (scene.js). Le quartier où l'on va part ainsi dès le clic, et ceux qu'on ne fait que survoler ne sont pas demandés. auRepos : la caméra est posée depuis une seconde. */
export function suis(cible, oeil = cam) {
  if (!VILLE.index) return; if (enVol < auPlus) lointain(); if (!ouverte) return; allume(); const p = oeil.position, mv = der.distanceTo(p), tq = derQ.angleTo(oeil.quaternion); if (++tour % 30 && mv < 12 && tq < .03) return;
  if (!minuteur || mv < 1e6 && (mv >= 12 || tq >= .03)) { auRepos = false; clearTimeout(minuteur); minuteur = setTimeout(() => { auRepos = true; der.x = 1e9; demande(); }, 1000); }
  cadre(oeil, mv < 60 && (mv > 1 || tq > .003) ? 1.35 : 1.12); derQ.copy(oeil.quaternion); der.copy(p); oeil.getWorldDirection(av); const l = []; for (const b of BOULES) b.geometry = b.userData.formes[b.boundingSphere.distanceToPoint(cam.position) < 150 ? 1 : 0];
  for (const c of VILLE.carres.values()) { c.d = c.distance(p); c.vu = c.d < RAYON() && utile(c, cible, p); vers.set(c.x - p.x, 0, c.z - p.z); c.rang = c.d + (vers.length() > 400 && vers.normalize().dot(av) < .2 ? 500 : 0) + Math.hypot(c.x - cible.x, c.z - cible.z) * .3; if (c.etat && c.d > RAYON() * 1.25 && (oeil === cam || c.distance(cam.position) > RAYON() * 1.25)) c.enleve(); else if ((c.etat === 0 || (c.etat === 3 && performance.now() - c.essai > 2e4)) && c.vu) l.push(c); }
  enAttente = l.length > 0 || [...VILLE.carres.values()].some(c => c.etat === 1 && c.vu); VILLE.attend = enAttente && [...VILLE.carres.values()].some(c => c.etat < 2 && c.vu && c.d < 700);      // les passants et la métropole laissent passer les quartiers proches
  // à pied, une fois l'image complète : les carrés tout proches qui sont derrière soi, un par un, pour le moment où l'on se retournera
  if (!l.length && auRepos && cible.pied && !RENDU.leger && ![...VILLE.carres.values()].some(c => c.etat === 1)) l.push(...[...VILLE.carres.values()].filter(c => !c.etat && c.d < 300).sort((a, b) => a.d - b.d).slice(0, 1)); if (auRepos) solsFins(p, cible);
  let n = 2 - [...VILLE.carres.values()].filter(c => c.etat === 1).length; for (const c of l.sort((a, b) => a.rang - b.rang)) if (n-- > 0) c.charge(); affine();
}
const nomDe = (e, t) => e.u ? e.nom(t) : `${e.f}_${t}.webp`; let plusTard = 0;
let enCours = 0; function affine() { // la meilleure image utile de chaque surface, trois chargements à la fois (un seul tant qu'il manque un carré dans l'image), les carrés proches d'abord
  const m0 = performance.now(), l = []; /** Tant que la caméra file, une 4096 attend d'avoir été utile une seconde de suite : ce qu'on ne fait que longer ne la demande pas. */ const tenue = (e, t) => { if (t !== 4096 || auRepos) return true; e.depuis ||= m0; if (m0 - e.depuis > 900) return true; plusTard ||= setTimeout(() => { plusTard = 0; affine(); }, 950); return false; }; for (const c of VILLE.carres.values()) if (c.etat === 2) for (const e of Object.values(c.im)) { const t = Math.min(choix(e.genre, c.d, e.t), c.i.leger && e.genre !== "facades" ? 2048 : 4096); if (t !== 4096) e.depuis = 0; if (t !== e.t && !e.occupe && !(m0 - e.rate < 2e4) && (t < e.t || c.vu && tenue(e, t))) l.push([t < e.t ? -1 : c.d, e, t, c]); }
  for (const [, e, t, c] of l.sort((a, b) => a[0] - b[0])) { if (enCours >= (enAttente ? 1 : 3)) break; enCours++; e.occupe = true; photo(nomDe(e, t), !e.u, t > 2000 && !e.u ? 8 : 4).then(im => { if (c.etat !== 2 || !Object.values(c.im).includes(e)) { im.dispose(); return; } if (e.u) { e.u.value.dispose(); e.u.value = im; } else { e.m.map.dispose(); e.m.map = im; } e.t = t; demande(); }).catch(x => { e.rate = performance.now(); console.info(x.message); }).finally(() => { e.occupe = false; enCours--; affine(); }); }
}

// ------------------------------------------------------------------ arbres : une forme par essence et par finesse, répétée sur tous les carrés chargés
/** Part de feuilles caduques par forme d'arbre : les feuillus perdent tout, les buissons une partie (beaucoup sont persistants), les conifères et les haies rien. */
const CADUC = {rond: 1, haut: 1, platane: 1, bouleau: 1, peuplier: 1, jeune: 1, saule: 1, buisson: .4};
/** Hors de l'écorce (ses cases dans l'atlas), la feuille roussit puis tombe : il ne reste que des brins sombres. Dessin de saison, pas une observation. */
const NU = `{ float ca = uCad, nu = (1. - uFeuilles) * ca; bool bois = (vMapUv.y > .678 && vMapUv.y < .8) || (vMapUv.x > .75 && vMapUv.y > .8);
  if (!bois && ca > 0.) { float lu = dot(diffuseColor.rgb, vec3(.3, .6, .1)), va = fract(vMapUv.x * 3.7 + vMapUv.y * 5.3); diffuseColor.rgb = mix(diffuseColor.rgb, lu * mix(vec3(2.7, 1.75, .3), vec3(2.3, .95, .25), va), uRoux * ca * .9);
    if (nu > 0.) { float ha = fract(sin(dot(floor(vMapUv * 70.), vec2(12.9898, 78.233))) * 43758.5453); if (ha < nu) { float br = min(abs(fract(vMapUv.x * 31. + vMapUv.y * 19.) - .5), abs(fract(vMapUv.x * 23. - vMapUv.y * 27.) - .5)); if (br > .045 || diffuseColor.a < .4) discard; diffuseColor.rgb = vec3(.12, .1, .085); } } } }`;
/** L'ombre d'un arbre nu : la même coupe que sa matière, sinon l'arbre sans feuilles porterait l'ombre de son feuillage. */
function ombreNue(m, cad) { const d = new THREE.MeshDepthMaterial({depthPacking: THREE.RGBADepthPacking, map: m.map, alphaTest: .4, side: THREE.DoubleSide}); d.onBeforeCompile = s => { Object.assign(s.uniforms, {uFeuilles: U.uFeuilles, uRoux: U.uRoux, uCad: {value: cad}}); s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nuniform float uFeuilles, uRoux, uCad;").replace("#include <alphatest_fragment>", "#ifdef USE_MAP\n" + NU + "\n#endif\n#include <alphatest_fragment>"); }; return d; }
const ARB = []; let modeles = null; const derN = new THREE.Vector3(1e9, 0, 0);
async function lesArbres() {
  const g = await absent(glb("ile/arbres.glb")); if (!g) return; const parNom = {}; g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (o.isMesh) (parNom[o.name] || (parNom[o.parent?.name] ??= o), parNom[o.name] = o); });
  const mu = new Map(), mat = (m, cad) => { const cle = m.uuid + cad; if (!mu.has(cle)) { const c = m.clone(); c.userData.cad = cad; c.side = THREE.DoubleSide; c.roughness = .8; c.metalness = 0; if (c.map) { c.alphaTest = .4; c.alphaToCoverage = true; c.transparent = false; c.map.anisotropy = 4; } c.onBeforeCompile = s => { Object.assign(s.uniforms, {uVent: U.uVent, uForce: U.uForce, uPenche: U.uPenche, uNeige: U.uNeige, uFeuilles: U.uFeuilles, uRoux: U.uRoux, uCad: {value: cad}});
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nuniform float uVent, uForce; uniform vec2 uPenche;").replace("#include <begin_vertex>", "#include <begin_vertex>\n#ifdef USE_INSTANCING\nfloat ph = instanceMatrix[3].x * .7 + instanceMatrix[3].z * .5; transformed.xz += vec2(sin(uVent * 1.3 + ph + position.y * 5.) + .5 * sin(uVent * 3.1 + position.x * 9.), cos(uVent * 1.1 + ph + position.x * 4.)) * .014 * uForce * position.y; { vec3 pl = vec3(uPenche.x, 0., uPenche.y) * mat3(instanceMatrix) / dot(instanceMatrix[0].xyz, instanceMatrix[0].xyz); transformed.xz += pl.xz * length(instanceMatrix[1].xyz) * position.y * position.y * (1. + .45 * sin(uVent * .9 + ph * .3)); }\n#endif");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nuniform float uNeige, uFeuilles, uRoux, uCad;").replace("#include <normal_fragment_begin>", THREE.ShaderChunk.normal_fragment_begin.replace("gl_FrontFacing ? 1.0 : - 1.0", "1.0")).replace("#include <color_fragment>", "#include <color_fragment>\ndiffuseColor.rgb *= vec3(.84, .92, .92);\n#ifdef USE_MAP\n" + NU + "\n#endif\ndiffuseColor.rgb = mix(diffuseColor.rgb, vec3(.75, .79, .85), uNeige * .45);")
      .replace("#include <lights_fragment_end>", "#include <lights_fragment_end>\n#if NUM_SUN_LIGHTS > 0\nreflectedLight.directDiffuse += diffuseColor.rgb * vec3(.95, 1.05, .5) * sunLights[0].color * (.02 + .075 * max(dot(-normal, sunLights[0].direction), 0.));\n#endif"); }; mu.set(cle, c); } return mu.get(cle); };
  VILLE.index.types.forEach(([t, max]) => { if (!max) { ARB.push({niv: [], l: []}); return; } const niv = [0, 1, 2].map(i => parNom[`${t}_${i}`]).filter(Boolean).map((o, i, l) => { const cad = CADUC[t] || 0, ms = Array.isArray(o.material) ? o.material.map(m => mat(m, cad)) : mat(o.material, cad), cap = i < l.length - 1 ? Math.min(max, i ? 2600 : 400) : max, im = new THREE.InstancedMesh(o.geometry, ms, cap); im.castShadow = true; im.receiveShadow = true; im.frustumCulled = false; im.count = 0; im.userData.cap = cap; if (cad) im.customDepthMaterial = ombreNue(Array.isArray(ms) ? ms[0] : ms, cad); im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3); sc.add(im); return im; }); ARB.push({niv, l: []}); }); modeles = true; rebat(); }
/** L'arbre proche touché par un rayon, avant la distance `max` : sa boule de feuillage, en gros. */
export function arbresPres(rayon, max) { let r = null, m = Math.min(max, 420); const b = new THREE.Sphere(), p = new THREE.Vector3(); if (montres) for (const A of ARB) for (const a of A.l) { b.center.set(a.x, a.y + a.h * .62, a.z); b.radius = a.h * .3; if (!rayon.intersectSphere(b, p)) continue; const d = p.distanceTo(rayon.origin); if (d < m) { m = d; r = a; } } return r; }
let montres = true; export const arbresMontres = () => montres; /** Les arbres s'effacent quand ils cacheraient la donnée. */
export function arbresVisibles(v) { if (v === montres) return; montres = v; for (const A of ARB) for (const im of A.niv) im.visible = v && im.count > 0; rangeBoules(); VILLE.metropole?.arbres(v); ombre(); demande(); }
let deHaut = false; const rangeBoules = () => { for (const l of VILLE.loin.values()) for (const m of l) if (m.isInstancedMesh) m.layers.set(montres && !deHaut ? 1 : 3); };
/** Vus de très haut, les arbres du lointain font moins d'un point à l'écran et mouchettent la photo : metropole.js les retire. */
export function vueDeHaut(v) { if (v !== deHaut) { deHaut = v; rangeBoules(); demande(); } }
const M4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), HAUT = new THREE.Vector3(0, 1, 0), pv = new THREE.Vector3(), ev = new THREE.Vector3();
function instances(c) { // les arbres d'un carré, prêts à poser
  if (c.inst) return c.inst; const T = VILLE.index.types.map(t => t[0]); c.inst = T.map(() => []); for (const a of c.arbres?.a || []) { const v = a[7], k = T.indexOf(c.arbres.types[a[5]]); if (k < 0) continue; M4.compose(pv.set(a[0] + c.x, a[2], -a[1] + c.z), q4.setFromAxisAngle(HAUT, a[6]), ev.set(a[4], a[3], a[4])); c.inst[k].push({x: a[0] + c.x, y: a[2], z: -a[1] + c.z, h: a[3], m: Float32Array.from(M4.elements), c: [.82 + .3 * v, .86 + .2 * v, .78 + .18 * v]}); } return c.inst; }
function rebat() { if (!modeles) return; for (const A of ARB) A.l = []; for (const c of VILLE.carres.values()) { if (c.etat !== 2) { c.inst = null; continue; } instances(c).forEach((l, k) => { ARB[k].l.push(...l); }); } niveaux(true); }
/** Les mâts d'éclairage (blender_ile.py) sont rangés par carrés de 500 m : au-delà de quelques centaines de mètres ils font moins d'un pixel, on ne les dessine plus. */
const PIECES = {}, CELLULES = new Map(); let LUM = null;
function mats() { const p = RENDU.leger || TEL ? 450 : 900; if (LUM) return matsVille(p); for (const o of EMBLEMES) { if (!o.isInstancedMesh || !/^eclairage_/.test(o.name)) continue; if (!o.boundingSphere) o.computeBoundingSphere(); const s = o.boundingSphere; o.visible = s.center.distanceTo(cam.position) - s.radius < p; } }
/** Les mâts de toute la maquette (couches/eclairage.bin, écrit par app/scripts/jumeau_eclairage.py) : les cinq modèles d'emblemes_ile.glb, répétés par case de 500 m autour de la caméra. Tant que ce fichier n'est pas lu, les copies du modèle restent. */
async function eclairage() { const b = await new Response((await fetch(adr("couches/eclairage.bin"))).body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(), n = new DataView(b).getUint32(0, true), t = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), m = t.cel.reduce((s, c) => s + c[3], 0), o = 4 + n;
  const co = t.teintes.map(c => new THREE.Color().setRGB(...c.map(v => v / 255), THREE.SRGBColorSpace)); LUM = {...t, co, X: new Uint16Array(b, o, m), Y: new Uint16Array(b, o + 2 * m, m), Z: new Int16Array(b, o + 4 * m, m), H: new Uint16Array(b, o + 6 * m, m), A: new Uint8Array(b, o + 8 * m, m), I: new Uint8Array(b, o + 9 * m, m)}; mats(); demande(); }
function matsVille(p) {
  if (Object.keys(PIECES).length < LUM.noms.length) { for (const o of EMBLEMES) if (o.isInstancedMesh && /^eclairage_/.test(o.name)) PIECES[o.name.split("_")[1]] ??= o; if (Object.keys(PIECES).length < LUM.noms.length) return; for (let i = EMBLEMES.length; i--;) { const o = EMBLEMES[i]; if (o.isInstancedMesh && /^eclairage_/.test(o.name)) { o.visible = false; EMBLEMES.splice(i, 1); } } ombre(); }
  for (const c of LUM.cel) { const k = c[0] + "_" + c[1], x = c[0] * 500 + 250, z = -(c[1] * 500 + 250), d = Math.hypot(x - cam.position.x, z - cam.position.z, cam.position.y) - 360; let l = CELLULES.get(k);
    if (d < p) { if (!l) { CELLULES.set(k, l = pose500(c)); sc.add(...l); EMBLEMES.push(...l); ombre(); } for (const o of l) o.visible = true; } else if (l) { if (d > p * 2.5) { for (const o of l) { sc.remove(o); o.dispose(); EMBLEMES.splice(EMBLEMES.indexOf(o), 1); } CELLULES.delete(k); } else for (const o of l) o.visible = false; } } }
function pose500([ci, cj, a, n]) { const par = LUM.noms.map(() => []); for (let i = a; i < a + n; i++) par[LUM.I[i] & 7].push(i); return par.map((l, k) => { if (!l.length) return null; const nom = LUM.noms[k], src = PIECES[nom], [e, cx, cy, cz] = LUM.pieces[nom], im = new THREE.InstancedMesh(src.geometry, src.material, l.length); im.name = `eclairage_${nom}_${ci}_${cj}`; im.castShadow = im.receiveShadow = true; im.userData.mats = l;
  l.forEach((i, j) => { const t = LUM.A[i] / 128 * Math.PI, f = LUM.H[i] / 10 / LUM.hauts[k], g = Math.min(Math.max(f, .8), 1.2), co = Math.cos(t), si = Math.sin(t), u = g * cx, w = g * cz; M4.compose(pv.set(ci * 500 + LUM.X[i] / 100 + u * co + w * si, LUM.Z[i] / 100 + f * cy, -(cj * 500 + LUM.Y[i] / 100) - u * si + w * co), q4.setFromAxisAngle(HAUT, t), ev.set(g * e, f * e, g * e)); im.setMatrixAt(j, M4); im.setColorAt(j, LUM.co[LUM.I[i] >> 3 & 7]); });
  im.computeBoundingSphere(); im.updateMatrixWorld(true); return im; }).filter(Boolean); }
/** Ce qu'on sait d'un mât touché : hauteur, modèle, hauteur supposée ou non, lampe à LED ou non. */
export function mat(o, i) { const k = o.userData.mats?.[i]; if (k === undefined || !LUM) return null; return {h: LUM.H[k] / 10, teinte: (LUM.I[k] >> 3 & 7) !== 5, modele: LUM.noms[LUM.I[k] & 7], supposee: !!(LUM.I[k] & 64), led: !!(LUM.I[k] & 128)}; }
export function niveaux(force) {
  if (!modeles || (!force && derN.distanceTo(cam.position) < Math.max(4, cam.position.y * .04))) return; derN.copy(cam.position); mats(); const s = RENDU.econome ? .25 : RENDU.leger ? .35 : TEL ? .45 : 1;
  for (const A of ARB) { if (!A.niv.length) continue; const n = A.niv.map(() => 0), der_ = A.niv.length - 1; for (const a of A.l) { const d = Math.hypot(a.x - derN.x, a.y - derN.y, a.z - derN.z) / Math.max(a.h, 4); let i = Math.min(d < 16 * s ? 0 : d < 60 * s ? 1 : 2, der_); while (i < der_ && n[i] >= A.niv[i].userData.cap) i++; const im = A.niv[i]; if (n[i] >= im.userData.cap) continue; im.instanceMatrix.array.set(a.m, 16 * n[i]); im.instanceColor.array.set(a.c, 3 * n[i]++); }
    A.niv.forEach((im, i) => { im.count = n[i]; im.visible = montres && n[i] > 0; for (const b of [im.instanceMatrix, im.instanceColor]) { b.clearUpdateRanges(); b.addUpdateRange(0, n[i] * b.itemSize); b.needsUpdate = true; } }); } ombre(); }

// ------------------------------------------------------------------ le lointain : toute l'île et ses rives, en léger, rangées par carré pour s'éteindre quand le détail arrive
function morceaux(g, mat, ombres) {
  const p = g.attributes.position.array, ix = g.index.array, bo = new THREE.Box3(), v = new THREE.Vector3();
  for (const q of g.userData.morceaux) { if (!q.n) continue; const h = new THREE.BufferGeometry(); for (const n in g.attributes) h.setAttribute(n, g.attributes[n]); const l = ix.subarray(q.a, q.a + q.n); h.setIndex(new THREE.BufferAttribute(l, 1)); bo.makeEmpty(); for (const i of l) bo.expandByPoint(v.fromArray(p, 3 * i)); h.boundingBox = bo.clone(); h.boundingSphere = bo.getBoundingSphere(new THREE.Sphere()); pose(q.m, new THREE.Mesh(h, typeof mat === "function" ? mat(q) : mat), ombres); }
}
function pose(nom, m, ombres) { m.castShadow = ombres; m.customDepthMaterial = OMBRE; m.receiveShadow = true; m.userData.solLeger = !ombres && !m.isInstancedMesh; m.matrixAutoUpdate = false; m.updateMatrix(); if (!VILLE.loin.has(nom)) VILLE.loin.set(nom, []); VILLE.loin.get(nom).push(m); m.visible = VILLE.carres.get(nom)?.etat !== 2; sc.add(m); }
/** Les photos du lointain : une seule, large, couvre tout dès l'ouverture ; les fines ne viennent que là où l'on regarde. */
let NUES = null;
/** Les photos du sol lointain viennent en 2048. La taille d'origine ne sert, caméra posée et en rendu détaillé, que là où elle se voit : à moins de 600 m d'un coin sans carré détaillé, dont elle est le seul sol, ou de haut (plus de 900 m) sur un écran fin. */
function solsFins(p, cible) {
  if (RENDU.leger || SOLS.some(q => q.occupe)) return; const sous = (x, z) => { const l = SOLS.filter(({b}) => x >= b[0] && x <= b[2] && z >= b[1] && z <= b[3]); return l.find(q => !q.large) || l[0]; }; let s = null;
  if (!NUES) { const r = VILLE.relief, pris = new Set([...VILLE.carres.values()].map(c => c.x + " " + c.z)); NUES = []; for (let x = -3000; x <= r.x0 + r.l * r.pas; x += C) for (let z = -5500; z <= r.z0 + r.h * r.pas; z += C) if (!pris.has(x + " " + z)) NUES.push([x, z]); }
  if (p.y > 900) s = R.getPixelRatio() > 1.3 ? sous(cible.x, cible.z) : null; else for (const [x, z] of NUES) { if (Math.hypot(Math.max(Math.abs(x - p.x) - C / 2, 0), Math.max(Math.abs(z - p.z) - C / 2, 0), p.y - altitudeLoin(x, z)) > 600 || !dedansC(x, z, 60)) continue; const q = sous(x, z); if (q?.t && !q.fin) { s = q; break; } }
  if (!s?.t || s.fin || performance.now() - (s.echec ?? -1e9) < 2e4) return; s.fin = true; if (s.nom !== nomPhoto(s)) finesse(s).then(() => { if (s.nom !== nomPhoto(s)) s.fin = false; der.x = 1e9; demande(); });
}
const SOLS = [], nomPhoto = p => "ile/" + (p.fin && !RENDU.leger ? p.f : p.f.replace(/_\d+\./, "_2048.")), loin = p => photo(nomPhoto(p), true, RENDU.leger ? 2 : 8);
/** Change de rendu : tout ce qui dépend de la distance est revu, et les photos du lointain sont relues à la bonne taille, une par une. */
export async function change() { der.set(1e9, 0, 0); tour = -1; niveaux(true); const but = RENDU.niveau; for (const p of SOLS) { if (RENDU.niveau !== but) return; if (p.t && p.nom !== nomPhoto(p)) await finesse(p); } }
async function finesse(p) { const nom = nomPhoto(p); p.occupe = true; try { const t = await loin(p); if (nom !== nomPhoto(p)) { t.dispose(); return; } const v = p.t; p.t = t; p.nom = nom; for (const q of SOLS) if (q === p || !q.t && p.large) { q.m.map = t; q.boite.copy(q === p ? ENTIERE : dansLarge(q)); } v?.dispose(); demande(); } catch (e) { p.echec = performance.now(); console.info("photo du lointain :", e.message); } finally { p.occupe = false; } }
const ENTIERE = new THREE.Vector4(1, 1, 0, 0), dansLarge = p => { const g = SOLS.find(q => q.large).b, b = p.b, l = g[2] - g[0], h = g[3] - g[1]; return new THREE.Vector4((b[2] - b[0]) / l, (b[3] - b[1]) / h, (b[0] - g[0]) / l, (b[1] - g[1]) / h); };      // où tombe une photo fine dans la large
async function terrainLoin() {
  const I = VILLE.index, n = I.photos.length - 1; for (const [i, p] of I.photos.entries()) { const boite = new THREE.Vector4(1, 1, 0, 0); SOLS.push({...p, large: i === n, boite, t: null, m: bordee(matiere({roughness: 1}, "loin", {uBoite: {value: boite}}))}); }
  const L = SOLS[n], [g, r, t] = await Promise.all([maillage("ile/sol.bin"), gz("ile/relief.bin"), loin(L)]); VILLE.relief = {...I.relief, d: new Uint8Array(r)}; L.t = t; L.nom = nomPhoto(L); for (const p of SOLS) { p.m.map = t; if (p !== L) p.boite.copy(dansLarge(p)); } morceaux(g, q => SOLS[q.p || 0].m, false); }

// ------------------------------------------------------------------ les lots du lointain : bâtiments et arbres par pavés de 1500 m, monuments un fichier à la fois
const LOTS = [], tronc = new THREE.Frustum(), vueM = new THREE.Matrix4(), boiteL = new THREE.Box3(), auPlus = 4; let enVol = 0;
/** Jusqu'où charger : là où la brume n'a pas encore tout effacé. Quand on monte, elle recule, et l'on charge plus loin. */
const PORTEE = () => Math.min(12000, 1.25 / Math.max(sc.fog.density, 1e-5)) * (RENDU.econome ? .6 : RENDU.leger ? .8 : 1);
/** Distance de la caméra à une boîte au sol [x0, z0, x1, z1], ou Infinity si elle n'est pas dans l'image ; tout près, on charge même derrière soi : son ombre peut entrer dans l'image. */
function vueDe(b, h = 60) { const p = cam.position, d = Math.hypot(Math.max(b[0] - p.x, 0, p.x - b[2]), Math.max(b[1] - p.z, 0, p.z - b[3])); if (Math.hypot(d, p.y) < 420) return d; boiteL.min.set(b[0], -5, b[1]); boiteL.max.set(b[2], h + 5, b[3]); return tronc.intersectsBox(boiteL) ? d : Infinity; }
/** Choisit ce qui manque dans l'image et le demande, du plus proche au plus lointain. Rend ce qui reste à faire. */
function lointain() {
  if (!LOTS.length) return []; tronc.setFromProjectionMatrix(vueM.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const R_ = PORTEE(), t = performance.now(), l = [];
  for (const q of LOTS) { if (q.etat && !(q.etat === 3 && t - q.essai > 2e4)) continue; const d = vueDe(q.b, q.h); if (d < R_) l.push([d, q]); }
  for (const p of SOLS) { if (p.t || p.occupe || t - (p.echec ?? -1e9) < 2e4) continue; const d = vueDe(p.b); if (d < Math.min(R_, 3500)) l.push([d + 300, {photo: p}]); }
  l.sort((a, b) => a[0] - b[0]); for (const [, q] of l) { if (enVol >= auPlus) break; enVol++; const fini = () => { enVol--; demande(); }; if (q.photo) { finesse(q.photo).then(fini); continue; } q.etat = 1; q.promesse = q.va().then(() => { q.etat = 2; }).catch(e => { console.info("lointain :", e.message); q.etat = 3; q.essai = performance.now(); setTimeout(demande, 21000); }).finally(fini); }
  return l; }
async function batiLoin(k) { const b = await maillage(`ile/bati_${k}.bin`), n = b.attributes.position.count, u = b.userData.uv, c = new Float32Array(3 * n), co = new THREE.Color(); for (let i = 0; i < n; i++) { co.setRGB((u[2 * i] >> 8) / 255, (u[2 * i] & 255) / 255, (u[2 * i + 1] >> 8) / 255, THREE.SRGBColorSpace); c.set([co.r, co.g, co.b], 3 * i); } b.setAttribute("color", new THREE.BufferAttribute(c, 3)); morceaux(b, BLOC ??= bordee(matiere({vertexColors: true, roughness: .9, side: THREE.DoubleSide}, "bloc")), true); ombre(); } let BLOC = null;
/** Les arbres au loin : une boule de feuillage à facettes par houppier (x, z, pied en 1/4 m, hauteur, rayon, teinte), sans tronc visible. */
const BOULES = []; let FEUILLE = null; export function feuillage() { if (FEUILLE) return FEUILLE;
  const G = [new THREE.IcosahedronGeometry(1.08, 0), new THREE.IcosahedronGeometry(1, 3)], m = new THREE.MeshStandardMaterial({roughness: 1, flatShading: false});
  for (const g of G) { const p = g.attributes.position, f = g === G[1] ? 1 : .6; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 1 + f * (.14 * Math.sin(x * 5 + z * 4) * Math.cos(y * 5 + x * 3) + .09 * Math.sin(x * 11 - z * 9 + y * 13)); p.setXYZ(i, x * k, Math.max(y, -.8) * k, z * k); } if (g === G[1]) { const n = g.attributes.normal; for (let i = 0; i < p.count; i++) { const v = new THREE.Vector3(p.getX(i), p.getY(i), p.getZ(i)).normalize(); n.setXYZ(i, v.x, v.y, v.z); } } else g.computeVertexNormals(); }
  m.onBeforeCompile = s => { Object.assign(s.uniforms, {uFaits: U.uFaits, uGrain: U.uGrain, uNeige: U.uNeige, uFeuilles: U.uFeuilles, uRoux: U.uRoux}); s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vF; varying float vH; uniform sampler2D uFaits;").replace("#include <begin_vertex>", "#include <begin_vertex>\nif (texelFetch(uFaits, ivec2(floor((vec2(instanceMatrix[3].x, -instanceMatrix[3].z) + 750.) / 500.)) + 60, 0).r > .5) transformed = vec3(0.);\nvF = (instanceMatrix * vec4(position, 1.)).xyz; vH = position.y;"); s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vF; varying float vH; uniform sampler2D uGrain; uniform float uNeige, uFeuilles, uRoux;").replace("#include <color_fragment>", "#include <color_fragment>\ndiffuseColor.rgb *= (.45 + 1.1 * texture2D(uGrain, vF.xz / 9. + vF.y / 13.).r) * mix(.55, 1.1, smoothstep(-.8, .7, vH)); { float lu = dot(diffuseColor.rgb, vec3(.3, .6, .1)), nu = 1. - uFeuilles; diffuseColor.rgb = mix(diffuseColor.rgb, lu * vec3(2.5, 1.4, .28), uRoux * .85); if (nu > 0.) { float ha = fract(sin(dot(floor(gl_FragCoord.xy / 2.), vec2(12.9898, 78.233))) * 43758.5453); if (ha < nu * .6) discard; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.17, .15, .13) * (.6 + lu * 3.), nu); } } diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.75, .79, .85), uNeige * .45);"); };
  cam.layers.enable(1); return FEUILLE = {G, m}; }
async function arbresLoin(k, l) {
  const b = await gz(`ile/arbres_${k}.bin`), n = b.byteLength / 10, X = new Int16Array(b, 0, 3 * n), H = new Uint8Array(b, 6 * n, 4 * n), {G, m} = feuillage(), co = new THREE.Color();
  for (const q of l) { if (!q.n) continue; const im = new THREE.InstancedMesh(G[0], m, q.n); im.userData.formes = G; BOULES.push(im); for (let j = 0; j < q.n; j++) { const i = q.a + j, h = H[4 * i] / 4, r = H[4 * i + 1] / 8, t = H[4 * i + 2] / 255, tronc = Math.min(h * .22, 2.5); M4.makeScale(r, (h - tronc) / 1.8, r); M4.setPosition(X[3 * i] / 4, X[3 * i + 2] / 20 + tronc + (h - tronc) / 1.8 * .8, -X[3 * i + 1] / 4); im.setMatrixAt(j, M4); co.setRGB(.10 + .055 * t, .145 + .05 * t, .055 + .03 * t); im.setColorAt(j, co); } im.computeBoundingSphere(); im.layers.set(montres && !deHaut ? 1 : 3); pose(q.m, im, false);      // couche 1 : pas dans le reflet de la Loire
     } }
/** Les têtes des lampadaires : des points chauds, au moins un pixel et demi de large pour qu'on lise les rues de loin. */
async function lampes() {
  if (!VILLE.index.lampes) return; const a = new Int16Array(await gz("ile/lampes.bin")), n = a.length / 3, p = new Float32Array(3 * n); for (let i = 0; i < n; i++) { p[3 * i] = a[3 * i] / 2; p[3 * i + 1] = a[3 * i + 2] / 20; p[3 * i + 2] = -a[3 * i + 1] / 2; }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(p, 3));
  const m = new THREE.ShaderMaterial({uniforms: {uNuit: U.uNuit, uH: {value: 900}}, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: "uniform float uNuit, uH; varying float vF; void main() { vec4 q = modelViewMatrix * vec4(position, 1.); gl_Position = uNuit < .02 ? vec4(2., 2., 2., 1.) : projectionMatrix * q; float t = 2.6 * uH / -q.z; gl_PointSize = clamp(t, 2.2, 90.); vF = uNuit * min(1., pow(t / 2.2, .7)) * exp(q.z / 5200.); }",
    fragmentShader: "varying float vF; void main() { float r = length(gl_PointCoord - .5) * 2.; float a = exp(-9. * r * r) + .22 * max(0., 1. - r) * max(0., 1. - r); gl_FragColor = vec4(vec3(1., .72, .42) * 1.7 * a * vF, 1.); }"});
  const o = new THREE.Points(g, m); o.onBeforeRender = r => { m.uniforms.uH.value = r.getDrawingBufferSize(new THREE.Vector2()).y; }; sc.add(o); }
/** Les monuments modelés suivent les couches d'informations comme les autres bâtiments : la ville pâlit, la donnée les colore ; sans donnée ils restent gris.
 *  Et le soir, une loggia de la Maison Radieuse sur deux environ s'allume : ses vitres sont les parties sombres et grises de l'image. Illustration, comme les autres fenêtres. */
const monument = m => { if (m.userData.monument) return; m.userData.monument = true; const loge = m.name === "loge"; m.onBeforeCompile = s => { for (const k of ["uNuit", "uVoile", "uMode", "uCarte", "uCadre", "uFixe", "uCoupe"]) s.uniforms[k] = U[k];
  s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vLieu; varying float vAllume;").replace("#include <begin_vertex>", `#include <begin_vertex>
    vec4 lieu = vec4(transformed, 1.), coin = vec4(0., 0., 0., 1.);
    #ifdef USE_INSTANCING
      lieu = instanceMatrix * lieu; coin = instanceMatrix * coin;
    #endif
    vLieu = (modelMatrix * lieu).xyz; coin = modelMatrix * coin; vAllume = fract(sin(dot(floor(coin.xyz * 2. + .5), vec3(12.98, 41.7, 78.2))) * 4375.85);`);
  s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vLieu; varying float vAllume; uniform float uNuit, uVoile; uniform int uMode; uniform sampler2D uCarte; uniform vec4 uCadre; uniform vec2 uFixe; uniform float uCoupe; float vitreM;").replace("#include <color_fragment>", `#include <color_fragment>
    vitreM = ${loge ? "(1. - smoothstep(.05, .16, dot(diffuseColor.rgb, vec3(.33)))) * smoothstep(.5, .75, diffuseColor.b / max(diffuseColor.r, .001))" : "0."};
    vec3 versNous = cross(dFdx(vLieu), dFdy(vLieu)); vec2 dedans = length(versNous.xz) > abs(versNous.y) ? normalize(versNous.xz) * 1.6 : vec2(0.); vec2 cuM = (vLieu.xz - dedans - uCadre.xy) / uCadre.zw; vec4 donnee = uMode == 0 || uMode == 3 || min(cuM.x, cuM.y) < 0. || max(cuM.x, cuM.y) > 1. ? vec4(0.) : textureLod(uCarte, uCoupe > 0. ? vec2(cuM.x, .5 * (clamp(cuM.y, .003, .997) + step(uCoupe, gl_FragCoord.x))) : cuM, 0.);
    float clarte = dot(diffuseColor.rgb, vec3(.3, .52, .18)); diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(mix(.40, clarte, .5)), donnee.rgb * mix(1., clamp(clarte / .32, .35, 1.5), .45), donnee.a * (uMode == 1 ? .78 : 1.)), uMode == 3 ? 0. : uMode == 4 ? uVoile * donnee.a : uVoile);`)
    .replace("#include <opaque_fragment>", "if (uFixe.x > 0.) outgoingLight = mix(outgoingLight, donnee.rgb * mix(1., clamp(clarte / .32, .35, 1.5), .4) * (.55 + .45 * abs(versNous.y) / max(length(versNous), 1e-6)) * uFixe.y, donnee.a * uFixe.x);\n#include <opaque_fragment>")      // la même teinte que la ville autour, à toute heure
    .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3(1., .72, .42) * uNuit * vitreM * (vAllume > .55 ? .3 + vAllume : .015);"); }; m.customProgramCacheKey = () => "monument" + loge; };
export const modele = async (f, o = {}) => { const g = await absent(glb(f)); if (!g) return null; g.scene.traverse(x => { if (x.isMesh) { x.castShadow = x.receiveShadow = true; if (x.material.map) x.material.map.anisotropy = 8; if (/emblemes/.test(f)) monument(x.material); } }); if (o.lieu) g.scene.position.set(...o.lieu); g.scene.updateMatrixWorld(true); sc.add(g.scene); ombre(); demande(); return g.scene; };

/** Démarre : le lointain d'abord (rend la main dès qu'il est affichable), puis les carrés autour de la caméra. */
export async function ouvre(o, avance, eau, montre) {
  ({sc, R, cam, demande, ombre} = o); U.uLampes.value ||= noir; U.uJour.value ||= noir; U.uMat.value ||= noir; const I = VILLE.index = await json(adr(RACINE + "ile/ile_r.json")).catch(() => json(adr(RACINE + "ile/ile.json"))); for (const [n, i] of Object.entries(I.carres)) VILLE.carres.set(n, new Carre(n, i)); VILLE.total = VILLE.carres.size;
  avance("La ville, vue de loin…", .15); await terrainLoin(); avance("Les bâtiments et la Loire…", .5);
  for (const [k, q] of I.lots.entries()) { if (!q.b) continue; const i = k; LOTS.push({b: q.b, h: q.h, va: () => Promise.all([q.bati && batiLoin(i), q.arbres.length && arbresLoin(i, q.arbres)])}); }
  for (const {f, b, h = 90} of I.modeles) LOTS.push({b: f === "emblemes_ile.glb" ? [-2e4, -2e4, 2e4, 2e4] : b, h, va: async () => { const g = await modele("ile/" + f); if (!g) throw new Error(f); g.traverse(o => o.isMesh && (/^ponts/.test(f) ? PONTS : /^emblemes/.test(f) ? EMBLEMES : []).push(o)); mats(); }});
  const mer = eau(); for (let k = 0; k < 40; k++) { const l = lointain().filter(([d]) => d < 1200); if (!l.length && !LOTS.some(q => q.etat === 1 && vueDe(q.b, q.h) < 1200)) break; await Promise.race([...LOTS.filter(q => q.etat === 1).map(q => q.promesse), new Promise(ok => setTimeout(ok, 500))]); }      // d'abord ce qui est tout près
  await mer; montre(); ouverte = true; demande(); const mats_ = () => eclairage().catch(e => { console.info("mâts :", e.message); setTimeout(mats_, 21000); }); return mats_(); }
