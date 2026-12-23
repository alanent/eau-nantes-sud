// Les textures des intérieurs, toutes calculées ici : aucune image à télécharger. Chacune se répète ; « m » est sa taille en mètres.
// Elles sont presque grises : la teinte vient de la couleur des sommets, donc un même parquet sert à plusieurs pièces.
import * as THREE from "three";

const hasard = g => () => { g |= 0; g = g + 0x6D2B79F5 | 0; let t = Math.imul(g ^ g >>> 15, 1 | g); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
/** Bruit lisse et répétable : n × n valeurs de 0 à 1, sx × sy mailles. */
function bruit(n, sx, sy, g) {
  const r = hasard(g), t = Float32Array.from({length: sx * sy}, r), o = new Float32Array(n * n), fx = new Float32Array(n), ix = new Int32Array(n), jx = new Int32Array(n);
  for (let x = 0; x < n; x++) { const u = x / n * sx, i = u | 0, f = u - i; ix[x] = i % sx; jx[x] = (i + 1) % sx; fx[x] = f * f * (3 - 2 * f); }
  for (let y = 0; y < n; y++) { const w = y / n * sy, j = w | 0, f = w - j, b = f * f * (3 - 2 * f), A = j % sy * sx, B = (j + 1) % sy * sx; for (let x = 0; x < n; x++) { const a = fx[x], i = ix[x], k = jx[x]; o[y * n + x] = (t[A + i] * (1 - a) + t[A + k] * a) * (1 - b) + (t[B + i] * (1 - a) + t[B + k] * a) * b; } } return o;
}
const li = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };

// Chaque recette rend [côté en pixels, taille en mètres, fonction (x, y en mètres, indice du pixel) → [r, v, b] de 0 à 1 environ]
const R = {
  uni() { const a = bruit(128, 60, 60, 1), b = bruit(128, 5, 5, 2); return [128, 2, (x, y, i) => .955 + .03 * a[i] + .03 * b[i]]; },
  enduit() { const a = bruit(256, 110, 110, 3), b = bruit(256, 14, 14, 4), c = bruit(256, 4, 4, 5); return [256, 2.5, (x, y, i) => .945 + .022 * a[i] + .018 * b[i] + .035 * c[i]]; },
  parquet() { // point de Hongrie : lames à 45°, coupées droit
    const n = 512, m = 1.6, a = bruit(n, 200, 200, 6), t = Float32Array.from({length: 4096}, hasard(7)), w = .1, L = .4; return [n, m, (x, y, i) => { const c = Math.floor(x / L), u = x - c * L, s = c % 2 ? u : L - u, q = (y + s) / w, k = Math.floor(q), f = q - k, r = t[((k % 16 + 16) % 16) * 8 + c % 4], fil = bruitFil(t, (c % 2 ? u - y : u + y) * 7 + r * 90, (y + s) * 90 + k * 13); const j = Math.min(f, 1 - f) * w, e = Math.min(u, L - u); return (.70 + .30 * r + .10 * (fil - .5) + .05 * (a[i] - .5)) * (.55 + .45 * li(.0, .003, j)) * (.6 + .4 * li(0, .003, e)); }]; },
  planches() { const n = 512, m = 2.4, a = bruit(n, 200, 200, 8), t = Float32Array.from({length: 4096}, hasard(9)), w = .15; return [n, m, (x, y, i) => { const k = Math.floor(x / w), f = x / w - k, d = t[k] * m, l = Math.floor((y + d) / 1.2), g = (y + d) / 1.2 - l, r = t[100 + k * 3 + l % 2], fil = bruitFil(t, (y + d) * 3 + r * 60, x * 80 + k * 7); return (.76 + .22 * r + .14 * (fil - .5) + .05 * (a[i] - .5)) * (.5 + .5 * li(0, .004, Math.min(f, 1 - f) * w)) * (.6 + .4 * li(0, .003, Math.min(g, 1 - g) * 1.2)); }]; },
  bois() { const t = Float32Array.from({length: 4096}, hasard(10)), b = bruit(256, 3, 12, 11); return [256, 1, (x, y, i) => .80 + .22 * bruitFil(t, y * 3, (x + .035 * b[i]) * 64, 64) * .8 + .08 * b[i]]; },
  damier() { const n = 512, a = bruit(n, 9, 9, 12), b = bruit(n, 40, 40, 13); return [n, 1, (x, y, i) => { const k = (Math.floor(x * 4) + Math.floor(y * 4)) % 2, f = Math.min((x * 4) % 1, 1 - (x * 4) % 1, (y * 4) % 1, 1 - (y * 4) % 1) / 4, v = Math.pow(1 - Math.abs(2 * a[i] - 1), 9); return ((k ? .13 + .10 * v : .88 - .13 * v) + .04 * (b[i] - .5)) * (.72 + .28 * li(.0, .003, f)); }]; },
  ciment() { // carreaux de ciment, motif à quatre feuilles
    const n = 512, a = bruit(n, 60, 60, 14); return [n, .8, (x, y, i) => { const u = (x / .2) % 1 - .5, v = (y / .2) % 1 - .5, r = Math.hypot(u, v), an = Math.atan2(v, u), q = Math.hypot(Math.abs(u) - .5, Math.abs(v) - .5), f = .5 - Math.max(Math.abs(u), Math.abs(v)), g = .9 + .16 * (a[i] - .5); let c = [.80, .76, .68]; if (r < .2 + .13 * Math.cos(4 * an)) c = [.36, .42, .48]; if (r < .085) c = [.62, .27, .20]; if (q < .24) c = [.62, .30, .22]; if (q < .15) c = [.84, .80, .72]; const j = g * (.75 + .25 * li(0, .012, f)); return c.map(k => k * j); }]; },
  carrelage() { const n = 256, a = bruit(n, 40, 40, 15), t = Float32Array.from({length: 64}, hasard(16)); return [n, 1.2, (x, y, i) => { const k = Math.floor(x / .3) + 4 * Math.floor(y / .3), u = (x / .3) % 1, v = (y / .3) % 1, f = Math.min(u, 1 - u, v, 1 - v) * .3; return (.87 + .07 * t[k] + .05 * (a[i] - .5)) * (.70 + .30 * li(.001, .004, f)); }]; },
  faience() { const n = 256, a = bruit(n, 50, 50, 17), t = Float32Array.from({length: 256}, hasard(18)); return [n, .8, (x, y, i) => { const r = Math.floor(y / .1), q = x / .2 + .5 * (r % 2), k = Math.floor(q) % 4 + 4 * r, u = q % 1, v = (y / .1) % 1, f = Math.min(Math.min(u, 1 - u) * .2, Math.min(v, 1 - v) * .1); return (.92 + .06 * t[k] + .03 * (a[i] - .5)) * (.72 + .28 * li(.001, .004, f)); }]; },
  dalles() { // pierre au sol ou marches, en grands carreaux
    const n = 512, a = bruit(n, 14, 14, 19), b = bruit(n, 120, 120, 20), t = Float32Array.from({length: 64}, hasard(21)); return [n, 2.4, (x, y, i) => { const r = Math.floor(y / .6), q = x / .6 + .5 * (r % 2), k = Math.floor(q) % 4 + 4 * r, u = q % 1, v = (y / .6) % 1, f = Math.min(u, 1 - u, v, 1 - v) * .6; return (.78 + .12 * t[k] + .12 * (a[i] - .5) + .08 * (b[i] - .5)) * (.66 + .34 * li(.001, .007, f)); }]; },
  pierre() { // mur en pierre de taille : assises de 33 cm
    const n = 512, a = bruit(n, 18, 18, 22), b = bruit(n, 150, 150, 23), t = Float32Array.from({length: 256}, hasard(24)); return [n, 2.64, (x, y, i) => { const r = Math.floor(y / .33), w = .66, q = (x + t[r] * .5) / w, k = (Math.floor(q) % 4 + 4) % 4 + 4 * r, u = ((q % 1) + 1) % 1, v = (y / .33) % 1, f = Math.min(Math.min(u, 1 - u) * w, Math.min(v, 1 - v) * .33); return (.84 + .09 * t[k + 20] + .09 * (a[i] - .5) + .07 * (b[i] - .5)) * (.80 + .20 * li(.001, .006, f)); }]; },
  tuffeau() { // la pierre blanche de la Loire : assises fines, joints clairs
    const n = 512, a = bruit(n, 9, 9, 52), b = bruit(n, 150, 150, 53), t = Float32Array.from({length: 256}, hasard(54)); return [n, 2.64, (x, y, i) => { const r = Math.floor(y / .33), w = .66, q = (x + t[r] * .5) / w, k = (Math.floor(q) % 4 + 4) % 4 + 4 * r, u = ((q % 1) + 1) % 1, v = (y / .33) % 1, f = Math.min(Math.min(u, 1 - u) * w, Math.min(v, 1 - v) * .33), g = (.945 + .035 * t[k + 20] + .04 * (a[i] - .5) + .04 * (b[i] - .5)) * (.90 + .10 * li(.001, .005, f)); return [g, g * .992, g * .975]; }]; },
  beton() { const n = 256, a = bruit(n, 5, 5, 25), b = bruit(n, 24, 24, 26), c = bruit(n, 120, 120, 27); return [n, 3, (x, y, i) => .80 + .14 * a[i] + .08 * b[i] + .06 * (c[i] - .5)]; },
  moquette() { const n = 256, a = bruit(n, 128, 128, 28), b = bruit(n, 90, 90, 29); return [n, 1, (x, y, i) => { const k = (Math.floor(x * 2) + Math.floor(y * 2)) % 2; return .70 + .28 * a[i] + .10 * b[i] + .035 * k; }]; },
  tissu() { const n = 128, a = bruit(n, 64, 64, 30), b = bruit(n, 8, 8, 31); return [n, .4, (x, y, i) => .80 + .16 * a[i] + .08 * b[i] + .05 * Math.sin(x * 2 * Math.PI / .0125) * Math.sin(y * 2 * Math.PI / .0125)]; },
  lino() { const n = 256, a = bruit(n, 120, 120, 32), b = bruit(n, 7, 7, 33); return [n, 1.5, (x, y, i) => .84 + (a[i] > .80 ? .10 : a[i] < .2 ? -.10 : 0) + .05 * b[i]]; },
  brique() { const n = 512, a = bruit(n, 140, 140, 34), b = bruit(n, 9, 9, 35), t = Float32Array.from({length: 1024}, hasard(36)); return [n, 1.76, (x, y, i) => { const r = Math.floor(y / .08), q = x / .22 + .5 * (r % 2), k = Math.floor(q) % 8 + 8 * r, u = q % 1, v = (y / .08) % 1, f = Math.min(Math.min(u, 1 - u) * .22, Math.min(v, 1 - v) * .08), j = li(.003, .008, f), c = .62 + .30 * t[k] + .14 * (a[i] - .5) + .10 * (b[i] - .5); return [c * j + .80 * (1 - j), c * (.60 + .06 * t[k + 200]) * j + .76 * (1 - j), c * .46 * j + .70 * (1 - j)]; }]; },
  tole() { const n = 128, a = bruit(n, 3, 30, 37); return [n, 1, (x, y, i) => { const u = (x * 5) % 1; return (u < .5 ? .92 : .80) * (.90 + .10 * a[i]) * (.7 + .3 * li(0, .06, Math.min(Math.abs(u - .5), u, 1 - u))); }]; },
  marbre() { const n = 256, a = bruit(n, 4, 4, 38), b = bruit(n, 11, 11, 39), c = bruit(n, 40, 40, 40); return [n, 1.5, (x, y, i) => { const v = Math.pow(1 - Math.abs(2 * (.6 * a[i] + .3 * b[i] + .1 * c[i]) - 1), 14); return [.94 - .24 * v, .93 - .23 * v, .91 - .20 * v]; }]; },
  livres() { // des dos de livres, trois hauteurs, sans aucun titre
    const n = 512, r = hasard(41), B = []; let x = 0; while (x < 1) { const w = .016 + .03 * r(), t = r(), p = [[.46, .16, .12], [.14, .24, .34], [.70, .64, .52], [.18, .30, .22], [.55, .40, .18], [.12, .12, .13], [.78, .76, .72], [.38, .22, .30]][Math.floor(r() * 8)]; B.push([x, Math.min(1, x + w), .70 + .28 * r(), p.map(v => v * (.8 + .5 * t)), r()]); x += w; } const I = new Int32Array(n); for (let i = 0, k = 0; i < n; i++) { while (i / n >= B[k][1] && k < B.length - 1) k++; I[i] = k; }
    return [n, 1, (x, y, i) => { const b = B[I[i % n]], v = 1 - (y % 1), u = (x - b[0]) / (b[1] - b[0]); if (v > b[2]) return .045; const o = .55 + .45 * Math.sin(Math.PI * Math.min(1, Math.max(0, u))), l = b[4] > .5 && (Math.abs(v - .55) < .012 || Math.abs(v - .2) < .012); return b[3].map(c => (l ? c * .4 + .35 : c) * o); }]; },
  carton() { const n = 128, a = bruit(n, 6, 60, 42); return [n, .6, (x, y, i) => (.84 + .10 * a[i]) * (Math.abs(x - .3) < .028 ? 1.13 : 1)]; },
  tapis() { const n = 256, a = bruit(n, 128, 128, 43); return [n, 1, (x, y, i) => { const g = .82 + .2 * a[i], u = Math.abs((x * 4) % 1 - .5), v = Math.abs((y * 4) % 1 - .5), k = u + v; return (k < .16 ? [.80, .74, .62] : k < .26 ? [.30, .32, .38] : k > .47 && k < .53 ? [.78, .70, .56] : [1, 1, 1]).map(c => c * g); }]; },
  velours() { const n = 128, a = bruit(n, 40, 6, 44), b = bruit(n, 100, 100, 45); return [n, .8, (x, y, i) => .74 + .26 * a[i] + .08 * b[i]]; },
};
function bruitFil(t, u, v, p = 0) { // fil du bois : lignes serrées en v, étirées en u
  const h = (i, j) => t[((i * 57 + (p ? (j % p + p) % p : j) * 131) % 4096 + 4096) % 4096], i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j; return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b; }

const faites = new Map();
/** Une texture prête, avec sa taille en mètres dans userData.m. Gardée d'une visite à l'autre : elles pèsent peu. */
export function texture(nom) {
  if (faites.has(nom)) return faites.get(nom); const [n, m, f] = R[nom](), d = new Uint8Array(4 * n * n);
  for (let y = 0, i = 0; y < n; y++) for (let x = 0; x < n; x++, i++) { const c = f((x + .5) / n * m, (y + .5) / n * m, i), o = 4 * i; if (typeof c === "number") d[o] = d[o + 1] = d[o + 2] = Math.min(255, Math.max(0, c * 255)); else for (let k = 0; k < 3; k++) d[o + k] = Math.min(255, Math.max(0, c[k] * 255)); d[o + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; t.userData.m = m; faites.set(nom, t); return t;
}
export const noms = Object.keys(R);
