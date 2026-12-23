// Une pièce : une boîte vue du dedans, percée de portes et de fenêtres, avec ses plinthes, sa corniche et ses menuiseries.
// Côtés : b = façade (v = v0), h = fond (v = v1), g = gauche (x = x0), d = droite (x = x1). « s » court le long du côté, « e » s'en éloigne vers la pièce.
import {baie, lin} from "./moteur.js";

export const N = {b: [0, 0, 1], h: [0, 0, -1], g: [1, 0, 0], d: [-1, 0, 0]}, S = {b: [1, 0, 0], h: [1, 0, 0], g: [0, 0, 1], d: [0, 0, 1]}, ANGLE = {b: 0, h: Math.PI, g: -Math.PI / 2, d: Math.PI / 2};
export const pt = (p, c, s, y, e) => c === "b" ? [s, y, p.v0 + e] : c === "h" ? [s, y, p.v1 - e] : c === "g" ? [p.x0 + e, y, s] : [p.x1 - e, y, s];
export const bornes = (p, c) => c === "b" || c === "h" ? [p.x0, p.x1] : [p.v0, p.v1];
export const piece = (x0, x1, v0, v1, y0, h, o = {}) => ({x0, x1, v0, v1, y0, y1: y0 + h, ouv: [], baies: [], lampes: [], pris: [], blocs: [], ...o});
/** Boîte repérée sur un côté : s0..s1 le long du mur, y0..y1, e0..e1 depuis le mur vers la pièce. */
export function bloc(t, p, c, m, s0, s1, y0, y1, e0, e1, col, sans = "") { const a = pt(p, c, s0, y0, e0), b = pt(p, c, s1, y1, e1), q = {b: {f: "f", a: "a"}, h: {f: "a", a: "f"}, g: {f: "g", a: "d", g: "f", d: "a"}, d: {f: "d", a: "g", g: "f", d: "a"}}[c]; t.boite(m, Math.min(a[0], b[0]), y0, Math.min(a[2], b[2]), Math.abs(a[0] - b[0]), y1 - y0, Math.abs(a[2] - b[2]), col, [...sans].map(k => q[k] || k).join("")); }
const face = (t, p, c, m, s0, s1, y0, y1, e, col, pas = 0) => t.pan(m, pt(p, c, s0, y0, e), S[c].map(k => k * (s1 - s0)), [0, y1 - y0, 0], N[c], col, pas);

/** Profil le long du haut (ou du bas) des murs : [[recul e, hauteur y]…], raccordé dans les angles. */
export function profil(t, p, m, P, col, cotes = "bhgd", trous = null) {
  for (const c of cotes) { const [a, b] = bornes(p, c), J = trous ? trous(c) : [], L = []; let s = a; for (const [u, w] of J.sort((x, y) => x[0] - y[0])) { if (u > s) L.push([s, u]); s = Math.max(s, w); } if (s < b) L.push([s, b]); for (let i = L.length - 1; i >= 0; i--) { const [u, w] = L[i], X = [u]; if (w - u > .9) { if (u === a) X.push(u + .14, u + .42); const f = w === b ? [w - .42, w - .14] : [], d = X[X.length - 1], e = f[0] ?? w, n = Math.ceil((e - d) / .8); for (let k = 1; k < n; k++) X.push(d + (e - d) * k / n); X.push(...f); } X.push(w); L.splice(i, 1, ...X.slice(1).map((x, k) => [X[k], x])); }
    for (const [u, w] of L) for (let i = 0; i + 1 < P.length; i++) { const [e0, y0] = P[i], [e1, y1] = P[i + 1], k = (e, x) => x === a ? a + e : x === b ? b - e : x, A = pt(p, c, k(e0, u), y0, e0), B = pt(p, c, k(e0, w), y0, e0), C = pt(p, c, k(e1, w), y1, e1), D = pt(p, c, k(e1, u), y1, e1), n0 = [(y1 - y0), -(e1 - e0)], l = Math.hypot(...n0) || 1, n = [N[c][0] * n0[0] / l, n0[1] / l, N[c][2] * n0[0] / l].map(x => x * (P.sens || 1)); t.tri(m, [A, B, C, A, C, D], col, [n, n, n, n, n, n]); } }
}
/** Un mur percé, découpé assez fin pour porter la lumière. */
export function mur(t, p, c, m, col, y0 = p.y0, y1 = p.y1, pas = .7) {
  const [a, b] = bornes(p, c), T = p.ouv.filter(o => o.c === c && o.y0 < y1 - .01 && o.y1 > y0 + .01), X = new Set([a, b]), Y = new Set([y0, y1]); if (b - a < .02) return;
  for (const o of T) { X.add(Math.max(a, o.s0)); X.add(Math.min(b, o.s1)); Y.add(Math.max(y0, o.y0)); Y.add(Math.min(y1, o.y1)); } for (const d of [.14, .42]) { if (b - a > 1) { X.add(a + d); X.add(b - d); } if (y1 - y0 > 1) { Y.add(y0 + d); Y.add(y1 - d); } }
  const fin = (E, k) => { const L = [...E].sort((x, y) => x - y).filter((x, i, l) => !i || x - l[i - 1] > 1e-3), o = []; for (let i = 0; i + 1 < L.length; i++) { const n = Math.max(1, Math.ceil((L[i + 1] - L[i]) / k)); for (let j = 0; j < n; j++) o.push(L[i] + (L[i + 1] - L[i]) * j / n); } o.push(L[L.length - 1]); return o; }, sx = fin(X, pas), sy = fin(Y, pas), l = b - a, h = y1 - y0;
  t.grille(t.de(m), sx.map(s => (s - a) / l), sy.map(y => (y - y0) / h), pt(p, c, a, y0, 0), S[c].map(k => k * l), [0, h, 0], N[c], typeof col === "number" ? couleur(col) : col, (s, w) => { const u = a + s * l, y = y0 + w * h; return T.some(o => u > o.s0 && u < o.s1 && y > o.y0 && y < o.y1); });
}
const memo = new Map(), couleur = h => { let c = memo.get(h); if (!c) memo.set(h, c = lin(h)); return c; };
/** Sol ou plafond d'une pièce, avec des trous rectangulaires [x0, x1, v0, v1]. */
export function dalle(t, p, m, col, y, haut, trous = [], pas = .7) {
  const X = [p.x0, p.x1], V = [p.v0, p.v1]; for (const [a, b, c, d] of trous) { X.push(a, b); V.push(c, d); } for (const d of [.14, .42]) { if (p.x1 - p.x0 > 1) X.push(p.x0 + d, p.x1 - d); if (p.v1 - p.v0 > 1) V.push(p.v0 + d, p.v1 - d); }
  const fin = (E, a, b) => { const L = [...new Set(E)].filter(x => x >= a - 1e-6 && x <= b + 1e-6).sort((x, y) => x - y).filter((x, i, l) => !i || x - l[i - 1] > 1e-3), o = []; for (let i = 0; i + 1 < L.length; i++) { const n = Math.max(1, Math.ceil((L[i + 1] - L[i]) / pas)); for (let j = 0; j < n; j++) o.push(L[i] + (L[i + 1] - L[i]) * j / n); } o.push(L[L.length - 1]); return o; }, l = p.x1 - p.x0, d = p.v1 - p.v0;
  t.grille(t.de(m), fin(X, p.x0, p.x1).map(x => (x - p.x0) / l), fin(V, p.v0, p.v1).map(v => (v - p.v0) / d), [p.x0, y, p.v0], [l, 0, 0], [0, 0, d], [0, haut ? 1 : -1, 0], typeof col === "number" ? couleur(col) : col, trous.length ? (s, w) => { const x = p.x0 + s * l, v = p.v0 + w * d; return trous.some(q => x > q[0] && x < q[1] && v > q[2] && v < q[3]); } : null);
}

// ------------------------------------------------------------------ portes
/** Passage entre deux pièces : ouvre les deux murs, laisse passer la lumière et le marcheur. q : {A, a (côté), B, b, s0, s1, h, vantail} */
export function passage(M, q) {
  // le vantail s'ouvre à plat contre un mur, sinon à angle droit s'il reste la place de passer, sinon il n'y en a pas
  if (q.vantail !== null) { const w = q.s1 - q.s0, y = Math.max(q.A.y0, q.y ?? 0), va = (B, b) => { const [u0, u1] = bornes(B, b), pris = (x0, x1) => B.ouv.some(k => k.c === b && k.s1 > x0 && k.s0 < x1 && k.y1 > y && k.y0 < y + q.h), f = b === "b" || b === "h" ? B.v1 - B.v0 : B.x1 - B.x0; return q.s0 - u0 > w + .12 && !pris(q.s0 - w - .05, q.s0) || u1 - q.s1 > w + .12 && !pris(q.s1, q.s1 + w + .05) ? 2 : f > w + .85 && B.genre !== "cage" ? 1 : 0; }, i = va(q.B, q.b), j = va(q.A, q.a); if (j > i) [q.A, q.a, q.B, q.b] = [q.B, q.b, q.A, q.a]; if (!Math.max(i, j)) q.vantail = null; }
  const {A, a, B, b, s0, s1, h} = q, y = A.y0Porte ?? q.y ?? Math.max(A.y0, B.y0), o = {s0, s1, y0: y, y1: y + h, q}; q.y = y; A.ouv.push({...o, c: a}); B.ouv.push({...o, c: b}); const w = s1 - s0, m = (s0 + s1) / 2;
  A.baies.push(baie(pt(A, a, m, y + h / 2, 0), S[a].map(k => k * w / 2), [0, h / 2, 0], N[a], 1, B)); B.baies.push(baie(pt(B, b, m, y + h / 2, 0), S[b].map(k => k * w / 2), [0, h / 2, 0], N[b], 1, A));
  const P = pt(A, a, s0 + .25, 0, .32), Q = pt(B, b, s1 - .25, 0, .32); M.zone(Math.min(P[0], Q[0]), Math.min(P[2], Q[2]), Math.max(P[0], Q[0]), Math.max(P[2], Q[2]), y, q.etage);
  for (const [p, c] of [[A, a], [B, b]]) reserve(p, c, s0 - .08, s1 + .08, 1.0);
  // le vantail, ouvert contre le mur ou à angle droit, du côté B
  if (q.vantail !== null) { const [u0, u1] = bornes(B, b), gauche = s0 - u0 > w + .12, droite = u1 - s1 > w + .12, pris = (x0, x1) => B.ouv.some(k => k.c === b && k.q !== q && k.s1 > x0 && k.s0 < x1 && k.y1 > y && k.y0 < y + h); const plat = gauche && !pris(s0 - w - .05, s0) ? -1 : droite && !pris(s1, s1 + w + .05) ? 1 : 0; q.plat = plat; q.bat = plat || (s0 - u0 < u1 - s1 ? -1 : 1);
    if (plat) reserve(B, b, plat < 0 ? s0 - w - .1 : s1, plat < 0 ? s0 : s1 + w + .1, .16); else { const c = pt(B, b, q.bat < 0 ? s0 + .02 : s1 - .02, 0, w / 2); M.bloc(c[0], c[2], b === "b" || b === "h" ? .02 : w / 2, b === "b" || b === "h" ? w / 2 : .02, 0, y, y + h); reserve(B, b, q.bat < 0 ? s0 - .06 : s1 - .05, q.bat < 0 ? s0 + .05 : s1 + .06, w + .05); } }
  return q;
}
/** Bande devant un mur où aucun meuble ne se pose. */
export function reserve(p, c, s0, s1, e) { const a = pt(p, c, s0, 0, 0), b = pt(p, c, s1, 0, e); p.pris.push([Math.min(a[0], b[0]), Math.max(a[0], b[0]), Math.min(a[2], b[2]), Math.max(a[2], b[2])]); }

/** Dessine l'embrasure, le chambranle et le vantail d'un passage. style : {bois, sol: [matière, teinte], vantail: "panneaux" | "lisse" | "vitre"} */
export function dessinePassage(t, q, st) {
  const {A, a, B, b, s0, s1, y, h} = q, ep = Math.abs((a === "b" || a === "h" ? pt(A, a, 0, 0, 0)[2] - pt(B, b, 0, 0, 0)[2] : pt(A, a, 0, 0, 0)[0] - pt(B, b, 0, 0, 0)[0])); t.piece = B; const c = st.bois ?? 0xeceae4, m = st.mat || "laque";
  const j = (s, n) => t.pan(m, pt(A, a, s, y, 0), N[a].map(k => -k * ep), [0, h, 0], S[a].map(k => k * n), c); j(s0, 1); j(s1, -1); t.pan(m, pt(A, a, s0, y + h, 0), S[a].map(k => k * (s1 - s0)), N[a].map(k => -k * ep), [0, -1, 0], c); t.pan(st.sol[0], pt(A, a, s0, y + .001, 0), S[a].map(k => k * (s1 - s0)), N[a].map(k => -k * ep), [0, 1, 0], st.sol[1]);
  const l = st.cadre ?? .08; for (const [p, k] of [[A, a], [B, b]]) { t.piece = p; bloc(t, p, k, m, s0 - l, s0, y, y + h + l, 0, .018, c, "f"); bloc(t, p, k, m, s1, s1 + l, y, y + h + l, 0, .018, c, "f"); bloc(t, p, k, m, s0, s1, y + h, y + h + l, 0, .018, c, "f"); if (st.vantail === "panneaux") bloc(t, p, k, m, s0 - l - .02, s1 + l + .02, y + h + l, y + h + l + .035, 0, .04, c, "f"); }
  if (q.vantail === null) return; t.piece = B; const w = s1 - s0 - .02, s = q.bat < 0 ? s0 : s1, P = pt(B, b, s, y, q.plat ? .03 : .01), pl = q.plat ? 0 : 1; // repère du vantail : x le long du vantail depuis les gonds
  const dir = q.plat ? S[b].map(k => k * q.bat) : N[b], an = Math.atan2(dir[2], dir[0]); t.dans(P[0], y, P[2], an); vantail(t, w, h - .012, st.vantail, st.porte ?? c, m); t.fin(); void pl;
}
/** Un vantail de porte : x de 0 à l, épaisseur 4 cm centrée sur v = 0. */
export function vantail(t, l, h, genre, c, m = "laque") {
  const e = .04; if (genre === "vitre") { for (const [a, b, u, w] of [[0, l, 0, .1], [0, l, h - .08, h], [0, .08, .1, h - .08], [l - .08, l, .1, h - .08]]) t.boite("metal", a, u, -e / 2, b - a, w - u, e, c, ""); t.boite("voile", .08, .1, -.003, l - .16, h - .18, .006, 0xdfeaec, "bhgd"); }
  else { t.boite(m, 0, .006, -e / 2, l, h - .006, e, c, "b"); if (genre === "panneaux") for (const s of [1, -1]) for (const [u, w] of [[.16, .62], [.80, h - .16]]) { const x0 = .11, x1 = l - .11, v = s * e / 2, q = .022; for (const [a, b, f, g] of [[x0, x1, u, u + q], [x0, x1, w - q, w], [x0, x0 + q, u, w], [x1 - q, x1, u, w]]) t.boite(m, a, f, s > 0 ? v : v - .012, b - a, g - f, .012, c, s > 0 ? "f" : "a"); } }
  for (const s of [1, -1]) { t.coussin("metal", l - .06, 1.0, s * (e / 2 + .012), .03, .12, .012, .005, 0xb9bcc0); t.coussin("metal", l - .11, 1.045, s * (e / 2 + .04), .12, .018, .018, .008, 0xb9bcc0); }
}

// ------------------------------------------------------------------ fenêtres
/** Ajoute une fenêtre : f = {c, s0, s1, y0, y1 (altitudes), ep: épaisseur du mur, style, vue: "b" | "h" | "g" | "d" | null (verre dépoli)} */
export function fenetre(p, f) { p.ouv.push({...f, fen: true}); const w = f.s1 - f.s0, h = f.y1 - f.y0; p.baies.push(baie(pt(p, f.c, (f.s0 + f.s1) / 2, (f.y0 + f.y1) / 2, 0), S[f.c].map(k => k * w / 2), [0, h / 2, 0], N[f.c], f.force ?? (f.vue ? .82 : .5))); }
/** Dessine une fenêtre : embrasure, châssis, verre (dans « vitres », rangé par façade), rideaux et garde-corps. */
export function dessineFenetre(t, p, f, st, vitres) {
  const {c, s0, s1, y0, y1, ep} = f, w = s1 - s0, h = y1 - y0, col = st.embrasure ?? 0xf2f0ea, me = st.men ?? 0xf0eee8, r = .16, m = st.matEmb || "enduit"; t.piece = p; const e = -Math.max(.1, ep - r);
  for (const [s, n] of [[s0, 1], [s1, -1]]) t.pan(m, pt(p, c, s, y0, 0), N[c].map(k => k * e), [0, h, 0], S[c].map(k => k * n), col, .5); t.pan(m, pt(p, c, s0, y1, 0), S[c].map(k => k * w), N[c].map(k => k * e), [0, -1, 0], col, .5); t.pan(st.appui || "laque", pt(p, c, s0, y0, 0), S[c].map(k => k * w), N[c].map(k => k * e), [0, 1, 0], st.cAppui ?? 0xf2f0ea, .5);
  if (y0 > p.y0 + .3 && f.style !== "atelier") bloc(t, p, c, st.appui || "laque", s0 - .05, s1 + .05, y0 - .035, y0, 0, .05, st.cAppui ?? 0xf2f0ea, "f");
  const M = st.matMen || "laque", ba = (a, b, u, v, k = .05) => bloc(t, p, c, M, a, b, u, v, e, e + k, me, ""), q = f.style === "atelier" ? .035 : f.style === "bandeau" || f.style === "vitrine" ? .05 : .06; ba(s0, s1, y0, y0 + q); ba(s0, s1, y1 - q, y1); ba(s0, s0 + q, y0 + q, y1 - q); ba(s1 - q, s1, y0 + q, y1 - q);
  const n = f.style === "bandeau" || f.style === "vitrine" ? Math.max(1, Math.round(w / 1.3)) : f.style === "atelier" ? Math.max(2, Math.round(w / .55)) : w > .85 ? 2 : 1, g = f.style === "atelier" ? .025 : f.style === "bandeau" || f.style === "vitrine" ? .05 : .09; for (let i = 1; i < n; i++) ba(s0 + i * w / n - g / 2, s0 + i * w / n + g / 2, y0 + q, y1 - q);
  const k = f.style === "croisee" ? Math.max(2, Math.round(h / .55)) : f.style === "atelier" ? Math.max(2, Math.round(h / .5)) : f.style === "bandeau" && h > 1.9 ? 2 : 1; for (let i = 1; i < k; i++) { const y = y0 + (f.style === "bandeau" ? h * .72 : i * h / k); ba(s0 + q, s1 - q, y - .014, y + .014, f.style === "atelier" ? .03 : .035); } if (f.style === "croisee" || f.style === "simple") bloc(t, p, c, "metal", (s0 + s1) / 2 - .012, (s0 + s1) / 2 + .012, y0 + h * .42, y0 + h * .42 + .1, e + .05, e + .08, 0xb9a06a, "");
  const V = [pt(p, c, s0 + .02, y0 + .02, e + .02), S[c].map(k_ => k_ * (w - .04)), [0, h - .04, 0], N[c]]; if (f.vue) (vitres[f.vue] ||= []).push(V); else t.pan("ciel", ...V, [.62, .66, .68]);
  if (f.garde) { const G = 0x2c2c2e, y = Math.max(y0, p.y0 + .0); for (const z of [y + .12, y + 1.0]) bloc(t, p, c, "metal", s0 + .02, s1 - .02, z, z + .03, e - .10, e - .07, G, ""); for (let s = s0 + .08; s < s1 - .05; s += .11) bloc(t, p, c, "metal", s, s + .014, y + .12, y + 1.0, e - .09, e - .076, G, "bh"); }
  if (st.rideaux && f.style !== "vitrine" && f.rideau !== false) { const y = Math.min(p.y1 - .12, y1 + .14); bloc(t, p, c, "metal", s0 - .32, s1 + .32, y, y + .025, .085, .11, 0x8d7a52, ""); for (const s of [-1, 1]) { const L = Math.min(.42, .2 + w * .13), a = s < 0 ? s0 - .26 : s1 + .26 - L, [b0, b1] = bornes(p, c); if (a < b0 + .02 || a + L > b1 - .02) continue; drape(t, p, c, a, a + L, y0 < p.y0 + .7 ? p.y0 + .02 : Math.max(p.y0 + .02, y0 - .55), y, .1, st.rideaux); } }
  if (st.voilage && f.style !== "vitrine") { t.pan("voile", pt(p, c, s0 + .02, y0 + .03, e + .09), S[c].map(k_ => k_ * w * .36), [0, h - .06, 0], N[c], 0xffffff); }
}
/** Un rideau plissé. */
export function drape(t, p, c, s0, s1, y0, y1, e, col) { const n = Math.max(4, Math.round((s1 - s0) / .035)), L = []; for (let i = 0; i <= n; i++) L.push([s0 + (s1 - s0) * i / n, e + .028 * Math.sin(i * 1.9) + .01 * Math.sin(i * 3.1)]); for (let i = 0; i < n; i++) { const [a, u] = L[i], [b, w] = L[i + 1], ds = b - a, de = w - u, l = Math.hypot(ds, de), n3 = [0, 1, 2].map(k => N[c][k] * ds / l - S[c][k] * de / l), A = pt(p, c, a, y0, u), B = pt(p, c, b, y0, w); t.pan("velours", A, B.map((x, k) => x - A[k]), [0, y1 - y0, 0], n3, col, .8, [a, y0]); } }
