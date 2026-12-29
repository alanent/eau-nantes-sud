// Petites fonctions partagées par tous les modules du jumeau.
export const VER = new URL(import.meta.url).search;           // le numéro de version vient de index.html, seul endroit où l'augmenter
export const $ = id => document.getElementById(id);
export const clip = (x, a, b) => Math.min(Math.max(x, a), b);
export const fmt = (x, d = 0) => x == null || !isFinite(x) ? "–" : x.toLocaleString("fr-FR", {minimumFractionDigits: d, maximumFractionDigits: d});
/** Arrondi lisible pour une estimation : deux ou trois chiffres significatifs. */
export const env = x => { if (!isFinite(x)) return "–"; const p = 10 ** Math.max(Math.floor(Math.log10(Math.max(Math.abs(x), 1))) - 2, 0); return fmt(Math.round(x / p) * p); };
export const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
/** Crée un élément : el("p", {class: "x", onclick: f}, "texte", autre élément…). Le texte n'est jamais lu comme du HTML. */
export function el(nom, at = {}, ...enf) {
  const e = document.createElement(nom);
  for (const [k, v] of Object.entries(at)) if (v == null || v === false) continue; else if (k.startsWith("on")) e[k] = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v === true ? "" : v);
  e.append(...enf.flat().filter(x => x != null && x !== false)); return e;
}
/** Vrai si une liste déroulante est dépliée sous le focus : Échap doit alors la replier, et rien d'autre. Un navigateur qui ne sait pas répondre laisse Échap à la liste. */
export const listeOuverte = e => { const l = e.closest("select"); if (!l) return false; try { return l.matches(":open"); } catch { return true; } };
/** Rend la main au navigateur sans être ralenti quand l'onglet est caché. */
export const pause = () => new Promise(r => { const c = new MessageChannel(); c.port1.onmessage = () => r(); c.port2.postMessage(0); });
export const json = (u, o) => fetch(u, o).then(r => { if (!r.ok) throw new Error(r.status + " " + u); return r.json(); });
export const octets = (u, o) => fetch(u, o).then(r => { if (!r.ok) throw new Error(r.status + " " + u); return r.arrayBuffer(); });

// ------------------------------------------------------------------ Lambert 93 <-> longitude, latitude
const N = 0.725607765053267, C = 11754255.426096, XS = 700000, YS = 12655612.049876, E = 0.0818191910428158, RAD = Math.PI / 180;
export function wgs(x, y) {
  const dx = x - XS, dy = y - YS, L = -Math.log(Math.hypot(dx, dy) / C) / N; let p = 2 * Math.atan(Math.exp(L)) - Math.PI / 2;
  for (let k = 0; k < 8; k++) { const s = E * Math.sin(p); p = 2 * Math.atan(((1 + s) / (1 - s)) ** (E / 2) * Math.exp(L)) - Math.PI / 2; }
  return [3 + Math.atan(dx / -dy) / N / RAD, p / RAD];
}
export function l93(lon, lat) {
  const s = E * Math.sin(lat * RAD), L = Math.log(Math.tan(Math.PI / 4 + lat * RAD / 2) * ((1 - s) / (1 + s)) ** (E / 2)), R = C * Math.exp(-N * L), g = N * (lon - 3) * RAD;
  return [XS + R * Math.sin(g), YS - R * Math.cos(g)];
}

// ------------------------------------------------------------------ soleil : hauteur et azimut à Nantes (radians, azimut depuis le nord)
export function soleil(date) {
  const j = (date - Date.UTC(2000, 0, 1, 12)) / 864e5, g = (357.528 + 0.9856003 * j) * RAD, l = (280.46 + 0.9856474 * j + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * RAD, o = 23.439 * RAD;
  const ra = Math.atan2(Math.cos(o) * Math.sin(l), Math.cos(l)), de = Math.asin(Math.sin(o) * Math.sin(l)), h = (280.46061837 + 360.98564736629 * j - 1.55) * RAD - ra, la = 47.22 * RAD;
  return {h: Math.asin(Math.sin(la) * Math.sin(de) + Math.cos(la) * Math.cos(de) * Math.cos(h)), az: Math.PI + Math.atan2(Math.sin(h), Math.cos(h) * Math.sin(la) - Math.tan(de) * Math.cos(la))};
}

// ------------------------------------------------------------------ matrices 4 × 4 (colonnes d'abord)
export function mul(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let v = 0; for (let k = 0; k < 4; k++) v += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = v; } return o; }
export function perspective(f, a, n, fa) { const t = 1 / Math.tan(f / 2), o = new Float32Array(16); o[0] = t / a; o[5] = t; o[10] = (fa + n) / (n - fa); o[11] = -1; o[14] = 2 * fa * n / (n - fa); return o; }
export function base(e, c, yaw) {                            // axes de la caméra : droite, haut, avant ; « yaw » sert quand on regarde à la verticale
  const f = c.map((v, i) => v - e[i]), l = Math.hypot(...f), F = f.map(v => v / l), S = [Math.cos(yaw), -Math.sin(yaw), 0];
  return {S, U: [S[1] * F[2] - S[2] * F[1], S[2] * F[0] - S[0] * F[2], S[0] * F[1] - S[1] * F[0]], F};
}
export function regard(e, {S, U, F}) { const d = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; return new Float32Array([S[0], U[0], -F[0], 0, S[1], U[1], -F[1], 0, S[2], U[2], -F[2], 0, -d(S, e), -d(U, e), d(F, e), 1]); }

/** Triangule un polygone simple [x0, y0, x1, y1…] ; rend les numéros des sommets. */
export function triangule(P) {
  const n = P.length / 2, V = [], T = []; let a = 0, g = 0; for (let i = 0; i < n; i++) { const j = (i + 1) % n; a += P[2 * i] * P[2 * j + 1] - P[2 * j] * P[2 * i + 1]; }
  for (let i = 0; i < n; i++) V.push(a > 0 ? i : n - 1 - i);
  const cr = (i, j, k) => (P[2 * j] - P[2 * i]) * (P[2 * k + 1] - P[2 * i + 1]) - (P[2 * j + 1] - P[2 * i + 1]) * (P[2 * k] - P[2 * i]);
  while (V.length > 3 && g++ < 400) { let coupe = false;
    for (let i = 0; i < V.length; i++) { const A = V[(i + V.length - 1) % V.length], B = V[i], D = V[(i + 1) % V.length]; if (cr(A, B, D) <= 0) continue; let ok = true;
      for (const q of V) if (q !== A && q !== B && q !== D && cr(A, B, q) >= 0 && cr(B, D, q) >= 0 && cr(D, A, q) >= 0) { ok = false; break; }
      if (ok) { T.push(A, B, D); V.splice(i, 1); coupe = true; break; } }
    if (!coupe) break; }
  for (let i = 1; i + 1 < V.length; i++) T.push(V[0], V[i], V[i + 1]); return T;
}
export function dansPoly(x, y, P) { let o = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const [a, b] = P[i], [c, d] = P[j]; if (b > y !== d > y && x < (c - a) * (y - b) / (d - b) + a) o = !o; } return o; }
