// Les reports de trafic : chaque conducteur prend le chemin le plus court pour lui, jusqu'à ce que personne ne gagne à en changer (équilibre de Wardrop). Aucun affichage ici.
// Le temps d'une rue monte avec sa charge : t = t0 × (1 + a × (débit / capacité)^b). Capacités et coefficients sont supposés, par genre de rue : voir CAPACITES.
// Ce calcul dit quelles rues débordent. Il ne dit ni la longueur des files, ni l'heure du retour à la normale.
export const VERSION = 1;

/** Véhicules par heure et par voie, et la courbe du temps. Rapide : rocade et voies express ; les autres comptent leurs carrefours. Supposés, d'après les ordres de grandeur usuels. */
export const CAPACITES = {rapide: {voie: 1900, a: .4, b: 6}, bretelle: {voie: 1400, a: .5, b: 4}, 2: {voie: 1100, a: .8, b: 4}, 3: {voie: 850, a: 1, b: 4}, 4: {voie: 650, a: 1, b: 4}, 5: {voie: 400, a: 1, b: 4}, 6: {voie: 200, a: 1, b: 4}};

/** Le nombre de voies d'un sens : celui d'OpenStreetMap s'il est connu, sinon tiré de la largeur de chaussée de la BD TOPO (bande d'arrêt comprise sur les voies rapides). */
export function voies(larg, genre, osm = 0) { const cl = genre & 7, unique = genre & 8; if (osm) return Math.min(4, osm); if (genre & 16) return larg >= 6 ? 2 : 1; if (cl === 3) return larg < 5.5 ? 1 : larg < 12.5 ? 2 : 3; if (unique) return larg >= 5.5 ? 2 : 1; return larg >= 11 ? 2 : 1; }

/** Le graphe du calcul : les rues, plus les lieux hors du cadre reliés aux portes. Chaque arc de rue c = 2 × rue + sens ; les arcs ajoutés suivent. cout : attente aux carrefours comprise. */
export function graphe(N, larg, dehors, osm) {
  const A = 2 * N.n, M = N.m + dehors.xe.length, sup = [...dehors.arcs.flatMap(([i, q, t]) => [[N.m + i, q, t], [q, N.m + i, t]])], n = A + sup.length;
  const de = new Int32Array(n), vers = new Int32Array(n), t0 = new Float64Array(n), cap = new Float64Array(n), a = new Float64Array(n), b = new Uint8Array(n), ouvert = new Uint8Array(n);
  for (let e = 0; e < N.n; e++) { const g = N.genre[e], K = g & 16 ? CAPACITES.bretelle : (g & 7) === 3 ? CAPACITES.rapide : CAPACITES[Math.max(2, Math.min(6, N.imp[e]))];
    for (const s of [0, 1]) { const c = 2 * e + s, k = g & 32 ? 60 : K.voie * voies(larg[e], g, osm?.[c]); de[c] = s ? N.b[e] : N.a[e]; vers[c] = s ? N.a[e] : N.b[e]; t0[c] = N.cout.prudent[c]; cap[c] = k; a[c] = K.a; b[c] = K.b; ouvert[c] = s && g & 8 ? 0 : 1; } }
  sup.forEach(([x, y, t], i) => { const c = A + i; de[c] = x; vers[c] = y; t0[c] = t; cap[c] = 1e9; ouvert[c] = 1; b[c] = 1; });
  const dep = new Int32Array(M + 1); for (let c = 0; c < n; c++) if (ouvert[c]) dep[de[c] + 1]++; for (let i = 0; i < M; i++) dep[i + 1] += dep[i]; const p = dep.slice(), arc = new Int32Array(dep[M]); for (let c = 0; c < n; c++) if (ouvert[c]) arc[p[de[c]]++] = c;
  return {n, m: M, rues: A, de, vers, t0, cap, a, b, dep, arc};
}

export function temps(G, q, t = new Float64Array(G.n)) { for (let c = 0; c < G.n; c++) { const r = q[c] / G.cap[c]; let p = r * r; if (G.b[c] === 4) p *= p; else if (G.b[c] === 6) p *= p * p; t[c] = G.b[c] === 1 ? G.t0[c] : G.t0[c] * (1 + G.a[c] * p); } return t; }

/** Outil de calcul réutilisé d'un départ à l'autre. charge() pose les trajets d'un départ sur leurs plus courts chemins : ajoute à q, rend {tt (véhicules × secondes), perdu (véhicules sans chemin)}. */
export function outil(G) {
  const T = new Float64Array(G.m), par = new Int32Array(G.m), ordre = new Int32Array(G.m), v = new Float64Array(G.m), tas = new Int32Array(G.arc.length + 8), val = new Float64Array(G.arc.length + 8), {dep, arc, vers, de} = G;
  return {charge(o, D, W, t, F, q) {
    T.fill(Infinity); par.fill(-1); let n = 0, k = 0, reste = D.length, tt = 0, perdu = 0; const vise = new Set(D); reste = vise.size;
    const pousse = (x, w) => { let i = n++; while (i) { const p = i - 1 >> 1; if (val[p] <= w) break; val[i] = val[p]; tas[i] = tas[p]; i = p; } val[i] = w; tas[i] = x; };
    T[o] = 0; pousse(o, 0);
    while (n && reste) { const w = val[0], x = tas[0], y = val[--n], z = tas[n]; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && val[c + 1] < val[c]) c++; if (val[c] >= y) break; val[i] = val[c]; tas[i] = tas[c]; i = c; } val[i] = y; tas[i] = z;
      if (w > T[x]) continue; ordre[k++] = x; if (vise.has(x)) reste--; for (let j = dep[x]; j < dep[x + 1]; j++) { const c = arc[j]; if (F[c]) continue; const m = vers[c], u = w + t[c]; if (u < T[m]) { T[m] = u; par[m] = c; pousse(m, u); } } }
    for (let i = 0; i < D.length; i++) if (T[D[i]] < Infinity) { v[D[i]] += W[i]; tt += W[i] * T[D[i]]; } else perdu += W[i];
    for (let i = k - 1; i > 0; i--) { const x = ordre[i], w = v[x]; if (w) { const c = par[x]; q[c] += w; v[de[c]] += w; v[x] = 0; } } v[o] = 0; return {tt, perdu}; }};
}

/** L'équilibre, par directions conjuguées (Mitradjiev et Lindberg). pose(t, F) → {q, tt, perdu} met toute la demande sur les plus courts chemins. S'arrête quand l'écart relatif passe sous « precision ». */
export async function equilibre(G, F, pose, {precision = 1e-3, tours = 60, dit} = {}) {
  let r = await pose(temps(G, new Float64Array(G.n)), F), q = Float64Array.from(r.q), s = null, ecart = 1, i = 0, dernier = 1; const t = new Float64Array(G.n), perdu = r.perdu;
  for (i = 1; i <= tours; i++) {
    temps(G, q, t); r = await pose(t, F); let tt = 0, rues = 0; for (let c = 0; c < G.n; c++) { const v = q[c] * t[c]; tt += v; if (c < G.rues) rues += v; } ecart = rues ? (tt - r.tt) / rues : 0; dit?.(i, ecart, tt); if (ecart < precision) break;
    const y = r.q; let al = 0; if (s && dernier < .9999) { let N = 0, D = 0; for (let c = 0; c < G.n; c++) { if (!q[c] && !y[c] && !s[c]) continue; const h = G.b[c] === 1 ? 0 : G.t0[c] * G.a[c] * G.b[c] * (q[c] / G.cap[c]) ** (G.b[c] - 1) / G.cap[c], a = h * (s[c] - q[c]); N += a * (y[c] - q[c]); D += a * (y[c] - s[c]); } al = D ? Math.max(0, Math.min(.99, N / D)) : 0; if (!isFinite(al)) al = 0; }
    s = s ? s.map((v, c) => al * v + (1 - al) * y[c]) : Float64Array.from(y);
    let lo = 0, hi = 1; const pente = x => { let g = 0; for (let c = 0; c < G.n; c++) { const d = s[c] - q[c]; if (d) { const u = q[c] + x * d, p = (u / G.cap[c]) ** G.b[c]; g += d * (G.b[c] === 1 ? G.t0[c] : G.t0[c] * (1 + G.a[c] * p)); } } return g; };
    if (pente(1) <= 0) lo = hi = 1; else for (let k = 0; k < 14; k++) { const m = (lo + hi) / 2; pente(m) > 0 ? hi = m : lo = m; } dernier = (lo + hi) / 2; for (let c = 0; c < G.n; c++) q[c] += dernier * (s[c] - q[c]);
  }
  return {q, t: temps(G, q), ecart, tours: Math.min(i, tours), atteint: ecart < precision, perdu};      // sans « atteint », l'écart rendu est celui d'avant le dernier pas : un peu pessimiste
}
