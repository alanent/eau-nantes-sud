// Lit les fichiers rangés par serre.py : mêmes sommets, mêmes triangles, mêmes images qu'avant, en deux à trois fois moins d'octets.
/** Les colonnes d'un fichier : entiers en écarts, repliés, octet par octet, avec renvois aux dernières valeurs vues. */
function ouvre(b) {
  const t = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, t))), u = new Uint8Array(b); let o = 4 + t, k = 0;
  const col = () => { const [n, w, m, nn] = h.c[k++], r = m & 4 ? u.subarray(o, o += n) : null, v = new Int32Array(nn); let p = 0; for (let q = 0; q < w; q++) for (let i = 0; i < nn; i++) v[i] |= u[o++] << 8 * q;
    if (m & 2) for (let i = 0; i < nn; i++) v[i] = v[i] >>> 1 ^ -(v[i] & 1); if (m & 1) for (let i = 0; i < nn; i++) v[i] = p += v[i]; return r ? renvois(r, v, n, 64) : v; };
  const groupe = c => { const [n, , t] = h.c[k++], l = []; let q = null; if (t) { const r = col(), id = new Int32Array(h.c[k][0]).map((_, i) => i); q = renvois(r, id, n, 250); } for (let i = 0; i < c; i++) { const a = col(); l.push(q ? q.map(j => a[j]) : a); } return l; };
  return {h, col, groupe, octets: n => u.subarray(o, o += n)};
}
function renvois(r, v, n, lim) { const L = new Int32Array(lim + 1), s = new Int32Array(n); let j = 0; for (let i = 0; i < n; i++) { const k = r[i], x = k ? L[k - 1] : v[j++]; L.copyWithin(1, 0, k ? k - 1 : lim); L[0] = x; s[i] = x; } return s; }
/** Refait les triangles de proche en proche (parcours() de serre.py). Rend les triangles, et pour chaque sommet neuf les deux bouts a, b de l'arête d'où il vient. */
function parcours(sym, loin, morceaux) {
  let nt = 0; for (const s of sym) if (s) nt++; const m = 3 * nt, T = new Int32Array(m), par = new Int32Array(nt), va = new Int32Array(m), vb = new Int32Array(m), sort = new Int32Array(m), entre = new Int32Array(m), tete = new Int32Array(m).fill(-1), suiv = new Int32Array(m), Q = []; let n = 0, t = 0, l = 0, fond = 0, mo = 0;
  const emis = (u, v) => { for (let e = tete[u]; e >= fond; e = suiv[e]) if (T[e - e % 3 + (e + 1) % 3] === v) return true; return false; };
  const pose = (a, b, c, p) => { const e = 3 * t; T[e] = a; T[e + 1] = b; T[e + 2] = c; par[t] = p; for (let i = 0; i < 3; i++) { const u = T[e + i]; suiv[e + i] = tete[u]; tete[u] = e + i; } for (let i = 0; i < 3; i++) { const u = T[e + i], v = T[e + (i + 1) % 3]; if (!emis(v, u)) { sort[u] = v; entre[v] = u; Q.push(e + i); } } t++; };
  for (let i = 0; i < sym.length;) {
    if (sym[i] !== 5) throw new Error("départ attendu"); i++; while (mo < morceaux.length && 3 * t >= morceaux[mo].a) fond = morceaux[mo++].a; const p = [0, 0, 0];      // les arêtes d'un autre morceau ne comptent pas
     for (let q = 0; q < 3; q++) { const d = loin[l++]; if (d) p[q] = n - d; else { va[n] = vb[n] = q ? p[q - 1] : Math.max(n - 1, 0); p[q] = n++; } } pose(p[0], p[1], p[2], -1);
    while (Q.length) { const e = Q.pop(), k = e - e % 3, a = T[e], b = T[k + (e + 1) % 3]; if (emis(b, a)) continue; const s = sym[i++]; if (!s) continue; let d; if (s === 1) { va[n] = a; vb[n] = b; d = n++; } else d = s === 2 ? sort[b] : s === 3 ? entre[a] : n - loin[l++]; pose(b, a, d, k / 3); }
  }
  return {T, par, va, vb, n};
}
function positions(S, {va, vb, n}) { // x, y, z entiers
  const e = S.col(), X = S.col(), Y = S.col(), Z = S.col(), p = new Int32Array(3 * n); let j = 0, k = 0;
  for (let i = 0; i < n; i++) { const a = 3 * va[i], b = 3 * vb[i], ex = e[i] % 3, ez = e[i] / 3 | 0, o = 3 * i; if (ex) { const q = ex === 1 ? a : b; p[o] = p[q]; p[o + 1] = p[q + 1]; } else { p[o] = ((i ? p[a] + p[b] >> 1 : 0) + X[j]) << 16 >> 16; p[o + 1] = ((i ? p[a + 1] + p[b + 1] >> 1 : 0) + Y[j++]) << 16 >> 16; } p[o + 2] = ez ? p[(ez === 1 ? a : b) + 2] : ((i ? p[a + 2] + p[b + 2] >> 1 : 0) + Z[k++]) << 16 >> 16; }
  return p;
}
const r8 = v => v > 127 ? 127 : v < -127 ? -127 : v;
/** Un maillage : {P, uv, num, N, J, ix, morceaux, plat}, tel que le rendait maillage() de carres.js. */
export function maillage(b) {
  const S = ouvre(b), {h} = S, {pas, pasz} = h; let n = h.n, P, uv, num, N, J, ix;
  const place = (p, m) => { P = new Float32Array(3 * m); for (let i = 0; i < 3 * m; i += 3) { P[i] = p[i] * pas; P[i + 1] = p[i + 2] * pasz; P[i + 2] = p[i + 1] * -pas; } };
  if (h.g === "murs") {
    const [x, y] = S.groupe(2), z = S.col(), u = S.col(), v = S.col(), nu = S.col(), [a, c, d] = S.groupe(3), jo = S.col(), id = S.col(), p = new Int32Array(3 * n); uv = new Uint16Array(2 * n); N = new Int8Array(4 * n); ix = new Uint32Array(id.length);
    for (let i = 0; i < n; i++) { p[3 * i] = x[i]; p[3 * i + 1] = y[i]; p[3 * i + 2] = z[i]; uv[2 * i] = u[i]; uv[2 * i + 1] = v[i]; N[4 * i] = a[i]; N[4 * i + 1] = d[i]; N[4 * i + 2] = -c[i]; } place(p, n); num = Uint16Array.from(nu); J = Uint8Array.from(jo); for (let i = 0, vus = 0; i < ix.length; i++) { ix[i] = vus - id[i]; if (!id[i]) vus++; }
  } else {
    const sym = S.col(), Q = parcours(sym, S.col(), h.morceaux), p = positions(S, Q), {T, par} = Q, nt = par.length;
    if (h.g === "bati") {
      const lie = S.col(), nu = S.col(), [cu, cv] = S.groupe(2), m = h.ns, q = new Int32Array(3 * m); ix = new Uint32Array(3 * nt); uv = new Uint16Array(2 * m); num = new Uint16Array(m); let k = 0, f = -1, l = 0; const de = new Int32Array(nt);
      for (let t = 0; t < nt; t++) { const e = 3 * t; let g = 0; if (par[t] >= 0 && lie[l++]) { const o = 3 * par[t]; de[t] = de[par[t]]; for (let i = 0; i < 2; i++) for (let j = 0; j < 3; j++) if (T[o + j] === T[e + i]) ix[e + i] = ix[o + j]; g = 2; } else de[t] = ++f; for (; g < 3; g++) { const v = 3 * T[e + g]; q[3 * k] = p[v]; q[3 * k + 1] = p[v + 1]; q[3 * k + 2] = p[v + 2]; uv[2 * k] = cu[de[t]]; uv[2 * k + 1] = cv[de[t]]; num[k] = nu[de[t]]; ix[e + g] = k++; } }
      n = m; place(q, n); N = new Int8Array(4 * n);
    } else {
      const q = h.pn, [dx, dy, dz] = [0, 0, 0].map(() => S.col()), [du, dv] = h.b ? [] : [S.col(), S.col()], F = new Float64Array(3 * n), g = v => Math.floor(Math.min(Math.max(v, 0), 1) * 65535 + .5); ix = Uint32Array.from(T); place(p, n); N = new Int8Array(4 * n); uv = new Uint16Array(2 * n); num = new Uint16Array(n);
      for (let t = 0; t < T.length; t += 3) { const a = 3 * T[t], b = 3 * T[t + 1], c = 3 * T[t + 2], ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2], vx = p[c] - p[a], vy = p[c + 1] - p[a + 1], vz = p[c + 2] - p[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; for (const k of [a, b, c]) { F[k] += x; F[k + 1] += y; F[k + 2] += z; } }
      for (let i = 0; i < n; i++) { const x = F[3 * i] * pasz, y = F[3 * i + 1] * pasz, z = F[3 * i + 2] * pas, l = Math.sqrt(x * x + y * y + z * z) || 1; N[4 * i] = r8(Math.floor(x / l * 127 + .5) + q * dx[i]); N[4 * i + 2] = -r8(Math.floor(y / l * 127 + .5) + q * dy[i]); N[4 * i + 1] = r8(Math.floor(z / l * 127 + .5) + q * dz[i]); }
      const vu = new Uint8Array(n); for (const m of h.morceaux) { const [x0, y0, x1, y1] = h.b ? h.b[m.p] : [-250, -250, 250, 250]; for (let i = m.a; i < m.a + m.n; i++) { const k = ix[i]; if (vu[k]) continue; vu[k] = 1; uv[2 * k] = g((p[3 * k] * pas - x0) / (x1 - x0)) + (du ? du[k] : 0); uv[2 * k + 1] = g((-p[3 * k + 1] * pas - y0) / (y1 - y0)) + (dv ? dv[k] : 0); } }
    }
    J = new Uint8Array(n).fill(255);
  }
  return {n, P, uv, num, N, J, ix, morceaux: h.morceaux, plat: h.g === "bati"};
}
const TAB = {5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array}, TYPE = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"};
/** Un glb entier, refait en mémoire pour GLTFLoader. */
export function glb(b) {
  const S = ouvre(b), {j, a, im} = S.h; j.accessors = []; j.bufferViews = []; const morc = []; let o = 0; const vue = (u, s) => { const v = {buffer: 0, byteOffset: o, byteLength: u.byteLength}; if (s) v.byteStride = s; j.bufferViews.push(v); morc.push([o, u]); o += u.byteLength + 3 & ~3; return j.bufferViews.length - 1; };
  for (const [g, ct, c, no, st, e, ids, ns] of a) { const T = TAB[ct], l = c > 1 ? S.groupe(c) : [S.col()], pas = st ? st / T.BYTES_PER_ELEMENT : c; let d = 0;
    ids.forEach((id, k) => { const n = ns[k], bits = ct === 5126 && !e, t = new (bits ? Int32Array : T)(pas * n); for (let q = 0; q < c; q++) { const v = l[q]; if (e) for (let i = 0; i < n; i++) t[pas * i + q] = v[d + i] / e; else for (let i = 0; i < n; i++) t[pas * i + q] = v[d + i]; }
      if (g === "IND") for (let i = 0, h = 0; i < n; i++) { const x = h - t[i] & 65535; t[i] = x; if (x >= h) h = x + 1; }
      const A = j.accessors[id] = {bufferView: vue(t, st), componentType: ct, count: n, type: TYPE[c]}; if (no) A.normalized = true; if (g === "POSITION") { const f = bits ? new Float32Array(t.buffer) : t; A.min = [1e9, 1e9, 1e9]; A.max = [-1e9, -1e9, -1e9]; for (let i = 0; i < n; i++) for (let q = 0; q < 3; q++) { const x = f[pas * i + q]; if (x < A.min[q]) A.min[q] = x; if (x > A.max[q]) A.max[q] = x; } } d += n; }); }
  im.forEach((n, i) => { j.images[i].bufferView = vue(S.octets(n)); }); j.buffers = [{byteLength: o}];
  let t = new TextEncoder().encode(JSON.stringify(j)); const lt = t.length + 3 & ~3, r = new ArrayBuffer(28 + lt + o), u = new Uint8Array(r), D = new DataView(r); u.fill(32, 20 + t.length, 20 + lt); u.set(t, 20); [0x46546C67, 2, r.byteLength, lt, 0x4E4F534A].forEach((x, i) => D.setUint32(4 * i, x, true)); D.setUint32(20 + lt, o, true); D.setUint32(24 + lt, 0x004E4942, true);
  for (const [p, x] of morc) u.set(new Uint8Array(x.buffer, x.byteOffset, x.byteLength), 28 + lt + p); return r;
}
const SORTE = {"<i2": Int16Array, "<u2": Uint16Array, "<i4": Int32Array, "u1": Uint8Array};
/** Les fichiers de circulation/ : {h, C}, comme colonnes() de circulation.js. */
export function colonnes(b) {
  const S = ouvre(b), {h} = S, C = {}; for (const [k, t] of h.cols) C[k] = SORTE[t].from(S.col());
  if (h.moitie) { const f = C.lien, m = C.nl, n = m.length, de = new Uint32Array(n + 1), nl = new Uint8Array(n), L = new Int32Array(2 * f.length); let j = 0; for (let a = 0; a < n; a++) for (let i = 0; i < m[a]; i++) { nl[a]++; nl[a + 1 + (f[j++] >> 1)]++; } for (let a = 0; a < n; a++) de[a + 1] = de[a] + nl[a]; const p = de.slice(); j = 0;
    for (let a = 0; a < n; a++) for (let i = 0; i < m[a]; i++) { const x = f[j++], z = a + 1 + (x >> 1), q = x & 1; L[p[a]++] = 2 * z + q - 2 * a; L[p[z]++] = 2 * a + q - 2 * z; } C.lien = L; C.nl = nl; }
  return {h, C};
}
