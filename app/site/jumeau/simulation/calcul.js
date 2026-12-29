// Le calcul des simulations « Et si… ? » : aucun affichage ici. Le même code tourne dans la page (ouvrier.js) et sur le Mac (essais avec node).
// Le réseau (rues.bin) vient de app/scripts/jumeau_simulation.py. Un « arc » est une rue prise dans un sens : 2 × numéro + (1 si on la prend à rebours). Mètres, y vers le nord ; temps en secondes.
export const VERSION = 1;

/** Les deux hypothèses de temps de parcours. La vitesse de la BD TOPO est déjà une moyenne : « rapide » ne lui ajoute rien, « prudent » ajoute une attente à chaque carrefour. La vérité sans bouchon est supposée entre les deux. */
export const HYPOTHESES = ["rapide", "prudent"];

export async function ouvre(url) {
  const r = await fetch(url); if (!r.ok) throw new Error("rues.bin : " + r.status);
  const u = new Uint8Array(await r.arrayBuffer()); return lit(u[0] === 31 && u[1] === 139 ? await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer() : u.buffer);
}

export function lit(buf) {
  const n = new DataView(buf).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))), T = {"<i4": Int32Array, "<i2": Int16Array, "<u2": Uint16Array, u1: Uint8Array}, C = {}; let o = 4 + n;
  for (const [k, t, m] of h.cols) { C[k] = new T[t](buf, o, m); o += C[k].byteLength; o += (4 - o % 4) % 4; }
  if (h.version !== 1) throw new Error("rues.bin : version inconnue");
  const deb = new Int32Array(h.n + 1), X = new Float32Array(C.x.length), Y = new Float32Array(C.x.length); let x0 = 0, y0 = 0, k = 0;
  for (let e = 0; e < h.n; e++) { x0 += C.x0[e]; y0 += C.y0[e]; let x = x0, y = y0; deb[e] = k; for (let i = 0; i < C.n[e]; i++, k++) { x += C.x[k]; y += C.y[k]; X[k] = x; Y[k] = y; } } deb[h.n] = k;
  const N = {n: h.n, m: h.noeuds, noms: h.noms, ponts: h.ponts, date: h.date, licence: h.licence, a: C.a, b: C.b, t: C.t, l: C.l, nom: C.nom, imp: C.imp, genre: C.genre, pont: C.pont, z: C.z, X, Y, deb};
  sorties(N); return N;
}

/** Les arcs qui partent de chaque carrefour, et le temps de chacun selon l'hypothèse (attente au bout comprise). */
function sorties(N) {
  const d = new Int32Array(N.m + 1), deg = new Uint8Array(N.m), vite = new Uint8Array(N.m), fort = new Uint8Array(N.m).fill(9), unique = e => N.genre[e] & 8;
  for (let e = 0; e < N.n; e++) { d[N.a[e] + 1]++; if (!unique(e)) d[N.b[e] + 1]++; for (const n of [N.a[e], N.b[e]]) { deg[n]++; if ((N.genre[e] & 23) === 3) vite[n] = 1; fort[n] = Math.min(fort[n], N.imp[e]); } }
  for (let i = 0; i < N.m; i++) d[i + 1] += d[i]; const p = d.slice(), arc = new Int32Array(d[N.m]); for (let e = 0; e < N.n; e++) { arc[p[N.a[e]]++] = 2 * e; if (!unique(e)) arc[p[N.b[e]]++] = 2 * e + 1; }
  const rapide = new Float32Array(2 * N.n), prudent = new Float32Array(2 * N.n);
  for (let c = 0; c < 2 * N.n; c++) { const e = c >> 1, n = c & 1 ? N.a[e] : N.b[e]; rapide[c] = N.t[e] / 10; prudent[c] = rapide[c] + (deg[n] > 2 ? attente(N.genre[e], N.imp[e], fort[n], vite[n]) : 0); }
  N.dep = d; N.arc = arc; N.cout = {rapide, prudent};
}
/** Attente supposée au bout d'une rue, en secondes : rien sur une voie rapide, sur une bretelle qui la rejoint ni dans un giratoire, plus longue quand on débouche sur une rue plus importante. */
function attente(genre, imp, fort, vite) { const cl = genre & 7; return cl === 1 || cl === 3 && (vite || !(genre & 16)) ? 0 : fort < imp ? 8 : imp <= 4 ? 4 : 2; }

/** Le point d'une rue le plus proche d'un lieu : {e, f (part du trajet depuis le bout a), d (distance)}. Les voies rapides et les bacs ne sont pas des adresses ; tout : les voies rapides aussi. */
export function accroche(N, x, y, tout_ = false) {
  let m = 1e18, r = null;
  for (let e = 0; e < N.n; e++) { if (!tout_ && (N.genre[e] & 7) === 3 || N.genre[e] & 32) continue; for (let i = N.deb[e]; i < N.deb[e + 1] - 1; i++) {
    const ax = N.X[i], ay = N.Y[i], ux = N.X[i + 1] - ax, uy = N.Y[i + 1] - ay, l = ux * ux + uy * uy, t = l ? Math.max(0, Math.min(1, ((x - ax) * ux + (y - ay) * uy) / l)) : 0, dx = ax + t * ux - x, dy = ay + t * uy - y, q = dx * dx + dy * dy; if (q < m) { m = q; r = {e, i, t}; } } }
  let av = 0, tout = 0; for (let i = N.deb[r.e]; i < N.deb[r.e + 1] - 1; i++) { const l = Math.hypot(N.X[i + 1] - N.X[i], N.Y[i + 1] - N.Y[i]); if (i < r.i) av += l; else if (i === r.i) av += l * r.t; tout += l; }
  return {e: r.e, f: tout ? av / tout : 0, d: Math.sqrt(m), nom: N.noms[N.nom[r.e]]};
}

/** Un scénario → les arcs fermés. ferme : [{pont: "Cheviré", sens: "deux" | "nord" | "sud"}] ; « nord » ferme le sens qui va vers le nord. Les causes se cumulent. */
export function fermetures(N, ferme) {
  const F = new Uint8Array(2 * N.n);
  for (const f of ferme) { const k = N.ponts.findIndex(p => p.nom === f.pont) + 1; if (!k) throw new Error("pont inconnu : " + f.pont);
    for (let e = 0; e < N.n; e++) if (N.pont[e] === k) { const nord = N.Y[N.deb[e + 1] - 1] > N.Y[N.deb[e]]; for (const c of [0, 1]) if (f.sens === "deux" || (f.sens === "nord") === (nord === !c)) F[2 * e + c] = 1; } }
  return F;
}

/** Le temps le plus court d'un lieu à tous les carrefours. Rend {t (secondes, Infinity si on n'y va pas), par (arc d'arrivée), de}. */
export function depuis(N, de, cout, F) {
  const t = new Float64Array(N.m).fill(Infinity), par = new Int32Array(N.m).fill(-1), tas = new Int32Array(4 * N.n + 8), val = new Float64Array(4 * N.n + 8), {dep, arc} = N; let n = 0;
  const pousse = (v, x) => { let i = n++; while (i) { const p = i - 1 >> 1; if (val[p] <= v) break; val[i] = val[p]; tas[i] = tas[p]; i = p; } val[i] = v; tas[i] = x; };
  const tire = () => { const v = val[--n], x = tas[n]; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && val[c + 1] < val[c]) c++; if (val[c] >= v) break; val[i] = val[c]; tas[i] = tas[c]; i = c; } val[i] = v; tas[i] = x; };
  const part = (c, r) => { if (F?.[c]) return; const m = c & 1 ? N.a[c >> 1] : N.b[c >> 1], v = cout[c] * r; if (v < t[m]) { t[m] = v; par[m] = -2 - c; pousse(v, m); } };
  part(2 * de.e, 1 - de.f); if (!(N.genre[de.e] & 8)) part(2 * de.e + 1, de.f);
  while (n) { const v = val[0], x = tas[0]; tire(); if (v > t[x]) continue; for (let i = dep[x]; i < dep[x + 1]; i++) { const c = arc[i]; if (F && F[c]) continue; const e = c >> 1, m = c & 1 ? N.a[e] : N.b[e], w = v + cout[c]; if (w < t[m]) { t[m] = w; par[m] = c; pousse(w, m); } } }
  return {t, par, de, cout, F};
}

/** Le trajet d'un calcul « depuis » jusqu'à un lieu : temps, longueur, arcs dans l'ordre, passages de la Loire. */
export function trajet(N, R, vers) {
  const e = vers.e, unique = N.genre[e] & 8, A = R.t[N.a[e]] + (R.F?.[2 * e] ? Infinity : R.cout[2 * e] * vers.f), B = unique ? Infinity : R.t[N.b[e]] + (R.F?.[2 * e + 1] ? Infinity : R.cout[2 * e + 1] * (1 - vers.f)), t = Math.min(A, B); if (!isFinite(t)) return null;
  if (R.de.e === e) { const av = vers.f >= R.de.f, c = 2 * e + (av ? 0 : 1); if ((av || !unique) && !R.F?.[c]) { const q = R.cout[c] * Math.abs(vers.f - R.de.f); if (q <= t) return {t: q, l: N.l[e] * Math.abs(vers.f - R.de.f), arcs: [c], ponts: []}; } }
  const arcs = [2 * e + (A <= B ? 0 : 1)]; let l = N.l[e] * (A <= B ? vers.f : 1 - vers.f), x = A <= B ? N.a[e] : N.b[e];
  for (;;) { const c = R.par[x]; if (c < -1) { const d = -2 - c; arcs.push(d); l += N.l[d >> 1] * (d & 1 ? R.de.f : 1 - R.de.f); break; } arcs.push(c); l += N.l[c >> 1]; x = c & 1 ? N.b[c >> 1] : N.a[c >> 1]; }
  arcs.reverse(); const ponts = []; for (const c of arcs) { const p = N.pont[c >> 1]; if (p) { const q = N.ponts[p - 1].nom; if (!ponts.includes(q)) ponts.push(q); } } return {t, l, arcs, ponts};
}

/** Secondes de plus à chaque carrefour quand le scénario s'applique (Infinity : plus d'accès). */
export function ecart(sans, avec) { const d = new Float32Array(sans.t.length); for (let i = 0; i < d.length; i++) d[i] = isFinite(sans.t[i]) ? avec.t[i] - sans.t[i] : 0; return d; }
