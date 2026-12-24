// La peinture au sol des rues : bandes cyclables, pistes cyclables, couloirs de bus (couches/ajouts/marquage.json, écrit par app/scripts/ajouts/marquage.py).
// Le tracé vient d'OpenStreetMap. La largeur du ruban, sa teinte et sa place exacte dans la rue sont supposées : ni pictogramme, ni lettrage.
// Un ruban : [genre (0 bande, 1 piste, 2 couloir de bus, 3 voie de bus), source de la largeur de chaussée, côté, largeur de chaussée (dm), largeur du ruban (dm), longueur (m), n° du nom de rue, précision,
//   x0, y0 (dm), z0 (cm), le premier pas, puis ce dont le pas change d'un point au suivant].
let NOMS = [];                                                    // les noms de rues du fichier, pour la fiche
const TEINTE = [[.30, .50, .31], [.21, .43, .29], [.20, .155, .13], [.20, .155, .13]], BLANC = [.74, .74, .70];
/** Les points d'un ruban, dans le repère de la page : [x, y, z] en mètres. */
function points(q) { const o = []; let x = q[8], y = q[9], z = q[10], vx = 0, vy = 0, vz = 0; o.push([x / 10, y / 10, z / 100]); for (let i = 11; i + 2 < q.length; i += 3) { vx += q[i]; vy += q[i + 1]; vz += q[i + 2]; x += vx; y += vy; z += vz; o.push([x / 10, y / 10, z / 100]); } return o; }
export function dessine(T, d, F) {
  const {THREE} = F; NOMS = d.n || [];
  // Un quadrillage plat le long des points, entre les écarts a et b de l'axe (en mètres, + à gauche du sens du tracé), h au-dessus : deux triangles par tronçon, la largeur tenue dans les angles.
  const ruban = (p, x0, y0, z0, a, b, h) => { const n = p.length, P = new Float32Array((n - 1) * 18), N = new Float32Array((n - 1) * 18), G = [], D = [];
    for (let i = 0; i < n; i++) { const u = p[Math.max(i - 1, 0)], v = p[Math.min(i + 1, n - 1)], c = p[i]; let ax = c[0] - u[0], ay = c[1] - u[1], bx = v[0] - c[0], by = v[1] - c[1]; const la = Math.hypot(ax, ay) || 1, lb = Math.hypot(bx, by) || 1; ax /= la; ay /= la; bx /= lb; by /= lb; if (!i) { ax = bx; ay = by; } if (i === n - 1) { bx = ax; by = ay; }
      let tx = ax + bx, ty = ay + by; const l = Math.hypot(tx, ty); if (l < 1e-6) { tx = ax; ty = ay; } else { tx /= l; ty /= l; } const m = 1 / Math.min(1, Math.max(.6, tx * ax + ty * ay)), nx = -ty * m, ny = tx * m, y = c[2] - z0 + h;
      G.push([c[0] + nx * a - x0, y, -(c[1] + ny * a) + y0]); D.push([c[0] + nx * b - x0, y, -(c[1] + ny * b) + y0]); }      // dans la scène, z est le sud
    for (let i = 0, k = 0; i < n - 1; i++) for (const s of [G[i], D[i], D[i + 1], G[i], D[i + 1], G[i + 1]]) { P[k] = s[0]; P[k + 1] = s[1]; P[k + 2] = s[2]; N[k + 1] = 1; k += 3; }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(P, 3)); g.setAttribute("normal", new THREE.BufferAttribute(N, 3)); return g; };
  for (const q of d.r) { const p = points(q); if (p.length < 2) continue; const g = q[0], c = q[2], w = q[4] / 20, [x0, y0, z0] = p[0], r = (a, b, h, t) => T.pose(ruban(p, x0, y0, z0, a, b, h), t);
    T.debut(q, x0, z0, -y0, 0); const l = .25;                                             // le liseré blanc : 25 cm, à côté du ruban et non dessus, pour que rien ne scintille
    if (g === 2) { r(c < 0 ? w - l : w, c < 0 ? -w : -w + l, 0, TEINTE[g]); r(c < 0 ? w : -w + l, c < 0 ? w - l : -w, 0, BLANC); }      // du côté des voitures
    else if (g === 3) { r(w - l, -w + l, 0, TEINTE[g]); r(w, w - l, 0, BLANC); r(-w + l, -w, 0, BLANC); }                              // une voie à part : un liseré de chaque côté
    else r(w, -w, 0, TEINTE[g]);
    T.fin(); }
}
const SOURCE = ["d'après la BD TOPO de l'IGN", "d'après OpenStreetMap", "supposée d'après le nombre de voies (3 m par voie)", "supposée"], VIENT = ["vient de la BD TOPO de l'IGN", "est écrite dans OpenStreetMap", "est supposée d'après le nombre de voies", "est supposée"], VENT = ["nord", "nord-est", "est", "sud-est", "sud", "sud-ouest", "ouest", "nord-ouest"];
export function fiche(q, F) {
  const [g, s, c, wc, wr, L, n, pr] = q, m = v => F.fmt(v / 10, 1) + " m", p = points(q), a = p[0], b = p[p.length - 1];
  // Le côté de la rue, dit par un point cardinal : la gauche du sens du tracé est (-dy, dx). Sur un rond-point ou dans un virage serré, la corde ne dit plus rien : le côté n'est pas nommé.
  const cote = c && Math.hypot(b[0] - a[0], b[1] - a[1]) > L * .7 ? VENT[(Math.round(Math.atan2(-c * (b[1] - a[1]), c * (b[0] - a[0])) / (Math.PI / 4)) + 8) % 8] : null;
  const lignes = [["Longueur du tracé", F.fmt(L) + " m"], ["Voie", n >= 0 ? NOMS[n] || null : null]];
  if (g === 1) lignes.push(["Largeur du ruban", m(wr) + (s === 1 ? ", écrite dans OpenStreetMap" : ", supposée")]);
  else lignes.push(["Largeur du ruban", m(wr) + ", supposée"], ["Largeur de la chaussée", m(wc) + ", " + SOURCE[s]], ["Place dans la rue", (c ? "au bord de la chaussée" + (cote ? ", côté " + cote : "") : "dans l'axe de la voie") + " (supposée)"]);
  if (g === 0) lignes.push(["Genre", pr === 1 ? "bande réservée aux vélos" : pr === 2 ? "bande conseillée : les voitures peuvent y rouler" : null]);
  if (g === 2) lignes.push(["Vélos", pr ? "ils roulent dans le couloir" : null]);
  if (g === 3) lignes.push(["Genre", "voie réservée aux bus, à part des voitures"]);
  return {titre: ["Bande cyclable", "Piste cyclable", "Couloir de bus", "Couloir de bus"][g], lignes,
    note: "Le tracé vient d'OpenStreetMap (© les contributeurs d'OpenStreetMap, ODbL) et l'altitude du LiDAR HD de l'IGN. "
      + (g === 1 ? (s === 1 ? "La teinte du ruban est supposée." : "La largeur du ruban et sa teinte sont supposées.")
        : "La largeur du ruban, sa teinte et sa place exacte dans la rue sont supposées : il " + (g === 3 ? "suit l'axe" : "longe le bord") + " d'une chaussée dont la largeur " + VIENT[s] + ".")
      + " Ni pictogramme ni lettrage ne sont dessinés."};
}
