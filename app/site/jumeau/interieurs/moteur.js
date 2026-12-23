// Le moteur des intérieurs : surfaces rangées par matière, lumière du jour et des lampes calculée pièce par pièce, et le sol où l'on marche.
// Repère d'un intérieur : x le long de la façade, y vers le haut, v vers le fond (la façade est à v = 0). À l'écran, z = −v.
import * as THREE from "three";
import {texture} from "./textures.js";

export const LUM = {uCiel: {value: new THREE.Color(1, 1, 1)}, uLampe: {value: new THREE.Color(0, 0, 0)}, uVeille: {value: new THREE.Color(0, 0, 0)}, uMini: {value: new THREE.Color(.012, .012, .014)}, uAllume: {value: 0}};
export const lin = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; };
const teintes = new Map(), T_ = c => { if (typeof c !== "number") return c; let t = teintes.get(c); if (!t) teintes.set(c, t = lin(c)); return t; };

// ------------------------------------------------------------------ matières
// nom : [texture, rugosité, métal, relief des reflets, double face]
const MATIERES = {uni: ["uni", .85, 0], enduit: ["enduit", .95, 0], parquet: ["parquet", .42, 0], planches: ["planches", .55, 0], bois: ["bois", .5, 0], damier: ["damier", .22, 0], ciment: ["ciment", .5, 0], carrelage: ["carrelage", .3, 0], faience: ["faience", .18, 0], dalles: ["dalles", .6, 0], pierre: ["pierre", .92, 0], tuffeau: ["tuffeau", .95, 0], beton: ["beton", .8, 0], moquette: ["moquette", 1, 0], tissu: ["tissu", 1, 0], velours: ["velours", .9, 0], lino: ["lino", .4, 0], brique: ["brique", .95, 0], tole: ["tole", .55, .2], marbre: ["marbre", .2, 0], livres: ["livres", .8, 0], carton: ["carton", .9, 0], tapis: ["tapis", 1, 0], metal: ["uni", .32, .85], laque: ["uni", .25, 0], or: ["uni", .34, .9], miroir: ["uni", .04, 1], feuille: ["uni", .7, 0, true], voile: ["tissu", 1, 0, true]};
const LUMINEUX = {lampe: "uLampe", veille: "uVeille", ciel: "uCiel"}, matieres = new Map();
const PIECE_JOINTE = ["#include <lights_fragment_maps>", "vec3 baigne = uCiel * vLum.x + uLampe * vLum.y + uVeille * vLum.z + uMini;\n#include <lights_fragment_maps>\nirradiance = baigne; radiance *= baigne * .32;"];
/** Matière partagée par tous les intérieurs. carte : la lumière est lue dans une image (lieux modelés dans Blender) au lieu des sommets. */
export function matiere(nom, carte = null) {
  const cle = nom + (carte ? carte.uuid : ""); if (matieres.has(cle)) return matieres.get(cle); let m;
  if (LUMINEUX[nom]) { m = new THREE.MeshBasicMaterial({vertexColors: true}); m.onBeforeCompile = s => { s.uniforms.uAl = LUM[LUMINEUX[nom]]; s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nuniform vec3 uAl;").replace("#include <opaque_fragment>", (nom === "ciel" ? "outgoingLight = diffuseColor.rgb * uAl;" : "outgoingLight = diffuseColor.rgb * (.6 + uAl * 1.5);") + "\n#include <opaque_fragment>"); }; m.customProgramCacheKey = () => "lum" + nom; }
  else {
    const [t, r, me, deux] = MATIERES[nom] || MATIERES.uni, map = texture(t); map.repeat.setScalar(1 / map.userData.m); m = new THREE.MeshStandardMaterial({map, roughness: r, metalness: me, vertexColors: true, side: deux ? THREE.DoubleSide : THREE.FrontSide}); if (nom === "voile") { m.transparent = true; m.opacity = .42; m.depthWrite = false; }
    m.onBeforeCompile = s => { Object.assign(s.uniforms, LUM, carte ? {uCarteL: {value: carte}} : {}); s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\n" + (carte ? "attribute vec2 uv1; varying vec2 vL;" : "attribute vec3 lum; varying vec3 vLum;")).replace("#include <begin_vertex>", "#include <begin_vertex>\n" + (carte ? "vL = uv1;" : "vLum = lum;"));
      s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nuniform vec3 uCiel, uLampe, uVeille, uMini; " + (carte ? "varying vec2 vL; uniform sampler2D uCarteL;" : "varying vec3 vLum;")).replace(PIECE_JOINTE[0], (carte ? "vec3 vLum = texture2D(uCarteL, vL).rgb; vLum *= vLum * 4.;\n" : "") + PIECE_JOINTE[1]); }; m.customProgramCacheKey = () => "int" + (carte ? "c" : "s");
  }
  matieres.set(cle, m); return m;
}
/** Rend les matières propres à un lieu (celles qui lisent une image de lumière). */
export function oublie(carte) { for (const [k, m] of matieres) if (k.endsWith(carte.uuid)) { m.dispose(); matieres.delete(k); } }

// ------------------------------------------------------------------ surfaces
const HAUT = [0, 1, 0], BAS = [0, -1, 0];
export class Tas {
  constructor() { this.m = new Map(); this.T = [0, 0, 0, 1, 0]; this.pile = []; this.piece = null; this.n = 0; }
  de(nom) { let q = this.m.get(nom); if (!q) this.m.set(nom, q = {P: [], N: [], U: [], C: [], R: [], I: [], n: 0}); return q; }
  /** Pose un repère local : origine et angle, à défaire par fin(). */
  dans(x, y, v, a = 0) { this.pile.push(this.T); const [X, Y, V, c, s] = this.T, k = Math.cos(a), q = Math.sin(a); this.T = [X + c * x - s * v, Y + y, V + s * x + c * v, c * k - s * q, s * k + c * q]; return this; }
  fin() { this.T = this.pile.pop(); return this; }
  som(q, x, y, v, nx, ny, nv, u, w, c) { const [X, Y, V, k, s] = this.T; q.P.push(X + k * x - s * v, Y + y, V + s * x + k * v); q.N.push(k * nx - s * nv, ny, s * nx + k * nv); q.U.push(u, w); q.C.push(c[0], c[1], c[2]); q.R.push(this.piece); return q.n++; }
  /** Rectangle A + U·s + V·t, tourné vers n, découpé tous les « pas » mètres (0 : d'un seul morceau). */
  pan(nom, A, U, V, n, c, pas = 0, uv = null) {
    const q = this.de(nom), lu = Math.hypot(...U), lv = Math.hypot(...V), nu = pas ? Math.max(1, Math.ceil(lu / pas)) : 1, nv = pas ? Math.max(1, Math.ceil(lv / pas)) : 1; c = T_(c); if (lu < 1e-4 || lv < 1e-4) return;
    this.grille(q, Array.from({length: nu + 1}, (_, i) => i / nu), Array.from({length: nv + 1}, (_, i) => i / nv), A, U, V, n, c, null, uv); }
  grille(q, S, W, A, U, V, n, c, trou, uv) {
    const o = q.n, k = S.length, ay = Math.abs(n[1]), ax = Math.abs(n[0]), av = Math.abs(n[2]), lu = Math.hypot(...U), lv = Math.hypot(...V);
    for (const t of W) for (const s of S) { const x = A[0] + U[0] * s + V[0] * t, y = A[1] + U[1] * s + V[1] * t, v = A[2] + U[2] * s + V[2] * t; let a, b; if (uv) { a = uv[0] + s * lu; b = uv[1] + t * lv; } else if (ay > .7) { a = x; b = v; } else if (ax > av) { a = v; b = y; } else { a = x; b = y; } this.som(q, x, y, v, n[0], n[1], n[2], a, b, c); }
    // sens des triangles : la face doit regarder vers n une fois v retourné en −z
    const X = U[1] * V[2] - U[2] * V[1], Y = U[2] * V[0] - U[0] * V[2], Z = U[0] * V[1] - U[1] * V[0], d = X * n[0] + Y * n[1] + Z * n[2] < 0;
    for (let j = 0; j + 1 < W.length; j++) for (let i = 0; i + 1 < k; i++) { if (trou && trou((S[i] + S[i + 1]) / 2, (W[j] + W[j + 1]) / 2)) continue; const a = o + j * k + i, b = a + 1, e = a + k, f = e + 1; d ? q.I.push(a, b, f, a, f, e) : q.I.push(a, f, b, a, e, f); } }
  /** Boîte posée : coin bas (x, y, v), tailles (l, h, p) ; « sans » : faces omises parmi b (bas) h g d a (avant, +v) f (fond). */
  boite(nom, x, y, v, l, h, p, c, sans = "b") {
    const X = x + l, Y = y + h, V = v + p; c = T_(c);
    if (!sans.includes("h")) this.pan(nom, [x, Y, v], [l, 0, 0], [0, 0, p], HAUT, c); if (!sans.includes("b")) this.pan(nom, [x, y, v], [l, 0, 0], [0, 0, p], BAS, c);
    if (!sans.includes("f")) this.pan(nom, [x, y, v], [l, 0, 0], [0, h, 0], [0, 0, -1], c); if (!sans.includes("a")) this.pan(nom, [x, y, V], [l, 0, 0], [0, h, 0], [0, 0, 1], c);
    if (!sans.includes("g")) this.pan(nom, [x, y, v], [0, 0, p], [0, h, 0], [-1, 0, 0], c); if (!sans.includes("d")) this.pan(nom, [X, y, v], [0, 0, p], [0, h, 0], [1, 0, 0], c); return this; }
  /** Bloc aux bords arrondis, centré en (cx, cv), posé à y : coussins, matelas, poignées. */
  coussin(nom, cx, y, cv, l, h, p, r, c, bombe = 0) {
    const q = this.de(nom); c = T_(c); r = Math.min(r, l / 2, h / 2, p / 2); const H = [l / 2, h / 2, p / 2], cy = y + h / 2;
    for (let a = 0; a < 3; a++) for (const s of [-1, 1]) { const b = (a + 1) % 3, d = (a + 2) % 3, g = k => { const e = H[k]; return [-e, -e + r * .3, -e + r, 0, e - r, e - r * .3, e]; }, B = g(b), D = g(d), o = q.n;
      for (const w of D) for (const u of B) { const P = [0, 0, 0]; P[a] = s * H[a]; P[b] = u; P[d] = w; const I = P.map((t, i) => Math.max(-H[i] + r, Math.min(H[i] - r, t))), N = P.map((t, i) => t - I[i]), n = Math.hypot(...N) || 1, F = I.map((t, i) => t + N[i] / n * r); if (bombe && a !== 1) F[1] *= 1; if (bombe) F[1] += bombe * (1 - (F[0] / H[0]) ** 2) * (1 - (F[2] / H[2]) ** 2) * Math.sign(F[1]); this.som(q, cx + F[0], cy + F[1], cv + F[2], N[0] / n, N[1] / n, N[2] / n, F[(a + 1) % 3 === 1 ? d : b], a === 1 ? F[b] : F[1], c); }
      for (let j = 0; j < 6; j++) for (let i = 0; i < 6; i++) { const A = o + j * 7 + i; s < 0 ? q.I.push(A, A + 1, A + 8, A, A + 8, A + 7) : q.I.push(A, A + 8, A + 1, A, A + 7, A + 8); } } return this; }
  /** Solide de révolution : profil [[rayon, y]…] du bas vers le haut autour de (cx, cv). */
  tour(nom, cx, y, cv, prof, c, n = 14, ex = 1, ev = 1) {
    const q = this.de(nom); c = T_(c); for (let j = 0; j + 1 < prof.length; j++) { const [r0, y0] = prof[j], [r1, y1] = prof[j + 1], dy = y1 - y0, dr = r1 - r0, L = Math.hypot(dy, dr); if (L < 1e-6) continue; const o = q.n;
      for (let i = 0; i <= n; i++) { const a = i / n * 2 * Math.PI, k = Math.cos(a), s = Math.sin(a), nx = k * dy / L, ny = -dr / L, nv = s * dy / L; this.som(q, cx + r0 * k * ex, y + y0, cv + r0 * s * ev, nx, ny, nv, a * Math.max(r0, r1), y0, c); this.som(q, cx + r1 * k * ex, y + y1, cv + r1 * s * ev, nx, ny, nv, a * Math.max(r0, r1), y1, c); }
      for (let i = 0; i < n; i++) { const a = o + 2 * i; q.I.push(a, a + 3, a + 1, a, a + 2, a + 3); } } return this; }
  cylindre(nom, cx, y, cv, r, h, c, n = 12, plein = true) { return this.tour(nom, cx, y, cv, plein ? [[r, 0], [r, h], [0, h]] : [[r, 0], [r, h]], c, n); }
  /** Barre droite de section carrée entre deux points. */
  barre(nom, A, B, e, c, e2 = e) {
    const d = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], l = Math.hypot(...d) || 1, f = d.map(t => t / l), w = Math.abs(f[1]) > .9 ? [1, 0, 0] : [0, 1, 0], x = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], S0 = x(f, w), ls = Math.hypot(...S0), S = S0.map(t => t / ls), H = x(S, f), P = (o, a, b) => o.map((t, i) => t + S[i] * a * e / 2 + H[i] * b * e2 / 2);
    for (const [a, b, n] of [[[-1, 1], [1, 1], H], [[-1, -1], [1, -1], H.map(t => -t)], [[1, -1], [1, 1], S], [[-1, -1], [-1, 1], S.map(t => -t)]]) { const p = P(A, ...a), q = P(A, ...b); this.pan(nom, p, d, q.map((t, i) => t - p[i]), n, c); } return this; }
  /** Tube rond le long d'une suite de points. */
  tube(nom, P, r, c, n = 6) { const q = this.de(nom); c = T_(c); let o = -1, S0 = null; P.forEach((p, k) => { const a = P[Math.max(0, k - 1)], b = P[Math.min(P.length - 1, k + 1)], f = [0, 1, 2].map(i => b[i] - a[i]), l = Math.hypot(...f) || 1; for (let i = 0; i < 3; i++) f[i] /= l; const w = Math.abs(f[1]) > .9 ? [1, 0, 0] : [0, 1, 0], S = [f[1] * w[2] - f[2] * w[1], f[2] * w[0] - f[0] * w[2], f[0] * w[1] - f[1] * w[0]]; if (S0) { const e = S0[0] * f[0] + S0[1] * f[1] + S0[2] * f[2], s = S0.map((v, i) => v - e * f[i]); if (Math.hypot(...s) > .1) S.splice(0, 3, ...s); } const ls = Math.hypot(...S); for (let i = 0; i < 3; i++) S[i] /= ls; S0 = S; const H = [S[1] * f[2] - S[2] * f[1], S[2] * f[0] - S[0] * f[2], S[0] * f[1] - S[1] * f[0]], d = q.n;
    for (let i = 0; i <= n; i++) { const t = i / n * 2 * Math.PI, x = Math.cos(t), y = Math.sin(t), N = [0, 1, 2].map(j => S[j] * x + H[j] * y); this.som(q, p[0] + N[0] * r, p[1] + N[1] * r, p[2] + N[2] * r, ...N, t * r, k * .1, c); } if (o >= 0) for (let i = 0; i < n; i++) q.I.push(o + i, d + i + 1, d + i, o + i, o + i + 1, d + i + 1); o = d; }); return this; }
  /** Triangles libres : points en repère local, normale lisse ou de face. */
  tri(nom, P, c, N = null, uv = null) { const q = this.de(nom); c = T_(c); for (let i = 0; i < P.length; i += 3) { const [a, b, d] = [P[i], P[i + 1], P[i + 2]], u = b.map((t, k) => t - a[k]), w = d.map((t, k) => t - a[k]); let n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]; const l = Math.hypot(...n) || 1; n = n.map(t => t / l); const vers = N ? N[i] : n, inv = n[0] * vers[0] + n[1] * vers[1] + n[2] * vers[2] < 0, k = [a, b, d].map((p, j) => { const m = N ? N[i + j] : n, ay = Math.abs(m[1]), ax = Math.abs(m[0]); return this.som(q, ...p, ...m, ...(uv ? uv[i + j] : ay > .7 ? [p[0], p[2]] : ax > Math.abs(m[2]) ? [p[2], p[1]] : [p[0], p[1]]), c); }); inv ? q.I.push(k[0], k[1], k[2]) : q.I.push(k[0], k[2], k[1]); } return this; }

  // ---------------------------------------------------------------- les maillages, lumière comprise
  /** Rend un groupe three.js ; « origine » : [x, y, z] et angle du bâtiment dans la ville. */
  maille() {
    const g = new THREE.Group(), l = []; for (const [nom, q] of this.m) { if (!q.I.length) continue; const n = q.n, geo = new THREE.BufferGeometry(), P = new Float32Array(3 * n), N = new Int8Array(4 * n), lum = new Float32Array(3 * n), L = LUMINEUX[nom], p = [0, 0, 0], m = [0, 0, 0], r = [0, 0, 0];
      for (let i = 0; i < n; i++) { const a = 3 * i; P[a] = q.P[a]; P[a + 1] = q.P[a + 1]; P[a + 2] = -q.P[a + 2]; N[4 * i] = 127 * q.N[a]; N[4 * i + 1] = 127 * q.N[a + 1]; N[4 * i + 2] = -127 * q.N[a + 2]; if (!L) { p[0] = q.P[a]; p[1] = q.P[a + 1]; p[2] = q.P[a + 2]; m[0] = q.N[a]; m[1] = q.N[a + 1]; m[2] = q.N[a + 2]; eclaire(p, m, q.R[i], r); lum[a] = r[0]; lum[a + 1] = r[1]; lum[a + 2] = r[2]; } }
      geo.setAttribute("position", new THREE.BufferAttribute(P, 3)); geo.setAttribute("normal", new THREE.BufferAttribute(N, 4, true)); geo.setAttribute("uv", new THREE.BufferAttribute(Float32Array.from(q.U), 2)); geo.setAttribute("color", new THREE.BufferAttribute(Float32Array.from(q.C), 3)); if (!L) geo.setAttribute("lum", new THREE.BufferAttribute(lum, 3)); geo.setIndex(n > 65535 ? new THREE.BufferAttribute(Uint32Array.from(q.I), 1) : new THREE.BufferAttribute(Uint16Array.from(q.I), 1));
      const o = new THREE.Mesh(geo, matiere(nom)); o.castShadow = !L && nom !== "voile"; o.receiveShadow = !L; o.name = nom; l.push(o); g.add(o); this.n += q.I.length / 3; }
    this.m.clear(); return {g, l}; }
}

// ------------------------------------------------------------------ lumière d'une pièce
// piece : {x0, x1, v0, v1, y0, y1, baies: [{p: centre, u, w: demi-côtés, n, aire, force}], lampes: [{p, f, veille}], fond: [jour, lampe, veille]}
/** Équilibre la lumière entre les pièces : ce qui entre par les fenêtres et les portes, et ce que les murs renvoient. */
export function equilibre(pieces) {
  const RHO = .58; for (const p of pieces) { const L = p.x1 - p.x0, D = p.v1 - p.v0, H = p.y1 - p.y0; p.aire = 2 * (L * D + (L + D) * H); p.direct = [0, 0, 0]; for (const b of p.baies) if (!b.vers) p.direct[0] += 2.6 * b.aire * (b.force ?? 1); for (const l of p.lampes) p.direct[l.veille ? 2 : 1] += 9 * l.f; p.fond = [0, 0, 0]; }
  for (let k = 0; k < 5; k++) { for (const p of pieces) { p.suiv = [0, 1, 2].map(i => { let f = p.direct[i]; for (const b of p.baies) if (b.vers) f += 2.2 * b.aire * b.vers.fond[i] * RHO / 3.14; return Math.min(2.2, 1.9 * f * RHO / (p.aire * (1 - RHO))); }); } for (const p of pieces) p.fond = p.suiv; }
}
const SOMB = d => d >= .5 ? 1 : 1 - .42 * (1 - d / .5) * (1 - d / .5);
/** Lumière reçue en p (normale n) dans une pièce : [jour, lampes du soir, lampes de service]. */
export function eclaire(p, n, r, o) {
  if (!r) { o[0] = .5; o[1] = .5; o[2] = .2; return; } let j = 0, s = 0, w = 0;
  for (const b of r.baies) { const F = b.vers ? b.vers.fond : null, ns = b.pts.length, da = b.aire / ns; let g = 0; for (const q of b.pts) { const x = q[0] - p[0], y = q[1] - p[1], v = q[2] - p[2], d2 = x * x + y * y + v * v, cp = n[0] * x + n[1] * y + n[2] * v; if (cp <= 0) continue; const cw = -(b.n[0] * x + b.n[1] * y + b.n[2] * v); if (cw <= 0) continue; g += da * cp * cw / (d2 * d2 + .12); } if (F) { g *= .185; j += g * F[0]; s += g * F[1]; w += g * F[2]; } else j += g * (b.force ?? 1); }
  for (const l of r.lampes) { const x = l.p[0] - p[0], y = l.p[1] - p[1], v = l.p[2] - p[2], d2 = x * x + y * y + v * v; if (d2 > 70 * l.f || l.haut && Math.abs(y) > l.haut) continue; const c = n[0] * x + n[1] * y + n[2] * v, d = Math.sqrt(d2); if (c <= 0) continue; const e = l.f * c / (d * (d2 + .25)); if (l.veille) w += e; else s += e; }
  let a = 1; { const ax = Math.abs(n[0]) + (r.coins === false), ay = Math.abs(n[1]), av = Math.abs(n[2]) + (r.coins === false); if (ax < .5) a *= SOMB(Math.max(0, Math.min(p[0] - r.x0, r.x1 - p[0]))); if (av < .5) a *= SOMB(Math.max(0, Math.min(p[2] - r.v0, r.v1 - p[2]))); if (ay < .5) a *= SOMB(Math.max(0, p[1] - (r.sols ? r.sols(p[1]) : r.y0))) * SOMB(Math.max(0, r.y1 - p[1])); }
  o[0] = (j * .9 + r.fond[0]) * a; o[1] = (s + r.fond[1]) * a; o[2] = (w + r.fond[2]) * a;
}
/** Une ouverture lumineuse : centre, demi-vecteurs, normale vers la pièce. */
export function baie(p, u, w, n, force = 1, vers = null) { const L = Math.hypot(...u), H = Math.hypot(...w), a = 4 * L * H, i = Math.min(4, Math.max(1, Math.round(L / .5))), k = Math.min(4, Math.max(1, Math.round(H / .6))), pts = []; for (let s = 0; s < i; s++) for (let t = 0; t < k; t++) { const f = (s + .5) / i * 2 - 1, g = (t + .5) / k * 2 - 1; pts.push([0, 1, 2].map(d => p[d] + u[d] * f + w[d] * g)); } return {p, u, w, n, aire: a, force, vers, pts}; }

// ------------------------------------------------------------------ où l'on marche
export const RAYON = .25;
/** Zones de sol et obstacles, rangés par cases de 2 m. Le pied ne tombe jamais : hors d'une zone, sol() rend null et l'on n'avance pas. */
export class Marche {
  constructor() { this.jeu = 0; this.zones = []; this.obst = []; this.cz = new Map(); this.co = new Map(); }
  range(m, o, x0, v0, x1, v1) { for (let i = Math.floor(x0 / 2); i <= Math.floor(x1 / 2); i++) for (let j = Math.floor(v0 / 2); j <= Math.floor(v1 / 2); j++) { const k = i * 4096 + j; let l = m.get(k); if (!l) m.set(k, l = []); l.push(o); } }
  /** Rectangle de sol, déjà rétréci du rayon du corps ; h : altitude, ou [axe, début, h0, fin, h1] pour une rampe d'escalier. */
  zone(x0, v0, x1, v1, h, etage = 0) { if (x1 - x0 < .02 || v1 - v0 < .02) return null; const z = {x0, v0, x1, v1, h, etage}; this.zones.push(z); this.range(this.cz, z, x0, v0, x1, v1); return z; }
  /** Sol de forme quelconque : anneaux [[x, v]…], le premier dehors ; on reste à « marge » des bords. */
  forme(anneaux, h, marge = RAYON + .05, etage = 0) { const X = anneaux[0].map(p => p[0]), V = anneaux[0].map(p => p[1]), z = {x0: Math.min(...X), x1: Math.max(...X), v0: Math.min(...V), v1: Math.max(...V), h, etage, anneaux, marge}; this.zones.push(z); this.range(this.cz, z, z.x0, z.v0, z.x1, z.v1); return z; }
  /** Meuble, poteau, garde-corps : centre, demi-tailles, angle, du bas y0 au haut y1. */
  bloc(cx, cv, l, p, a, y0, y1) { const c = Math.cos(a), s = Math.sin(a), R = Math.hypot(l, p) + RAYON + .12, o = {cx, cv, l, p, c, s, y0, y1}; this.obst.push(o); this.range(this.co, o, cx - R, cv - R, cx + R, cv + R); return o; }
  haut(z, x, v) { if (typeof z.h === "number") return z.h; const [ax, a, h0, b, h1] = z.h, t = Math.max(0, Math.min(1, ((ax === "x" ? x : v) - a) / (b - a))); return h0 + (h1 - h0) * t; }
  dedans(z, x, v) { if (x < z.x0 || x > z.x1 || v < z.v0 || v > z.v1) return false; if (!z.anneaux) return true; let o = false, m = 1e9; for (const A of z.anneaux) for (let i = 0, j = A.length - 1; i < A.length; j = i++) { const [a, b] = A[i], [c, d] = A[j]; if (b > v !== d > v && x < (c - a) * (v - b) / (d - b) + a) o = !o; const ex = c - a, ev = d - b, t = Math.max(0, Math.min(1, ((x - a) * ex + (v - b) * ev) / (ex * ex + ev * ev || 1))); m = Math.min(m, (x - a - ex * t) ** 2 + (v - b - ev * t) ** 2); } return o && m > z.marge * z.marge; }
  gene(x, v, h) { const l = this.co.get(Math.floor(x / 2) * 4096 + Math.floor(v / 2)); if (l) for (const o of l) { if (o.y1 < h + .3 || o.y0 > h + 1.75) continue; const dx = x - o.cx, dv = v - o.cv, a = Math.max(0, Math.abs(dx * o.c + dv * o.s) - o.l), b = Math.max(0, Math.abs(-dx * o.s + dv * o.c) - o.p); if (a * a + b * b < (RAYON + this.jeu) ** 2) return true; } return false; }
  /** Altitude du pied en (x, v) quand on vient de l'altitude y ; null s'il n'y a pas de place. */
  sol(x, v, y, brut = false) { const l = this.cz.get(Math.floor(x / 2) * 4096 + Math.floor(v / 2)); if (!l) return null; let m = null; for (const z of l) { if (!this.dedans(z, x, v)) continue; const h = this.haut(z, x, v); if (y < 90 && (h > y + .62 || h < y - 1.25)) continue; if (m === null || h > m) m = h; } return m === null || (!brut && this.gene(x, v, m)) ? null : m; }
  /** Le point libre le plus proche, à ce niveau : sert quand on double-clique contre un mur ou sur un meuble. */
  libre(x, v, y, R = 6) { let h = this.sol(x, v, y); if (h !== null) return [x, h, v]; for (let r = .12; r < R; r += r < 1 ? .12 : .3) for (let k = 0, n = Math.max(8, Math.round(r * 14)); k < n; k++) { const a = k / n * 2 * Math.PI, X = x + r * Math.cos(a), V = v + r * Math.sin(a); h = this.sol(X, V, y); if (h !== null) return [X, h, V]; } return null; }
  /** Un pas : avance, et glisse le long de ce qui gêne. Rend [x, v]. */
  pas(x, v, dx, dv, y) { if (this.sol(x + dx, v + dv, y) !== null) return [x + dx, v + dv]; const l = Math.hypot(dx, dv), a = Math.atan2(dv, dx); for (const t of [.35, .7, 1.05, 1.35]) for (const s of [1, -1]) { const k = l * Math.cos(t), X = x + k * Math.cos(a + s * t), V = v + k * Math.sin(a + s * t); if (this.sol(X, V, y) !== null) return [X, V]; } return [x, v]; }
  /** Parcours de proche en proche depuis un départ : les altitudes et points atteints (contrôle automatique et recherche des coins perdus). */
  parcourt(x, v, y, pas = .2, max = 4e5) { const vus = new Map(), cle = (i, j, h) => `${i},${j},${Math.round(h / 1.2)}`, f = [[0, 0, y]]; vus.set(cle(0, 0, y), [x, y, v]); let bas = y, haut = y; for (let t = 0; t < f.length && f.length < max; t++) { const [i, j, h] = f[t]; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + (i + a) * pas, V = v + (j + b) * pas, g = this.sol(X, V, h); if (g === null || g > h + .6 || g < h - 1.2) continue; const k = cle(i + a, j + b, g); if (vus.has(k)) continue; vus.set(k, [X, g, V]); bas = Math.min(bas, g); haut = Math.max(haut, g); f.push([i + a, j + b, g]); } } return {vus, bas, haut}; }
}
