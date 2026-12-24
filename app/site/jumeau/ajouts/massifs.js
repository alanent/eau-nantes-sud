// Chantier « massifs » : les jardins et le végétal bas (couches/ajouts/massifs.json, écrit par app/scripts/ajouts/massifs.py).
// Sept genres : m massifs fleuris, b jardinières, j jardins potagers et familiaux, v vergers, g vignes, a arbustes isolés, k kiosques de jardin.
// Les contours et les places viennent d'OpenStreetMap, le sol du LiDAR. Les plantes, les planches de culture, les rangs de vigne et les jeunes fruitiers sont
// imaginés : ils sont tirés au sort d'après la place de l'objet, donc toujours les mêmes d'une visite à l'autre. Chaque fiche dit ce qui est mesuré et ce qui ne l'est pas.
// Un massif : [x, y, z, surface, nom, contour, morceaux ou 0, m² non dessinés (mur, marche)]. Un arbuste : [x, y, z, hauteur, source (1 mesurée ; 0, 2, 3 supposée), espèce].
const alea = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const graine = (x, y) => Math.imul(Math.round(x * 10) + 60000, 73856093) ^ Math.imul(Math.round(y * 10) + 60000, 19349663);
const OSM = "© les contributeurs d'OpenStreetMap, ODbL", LIDAR = "LiDAR HD de l'IGN";

/** Un lot de triangles rangés par teinte, dans le repère de l'objet (x est, y haut, z sud) ; chaque triangle est tourné vers la direction donnée. */
function lot(T, F) {
  const m = new Map();
  const tri = (c, a, b, d, nx, ny, nz) => { let p = m.get(c); if (!p) m.set(c, p = []); const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2];
    if ((uy * vz - uz * vy) * nx + (uz * vx - ux * vz) * ny + (ux * vy - uy * vx) * nz >= 0) p.push(a[0], a[1], a[2], b[0], b[1], b[2], d[0], d[1], d[2]); else p.push(a[0], a[1], a[2], d[0], d[1], d[2], b[0], b[1], b[2]); };
  return {tri, quad(c, a, b, d, e, nx, ny, nz) { tri(c, a, b, d, nx, ny, nz); tri(c, a, d, e, nx, ny, nz); },
    hors(c, a, b, d, o) { tri(c, a, b, d, (a[0] + b[0] + d[0]) / 3 - o[0], (a[1] + b[1] + d[1]) / 3 - o[1], (a[2] + b[2] + d[2]) / 3 - o[2]); },      // tourné à l'opposé du point o
    vide() { for (const [c, p] of m) { const g = new F.THREE.BufferGeometry(); g.setAttribute("position", new F.THREE.BufferAttribute(new Float32Array(p), 3)); g.computeVertexNormals(); T.pose(g, c); } m.clear(); }};
}
const pt = (p, dh = 0) => [p[0], p[2] + dh, -p[1]];      // d'un point [est, nord, altitude] au repère de l'objet

/** Les triangles d'une surface donnée par son contour à plat [dx, dy, dz…] ou par ses morceaux : [[a, b, c]…], chaque sommet [dx, dy, dz]. */
function triangles(F, c, M) {
  const out = [];
  for (const p of (M || [c])) { const v = []; for (let i = 0; i < p.length; i += 3) v.push(new F.THREE.Vector2(p[i], p[i + 1]));
    for (const t of F.THREE.ShapeUtils.triangulateShape(v, [])) out.push(t.map(i => [p[3 * i], p[3 * i + 1], p[3 * i + 2]])); }
  return out;
}
const nappe = (L, tris, c, dh) => { for (const [a, b, d] of tris) L.tri(c, pt(a, dh), pt(b, dh), pt(d, dh), 0, 1, 0); };

/** Une bordure basse le long d'un contour (sens direct) : la face du dehors et le dessus, large de w, haut de h au-dessus du sol. Pas de bordure sur un côté qui grimpe un mur (pente de plus de 80 %). */
function bordure(L, c, teinte, w, h) {
  const n = c.length / 3, P = i => { const k = 3 * ((i + n) % n); return [c[k], c[k + 1], c[k + 2]]; }, In = [];
  for (let i = 0; i < n; i++) { const a = P(i - 1), b = P(i), d = P(i + 1), l1 = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, l2 = Math.hypot(d[0] - b[0], d[1] - b[1]) || 1, n1 = [-(b[1] - a[1]) / l1, (b[0] - a[0]) / l1], n2 = [-(d[1] - b[1]) / l2, (d[0] - b[0]) / l2];
    let bx = n1[0] + n2[0], by = n1[1] + n2[1]; const l = Math.hypot(bx, by) || 1; bx /= l; by /= l; const k = w / Math.max(.5, bx * n1[0] + by * n1[1]); In.push([b[0] + bx * k, b[1] + by * k, b[2]]); }
  for (let i = 0; i < n; i++) { const a = P(i), b = P(i + 1), ai = In[i], bi = In[(i + 1) % n]; if (Math.abs(b[2] - a[2]) > .8 * Math.hypot(b[0] - a[0], b[1] - a[1])) continue;
    L.quad(teinte, pt(a, -.12), pt(b, -.12), pt(b, h), pt(a, h), b[1] - a[1], 0, b[0] - a[0]); L.quad(teinte, pt(a, h), pt(b, h), pt(bi, h), pt(ai, h), 0, 1, 0); }
}

/** Une touffe basse : une couronne de n pans (teinte cb) et un dessus (teinte ch), posée en (x, y) à l'altitude z. */
function touffe(L, x, y, z, r, h, cb, ch, n, rot) {
  const o = [x, z + h * .3, -y], A = [x, z + h, -y], bas = [], ep = [];
  for (let i = 0; i < n; i++) { const a = rot + i * 2 * Math.PI / n, b = a + Math.PI / n; bas.push([x + Math.cos(a) * r * .72, z - .05, -y + Math.sin(a) * r * .72]); ep.push([x + Math.cos(b) * r, z + h * .5, -y + Math.sin(b) * r]); }
  for (let i = 0; i < n; i++) { const j = (i + 1) % n; L.hors(cb, bas[i], bas[j], ep[i], o); L.hors(cb, ep[i], bas[j], ep[j], o); L.hors(ch, ep[i], ep[j], A, o); }
}
/** Un tapis de fleurs ou de couvre-sol : un coussin bas de n pans. */
function tapis(L, x, y, z, r, c, n, rot, gx, gy) {
  const A = [x, z + Math.min(.25, r * .3), -y], p = a => [x + Math.cos(a) * r, z - .02 + r * (Math.cos(a) * gx + Math.sin(a) * gy), -y - Math.sin(a) * r];      // le bord suit la pente (gx, gy) du sol
  for (let i = 0; i < n; i++) L.tri(c, p(rot + i * 2 * Math.PI / n), p(rot + (i + 1) * 2 * Math.PI / n), A, 0, 1, 0);
}
/** Une gerbe de graminée : un cône de n pans. */
function gerbe(L, x, y, z, r, h, c, n, rot) {
  const o = [x, z, -y], A = [x, z + h, -y];
  for (let i = 0; i < n; i++) { const a = rot + i * 2 * Math.PI / n, b = a + 2 * Math.PI / n; L.hors(c, [x + Math.cos(a) * r, z - .05, -y + Math.sin(a) * r], [x + Math.cos(b) * r, z - .05, -y + Math.sin(b) * r], A, o); }
}
/** Un feuillage en boule de six pans, du niveau z0 au niveau z0 + h : arbuste (posé au sol) ou tête d'un petit arbre. */
function boule(L, x, y, z0, r, h, cb, ch, rot, pied = .6) {
  const n = 6, o = [x, z0 + h * .4, -y], A = [x, z0 + h, -y], an = (k, f, dy, d) => { const a = rot + (k + d) * 2 * Math.PI / n; return [x + Math.cos(a) * r * f, z0 + h * dy, -y + Math.sin(a) * r * f]; };
  for (let i = 0; i < n; i++) { const a0 = an(i, pied, 0, 0), a1 = an(i + 1, pied, 0, 0), b0 = an(i, 1, .42, .5), b1 = an(i + 1, 1, .42, .5), c0 = an(i, .66, .8, 1), c1 = an(i + 1, .66, .8, 1);
    L.hors(cb, a0, a1, b0, o); L.hors(cb, b0, a1, b1, o); L.hors(cb, b0, b1, c0, o); L.hors(ch, c0, b1, c1, o); L.hors(ch, c0, c1, A, o); }
}
/** Distance d'un point au contour à plat c. */
function bord(c, x, y) {
  let m = 1e9; const n = c.length / 3;
  for (let i = 0; i < n; i++) { const j = (i + 1) % n, ax = c[3 * i], ay = c[3 * i + 1], ex = c[3 * j] - ax, ey = c[3 * j + 1] - ay, t = Math.max(0, Math.min(1, ((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey || 1))); m = Math.min(m, Math.hypot(x - ax - t * ex, y - ay - t * ey)); }
  return m;
}
/** Des points tirés au sort sur une surface en triangles, à proportion des aires : appelle n fois f(x, y, z, pente vers l'est, pente vers le nord). */
function seme(R, tris, n, f) {
  const cum = []; let s = 0; for (const [a, b, d] of tris) { s += Math.abs((b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1])) / 2; cum.push(s); }
  for (let k = 0; k < n && s > 0; k++) { const v = R() * s; let lo = 0, hi = cum.length - 1; while (lo < hi) { const mi = lo + hi >> 1; if (cum[mi] < v) lo = mi + 1; else hi = mi; }
    const [a, b, d] = tris[lo], ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2], det = ux * vy - vx * uy || 1e-9, lim = t => Math.max(-.5, Math.min(.5, t)); let u = R(), w = R(); if (u + w > 1) { u = 1 - u; w = 1 - w; }
    f(a[0] + u * ux + w * vx, a[1] + u * uy + w * vy, a[2] + u * uz + w * vz, lim((uz * vy - vz * uy) / det), lim((vz * ux - uz * vx) / det)); }
}

export function dessine(T, d, F) {
  const {B, Y, ton, BOIS, PIERRE} = F, L = lot(T, F), [PL, PW] = d.pl || [4.5, 1.5];
  const VERTS = [ton(62, 92, 48), ton(78, 104, 56), ton(52, 82, 52), ton(96, 112, 62), ton(70, 96, 74), ton(104, 118, 84)];
  const FLEURS = [ton(226, 222, 206), ton(214, 188, 96), ton(196, 128, 142), ton(142, 116, 170), ton(120, 124, 160), ton(160, 86, 80), ton(198, 140, 86), ton(214, 170, 180)];
  const PAILLE = ton(158, 150, 96), TERRE = ton(74, 58, 44), LABOUR = ton(98, 78, 58), PAILLIS = ton(150, 128, 88), REBORD = ton(142, 138, 128), HERBE = ton(104, 112, 66), ZINC = ton(118, 124, 126);
  const BACS = [ton(122, 96, 68), ton(150, 148, 142), ton(64, 66, 68), ton(60, 84, 62)];      // bois, béton, métal sombre, vert des caisses de jardin

  // massifs fleuris : la bordure, la terre, puis des touffes semées dans le contour
  for (const q of d.m) { const [x, y, z, A, , c, M] = q, R = alea(graine(x, y)), tris = triangles(F, c, M); T.debut(["m", q], x, z, -y, 0);
    bordure(L, c, REBORD, Math.min(.1, Math.sqrt(A) * .08), .15); nappe(L, tris, TERRE, .11);
    const petit = A < 1.5, rb = petit ? .24 * Math.sqrt(A) : A < 8 ? .3 : A < 40 ? .5 : A < 150 ? .7 : .9, v1 = VERTS[R() * 6 | 0], v2 = VERTS[R() * 6 | 0], f1 = FLEURS[R() * 8 | 0], f2 = FLEURS[R() * 8 | 0];
    seme(R, tris, petit ? 3 : Math.max(1, Math.min(200, Math.round(.5 * A / (Math.PI * rb * rb)))), (px, py, pz, gx, gy) => { if (petit) { px *= .45; py *= .45; }      // un petit carré : les plantes se serrent au milieu
      const k = R(), g = R() < .6 ? v1 : v2, fl = R() < .7 ? f1 : f2, rot = R() * 6.3, hh = .9 + .9 * R(), lim = bord(c, px, py) + .04; let r = Math.min(rb * (.7 + .6 * R()), lim); if (r < .09) return;      // rien ne déborde du contour
      if (k < .45 && !petit) tapis(L, px, py, pz + .1, Math.min(r * 1.5, lim), R() < .55 ? fl : g === v1 ? v2 : v1, 5, rot, gx, gy);
      else if (k < .7) touffe(L, px, py, pz + .1, r, r * hh, g, fl, r < .3 ? 4 : 5, rot); else if (k < .9) touffe(L, px, py, pz + .1, r, r * hh, g, g === v1 ? v2 : v1, r < .3 ? 4 : 5, rot); else gerbe(L, px, py, pz + .1, r * .7, r * (1.3 + .5 * hh), PAILLE, 5, rot); });
    L.vide(); T.fin(); }

  // jardinières et bacs : un bac type (le même pour les voisins à 80 m près), sa terre, un arbuste et des fleurs
  for (const q of d.b) { const [x, y, z, cap, lo, la] = q, R = alea(graine(x, y)), Q = alea(graine(Math.round(x / 80) * 80, Math.round(y / 80) * 80)), c = BACS[Q() * 4 | 0], h = .55 + .2 * Q(), v = VERTS[R() * 6 | 0]; T.debut(["b", q], x, z, -y, cap);
    T.pose(B(lo, h, la), c, 0, h / 2 - .02); T.pose(B(lo - .1, .04, la - .1), TERRE, 0, h); const n = Math.max(1, Math.round(lo / 1.2));
    for (let i = 0; i < n; i++) { const px = (i - (n - 1) / 2) * (lo / n), r = Math.min(.42, la * .42) * (.85 + .3 * R()); boule(L, px, 0, h, r, r * (1.6 + .8 * R()), v, VERTS[R() * 6 | 0], R() * 6.3, .5); touffe(L, px + (R() - .5) * lo / n * .6, (R() < .5 ? -1 : 1) * la * .3, h, .14, .2, v, FLEURS[R() * 8 | 0], 4, R() * 6.3); }
    L.vide(); T.fin(); }

  // jardins potagers et familiaux : des planches de culture en rangs (supposées), chacune penchée comme le sol
  for (const q of d.j) { const [x, y, z, , , a, P] = q, R = alea(graine(x, y)), u = [Math.cos(a), Math.sin(a)], v = [-u[1], u[0]]; T.debut(["j", q], x, z, -y, 0);
    for (let i = 0; i < P.length; i += 4) { const cx = P[i], cy = P[i + 1], za = P[i + 2], zb = P[i + 3], k = R(), sol = k < .12 ? PAILLIS : LABOUR;
      const p = (s, t, dh) => [cx + s * u[0] + t * v[0], za + (zb - za) * (s / PL + .5) + dh, -(cy + s * u[1] + t * v[1])], e = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([s, t]) => [s * PL / 2, t * PW / 2]);
      L.quad(sol, p(...e[0], .13), p(...e[1], .13), p(...e[2], .13), p(...e[3], .13), 0, 1, 0);
      for (let j = 0; j < 4; j++) { const m = e[j], n = e[(j + 1) % 4], nx = (m[0] + n[0]) * u[0] + (m[1] + n[1]) * v[0], ny = (m[0] + n[0]) * u[1] + (m[1] + n[1]) * v[1]; L.quad(sol, p(...m, -.25), p(...n, -.25), p(...n, .13), p(...m, .13), nx, 0, -ny); }
      const nr = k < .3 ? 0 : k < .75 ? 2 : 3;      // planche nue ou paillée, deux rangs, trois rangs
      for (let j = 0; j < nr; j++) { const t = (j - (nr - 1) / 2) * PW / (nr + .4), w = PW / (nr + .4) * .32, h = .22 + .4 * R(), s0 = -PL / 2 + .25 + .5 * R(), s1 = PL / 2 - .25 - .5 * R(), g = VERTS[R() * 6 | 0], o = p(0, t, 0);
        L.quad(g, p(s0, t - w, .13), p(s1, t - w, .13), p(s1, t, .13 + h), p(s0, t, .13 + h), -v[0], .5, v[1]); L.quad(g, p(s0, t + w, .13), p(s1, t + w, .13), p(s1, t, .13 + h), p(s0, t, .13 + h), v[0], .5, -v[1]);
        L.hors(g, p(s0, t - w, .13), p(s0, t + w, .13), p(s0, t, .13 + h), o); L.hors(g, p(s1, t - w, .13), p(s1, t + w, .13), p(s1, t, .13 + h), o); } }
    L.vide(); T.fin(); }

  // vergers : le sol du contour (s'il est petit) et, dans les vides, de jeunes fruitiers supposés (les arbres vus au LiDAR sont dessinés avec les autres arbres)
  for (const q of d.v) { const [x, y, z, A, , c, M, fr, , fin] = q, R = alea(graine(x, y)); T.debut(["v", q], x, z, -y, 0); if (A < 60 || !fr.length) nappe(L, triangles(F, c, M), HERBE, .05);      // un grand verger garde le sol de la maquette
    for (let i = 0; i < fr.length; i += 3) { const h = (fin ? 1.5 : 2.3) + .6 * R(), r = (fin ? .5 : .85) + .25 * R(), t = h * .36, g = VERTS[R() * 4 | 0]; T.pose(Y(.05, t + .1, 5, .035), BOIS, fr[i], fr[i + 2] + t / 2, -fr[i + 1]); boule(L, fr[i], fr[i + 1], fr[i + 2] + t, r, h - t, g, VERTS[R() * 4 | 0], R() * 6.3, .45); }
    L.vide(); T.fin(); }

  // vignes : la terre du contour et des rangs palissés (supposés) entre deux piquets
  for (const q of d.g) { const [x, y, z, , , c, M, rg] = q, R = alea(graine(x, y)); T.debut(["g", q], x, z, -y, 0); nappe(L, triangles(F, c, M), LABOUR, .05);
    for (let i = 0; i < rg.length; i += 6) { const a = [rg[i], rg[i + 1], rg[i + 2]], b = [rg[i + 3], rg[i + 4], rg[i + 5]], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, n = [-(b[1] - a[1]) / l * .17, (b[0] - a[0]) / l * .17], g = VERTS[R() * 4 | 0];
      const p = (e, s, dh) => [e[0] + s * n[0], e[2] + dh, -(e[1] + s * n[1])];
      L.quad(g, p(a, -1, .45), p(b, -1, .45), p(b, -1, 1.3), p(a, -1, 1.3), -n[0], 0, n[1]); L.quad(g, p(a, 1, .45), p(b, 1, .45), p(b, 1, 1.3), p(a, 1, 1.3), n[0], 0, -n[1]); L.quad(g, p(a, -1, 1.3), p(b, -1, 1.3), p(b, 1, 1.3), p(a, 1, 1.3), 0, 1, 0);
      L.quad(g, p(a, -1, .45), p(a, 1, .45), p(a, 1, 1.3), p(a, -1, 1.3), a[0] - b[0], 0, b[1] - a[1]); L.quad(g, p(b, -1, .45), p(b, 1, .45), p(b, 1, 1.3), p(b, -1, 1.3), b[0] - a[0], 0, a[1] - b[1]);
      for (const e of [a, b]) T.pose(B(.07, 1.5, .07), BOIS, e[0], e[2] + .75, -e[1]);
      for (let k = 1, m = Math.round(l / 1.2); k < m; k++) T.pose(Y(.025, .5, 4), BOIS, a[0] + (b[0] - a[0]) * k / m, a[2] + (b[2] - a[2]) * k / m + .25, -(a[1] + (b[1] - a[1]) * k / m)); }
    L.vide(); T.fin(); }

  // arbustes isolés : une boule de feuillage à la hauteur mesurée (ou supposée : 0,5 m là où le LiDAR ne voit rien, 1,2 m ailleurs)
  for (const q of d.a) { const [x, y, z, h] = q, R = alea(graine(x, y)), g = VERTS[R() * 6 | 0]; T.debut(["a", q], x, z, -y, 0);
    boule(L, 0, 0, -.05, Math.max(h < .8 ? .3 : .45, Math.min(1.6, h * .55)), h + .05, g, VERTS[R() * 6 | 0], R() * 6.3, .6); L.vide(); T.fin(); }

  // kiosques de jardin : un socle à huit pans, huit poteaux et un toit en pavillon (forme type)
  for (const q of d.k) { const [x, y, z, r, , h] = q, s = Math.min(.8, h * .15), t = h * .62; T.debut(["k", q], x, z, -y, 0);
    T.pose(Y(r, s + .3, 8), PIERRE, 0, s / 2 - .15); for (let i = 0; i < 8; i++) { const a = (i + .5) * Math.PI / 4; T.pose(Y(.07, t - s, 5), ZINC, Math.cos(a) * (r - .25), (s + t) / 2, Math.sin(a) * (r - .25)); }
    T.pose(Y(r * 1.1, h - t - .25, 8, .15), ZINC, 0, t + (h - t - .25) / 2); T.pose(Y(.05, .5, 5), ZINC, 0, h - .25); T.fin(); }
}

export function fiche(q, F) {
  const [g, e] = q, f = F.fmt, pos = `Sa place vient d'OpenStreetMap (${OSM})`, cont = `Le contour vient d'OpenStreetMap (${OSM}), le sol du ${LIDAR}`, s = a => `${f(a, a < 10 ? 1 : 0)} m², d'après le contour relevé`;
  if (g === "m") return {titre: "Massif fleuri", lignes: [["Nom", e[4] || null], ["Surface", s(e[3])], ["Sol", e[6] ? `relevé au LiDAR en ${f(e[6].reduce((n, p) => n + p.length / 3, 0))} points, car le terrain penche` : "relevé au LiDAR à chaque angle du contour"], ["Non dessiné", e[7] ? `${f(e[7], e[7] < 10 ? 1 : 0)} m² à cheval sur un mur ou une marche, où la terre ne tient pas` : null], ["Bordure", "supposée (15 cm)"], ["Plantes", "touffes type : l'espèce, la couleur et la hauteur ne sont pas connues"]],
    note: `Les plantes sont imaginées : leurs formes et leurs teintes sont tirées au sort, toujours de la même façon pour un même massif. ${cont}.`};
  if (g === "b") return {titre: "Jardinière", lignes: [["Taille", e[6] ? `${f(e[4], 1)} m sur ${f(e[5], 1)} m, d'après le contour relevé` : "1 m de côté, supposée"], ["Hauteur du bac", "supposée (55 à 75 cm)"], ["Plantes", "arbuste et fleurs type : l'espèce n'est pas connue"]],
    note: `${pos}. Le bac, sa matière et ses plantes sont une forme type ; il est tourné vers la façade la plus proche quand il y en a une à moins de 12 m.`};
  if (g === "j") return {titre: /famil/i.test(e[4]) ? "Jardins familiaux" : /partag|collectif/i.test(e[4]) ? "Jardin partagé" : "Jardin potager", lignes: [["Nom", e[4] || null], ["Surface", `${f(e[3])} m², d'après le contour relevé`], ["Planches de culture", `${f(e[6].length / 4)}, imaginées : ${e[6].length > 4 ? "rangées" : "posée"} là où le LiDAR ne voit ni arbre, ni haie, ni cabanon, et où la photo aérienne ne montre pas d'allée`], ["Cultures", "non connues"]],
    note: `Les planches sont imaginées pour montrer un potager : leur nombre, leur place, leur taille, leur sens et ce qui y pousse ne viennent d'aucun relevé. Seuls le contour du jardin et les endroits libres sont réels. ${cont} ; les allées claires sont écartées d'après la photo aérienne de l'IGN.`};
  const fruits = g === "v" ? (e[4] || "").split(";").map(k => ({cherry: "cerises", apple: "pommes", pear: "poires", peach: "pêches", grape: "raisin", plum: "prunes", fig: "figues", walnut: "noix", hazelnut: "noisettes", quince: "coings", apricot: "abricots", kiwi: "kiwis", olive: "olives", chestnut: "châtaignes", medlar: "nèfles"}[k.trim()])).filter(Boolean) : [];      // un fruit sans nom français connu n'est pas affiché
  if (g === "v") return {titre: "Verger", lignes: [["Fruits", fruits.length ? fruits.join(", ") + ", d'après OpenStreetMap" : null], ["Surface", s(e[3])], ["Arbres vus au LiDAR", e[8] ? `${f(e[8])}, dessinés avec les autres arbres de la maquette` : "aucun"], ["Jeunes fruitiers ajoutés", e[7].length ? `${f(e[7].length / 3)}, imaginés (place, taille et forme)` : "aucun"]],
    note: `${e[7].length ? `Les petits fruitiers ajoutés ici dans les vides sont imaginés : rien ne dit qu'un arbre se trouve à cet endroit précis. ` : ""}${cont}. Les arbres que le LiDAR a vus sont dessinés avec les autres arbres.`};
  if (g === "g") return {titre: "Vigne", lignes: [["Nom", e[4] || null], ["Surface", s(e[3])], ["Rangs", `${f(e[7].length / 6)}, imaginés : un tous les 1,4 m, hauts de 1,3 m, dans le sens de la longueur`]],
    note: `Les rangs, leur nombre, leur sens, leur écart et leur hauteur sont imaginés. ${cont}.`};
  if (g === "a") return {titre: "Arbuste", lignes: [["Espèce", e[5] ? `${e[5]}, d'après OpenStreetMap` : "non connue"],
    ["Hauteur", `${f(e[3], 1)} m, ${["supposée : le LiDAR ne sépare pas l'arbuste de la végétation voisine", "mesurée au LiDAR (le plus haut à moins de 1 m)", "supposée : le LiDAR ne voit rien de plus de 50 cm à cet endroit, l'arbuste est bas ou a été planté après le passage de l'avion", "supposée : sous le feuillage d'un arbre, le LiDAR ne peut pas le mesurer"][e[4]] || "supposée"}`], ["Largeur", "supposée, d'après la hauteur"]],
    note: `${pos}${e[4] === 1 ? `, sa hauteur du ${LIDAR}` : ""}. La forme est une boule type : ni le port de l'arbuste ni la couleur de ses fleurs ne sont connus.`};
  return {titre: "Kiosque de jardin", lignes: [["Nom", e[7] || null], ["Hauteur", `${f(e[5], 1)} m, ${e[6] ? "mesurée au LiDAR" : "supposée"}`], ["Largeur", `${f(e[3] * 2, 1)} m, ${e[4] ? "d'après le contour relevé" : "supposée"}`]],
    note: `${pos}. Le socle, les huit poteaux et le toit sont une forme type.`};
}
