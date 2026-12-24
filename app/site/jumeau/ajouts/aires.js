// Chantier « aires » : les jeux des aires de jeux que le LiDAR n'a pas vus, les sols de sable, de copeaux ou de caoutchouc, les aires de pique-nique
// (couches/ajouts/aires.json, écrit par app/scripts/ajouts/aires.py, qui décrit chaque nombre).
// La place et le genre viennent d'OpenStreetMap, le sol du LiDAR. Chaque jeu est un dessin type, aux dimensions courantes, sauf quand un tracé, un contour
// ou le LiDAR en donne une ; les teintes des jeux sont imaginées, sobres. Ni lettrage, ni marque, ni personnage.
const NOMS = ["Toboggan", "Balançoire", "Balançoire nid", "Jeu sur ressort", "Structure de jeux", "Cabane de jeu", "Cage à grimper", "Balançoire à bascule", "Tyrolienne", "Poutre d'équilibre", "Mur d'escalade", "Panneau de jeux", "Plots à enjamber", "Planche sur ressorts", "Trampoline au sol", "Table de jeu", "Pont mouvant", "Passerelle de jeu"];
const SENS = {0: "inconnu (dessiné face à l'est)", 1: "d'après le tracé d'OpenStreetMap", 2: "l'axe vient du tracé d'OpenStreetMap ; le côté du départ est supposé", 3: "supposé, d'après le jeu voisin", 4: "d'après le tracé d'OpenStreetMap et la pente du sol", 5: "d'après le grand côté du contour d'OpenStreetMap",
  6: "supposé, dans le sens de la pente du sol", 7: "supposé (le long du grand côté de l'aire de jeux)", 8: "inconnu (dessiné le long d'un côté du contour d'OpenStreetMap, presque carré)", 9: "d'après le contour d'OpenStreetMap et la pente du sol"};
const SOLS = ["Bac à sable", "Sol de sable", "Sol en copeaux de bois", "Sol souple en caoutchouc", "Sol de bois"];
const OSM = "© les contributeurs d'OpenStreetMap, ODbL";

export function dessine(T, d, F) {
  const {B, Y, THREE} = F, BOIS = [.30, .21, .13], CLAIR = [.44, .34, .21], INOX = [.50, .51, .52], FER = [.15, .16, .17], CORDE = [.40, .34, .22], TAPIS = [.04, .04, .045];
  const TEINTES = [[.38, .10, .07], [.08, .18, .31], [.11, .26, .13], [.52, .36, .07]];      // rouge brique, bleu, vert, ocre : imaginées
  /** Une barre (ou une planche de largeur w) d'un point à un autre du repère de l'objet. */
  const tige = (c, x0, y0, z0, x1, y1, z1, e = .05, w = e) => { const dx = x1 - x0, dy = y1 - y0, dz = z1 - z0, l = Math.hypot(dx, dy, dz) || .01; T.pose(B(l, e, w), c, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, 0, Math.atan2(-dz, dx), Math.asin(dy / l)); };
  /** Un poteau, enfoncé de 30 cm pour ne pas flotter sur un sol en pente. */
  const poteau = (c, x, z, h, e = .1) => T.pose(B(e, h + .3, e), c, x, (h - .3) / 2, z);
  /** Une glissière : fond d'inox et deux rives, le long des points [x, y]. */
  const glisse = (c, pts, l) => { for (let i = 0; i + 1 < pts.length; i++) { const [x0, y0] = pts[i], [x1, y1] = pts[i + 1]; tige(INOX, x0, y0, 0, x1, y1, 0, .04, l - .06); for (const s of [-1, 1]) tige(c, x0, y0 + .09, s * (l / 2 - .02), x1, y1 + .09, s * (l / 2 - .02), .2, .03); } };
  /** Le portique d'une balançoire : la poutre le long de z, à la hauteur h, sur deux chevalets. */
  const portique = (L, h, e) => { for (const s of [-1, 1]) for (const u of [-1, 1]) tige(FER, u * e, -.2, s * (L / 2 + .1), 0, h, s * L / 2, .07); tige(FER, 0, h, -L / 2, 0, h, L / 2, .08); };
  /** Une tour : quatre poteaux, un plancher, des garde-corps, un toit à quatre pans. */
  const tour = (c, x, p, h, hp) => { for (const s of [-1, 1]) for (const u of [-1, 1]) poteau(BOIS, x + s * (p / 2 - .05), u * (p / 2 - .05), h * .78); T.pose(B(p, .08, p), BOIS, x, hp, 0); T.pose(Y(p * .78, h * .24, 4, 0), c, x, h * .89, 0, 0, Math.PI / 4); for (const u of [-1, 1]) T.pose(B(p, .5, .04), c, x, hp + .35, u * (p / 2 - .03)); };
  /** Les points d'un tracé [dx, dy, dz…] dans le repère de l'objet (cap nul : x l'est, y le haut, z le sud), resserrés à un pas donné. */
  const points = (v, pas) => { const P = [], o = []; for (let i = 0; i < v.length; i += 3) P.push([v[i], v[i + 2], -v[i + 1]]); for (let i = 0; i + 1 < P.length; i++) { const a = P[i], b = P[i + 1], n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[2] - a[2]) / pas)); for (let k = i ? 1 : 0; k <= n; k++) o.push(a.map((w, j) => w + (b[j] - w) * k / n)); } return o; };

  const J = [
    // 0 toboggan : l'origine est le départ, x descend la glissière ; sur un talus (profil du sol donné), il est couché sur la pente
    (q, c) => { const L = q[6], l = Math.min(1, q[7] || .6), a = q[8], dz = q[10] || 0, pr = Array.isArray(q[14]) ? q[14] : null, pl = pr ? 0 : .8;
      if (pr) { glisse(c, [[0, a], ...pr.map((v, i) => [L * (i + 1) / (pr.length + 1), v + .14]), [L, dz + .14]], l); T.pose(B(.5, .08, l + .3), BOIS, -.2, a - .08, 0); return; }
      for (const s of [-1, 1]) for (const u of [0, pl]) poteau(BOIS, u, s * (l / 2 + .03), a + .95, .09); T.pose(B(pl, .06, l), BOIS, pl / 2, a, 0); for (const s of [-1, 1]) T.pose(B(pl, .55, .03), c, pl / 2, a + .45, s * (l / 2 + .03));
      tige(BOIS, -a * .45, 0, 0, 0, a, 0, .05, l - .1); glisse(c, [[pl, a], [L - .4, dz + .24], [L, dz + .2]], l); },
    // 1 balançoire : la poutre le long de z, les sièges se balancent le long de x
    (q, c) => { const L = q[6], h = q[8], n = q[10] || Math.max(1, Math.round((L - .8) / 1.3)); portique(L, h, (q[7] || 1.8) / 2);
      for (let i = 0; i < n; i++) { const z = (i + .5) / n * (L - .6) - (L - .6) / 2; for (const s of [-.22, .22]) T.pose(B(.02, h - .5, .02), FER, 0, (h + .5) / 2, z + s); T.pose(B(.2, .04, .48), c, 0, .5, z); } },
    // 2 balançoire nid : une corbeille ronde pendue à quatre cordes
    (q, c) => { const L = q[6], h = q[8]; portique(L, h, (q[7] || 2) / 2); T.pose(Y(.55, .07, 8), CORDE, 0, .55, 0); for (const s of [-1, 1]) for (const u of [-1, 1]) tige(FER, 0, h, s * .45, u * .36, .58, s * .36, .025); },
    // 3 jeu sur ressort : un corps, une encolure sans tête dessinée, un dossier, une poignée et un repose-pied ; ou une planche à deux places
    (q, c) => { const L = q[6]; T.pose(Y(.09, .55, 6), FER, 0, .12, 0); T.pose(Y(.17, .04, 6), FER, 0, .02, 0);
      if (q[10] > 1) { T.pose(B(L, .06, .28), c, 0, .42, 0); for (const s of [-1, 1]) { T.pose(B(.3, .04, .3), BOIS, s * (L / 2 - .2), .47, 0); T.pose(B(.03, .3, .03), FER, s * (L / 2 - .45), .6, 0); T.pose(B(.03, .03, .4), FER, s * (L / 2 - .45), .75, 0); } }
      else { T.pose(B(L, .2, .2), c, 0, .5, 0); T.pose(B(.18, .36, .16), c, L * .36, .72, 0, 0, 0, -.3); T.pose(B(.06, .2, .2), c, -L * .42, .68, 0); T.pose(B(.03, .03, .46), FER, L * .36, .8, 0); T.pose(B(.03, .03, .46), FER, L * .14, .37, 0); } },
    // 4 structure de jeux : une tour et son toboggan ; au-delà de 6 m, deux tours reliées par une passerelle
    (q, c) => { const L = q[6], l = q[7], h = q[8], p = Math.min(l, 1.5, L), hp = Math.min(1.5, h * .45);
      if (L > 6) { const x = L / 2 - p / 2; tour(c, -x, p, h, hp); tour(c, x, p, h, hp); T.pose(B(2 * x - p, .08, .8), BOIS, 0, hp, 0); for (const u of [-1, 1]) T.pose(B(2 * x - p, .05, .04), BOIS, 0, hp + .8, u * .4); return; }
      const x = -L / 2 + p / 2, lg = L - p - .1; tour(c, x, p, h, hp); tige(BOIS, x - p / 2 - hp * .45, 0, 0, x - p / 2, hp, 0, .05, p - .3); if (lg > .8) glisse(c, [[x + p / 2, hp], [L / 2 - .4, .24], [L / 2, .2]], .55); },
    // 5 cabane : trois murs, une porte, un toit à deux pentes
    (q, c) => { const L = q[6], l = q[7], h = q[8], hw = h * .66, a = Math.atan2(h - hw, l / 2), s = Math.hypot(h - hw, l / 2) + .12, y = hw / 2 - .2, e = hw + .4;
      for (const u of [-1, 1]) T.pose(B(L, e, .05), CLAIR, 0, y, u * (l / 2 - .025)); T.pose(B(.05, e, l), CLAIR, -L / 2 + .025, y, 0);
      for (const u of [-1, 1]) T.pose(B(.05, e, l * .28), CLAIR, L / 2 - .025, y, u * l * .36); T.pose(B(.05, hw * .25, l * .44), CLAIR, L / 2 - .025, hw * .875, 0);
      for (const u of [-1, 1]) T.pose(B(L + .2, .05, s), c, 0, (h + hw) / 2 + .03, u * l / 4, u * a); },
    // 6 cage à grimper : des poteaux tous les 2,4 m au plus, deux rangs de barres, une croix de cordes
    (q, c) => { const L = q[6], l = q[7], h = q[8], nx = Math.max(2, Math.min(4, Math.round(L / 2.4) + 1)), nz = Math.max(2, Math.min(4, Math.round(l / 2.4) + 1)), X = i => -L / 2 + .08 + (L - .16) * i / (nx - 1), Z = i => -l / 2 + .08 + (l - .16) * i / (nz - 1);
      for (let i = 0; i < nx; i++) for (let k = 0; k < nz; k++) T.pose(Y(.05, h + .3, 5), FER, X(i), (h - .3) / 2, Z(k));
      for (const y of [h * .45, h - .04]) { for (let k = 0; k < nz; k++) T.pose(B(L - .16, .05, .05), c, 0, y, Z(k)); for (let i = 0; i < nx; i++) T.pose(B(.05, .05, l - .16), c, X(i), y, 0); }
      tige(CORDE, X(0), 0, Z(0), X(1), h, Z(0), .03); tige(CORDE, X(1), 0, Z(0), X(0), h, Z(0), .03); },
    // 7 balançoire à bascule : une poutre penchée sur son pivot, un siège et une poignée à chaque bout
    (q, c) => { const L = q[6], y = x => .53 + x * .5 / L; T.pose(Y(.07, .7, 6), FER, 0, .15, 0); tige(c, -L / 2, y(-L / 2), 0, L / 2, y(L / 2), 0, .07, .14);
      for (const s of [-1, 1]) { const x = s * (L / 2 - .2), u = x - s * .3; T.pose(B(.3, .04, .26), BOIS, x, y(x) + .06, 0, 0, 0, Math.asin(.5 / L)); T.pose(B(.03, .25, .03), FER, u, y(u) + .16, 0); T.pose(B(.03, .03, .3), FER, u, y(u) + .29, 0); } },
    // 8 tyrolienne : deux chevalets, un câble du départ (l'origine) à l'arrivée, un siège pendu
    (q, c) => { const L = q[6], dz = q[10] || 0, h0 = q[8], h1 = h0 - .4;
      for (const [x, y, h, s] of [[0, 0, h0, -1], [L, dz, h1, 1]]) { for (const u of [-1, 1]) tige(BOIS, x, y - .3, u * 1., x, y + h, 0, .12); tige(BOIS, x + s * 1.6, y - .3, 0, x, y + h, 0, .1); }
      tige(FER, 0, h0 - .1, 0, L, dz + h1 - .1, 0, .03); const u = .2, xs = L * u, ys = h0 - .1 + (dz + h1 - h0) * u; T.pose(B(.02, 2.2, .02), FER, xs, ys - 1.1, 0); T.pose(Y(.15, .04, 6), c, xs, ys - 2.2, 0); },
    // 9 poutre d'équilibre : le long du tracé, sinon 3 m tout droit ; un appui tous les 2,5 m au plus
    (q) => { const P = Array.isArray(q[14]) ? points(q[14], 2.5) : [[-q[6] / 2, 0, 0], [q[6] / 2, 0, 0]];
      for (let i = 0; i < P.length; i++) { const a = P[i], b = P[i + 1]; T.pose(Y(.07, .6, 5), BOIS, a[0], a[1], a[2]); if (b) tige(CLAIR, a[0], a[1] + .3, a[2], b[0], b[1] + .3, b[2], .12, .14); } },
    // 10 mur d'escalade : un panneau droit entre deux poteaux, ou deux pans appuyés l'un sur l'autre quand le contour est large ; des prises.
    //    Sur un talus (profil du sol donné), c'est une rampe couchée sur la pente : l'origine est en haut, x descend, la largeur est le long de z
    (q) => { const L = q[6], l = q[7], h = q[8], n = Math.max(3, Math.round(L / .4));
      if (Array.isArray(q[14])) { const pr = q[14], pts = [[0, 0], ...pr.map((v, i) => [L * (i + 1) / (pr.length + 1), v]), [L, q[10] || 0]], np = Math.max(4, Math.min(14, Math.round(L * l / .6)));
        for (let i = 0; i + 1 < pts.length; i++) { const [x0, y0] = pts[i], [x1, y1] = pts[i + 1]; tige(CLAIR, x0, y0 + .08, 0, x1, y1 + .08, 0, .08, l); for (const s of [-1, 1]) tige(BOIS, x0, y0 + .04, s * l / 2, x1, y1 + .04, s * l / 2, .2, .08); }
        for (let i = 0; i < np; i++) { const f = (i + .5) / np * (pts.length - 1), k = Math.min(pts.length - 2, Math.floor(f)); T.pose(B(.09, .07, .09), TEINTES[i % 4], pts[k][0] + (pts[k + 1][0] - pts[k][0]) * (f - k), pts[k][1] + (pts[k + 1][1] - pts[k][1]) * (f - k) + .15, (((i * 7 + 3) % 10) / 9 - .5) * (l - .4)); }
        return; }
      if (l > 1.2) { const b = l / 2, s = Math.hypot(b, h), a = Math.atan2(b, h); for (const u of [-1, 1]) { T.pose(B(L, s + .3, .08), CLAIR, 0, h / 2 - .1, u * b / 2, -u * a); for (let i = 0; i < n; i++) { const f = .15 + .7 * ((i * 7 + (u > 0 ? 3 : 0)) % 10) / 10; T.pose(B(.09, .07, .09), TEINTES[i % 4], -L / 2 + L * (i + .5) / n, h * (1 - f) + .05, u * (b * f + .06)); } } return; }
      T.pose(B(L, h + .3, .1), CLAIR, 0, h / 2 - .05, 0); for (const s of [-1, 1]) poteau(BOIS, s * L / 2, 0, h + .2, .12); for (const u of [-1, 1]) for (let i = 0; i < n; i++) T.pose(B(.09, .07, .07), TEINTES[i % 4], -L / 2 + L * (i + .5) / n, .35 + (h - .6) * ((i * 7 + (u > 0 ? 3 : 0)) % 10) / 10, u * .08); },
    // 11 panneau de jeux : un panneau plein entre deux poteaux, sans dessin
    (q, c) => { for (const s of [-1, 1]) poteau(BOIS, 0, s * .5, q[8], .08); T.pose(B(.05, .75, .92), c, 0, q[8] - .45, 0); },
    // 12 plots à enjamber : des rondins de hauteurs inégales, un tous les 90 cm le long du tracé, sinon quatre en ligne
    (q) => { const P = Array.isArray(q[14]) ? points(q[14], .9) : [-1.05, -.35, .35, 1.05].map(x => [x, 0, 0]); P.forEach((a, i) => { const h = [.2, .32, .26, .4][i % 4]; T.pose(Y(.17, h + .2, 6), CLAIR, a[0], a[1] + h / 2 - .1, a[2]); }); },
    // 13 planche sur ressorts
    (q, c) => { for (const s of [-1, 1]) T.pose(Y(.07, .5, 6), FER, s * .3, .08, 0); T.pose(B(q[6], .05, q[7]), c, 0, .34, 0); },
    // 14 trampoline au sol : un cadre et une toile sombre, à ras du sol
    (q) => { T.pose(B(q[6], .12, q[7]), FER, 0, .01, 0); T.pose(B(q[6] - .35, .13, q[7] - .35), TAPIS, 0, .012, 0); },
    // 15 table de jeu
    (q) => { T.pose(B(q[6], .05, q[7]), CLAIR, 0, q[8], 0); for (const s of [-1, 1]) for (const u of [-1, 1]) poteau(BOIS, s * (q[6] / 2 - .08), u * (q[7] / 2 - .08), q[8], .06); },
    // 16 pont mouvant : des planches pendues entre quatre poteaux, deux cordes pour se tenir
    (q) => { const L = q[6], w = .8, n = Math.max(3, Math.round((L - .3) / .45)); for (const s of [-1, 1]) for (const u of [-1, 1]) poteau(BOIS, s * L / 2, u * (w / 2 + .1), 1.3, .12);
      for (let i = 0; i < n; i++) { const f = (i + .5) / n; T.pose(B(.32, .05, w), CLAIR, -L / 2 + .15 + (L - .3) * f, .5 - .6 * f * (1 - f), 0); }
      for (const u of [-1, 1]) for (const s of [-1, 1]) tige(CORDE, s * L / 2, 1.25, u * (w / 2 + .1), 0, 1.05, u * (w / 2 + .1), .03); },
    // 17 passerelle de jeu : un plancher à 1,2 m entre quatre poteaux, deux garde-corps pleins
    (q, c) => { const L = q[6], w = q[7]; for (const s of [-1, 1]) for (const u of [-1, 1]) poteau(BOIS, s * (L / 2 - .05), u * w / 2, q[8]); T.pose(B(L, .07, w), BOIS, 0, 1.2, 0); for (const u of [-1, 1]) { T.pose(B(L, .05, .04), BOIS, 0, 1.95, u * w / 2); T.pose(B(L, .45, .03), c, 0, 1.55, u * w / 2); } },
  ];
  // les sols d'abord, puis les jeux et les tables posés dessus
  for (const q of d.s || []) { const V = q[9], I = q[10], p = new Float32Array(I.length * 3), g = new THREE.BufferGeometry(); I.forEach((i, n) => { p[n * 3] = V[i * 3]; p[n * 3 + 1] = V[i * 3 + 2] + (q[0] === 30 ? .08 : .06); p[n * 3 + 2] = -V[i * 3 + 1]; });
    g.setAttribute("position", new THREE.BufferAttribute(p, 3)); g.computeVertexNormals(); T.debut(q, q[1], q[3], -q[2], 0); T.pose(g, F.ton(q[5], q[6], q[7], .85)); T.fin(); }
  for (const q of d.j || []) { if (!J[q[0]]) continue; T.debut(q, q[1], q[3], -q[2], q[4] || 0); J[q[0]](q, TEINTES[Math.abs(Math.round(q[1] * 3 + q[2] * 7)) % 4]); T.fin(); }
  // une aire de pique-nique : une table et ses deux bancs d'un seul tenant
  for (const q of d.p || []) { T.debut(q, q[1], q[3], -q[2], q[4] || 0); T.pose(B(1.8, .05, .75), CLAIR, 0, .74, 0); for (const u of [-1, 1]) T.pose(B(1.8, .05, .26), CLAIR, 0, .45, u * .62);
    for (const s of [-1, 1]) { for (const u of [-1, 1]) tige(BOIS, s * .65, -.15, u * .82, s * .65, .72, u * .22, .06, .08); T.pose(B(.06, .05, 1.4), BOIS, s * .65, .41, 0); } T.fin(); }
}

export function fiche(q, F) {
  const m = (v, n = 1) => `${F.fmt(v, n)} m`;
  if (q[0] >= 30) return {titre: SOLS[q[0] - 30], lignes: [["Surface", `${F.fmt(q[4])} m², d'après le contour d'OpenStreetMap`], ["Teinte", q[8] ? "celle de la photo aérienne de l'IGN" : "supposée : les arbres ou leur ombre cachent le sol sur la photo aérienne"]],
    note: `Son contour et son revêtement viennent d'OpenStreetMap (${OSM}). La nappe est posée sur le sol du LiDAR HD de l'IGN ; son épaisseur, quelques centimètres, n'est là que pour la voir.`};
  if (q[0] === 20) return {titre: "Aire de pique-nique", lignes: [["Table", "1,8 m, avec ses deux bancs : dessin type"], ["Sens", "inconnu (dessinée face à l'est)"]],
    note: `OpenStreetMap (${OSM}) signale ici une aire de pique-nique, sans table relevée à moins de 10 m. La table est un dessin type : son nombre, ses dimensions et son sens sont supposés. Le sol vient du LiDAR HD de l'IGN.`};
  const g = q[0], s = q[9] || 0, talus = g === 0 && Array.isArray(q[14]), rampe = g === 10 && Array.isArray(q[14]), contour = !!(s & 1) && (q[5] === 5 || q[5] === 9), ages = (q[12] || "").split("-");
  const long = [0, 4, 5, 6, 8, 9, 10, 12, 16, 17].includes(g), large = [4, 5, 6].includes(g) || rampe || (g === 10 && q[7] > 1.2);
  return {titre: rampe ? "Rampe d'escalade" : NOMS[g] + (talus ? " de talus" : ""), lignes: [
    ["Nom ou thème", q[13] || null],
    ["Genre", rampe ? "mur d'escalade, d'après OpenStreetMap" : null],
    ["Forme", rampe ? "couchée sur le talus : supposée, d'après la pente du sol" : talus ? "couché sur le talus : supposé, d'après la pente du sol" : null],
    ["Place", (q[5] === 5 || q[5] === 8) && !(s & 1) ? "au centre du contour d'OpenStreetMap" : null],
    ["Longueur", long ? `${m(q[6])}, ${s & 1 ? (contour ? "d'après le contour d'OpenStreetMap" : "d'après le tracé d'OpenStreetMap") : "supposée"}` : null],
    ["Largeur", large ? `${m(q[7])}, ${contour ? "d'après le contour d'OpenStreetMap" : "supposée"}` : null],
    [g === 0 ? "Hauteur du départ" : "Hauteur", talus || rampe || [9, 12, 14].includes(g) ? null : `${m(q[8])}, ${s & 2 ? "d'après les points du LiDAR autour du jeu" : s & 4 ? "d'après OpenStreetMap" : "supposée"}`],
    ["Dénivelé", (g === 0 || g === 8 || rampe) && Math.abs(q[10] || 0) >= .3 ? `${m(Math.abs(q[10]))}, mesuré sur le sol du LiDAR` : null],
    ["Sièges", (g === 1 || g === 3) && q[10] ? `${q[10]}, d'après OpenStreetMap` : null],
    ["Sens", [14, 15].includes(g) || ((g === 9 || g === 12) && Array.isArray(q[14])) ? null : SENS[q[5] || 0]],
    ["Matière", [null, "bois, d'après OpenStreetMap", "métal, d'après OpenStreetMap"][q[11] || 0]],
    ["Âges", ages[0] && ages[1] ? `de ${ages[0]} à ${ages[1]} ans` : ages[0] ? `à partir de ${ages[0]} ans` : ages[1] ? `jusqu'à ${ages[1]} ans` : null]],
    note: `Sa place et son genre viennent d'OpenStreetMap (${OSM}) ; le sol, du LiDAR HD de l'IGN, ${s & 2 ? "qui n'a vu de ce jeu que quelques points : ils en donnent la hauteur" : "qui n'a pas vu ce jeu"}. Sa forme est un dessin type et ses teintes sont imaginées : seules les mesures dites ci-dessus sont relevées.`};
}
