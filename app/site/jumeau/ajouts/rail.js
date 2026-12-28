// Chantier rail (couches/ajouts/rail.json, écrit par app/scripts/ajouts/rail.py) : les rails, les poteaux et le fil de contact du tramway, ses signaux ;
// pour le chemin de fer, les poteaux que le LiDAR n'avait pas vus, les signaux, les heurtoirs et les barrières des passages à niveau.
// Places : OpenStreetMap (voies, poteaux, signaux, heurtoirs, passages à niveau) et BD TOPO de l'IGN (routes des passages à niveau). Sol, hauteurs mesurées et place des barrières : LiDAR HD de l'IGN.
// Toutes les formes sont des modèles types ; la hauteur du fil (6 m) est supposée. Les suites de points sont en centimètres entiers : le premier en clair, les suivants en écarts.
const OSM = "© les contributeurs d'OpenStreetMap, ODbL", GRIS = [.23, .25, .25], RAIL = [.16, .13, .11], TETE = [.25, .26, .27], BLOCHET = [.2, .19, .175], FIL = [.05, .05, .05], ROUGE = [.55, .04, .03], BLANC = [.78, .78, .76], SOMBRE = [.05, .05, .05], JAUNE = [.7, .5, .05];
const plus = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
/** Deux triangles a b c e (dans l'ordre du tour), tournés pour que leur face regarde du côté de o. */
function face(P, a, b, c, e, o) {
  const n = [(b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])];
  if (n[0] * o[0] + n[1] * o[1] + n[2] * o[2] < 0) P.push(...a, ...c, ...b, ...a, ...e, ...c); else P.push(...a, ...b, ...c, ...a, ...c, ...e);
}
/** Une tige carrée de a à b, de demi-côté r, sans bouts : huit triangles. */
function tige(P, a, b, r) {
  let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]]; const L = Math.hypot(...d) || 1; d = d.map(v => v / L); const h = Math.abs(d[1]) > .9 ? [1, 0, 0] : [0, 1, 0];
  let l = [d[1] * h[2] - d[2] * h[1], d[2] * h[0] - d[0] * h[2], d[0] * h[1] - d[1] * h[0]]; const m = Math.hypot(...l); l = l.map(v => v / m * r); const u = [l[1] * d[2] - l[2] * d[1], l[2] * d[0] - l[0] * d[2], l[0] * d[1] - l[1] * d[0]];
  const q = [[1, 1], [-1, 1], [-1, -1], [1, -1]].map(([i, j]) => [l[0] * i + u[0] * j, l[1] * i + u[1] * j, l[2] * i + u[2] * j]);
  for (let k = 0; k < 4; k++) { const s = q[k], t = q[(k + 1) % 4]; face(P, plus(a, s), plus(a, t), plus(b, t), plus(b, s), plus(s, t)); }
}
/** Les points d'une suite, dans le repère de son premier point : x vers l'est, y vers le haut, z vers le sud. Rend aussi ce premier point et la longueur. */
function suite(c) {
  const p = [[0, 0, 0]]; let x = 0, y = 0, z = 0, L = 0;
  for (let i = 3; i < c.length; i += 3) { x += c[i]; y += c[i + 1]; z += c[i + 2]; const a = p[p.length - 1], b = [x / 100, z / 100, -y / 100]; L += Math.hypot(b[0] - a[0], b[2] - a[2]); p.push(b); }
  return {p, o: [c[0] / 100, c[1] / 100, c[2] / 100], L};
}

export function dessine(T, d, F) {
  const {B, Y, THREE} = F;
  const geo = P => { const g = new THREE.BufferGeometry(), N = new Float32Array(P.length);          // des triangles à plat : la normale de chacun vient de son tour
    for (let i = 0; i < P.length; i += 9) { const a = [P[i + 3] - P[i], P[i + 4] - P[i + 1], P[i + 5] - P[i + 2]], b = [P[i + 6] - P[i], P[i + 7] - P[i + 1], P[i + 8] - P[i + 2]], n = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], l = Math.hypot(...n) || 1; for (let k = 0; k < 9; k++) N[i + k] = n[k % 3] / l; }
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute("normal", new THREE.BufferAttribute(N, 3)); return g; };
  const tiges = (c, ...l) => { const P = []; for (const [a, b, r] of l) tige(P, a, b, r); T.pose(geo(P), c); };

  // Un sommet de plus à 3 m de chaque bout, pour que la rampe soit franche.
  const rampes = p => { const s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][2] - p[i - 1][2])); const T_ = s[s.length - 1], V = T_ > 6.2 ? [3, T_ - 3] : [T_ / 2], r = [p[0]]; for (let i = 1; i < p.length; i++) { for (const v of V) if (v > s[i - 1] + .05 && v < s[i] - .05) { const k = (v - s[i - 1]) / (s[i] - s[i - 1]); r.push(p[i - 1].map((w, j) => w + (p[i][j] - w) * k)); } r.push(p[i]); } return r; };

  // Les rails : à 1,435 m l'un de l'autre, déjà 4 cm au-dessus du sol dans le fichier. Trois lits, d'après OpenStreetMap (d.l) : 0 rail à gorge noyé dans la rue (tête et ornière), 1 dans l'herbe (tête à 7 cm, joues visibles),
  // 2 sur ballast (tête à 16 cm, traverses tous les 75 cm). Hauteurs et espacement : valeurs courantes, pas mesurées.
  d.v.forEach((c, j) => { const lit = d.l?.[j] || 0, H_ = [0, .03, .12][lit], {p: p0, o, L} = suite(c), p = lit ? rampes(p0) : p0, n = p.length, N = [], P = [], S = [], W = [], s_ = [0]; for (let i = 1; i < n; i++) s_.push(s_[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][2] - p[i - 1][2]));
    const monte = s => Math.max(0, Math.min(1, s / 3, (s_[n - 1] - s) / 3));      // les bouts descendent au ras du sol en 3 m : ils touchent une voie noyée dans la rue
    for (let i = 0; i < n; i++) { const a = p[Math.max(0, i - 1)], b = p[i], e = p[Math.min(n - 1, i + 1)]; let u = [-(b[2] - a[2]), b[0] - a[0]], v = [-(e[2] - b[2]), e[0] - b[0]]; const lu = Math.hypot(...u), lv = Math.hypot(...v);
      if (!lu) u = v.map(w => w / lv); else if (!lv) u = u.map(w => w / lu); else { u = u.map(w => w / lu); v = v.map(w => w / lv); const k = Math.max(.5, 1 + u[0] * v[0] + u[1] * v[1]); u = [(u[0] + v[0]) / k, (u[1] + v[1]) / k]; }
      N.push(u); }
    const pt = (i, e, h = H_ * monte(s_[i])) => [p[i][0] + N[i][0] * e, p[i][1] + h, p[i][2] + N[i][1] * e];
    for (let i = 0; i < n - 1; i++) for (const s of [-1, 1]) { const a = s * (d.e / 2 + (lit ? 0 : .01)), b = s * (d.e / 2 + .07);
      face(P, pt(i, a), pt(i, b), pt(i + 1, b), pt(i + 1, a), [0, 1, 0]);
      if (!lit) { const g = s * (d.e / 2 - .035); face(S, pt(i, g), pt(i, a), pt(i + 1, a), pt(i + 1, g), [0, 1, 0]); }
      else for (const [e, q] of [[a, -s], [b, s]]) face(S, pt(i, e), pt(i, e, -.06), pt(i + 1, e, -.06), pt(i + 1, e), [N[i][0] * q, 0, N[i][1] * q]); }
    if (lit === 2) { let r = .4; for (let i = 0; i < n - 1; i++) { const a = p[i], b = p[i + 1], l = Math.hypot(b[0] - a[0], b[2] - a[2]); if (l < .05) continue; const u = [(b[0] - a[0]) / l, (b[2] - a[2]) / l]; let q = r;
      for (; q < l; q += .75) { if (monte(s_[i] + q) < .6) continue; const at = (t, e, h) => [a[0] + u[0] * (q + t) - u[1] * e, a[1] + (b[1] - a[1]) * q / l + h, a[2] + u[1] * (q + t) + u[0] * e]; face(W, at(-.12, -1.2, .02), at(-.12, 1.2, .02), at(.12, 1.2, .02), at(.12, -1.2, .02), [0, 1, 0]); for (const t of [-.12, .12]) face(W, at(t, -1.2, .02), at(t, 1.2, .02), at(t, 1.2, -.08), at(t, -1.2, -.08), [u[0] * t, 0, u[1] * t]); }
      r = q - l; } }
    T.debut({k: "v", L, e: d.e, lit}, o[0], o[2], -o[1], 0); T.pose(geo(P), TETE); if (S.length) T.pose(geo(S), lit ? RAIL : SOMBRE); if (W.length) T.pose(geo(W), BLOCHET); T.fin(); });

  // Le fil de contact : une tige de 3 cm, d'un poteau au suivant.
  for (const c of d.f) { const {p, o, L} = suite(c), P = []; for (let i = 0; i < p.length - 1; i++) tige(P, p[i], p[i + 1], .015); T.debut({k: "f", L, h: d.hf}, o[0], o[2], -o[1], 0); T.pose(geo(P), FIL); T.fin(); }

  // Les poteaux : x, y, sol, hauteur, cap vers la voie, portée de la console, portée de la console opposée, 0 tram ou 1 chemin de fer, 1 hauteur mesurée + 2 remis au milieu des voies + 4 écarté à 2 m de l'axe, numéro.
  for (const q of d.p) { const [x, y, z, h, cap, c1, c2, fer] = q; T.debut({k: "p", q}, x, z, -y, cap);
    if (fer) { T.pose(B(.26, h, .3), F.ACIER, 0, h / 2); if (c1) { T.pose(B(c1 + .3, .1, .1), F.ACIER, c1 / 2, h - .9); T.pose(B(c1 * .8, .07, .07), F.ACIER, c1 * .4, h - 1.9, 0, 0, 0, .22); } }
    else { const P = [], yc = Math.min(d.hf + .35, h - .25); tige(P, [0, 0, 0], [0, h, 0], .09); face(P, [-.09, h, -.09], [.09, h, -.09], [.09, h, .09], [-.09, h, .09], [0, 1, 0]);
      for (const [s, c] of [[1, c1], [-1, c2]]) if (c) { tige(P, [0, yc, 0], [s * c, yc, 0], .035); tige(P, [0, Math.min(h - .05, yc + 1.1), 0], [s * c * .8, yc, 0], .02); }
      T.pose(geo(P), GRIS); }
    T.fin(); }

  // Les signaux : x, y, sol, cap (la face regarde par là), 0 tram, 1 chemin de fer, 2 ancien signal, hauteur, hauteur mesurée ?
  for (const q of d.s) { const [x, y, z, cap, g, h] = q; T.debut({k: "s", q}, x, z, -y, cap);
    if (g === 0) { tiges(GRIS, [[0, 0, 0], [0, h - .5, 0], .045]); T.pose(B(.16, .55, .26), SOMBRE, 0, h - .27); T.pose(B(.02, .06, .16), BLANC, .09, h - .2); }
    else { T.pose(Y(.08, h, 6, .07), GRIS, 0, h / 2); T.pose(B(.03, 1.42, .74), BLANC, .1, h - .75); T.pose(B(.05, 1.3, .62), SOMBRE, .13, h - .75); T.pose(B(.02, .13, .13), ROUGE, .16, h - .42); T.pose(B(.02, .13, .13), JAUNE, .16, h - 1.05); }
    T.fin(); }

  // Les heurtoirs : x, y, sol, cap (vers la voie), 0 tram ou 1 chemin de fer, sens : 1 d'après le tracé, 2 celui du heurtoir voisin, 0 supposé.
  for (const q of d.h) { const [x, y, z, cap] = q, l = []; T.debut({k: "h", q}, x, z, -y, cap);
    for (const s of [-d.e / 2, d.e / 2]) l.push([[0, 0, s], [0, 1.05, s], .06], [[-1.4, 0, s], [0, 1., s], .05]);
    tiges(GRIS, ...l); T.pose(B(.2, .28, 2.3), ROUGE, .1, .95); T.pose(B(.21, .29, .5), BLANC, .1, .95); T.fin(); }

  // Les passages à niveau : x, y, sol, cap, 0 croix de Saint-André (la face regarde par là), 1 barrière à droite de la route, 2 barrière à gauche (le bras part par là, vers l'axe de la route), longueur du bras,
  // 1 bras levé vu au LiDAR (sa longueur en vient) ou 0 pied de barrière vu au LiDAR, numéro. Une barrière n'est dessinée que là où le LiDAR la voit.
  for (const q of d.n) { const [x, y, z, cap, g, L] = q; T.debut({k: "n", q}, x, z, -y, cap);
    if (g === 0) { tiges(GRIS, [[0, 0, 0], [0, 2.4, 0], .04]); for (const s of [-1, 1]) T.pose(B(.03, 1.3, .16), BLANC, .05, 2.3, 0, s * Math.PI / 4); }
    else { const a = 82 * Math.PI / 180, u = [Math.cos(a), Math.sin(a)], l = [[], []]; T.pose(B(.4, 1.1, .45), GRIS, -.1, .55);           // barrière dessinée levée
      for (let i = 0; i < 6; i++) l[i % 2].push([[u[0] * L * i / 6, 1 + u[1] * L * i / 6, 0], [u[0] * L * (i + 1) / 6, 1 + u[1] * L * (i + 1) / 6, 0], .05]);
      tiges(ROUGE, ...l[0]); tiges(BLANC, ...l[1]);
      if (g === 1) { tiges(GRIS, [[-.7, 0, 0], [-.7, 2.2, 0], .045]); T.pose(B(.42, .6, .1), SOMBRE, -.7, 2.5); T.pose(B(.18, .18, .03), ROUGE, -.7, 2.5, -.06); } }
    T.fin(); }
}

export function fiche(o, F) {
  const {k, q} = o, m = v => `${F.fmt(v, 1)} m`, lidar = "LiDAR HD de l'IGN", num = v => v ? String(v).split(";").map(s => s.trim()).filter(Boolean).join(" et ") : null;
  if (k === "v") return {titre: "Rails du tramway", lignes: [["Longueur du tronçon", `${F.fmt(o.L)} m`], ["Écartement", `${F.fmt(o.e, 3)} m, d'après OpenStreetMap`], ["Lit de la voie", ["rail noyé dans la rue", "herbe", "ballast et traverses"][o.lit || 0]]],
    note: `Le tracé de la voie vient d'OpenStreetMap (${OSM}). Les rails suivent le sol relevé par le ${lidar}. ${o.lit ? "Le lit de la voie vient aussi d'OpenStreetMap ; la hauteur du rail et l'espacement des traverses sont des valeurs courantes." : "La forme du rail est un modèle type."} Rien n'est dessiné sur les ponts, dans les tunnels ni sous les dépôts couverts.`};
  if (k === "f") return {titre: "Fil de contact du tramway", lignes: [["Longueur de la portée", `${F.fmt(o.L)} m`], ["Hauteur au-dessus de la voie", `${F.fmt(o.h)} m, supposée`], ["Courant", "750 volts continu, d'après OpenStreetMap"]],
    note: `Le fil suit l'axe de la voie d'OpenStreetMap (${OSM}), entre deux poteaux relevés distants de moins de 70 m. Sa hauteur est supposée : le LiDAR ne voit presque jamais un fil aussi fin. Là où la ligne est accrochée aux façades, sans poteau, le fil n'est pas dessiné.`};
  if (k === "p") return q[7] ? {titre: "Poteau de caténaire", lignes: [["Hauteur", `${m(q[3])}, ${q[8] & 1 ? "mesurée au LiDAR" : "supposée"}`], ["Numéro", num(q[9])]],
      note: `Sa place vient d'OpenStreetMap (${OSM}) : le relevé LiDAR des voies ferrées n'avait pas vu ce poteau. ${q[8] & 1 ? `Sa hauteur vient du ${lidar}.` : "Sa hauteur est supposée : c'est la hauteur médiane des poteaux de caténaire mesurés au LiDAR le long des voies."} La forme est un modèle type ; les fils ne sont pas dessinés.`}
    : {titre: "Poteau de la ligne aérienne du tramway", lignes: [["Hauteur", `${m(q[3])}, ${q[8] & 1 ? "mesurée au LiDAR" : "supposée"}`], ["Console", q[5] ? `${m(q[5])}${q[6] ? ` d'un côté, ${m(q[6])} de l'autre` : ""}, jusqu'à l'axe de la voie` : "aucune (pas de voie à moins de 7 m)"], ["Numéro", num(q[9])]],
      note: `Sa place vient d'OpenStreetMap (${OSM}). ${q[8] & 1 ? `Sa hauteur vient du ${lidar}.` : `Le ${lidar} ne donne pas de mesure sûre de ce poteau : sa hauteur est supposée, c'est la hauteur médiane des poteaux du tramway qu'il a mesurés.`} ${q[8] & 2 ? "OpenStreetMap le plaçait trop près d'une voie pour laisser passer le tram : il est dessiné au milieu des deux voies. " : q[8] & 4 ? "OpenStreetMap le plaçait sur une voie : il est dessiné à 2 m de son axe, du même côté. " : ""}${q[5] ? "La console, tournée vers la voie, est un modèle type." : "La forme est un modèle type."}`};
  if (k === "s") return {titre: ["Signal du tramway", "Signal de chemin de fer", "Ancien signal de chemin de fer"][q[4]], lignes: [["Hauteur", `${m(q[5])}, ${q[6] ? "mesurée au LiDAR" : "supposée"}`]],
    note: `OpenStreetMap (${OSM}) relève ce signal ${q[4] === 2 ? "à cette place ; le sens dans lequel il regarde est supposé" : "sur la voie : il est dessiné à côté d'elle, " + (q[4] ? "à 2,3 m, du côté et dans le sens supposés (les trains roulent à gauche)" : "à 2,2 m de son axe, du côté où aucune autre voie ne passe ; ce côté est supposé")}. La forme est un modèle type : ses feux ne s'allument pas.`};
  if (k === "h") return {titre: q[4] ? "Heurtoir" : "Heurtoir du tramway", lignes: [["Hauteur", "1,1 m, supposée"], ["Sens", q[5] === 1 ? "vers la voie, d'après le tracé" : q[5] === 2 ? "supposé : celui du heurtoir voisin" : "supposé"]],
    note: `Le heurtoir arrête ${q[4] ? "un train" : "un tram"} au bout d'une voie. Sa place vient d'OpenStreetMap (${OSM}) ; la forme est un modèle type.`};
  return {titre: q[4] ? "Barrière de passage à niveau" : "Croix de Saint-André", lignes: [["Passage à niveau", q[7] ? `n° ${String(q[7]).replace(/^PN\s*/, "")}` : null], ["Bras", q[4] ? `${m(q[5])}, ${q[6] ? "d'après son plus haut point vu au LiDAR" : "supposé"} ; dessiné levé` : null]],
    note: q[4] ? `Le passage à niveau et son genre de barrière viennent d'OpenStreetMap (${OSM}). La place de la barrière est celle où le ${lidar} voit ${q[6] ? "un bras levé" : "un pied de barrière"}, au bord de la route de la BD TOPO de l'IGN${q[6] ? " : la longueur du bras en vient" : " ; le bras est supposé aller jusqu'à l'axe de la route"}. Les barrières que le LiDAR ne voit pas ne sont pas dessinées. La forme est un modèle type.`
      : `Le passage à niveau vient d'OpenStreetMap (${OSM}), la largeur de la route de la BD TOPO de l'IGN. La place exacte de la croix au bord de la route est supposée ; la forme est un modèle type.`};
}
