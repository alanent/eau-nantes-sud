// Les plantes et la terre des trois serres du Jardin des plantes (serre_aride.js, serre_canaries.js, serre_tropicale.js).
// Des formes simples, dessinées par le calcul : elles rappellent le port d'une plante, sans prétendre à l'espèce exacte.
// Repère du Tas : x à droite, y en haut, v vers le fond ; une feuille part d'un point B, vers l'azimut a (de x vers v), avec l'élévation e.
import {mele, nappe, teinte} from "./outils.js";

const {cos, sin, PI, abs, min, max, hypot, sqrt} = Math, TAU = 2 * PI;
export const VERT = {olive: 0x7f8a45, agave: 0x7d9a86, aloe: 0x5f8a45, sombre: 0x35552f, clair: 0x8fae58, sauge: 0x9db08a, paille: 0xb08d62, tronc: 0x9a8a78};
const norme = d => { const l = hypot(...d) || 1; return d.map(x => x / l); };
/** Une couleur un peu changée, plus claire ou plus sombre. */
export const nuance = (c, r, k = .25) => { const f = 1 + (r() - .5) * 2 * k; return teinte(c).map(x => x * f); };

/** Une feuille en gouttière, de la base à la pointe. chute : ce que l'élévation perd jusqu'au bout ; plat : deux triangles par tronçon au lieu de quatre. Rend la pointe. */
export function lame(t, B, a, e, L, w, {c = VERT.aloe, c2 = c, chute = .7, n = 3, pli = .35, ventre = .3, base = .7, plat = false} = {}) {
  const q = t.de("feuille"), ca = cos(a), sa = sin(a), o = q.n, k = plat ? 2 : 3; c = teinte(c); c2 = teinte(c2); let p = B, bout = B;
  for (let i = 0; i <= n; i++) {
    const s = i / n, el = e - chute * s * s, ce = cos(el), se = sin(el), N = [-ca * se, ce, -sa * se], l = w / 2 * (s < ventre ? base + (1 - base) * s / ventre : max(.04, 1 - ((s - ventre) / (1 - ventre)) ** 1.6)), C = c.map((x, j) => x + (c2[j] - x) * s);
    for (let j = 0; j < k; j++) { const d = plat ? 2 * j - 1 : j - 1, h = plat ? 0 : abs(d) * pli * l; t.som(q, p[0] - sa * d * l + N[0] * h, p[1] + N[1] * h, p[2] + ca * d * l + N[2] * h, N[0] + sa * d * pli, N[1], N[2] - ca * d * pli, s * L, d * l, C); }
    bout = p; const m = e - chute * (s + .5 / n) ** 2, g = L / n; p = [p[0] + ca * cos(m) * g, p[1] + sin(m) * g, p[2] + sa * cos(m) * g];
  }
  for (let i = 0; i < n; i++) for (let j = 0; j < k - 1; j++) { const A = o + i * k + j; q.I.push(A, A + k + 1, A + 1, A, A + k, A + k + 1); }
  return bout;
}
/** Une rosette : n feuilles rangées en spirale, les plus basses à l'élévation e0, celles du cœur à e1. */
export function rosette(t, x, y, v, n, L, w, r, {e0 = 0, e1 = 1.35, c = VERT.aloe, c2 = c, rayon = .03, haut = .12, jeu = .2, ...o} = {}) {
  for (let i = 0; i < n; i++) { const k = i / max(1, n - 1), a = i * 2.39996 + (r() - .5) * jeu, l = L * (1 - .25 * k) * (.85 + .3 * r()); lame(t, [x + rayon * cos(a), y + haut * k, v + rayon * sin(a)], a, e0 + (e1 - e0) * k + (r() - .5) * jeu, l, w, {c: nuance(c, r, .16), c2, ...o}); }
}
/** Une petite tige à trois ou quatre pans, sans bouts. */
export function brin(t, A, B, r0, r1, c, m = "uni", k = 3) {
  const q = t.de(m), f = norme([B[0] - A[0], B[1] - A[1], B[2] - A[2]]), w = abs(f[1]) > .9 ? [1, 0, 0] : [0, 1, 0], S = norme([f[1] * w[2] - f[2] * w[1], f[2] * w[0] - f[0] * w[2], f[0] * w[1] - f[1] * w[0]]), H = [f[1] * S[2] - f[2] * S[1], f[2] * S[0] - f[0] * S[2], f[0] * S[1] - f[1] * S[0]], o = q.n; c = teinte(c);
  for (const [P, r] of [[A, r0], [B, r1]]) for (let i = 0; i < k; i++) { const a = i / k * TAU, x = cos(a), y = sin(a), N = [S[0] * x + H[0] * y, S[1] * x + H[1] * y, S[2] * x + H[2] * y]; t.som(q, P[0] + N[0] * r, P[1] + N[1] * r, P[2] + N[2] * r, ...N, a * r, P[1], c); }
  for (let i = 0; i < k; i++) { const a = o + i, b = o + (i + 1) % k; q.I.push(a, b + k, b, a, a + k, b + k); }
}
/** Un tronc ou une branche qui suit des points, du rayon r0 au rayon r1, d'un seul tenant : un anneau par point, sans fente aux coudes. */
export function tronc(t, P, r0, r1, c, k = 6, m = "uni") {
  const q = t.de(m), n = P.length - 1, o = q.n, vec = (f, w) => [f[1] * w[2] - f[2] * w[1], f[2] * w[0] - f[0] * w[2], f[0] * w[1] - f[1] * w[0]]; c = teinte(c); let S = null, y = 0;
  P.forEach((p, i) => { const A = P[max(0, i - 1)], B = P[min(n, i + 1)], f = norme([B[0] - A[0], B[1] - A[1], B[2] - A[2]]); if (S) { const g = S[0] * f[0] + S[1] * f[1] + S[2] * f[2]; S = norme(S.map((x, j) => x - f[j] * g)); } else S = norme(vec(f, abs(f[1]) > .9 ? [1, 0, 0] : [0, 1, 0])); const H = vec(f, S), R = r0 + (r1 - r0) * i / n; if (i) y += hypot(p[0] - A[0], p[1] - A[1], p[2] - A[2]);
    for (let j = 0; j < k; j++) { const a = j / k * TAU, u = cos(a), w = sin(a), N = [S[0] * u + H[0] * w, S[1] * u + H[1] * w, S[2] * u + H[2] * w]; t.som(q, p[0] + N[0] * R, p[1] + N[1] * R, p[2] + N[2] * R, ...N, a * R, y, c); } });
  for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) { const a = o + i * k + j, b = o + i * k + (j + 1) % k; q.I.push(a, b + k, b, a, a + k, b + k); }
}
/** Un rameau plat : un triangle effilé au bout d'une ramure très serrée, deux triangles avant. */
export function ruban(t, A, B, w, c, r, bout) { const q = t.de("feuille"), a = r() * TAU, d = norme([B[0] - A[0], B[1] - A[1], B[2] - A[2]]), S = norme([d[1] * sin(a) - d[2] * .3, d[2] * cos(a) - d[0] * sin(a), d[0] * .3 - d[1] * cos(a)]), N = [.45 * cos(a), .8, .45 * sin(a)], o = q.n; for (const [P, s] of bout ? [[A, -w], [A, w], [B, 0]] : [[A, -w], [A, w], [B, -.8 * w], [B, .8 * w]]) t.som(q, P[0] + S[0] * s, P[1] + S[1] * s, P[2] + S[2] * s, ...N, 0, 0, c); bout ? q.I.push(o, o + 1, o + 2) : q.I.push(o, o + 1, o + 3, o, o + 3, o + 2); }
/** Une ramure serrée : chaque branche en porte deux ou trois. fin(P, d) est appelé au bout ; plat : rayon sous lequel les rameaux deviennent plats ; bas et haut : hauteurs entre lesquelles la ramure se tient. */
export function ramure(t, P, d, L, e, niveau, r, o) {
  const B = [P[0] + d[0] * L, P[1] + d[1] * L, P[2] + d[2] * L], s = niveau / o.niveaux, C = mele(o.c2, o.c, s ** .7).map(x => x * (.7 + .6 * r())); e < o.plat ? ruban(t, P, B, e, C, r, niveau <= 0) : brin(t, P, B, e, e * .8, C, o.m); if (niveau <= 0) { o.fin?.(B, d); return; }
  const k = r() < o.trois ? 3 : 2; for (let i = 0; i < k; i++) { const g = norme([d[0] + (r() - .5) * 2 * o.ouvre, d[1] + (r() - .5) * 2 * o.ouvre + (B[1] > o.haut ? -.7 : B[1] < o.bas ? .7 : o.monte), d[2] + (r() - .5) * 2 * o.ouvre]); ramure(t, B, g, L * o.k * (.75 + .5 * r()), e * .78, niveau - 1, r, o); }
}
/** Une tige côtelée de cactus ou d'euphorbe : côtes claires, creux sombres. axe : inclinaison en x et v, par mètre. */
const CIERGE = [[0, .86], [.25, 1], [.75, 1], [.93, .86], [.985, .5], [1, .04]], BOULE = [[0, .55], [.2, .9], [.5, 1], [.78, .84], [.95, .45], [1, .05]], COURT = [[0, .9], [.8, 1], [.95, .66], [1, .04]], PETITE = [[0, .6], [.4, 1], [.8, .8], [1, .05]];
export function cierge(t, B, h, r, {cotes = 7, creux = .3, c = VERT.sombre, c2 = VERT.clair, axe = [0, 0], boule = false, profil = r < .08 ? boule ? PETITE : COURT : boule ? BOULE : CIERGE} = {}) {
  const q = t.de("uni"), m = 2 * cotes, o = q.n; c = teinte(c); c2 = teinte(c2);
  profil.forEach(([s, k], j) => { const a = profil[max(0, j - 1)], b = profil[min(profil.length - 1, j + 1)], p = -(b[1] - a[1]) * r / max(.01, (b[0] - a[0]) * h), l = hypot(1, p); for (let i = 0; i < m; i++) { const g = i / m * TAU, R = r * k * (i % 2 ? 1 - creux : 1); t.som(q, B[0] + axe[0] * s * h + R * cos(g), B[1] + s * h, B[2] + axe[1] * s * h + R * sin(g), cos(g) / l, p / l, sin(g) / l, g * r, s * h, i % 2 ? c : c2); } });
  for (let j = 0; j + 1 < profil.length; j++) for (let i = 0; i < m; i++) { const a = o + j * m + i, b = o + j * m + (i + 1) % m; q.I.push(a, b, b + m, a, b + m, a + m); }
}
/** Des épines : de fins triangles tournés vers le dehors, le long d'une tige de rayon r. */
export function epines(t, B, h, r, n, l, c, h_, axe = [0, 0]) { const q = t.de("feuille"); c = teinte(c); for (let i = 0; i < n; i++) { const a = h_() * TAU, s = h_(), e = (h_() - .35) * 1.3, k = cos(e) * (r + l), x = B[0] + axe[0] * s * h, v = B[2] + axe[1] * s * h, y = B[1] + s * h, w = min(.0035, l * .055), o = q.n, N = [cos(a) * .6, .8, sin(a) * .6]; for (const [R, Y, d] of [[r * .8, y, -w], [r * .8, y, w], [k, y + sin(e) * l, 0]]) t.som(q, x + R * cos(a) - d * sin(a), Y, v + R * sin(a) + d * cos(a), ...N, 0, 0, c); q.I.push(o, o + 2, o + 1); } }
/** Une raquette de figuier de Barbarie, plate, tournée vers l'azimut a, penchée de p. Rend un point de son bord : bord(angle). */
export function raquette(t, B, a, p, L, l, c, r) {
  const q = t.de("feuille"), N = [cos(a), 0, sin(a)], S = [-sin(a) * cos(p), sin(p), cos(a) * cos(p)], U = [sin(a) * sin(p), cos(p), -cos(a) * sin(p)], C = B.map((x, i) => x + U[i] * L / 2), P = (g, k) => C.map((x, i) => x + S[i] * sin(g) * l / 2 * k - U[i] * cos(g) * L / 2 * k), n = 9, cc = nuance(c, r, .2), cb = mele(cc, VERT.clair, .35);
  for (const f of [1, -1]) { const o = q.n; t.som(q, ...C.map((x, i) => x + N[i] * f * l * .08), ...N.map(x => x * f), 0, 0, cc); for (let i = 0; i < n; i++) { const g = i / n * TAU, b = P(g, 1); t.som(q, ...b, ...norme(N.map((x, j) => x * f + (b[j] - C[j]) / l * 1.4)), 0, 0, cb); } for (let i = 0; i < n; i++) { const b = o + 1 + i, d = o + 1 + (i + 1) % n; f > 0 ? q.I.push(o, b, d) : q.I.push(o, d, b); } }
  return g => P(PI + g, .95);
}
export function figuier(t, x, y, v, n, L, r, c = 0x4f7a4a) { const suite = [[[x, y, v], r() * PI, 0, L]]; for (let i = 0; i < n && suite.length; i++) { const [B, a, p, l] = suite.shift(), bord = raquette(t, B, a, p, l, l * .68, c, r); for (const s of [-1, 1]) { const g = s * (.25 + .5 * r()); suite.push([bord(g), a + (r() - .5) * 1.4, p + g * .8, l * (.7 + .25 * r())]); } } }
/** Un buisson de petites feuilles en losange, dans un volume rond, sur quelques tiges. */
export function buisson(t, x, y, v, R, H, n, r, {c = VERT.aloe, l = .09, w = .5, tiges = 5, ct = 0x6b5a45, vide = .45, tombe = 0} = {}) {
  const q = t.de("feuille"), E = []; for (let i = 0; i < tiges; i++) { const a = i / tiges * TAU + r(), k = R * (.3 + .5 * r()), B = [x + k * cos(a), y + H * (.6 + .4 * r()), v + k * sin(a)]; brin(t, [x, y, v], B, .012, .005, ct); E.push(B); }
  for (let i = 0; i < n; i++) { const a = r() * TAU, z = r() * 2 - 1, m = vide + (1 - vide) * r(), k = sqrt(1 - z * z) * m, S_ = E[i % (tiges || 1)], u = .3 + .72 * sqrt(r()), g = R * .4 * m, C = S_ ? [x + (S_[0] - x) * u + g * k / m * cos(a), y + (S_[1] - y) * u + g * z * .7, v + (S_[2] - v) * u + g * k / m * sin(a)] : [x + R * k * cos(a), y + H * (.52 + .48 * z * m), v + R * k * sin(a)], b = a + (r() - .5) * 1.8, e = .5 - r() - tombe, D = [cos(b) * cos(e), sin(e), sin(b) * cos(e)], S = [-sin(b), 0, cos(b)], N = [-cos(b) * sin(e), cos(e), -sin(b) * sin(e)], L = l * (.7 + .6 * r()), o = q.n, cc = nuance(c, r, .35); for (const [s, d] of [[0, 0], [.5, -1], [1, 0], [.5, 1]]) t.som(q, C[0] + D[0] * L * s + S[0] * d * L * w / 2, C[1] + D[1] * L * s, C[2] + D[2] * L * s + S[2] * d * L * w / 2, ...N, 0, 0, cc); q.I.push(o, o + 1, o + 2, o, o + 2, o + 3); }
}
/** Une boule de brins très fins (touffe sèche, tillandsia). dôme : seulement vers le haut. */
export function herisson(t, x, y, v, R, n, c, r, {dome = false, w = .006, tombe = 0} = {}) { const q = t.de("feuille"); for (let i = 0; i < n; i++) { const a = r() * TAU, z = dome ? r() ** .7 : r() * 2 - 1, k = sqrt(1 - z * z), D = [k * cos(a), z, k * sin(a)], l = R * (.65 + .35 * r()), o = q.n, cc = nuance(c, r, .3), N = norme([D[0], D[1] + .6, D[2]]); for (const [s, d] of [[.1, -1], [.1, 1], [1, 0]]) t.som(q, x + D[0] * l * s - sin(a) * d * w, y + D[1] * l * s - tombe * R * s * s, v + D[2] * l * s + cos(a) * d * w, ...N, 0, 0, cc); q.I.push(o, o + 2, o + 1); } }
/** Des feuilles mortes ou un rideau de brins qui pend d'un cercle de rayon R. */
export function jupe(t, x, y, v, R, H, n, w, c, r) { const q = t.de("feuille"); for (let i = 0; i < n; i++) { const a = i / n * TAU + r() * .4, h = H * (.55 + .45 * r()), l = w * (.6 + .8 * r()), o = q.n, cc = nuance(c, r, .35), g = (r() - .5) * .5; for (let j = 0; j <= 3; j++) { const s = j / 3, k = R * (1 + .35 * sin(s * 2.6) - .2 * s), b = a + g * s; for (const d of [-1, 1]) t.som(q, x + k * cos(b) - sin(b) * d * l * (1 - .7 * s) / 2, y - h * s, v + k * sin(b) + cos(b) * d * l * (1 - .7 * s) / 2, cos(b), .15, sin(b), 0, 0, cc); } for (let j = 0; j < 3; j++) { const A = o + 2 * j; q.I.push(A, A + 3, A + 1, A, A + 2, A + 3); } } }
/** Une palme ou une fronde de fougère : une nervure qui retombe et des folioles d'un seul triangle. */
export function palme(t, B, a, e, L, w, n, c, r, chute = 1.2) { const q = t.de("feuille"), ca = cos(a), sa = sin(a), cc = nuance(c, r, .2); let p = B; for (let i = 0; i < n; i++) { const s = i / n, el = e - chute * s * s, g = L / n, D = [ca * cos(el), sin(el), sa * cos(el)], N = [-ca * sin(el), cos(el), -sa * sin(el)], b = p.map((x, j) => x + D[j] * g), l = w * sin(PI * min(1, .15 + .85 * s) ** .8) + .01; for (const d of [-1, 1]) { const o = q.n; t.som(q, ...p, ...N, 0, 0, cc); t.som(q, ...b, ...N, 0, 0, cc); t.som(q, p[0] + D[0] * g * 1.6 - sa * d * l, p[1] + D[1] * g - l * .25, p[2] + D[2] * g * 1.6 + ca * d * l, ...N, 0, 0, cc); d > 0 ? q.I.push(o, o + 1, o + 2) : q.I.push(o, o + 2, o + 1); } p = b; } }

/** Un caillou anguleux : un dessus et une ceinture, rien dessous. */
export function caillou(t, x, y, v, R, c, r, plat = .7) { const q = t.de("uni"), o = q.n, k = 5, a0 = r() * TAU, cc = nuance(c, r, .3); t.som(q, x + (r() - .5) * R * .5, y + R * plat, v + (r() - .5) * R * .5, 0, 1, 0, 0, 0, cc); for (const [f, h, ny] of [[.72, .62, .75], [1, -.12, .1]]) for (let i = 0; i < k; i++) { const a = a0 + i / k * TAU, m = R * f * (.75 + .5 * r()); t.som(q, x + m * cos(a), y + R * plat * h * (.8 + .4 * r()), v + m * sin(a), cos(a) * (1 - ny), ny, sin(a) * (1 - ny), 0, 0, cc); } for (let i = 0; i < k; i++) { const b = (i + 1) % k; q.I.push(o, o + 1 + i, o + 1 + b, o + 1 + i, o + 1 + k + i, o + 1 + k + b, o + 1 + i, o + 1 + k + b, o + 1 + b); } }
/** Un rocher : une boule bosselée, un peu enterrée. */
export function rocher(t, x, y, v, R, c, r, plat = .65, long = 1) { const b = Array.from({length: 40}, () => .8 + .4 * r()), g = r() * 6; t.dans(x, y, v, g); nappe(t, "beton", (s, k) => { const i = Math.round(s * 7) % 7, j = Math.round(k * 4), f = b[i + 7 * j] || 1, a = -s * TAU, h = k * 1.75 - .18, m = R * (k > .99 ? .05 : f); return [m * long * cos(h) * cos(a), R * plat * sin(h) * (k > .99 ? 1.02 : f), m * cos(h) * sin(a)]; }, 7, 4, (s, k) => nuance(c, r, .12), p => [p[0], p[1] + .1, p[2]]); t.fin(); }
/** Une terre bosselée sur un rectangle ; la hauteur est donnée par h(x, v), la couleur hésite entre c et c2. */
export function terre(t, x0, x1, v0, v1, h, c, c2, r, maille = .25, m = "beton") { const nu = max(1, Math.round((x1 - x0) / maille)), nv = max(1, Math.round((v1 - v0) / maille)); nappe(t, m, (s, k) => { const x = x0 + (x1 - x0) * s, v = v0 + (v1 - v0) * k; return [x, h(x, v), v]; }, nu, nv, () => mele(c, c2, r()), [0, 1, 0]); }
/** Un pot rond et sa terre. */
export const pot = (t, x, y, v, R, H, c = 0x1d1e20, n = 9) => { t.tour("laque", x, y, v, [[R * .74, 0], [R, H]], c, n); t.tour("uni", x, y + H * .9, v, [[R * .97, 0], [0, .01]], 0x4a372b, n); };
/** Une étiquette de plante sur sa tige. */
export const etiquette = (t, x, y, v, a, c = 0xd9dcd8) => { t.dans(x, y, v, a); t.barre("metal", [0, -.05, 0], [0, .1, 0], .006, 0x9a9d9e); t.pan("feuille", [-.05, .08, -.02], [.1, 0, 0], [0, .045, .05], [0, .74, -.67], c); t.fin(); };
