// L'ombre et les heures de soleil autour d'un immeuble posé : aucun affichage ici. Le même code tourne dans la page (soleil_ouvrier.js) et sur le Mac (essais avec node).
// Un relief « du dessus » (sol, toits, arbres) est un tableau de hauteurs en mètres, ligne par ligne du nord au sud, colonne par colonne d'ouest en est, au pas de « pas » mètres.
export const VERSION = 2, PAS_MIN = 15, BAS = 1.5 * Math.PI / 180, TOLERANCE = .6;      // une position du soleil tous les quarts d'heure, au-dessus de 1,5° ; 60 cm de tolérance, comme la couche « Heures de soleil »

/** Les positions du soleil d'un jour (ms, minuit UTC) : {x, z (vers le soleil, x à l'est, z au sud), t (tangente de la hauteur)}. « soleil » est celui de outils.js. */
export function positions(soleil, jour) { const l = []; for (let m = 0; m < 1440; m += PAS_MIN) { const p = position(soleil(new Date(jour + (m + PAS_MIN / 2) * 6e4))); if (p) l.push(p); } return l; }
export function position({h, az}, bas = BAS) { return h < bas ? null : {x: Math.sin(az), z: -Math.cos(az), t: Math.tan(h)}; }

/** Au soleil ou à l'ombre : 1 si rien ne dépasse le rayon qui va vers le soleil. On garde le plus haut de ce qui se dresse vers le soleil, rabaissé de la pente du rayon ; la portée double à chaque tour. */
export function eclaire(H, l, h, pas, p, sortie = new Uint8Array(l * h), F = new Float32Array(l * h), G = new Float32Array(l * h), relief = 200) {
  F.set(H); for (let k = 1; k * pas * p.t < relief && k < Math.max(l, h); k *= 2) {
    const dc = Math.round(k * p.x), dr = Math.round(k * p.z), b = k * pas * p.t; G.set(F); const r0 = Math.max(0, -dr), r1 = h - Math.max(0, dr), c0 = Math.max(0, -dc), c1 = l - Math.max(0, dc);
    for (let r = r0; r < r1; r++) { let i = r * l + c0, j = (r + dr) * l + c0 + dc; for (const n = r * l + c1; i < n; i++, j++) { const v = F[j] - b; if (v > G[i]) G[i] = v; } } const T = F; F = G; G = T; }
  for (let i = 0; i < sortie.length; i++) sortie[i] = F[i] <= H[i] + TOLERANCE ? 1 : 0; return sortie;
}

/** Heures de soleil direct de chaque case, pour une liste de positions. */
export function heures(H, l, h, pas, P) { const S = new Float32Array(l * h), e = new Uint8Array(l * h), F = new Float32Array(l * h), G = new Float32Array(l * h), R = etendue(H); for (const p of P) { eclaire(H, l, h, pas, p, e, F, G, R); for (let i = 0; i < S.length; i++) S[i] += e[i]; } for (let i = 0; i < S.length; i++) S[i] *= PAS_MIN / 60; return S; }
function etendue(H) { let a = Infinity, b = -Infinity; for (const v of H) { if (v < a) a = v; if (v > b) b = v; } return b - a; }

/** L'immeuble : {x, z (centre, dans le repère du tableau en mètres), long, large, cap (degrés, sens des aiguilles depuis le nord, du grand côté), haut}. Vrai si le point est dedans, « marge » mètres autour compris. Un bord compte, l'autre non : 15 m de large font 15 cases, pas 16. */
export function dedans(V, x, z, marge = 0) { const a = V.cap * Math.PI / 180, dx = x - V.x, dz = z - V.z, u = dx * Math.sin(a) - dz * Math.cos(a), v = dx * Math.cos(a) + dz * Math.sin(a); const L = V.long / 2 + marge, l = V.large / 2 + marge; return u + 1e-6 >= -L && u + 1e-6 < L && v + 1e-6 >= -l && v + 1e-6 < l; }
/** Le relief avec l'immeuble : l'emprise monte à « pied » + haut. */
export function pose(H, l, h, pas, V, pied) { const R = H.slice(); for (let r = 0; r < h; r++) for (let c = 0; c < l; c++) if (dedans(V, (c + .5) * pas, (r + .5) * pas)) R[r * l + c] = Math.max(R[r * l + c], pied + V.haut); return R; }
/** L'altitude du pied : la médiane du sol sous l'emprise. */
export function pied(S, l, h, pas, V) { const v = []; for (let r = 0; r < h; r++) for (let c = 0; c < l; c++) if (dedans(V, (c + .5) * pas, (r + .5) * pas)) v.push(S[r * l + c]); v.sort((a, b) => a - b); return v[v.length >> 1]; }

/** Le relevé LiDAR découpé (couches/dessus/<colonne>_<rang>.bin, écrit par app/scripts/jumeau_ombre.py), au pas de 1 m : le sol S et le dessus H d'un carré de n mètres dont le coin nord-ouest est (x0, z0), en mètres entiers. « lire(colonne, rang) » rend les octets décompressés. */
export const RELEVE = {x0: -2500, z0: -4650, x1: 4500, z1: 3350};
export async function dessus(lire, x0, z0, n) {
  const S = new Float32Array(n * n), H = new Float32Array(n * n), a = Math.floor((x0 - RELEVE.x0) / 500), b = Math.floor((x0 + n - 1 - RELEVE.x0) / 500), c = Math.floor((z0 - RELEVE.z0) / 500), d = Math.floor((z0 + n - 1 - RELEVE.z0) / 500), L = [];
  for (let i = Math.max(a, 0); i <= Math.min(b, 13); i++) for (let j = Math.max(c, 0); j <= Math.min(d, 15); j++) L.push([i, j]);
  await Promise.all(L.map(async ([i, j]) => { const q = await lire(i, j), g = new Int16Array(q, 0, 126 * 126).slice(), o = new Uint8Array(q, 2 * 126 * 126, 250000), X = RELEVE.x0 + 500 * i - x0, Z = RELEVE.z0 + 500 * j - z0; for (let r = 0; r < 126; r++) for (let k = 1; k < 126; k++) g[126 * r + k] += g[126 * r + k - 1];
    for (let r = Math.max(0, -Z); r < Math.min(500, n - Z); r++) { const v = r / 4 + .125, w = v | 0, t = v - w; for (let k = Math.max(0, -X); k < Math.min(500, n - X); k++) { const u = k / 4 + .125, m = u | 0, s = u - m, y = 126 * w + m, sol = ((g[y] * (1 - s) + g[y + 1] * s) * (1 - t) + (g[y + 126] * (1 - s) + g[y + 127] * s) * t) / 100, e = o[500 * r + k], f = (r + Z) * n + k + X; S[f] = sol; H[f] = sol + (e <= 160 ? e / 4 : e - 120); } } }));
  return {S, H}; }

/** Ce que l'immeuble change, jusqu'à « rayon » mètres de son centre, hors de son emprise : heures perdues par case, surface qui perd plus de 1 et 2 heures (m²), plus grande perte. */
export function bilan(avant, apres, l, h, pas, V, rayon = 350) { const perte = new Float32Array(l * h); let s1 = 0, s2 = 0, max = 0, n = 0; for (let r = 0; r < h; r++) for (let c = 0; c < l; c++) { const x = (c + .5) * pas, z = (r + .5) * pas, i = r * l + c; if (Math.hypot(x - V.x, z - V.z) > rayon || dedans(V, x, z, pas)) continue; n++; const d = avant[i] - apres[i]; perte[i] = d; if (d > 1) s1++; if (d > 2) s2++; if (d > max) max = d; } return {perte, plus1: s1 * pas * pas, plus2: s2 * pas * pas, max, cases: n}; }
