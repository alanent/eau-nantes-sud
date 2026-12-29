// Le calcul du feu de toiture de Saint-Donatien (15 juin 2015) : aucun affichage ici. Le même code tourne dans la page et sur le Mac (tests/simulation/incendie.mjs). Critères écrits avant : tests/simulation/incendie.json.
// Repère de l'église : u va de la façade vers le chevet, v vers le nord-ouest. Mètres, secondes depuis minuit (heure de Nantes), puissances en MW.
export const VERSION = 2, AXE = 51.813 * Math.PI / 180, O = [1989.434, 2520.154], UC = 18.55, DEMI = 5.15, BAS = 51.75, FAITE = 60.02, PENTE = 1 / Math.cos(Math.atan2(FAITE - BAS, DEMI));
export const h = (a, b = 0) => a * 3600 + b * 60;
/** Vers la maquette : x vers l'est, y vers le nord. */
export const place = (u, v) => [O[0] + u * Math.cos(AXE) - v * Math.sin(AXE), O[1] + u * Math.sin(AXE) + v * Math.cos(AXE)];
/** Les quatre bras des grands combles, depuis la croisée du transept : longueur et largeur à la distance d. */
export const BRAS = {
  nef: {long: 39.95, u: -1, v: 0, large: d => d < DEMI ? 2 * d : d < 32.95 ? 2 * DEMI : 7.9}, choeur: {long: 18.22, u: 1, v: 0, large: d => d < DEMI ? 2 * d : d < 13.05 ? 2 * DEMI : Math.min(2 * DEMI, 1.96 * Math.sqrt(Math.max(0, 5.35 ** 2 - (d - 13.05) ** 2)))},
  nord: {long: 15.1, u: 0, v: 1, large: d => d < DEMI ? 2 * d : 2 * DEMI}, sud: {long: 15.1, u: 0, v: -1, large: d => d < DEMI ? 2 * d : 2 * DEMI}};
export const NOMS = Object.keys(BRAS);
export const DEFAUT = {depart: h(10, 10), repere: h(11, 2), rhr: .4, energie: 2000, montee: 300, rendement: .4, partage: .5, secours: true, dx: 1, dt: 60, fin: h(18), lances: [[h(11, 2), 2 * 500 + 1000], [h(13, 3), 500]]};
/** Réglé APRÈS la mesure, parce que le débit supposé d'abord (2 000 L/min) n'arrêtait pas le feu : celui qui l'arrête dans la nef, à 77 % du toit (récits : 75 à 80 %). Le vrai débit n'a pas été publié. */
export const DEBIT_RETROUVE = 4000;
/** Le seul réglage sur 2015 : le chœur, le plus long des trois petits bras, est pris au bout à 11 h 02. */
export const vitesse = o => BRAS.choeur.long / ((o.repere ?? DEFAUT.repere) - o.depart);
/** MW par m² au sol, a secondes après l'inflammation : montée en t², plateau, baisse linéaire après 70 % de l'énergie. */
export function debit(a, o) { if (a <= 0) return 0; const m = o.montee, q = o.rhr, E = o.energie, p = m + (.7 * E - q * m / 3) / q, b = .6 * E / q; return a < m ? q * (a / m) ** 2 : a < p ? q : a < p + b ? q * (1 - (a - p) / b) : 0; }
/** Le feu entier, pas à pas. Rend l'état à toute heure : fronts par bras (m), puissance, part du toit touchée. */
export function feu(options = {}) {
  const o = {...DEFAUT, ...options}, v = o.v ?? vitesse(o), T = [], total = NOMS.reduce((s, k) => s + aire(k, BRAS[k].long, o.dx), 0), cases = {}, x = {}; let arret = null, max = 0;
  for (const k of NOMS) { const B = BRAS[k], n = Math.ceil(B.long / o.dx - 1e-9); cases[k] = Array.from({length: n}, (_, i) => { const a = i * o.dx, b = Math.min(B.long, a + o.dx); return {a, b, m: B.large((a + b) / 2) * (b - a), t: Infinity}; }); x[k] = 0; }
  for (let t = o.depart; t <= o.fin; t += o.dt) {
    let P = 0, devant = 0; for (const k of NOMS) for (const c of cases[k]) { if (c.a > x[k] || !(x[k] > 0 || t === o.depart)) continue; const l = c.b - c.a, q = c.m * debit(t - c.t, o); P += q * Math.min(1, (x[k] - c.a) / l); if (k === "nef") devant += q * Math.max(0, Math.min(c.b, x.nef) - Math.max(c.a, x.nef - 10)) / l; }      // une tranche entamée compte pour sa part prise : le résultat ne dépend plus de leur taille
    const eau = o.secours ? o.lances.reduce((s, [q, l]) => s + (t >= q ? l : 0), 0) / 60 * 2.6 * o.rendement : 0; max = Math.max(max, P); T.push({t, x: {...x}, P, eau, devant, part: NOMS.reduce((s, k) => s + aire(k, x[k], o.dx), 0) / total});
    for (const k of NOMS) { const r = k === "nef" && eau > 0 ? devant > 0 ? Math.max(0, 1 - eau * o.partage / devant) : 0 : 1, y = Math.min(BRAS[k].long, x[k] + v * r * o.dt); if (k === "nef" && y > x.nef) arret = t + o.dt; if (y > x[k]) for (const c of cases[k]) if (c.t === Infinity && c.a < y) c.t = t + Math.max(0, c.a - x[k]) / (v * r); x[k] = y; }
  }
  const tours = T.at(-1).part >= .995; if (tours || arret > o.fin) arret = null;      // arret : après la dernière avancée du front de la nef ; tours : le feu est allé jusqu'au bout
  return {o, v, T, total, cases, arret, tours, max, pic: T.find(e => e.P === max).t, a(t) { const i = Math.max(0, Math.min(T.length - 1, (t - o.depart) / o.dt)), a = T[Math.floor(i)], b = T[Math.ceil(i)], f = i % 1; if (t < o.depart) return {...T[0], t, P: 0, part: 0, x: {nef: 0, choeur: 0, nord: 0, sud: 0}}; return {t, P: a.P + (b.P - a.P) * f, part: a.part + (b.part - a.part) * f, eau: a.eau, x: Object.fromEntries(NOMS.map(k => [k, a.x[k] + (b.x[k] - a.x[k]) * f]))}; }};
}
/** Surface au sol d'un bras jusqu'à la distance d. */
export function aire(k, d, dx = 1) { const B = BRAS[k]; let s = 0; for (let a = 0; a < Math.min(d, B.long); a += dx) { const b = Math.min(a + dx, d, B.long); s += B.large((a + Math.min(a + dx, B.long)) / 2) * (b - a); } return s; }
/** Hauteur visible de la flamme (Heskestad), en mètres : MW et diamètre du foyer. */
export const flamme = (P, D) => Math.max(0, .235 * (P * 1000) ** .4 - 1.02 * D);
/** Montée de la fumée au-dessus du toit (Briggs, 1969), x mètres sous le vent. part : la chaleur qui part dans l'air. */
export function panache(P, vent, x, haut = 34, part = .7) { const F = 8.8 * P * part, fin = 10 * haut; return 1.6 * Math.cbrt(F) * Math.min(x, fin) ** (2 / 3) / Math.max(vent, .5); }
/** Un quart de rectangle a × b vu de son coin, à la distance d. */
const quart = (a, b, d) => { const X = Math.abs(a) / d, Y = Math.abs(b) / d, p = Math.sqrt(1 + X * X), q = Math.sqrt(1 + Y * Y); return Math.sign(a) * Math.sign(b) * (X / p * Math.atan(Y / p) + Y / q * Math.atan(X / q)) / (2 * Math.PI); };
/** Part de la vue prise par un rectangle vertical, de s0 à s1 le long de l'axe et de z0 à z1, pour un point en (s, z) à la distance d, face à lui. */
export const facteur = (s0, s1, z0, z1, s, z, d) => { d = Math.max(Math.abs(d), .5); return Math.max(0, quart(s1 - s, z1 - z, d) - quart(s0 - s, z1 - z, d) - quart(s1 - s, z0 - z, d) + quart(s0 - s, z0 - z, d)); };
/** Les flammes visibles à un moment : deux écrans verticaux, dans l'axe de la nef et dans celui du transept, du bas du toit au bout des flammes. Seules les tranches encore vives comptent. */
export function ecrans(F, t) {
  const vif = k => { let a = Infinity, b = -Infinity, q = 0, m = 0; for (const c of F.cases[k]) { const e = debit(t - c.t, F.o); if (e > .15 * F.o.rhr) { a = Math.min(a, c.a); b = Math.max(b, c.b); } q += e * c.m; m += c.m * (e > 0); } return {a, b, q, m}; }, V = Object.fromEntries(NOMS.map(k => [k, vif(k)])), D = 2 * DEMI;
  return [["nef", "choeur", 0], ["sud", "nord", 1]].map(([p, q, axe]) => { const s = []; for (const [k, g] of [[p, -1], [q, 1]]) if (V[k].b > 0) s.push(g * V[k].a, g * V[k].b); if (!s.length) return null; const m = V[p].m + V[q].m, dens = m ? (V[p].q + V[q].q) / m : 0; return {axe, s0: Math.min(...s), s1: Math.max(...s), z0: BAS, z1: FAITE + flamme(dens * D * D * Math.PI / 4, D)}; }).filter(Boolean);
}
/** Les deux écrans découpés en carreaux d'environ 3 m, une fois pour toutes les cibles : position dans la maquette, sens de la face, surface. */
export function carreaux(S) { const L = []; for (const e of S) { const n = Math.max(1, Math.ceil((e.s1 - e.s0) / 3)), m = Math.max(1, Math.ceil((e.z1 - e.z0) / 3)), a = (e.s1 - e.s0) / n, b = (e.z1 - e.z0) / m, N = e.axe ? [Math.cos(AXE), Math.sin(AXE)] : [-Math.sin(AXE), Math.cos(AXE)]; for (let i = 0; i < n; i++) { const s = e.s0 + (i + .5) * a, [x, y] = e.axe ? place(UC, s) : place(UC + s, 0); for (let j = 0; j < m; j++) L.push(x, y, e.z0 + (j + .5) * b, N[0], N[1], a * b); } } return L; }
/** Chaleur reçue (kW/m²) en un point par une surface tournée au mieux vers les flammes. E : kW/m² à la flamme. Rien ne fait écran, ni les murs ni la fumée. Plafond pour les façades sur les côtés ; dans l'axe de l'église, où l'écran est vu par la tranche, c'est environ 10 % trop bas. */
export function recu(L, x, y, z, E = 40) {
  let X = 0, Y = 0, Z = 0; for (let i = 0; i < L.length; i += 6) { const a = L[i] - x, b = L[i + 1] - y, c = L[i + 2] - z, r2 = Math.max(a * a + b * b + c * c, 4), f = Math.abs(a * L[i + 3] + b * L[i + 4]) * L[i + 5] / (Math.PI * r2 * r2); X += a * f; Y += b * f; Z += c * f; } return E * Math.sqrt(X * X + Y * Y + Z * Z);
}
