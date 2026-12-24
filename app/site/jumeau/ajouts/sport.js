// Chantier « sport » (couches/ajouts/sport.json, écrit par app/scripts/ajouts/sport.py) : ce que les terrains de la maquette n'avaient pas encore.
// Mâts d'éclairage relevés au LiDAR, morceaux de grillage et de pare-ballons que le LiDAR voit, modules des skateparks, agrès de plein air.
// Tout est à sa place ; ce qui est mesuré et ce qui est supposé est dit dans chaque fiche. Les terrains, leurs lignes, buts, filets et paniers sont dessinés par objets.js.
const GALVA = [.30, .31, .32], SOMBRE = [.05, .055, .06], VERRE = [.62, .62, .56], BETON = [.42, .41, .39], VERT = [.03, .09, .05], BOIS_CLAIR = [.36, .26, .15];
const AGRES = ["Agrès de plein air", "Barre fixe", "Barres parallèles", "Échelle horizontale", "Poutre d'équilibre", "Appuis pour pompes", "Banc à abdominaux", "Espalier", "Marches", "Panneau du parcours sportif", "Sangle d'équilibre"];

export function dessine(T, d, F) {
  const {B, Y, prisme} = F;
  // 1. Les mâts : [x, y, altitude, hauteur, cap de la herse, largeur de la herse, fût vu, distance au terrain, mâts de même hauteur autour, herse : 2 largeur et sens mesurés, 1 largeur seule, 0 rien]
  for (const q of d.mats || []) { const [x, y, z, h, cap, L] = q, rangs = h < 14 ? 1 : h < 20 ? 2 : 3, n = Math.max(2, Math.round(L / .55)), r = .08 + h * .006; T.debut({k: "m", q}, x, z, -y, cap);
    T.pose(B(r * 3.2, .12, r * 3.2), BETON, 0, .06); T.pose(Y(r, h - .25, 6, r * .45), GALVA, 0, (h - .25) / 2);
    for (let i = 0; i < rangs; i++) { const yb = h - .22 - i * .62; T.pose(B(.07, .07, L), GALVA, .1, yb);
      for (let j = 0; j < n; j++) { const zz = (j + .5) / n * L - L / 2; T.pose(B(.2, .3, Math.min(.42, L / n * .8)), SOMBRE, .24, yb, zz, 0, 0, -.45); T.pose(B(.02, .24, Math.min(.36, L / n * .7)), VERRE, .34, yb - .05, zz, 0, 0, -.45); } }
    T.fin(); }
  // 2. Les parois : [x0, y0, x1, y1, altitude 0, altitude 1, hauteur, genre]. Des poteaux et des lisses : le grillage lui-même, ajouré, n'est pas dessiné.
  for (const q of d.grilles || []) { const [x0, y0, x1, y1, z0, z1, h, g] = q, lg = Math.hypot(x1 - x0, y1 - y0), dz = z1 - z0, pas = h > 4.5 ? 4.5 : 2.6, n = Math.max(1, Math.round(lg / pas)), c = g === 0 ? VERT : GALVA, e = h > 4.5 ? .1 : .07, lisses = Math.max(2, Math.round(h / 1.3)); T.debut({k: "g", q}, (x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2, Math.atan2(y1 - y0, x1 - x0));
    for (let i = 0; i <= n; i++) { const u = i / n - .5; T.pose(B(e, h, e), c, u * lg, u * dz + h / 2); }
    for (let i = 0; i <= lisses; i++) T.pose(B(Math.hypot(lg, dz), .035, .035), g === 0 ? VERT : SOMBRE, 0, Math.max(.06, i / lisses * h - .02), 0, 0, 0, Math.atan2(dz, lg));
    T.fin(); }
  // 3. Les modules de skatepark : [x, y, altitude du pied (le dessus de la dalle que objets.js dessine), cap, longueur, largeur, [hauteurs le long du module], skatepark, relevé pour tenir sur la dalle]
  for (const q of d.modules || []) { const [x, y, z, cap, L, l, p] = q; T.debut({k: "s", q, n: (d.parcs || [])[q[7]]}, x, z, -y, cap);
    if (p.length === 1) T.pose(B(L, p[0], l), BETON, 0, p[0] / 2);
    else { const c = [[-L / 2, 0], [-L / 2, p[0]]]; p.forEach((v, i) => c.push([((i + .5) / p.length - .5) * L, v])); c.push([L / 2, p[p.length - 1]], [L / 2, 0]); T.pose(prisme(c, -l / 2, l / 2), BETON, 0, 0, 0, -Math.PI / 2); }      // le profil en long, relevé, tiré sur la largeur
    T.fin(); }
  // 4. Les agrès : [x, y, altitude, cap, genre, longueur, largeur, hauteur, source (0 tout supposé, 1 hauteur au LiDAR, 2 place, hauteur et sens au LiDAR, 3 sens du tracé d'OpenStreetMap), aire]
  for (const q of d.agres || []) { const [x, y, z, cap, k, L, l, h] = q, a = L / 2, b = l / 2, po = (px, pz, ph = h, r = .045) => T.pose(Y(r, ph, 5), GALVA, px, ph / 2, pz), bx = (lg, py, pz = 0, px = 0, c = GALVA) => T.pose(B(lg, .045, .045), c, px, py, pz), bz = (lg, py, px = 0, c = GALVA) => T.pose(B(.045, .045, lg), c, px, py, 0);
    T.debut({k: "a", q, n: q[9] >= 0 ? (d.aires || [])[q[9]] : null}, x, z, -y, cap);
    if (k === 0 && l < .6 || k === 1) { po(-a, 0); po(a, 0); bx(L, h - .04); }                                                  // deux poteaux, une barre
    else if (k === 0) { const m = Math.max(1, Math.round(L / 2.4)); for (let i = 0; i <= m; i++) for (const s of [-1, 1]) po((i / m - .5) * L, s * b); for (const s of [-1, 1]) bx(L, h - .04, s * b); for (let i = 0; i <= m; i++) bz(l, h - .04, (i / m - .5) * L); if (h > 1.8) bx(L, h * .55, -b); }      // un portique type aux dimensions relevées
    else if (k === 2) { for (const s of [-1, 1]) { po(-a * .8, s * b); po(a * .8, s * b); bx(L, h - .03, s * b); } }
    else if (k === 3) { for (const s of [-1, 1]) { po(-a, s * b); po(a, s * b); bx(L, h - .04, s * b); } const m = Math.max(3, Math.round(L / .38)); for (let i = 1; i < m; i++) bz(l, h - .04, (i / m - .5) * L); }
    else if (k === 4) { T.pose(B(L, .12, Math.max(.12, l)), BOIS_CLAIR, 0, h); for (const s of [-1, 1]) T.pose(B(.12, h, .14), GALVA, s * a * .8, h / 2); }
    else if (k === 5) { for (const [px, ph] of [[-a * .6, h * .6], [a * .6, h]]) { po(px, -b, ph, .035); po(px, b, ph, .035); bz(l, ph - .03, px); } }
    else if (k === 6) { T.pose(B(L, .05, l * .8), BOIS_CLAIR, 0, h * .55, 0, 0, 0, .28); po(a * .95, -b * .7, h, .035); po(a * .95, b * .7, h, .035); bz(l * .8, h - .03, a * .95); po(-a * .9, 0, h * .25, .035); }
    else if (k === 7) { po(-a, 0); po(a, 0); const m = Math.max(4, Math.round(h / .28)); for (let i = 1; i <= m; i++) bx(L, i / m * h - .04); }
    else if (k === 8) { for (let i = 0; i < 3; i++) T.pose(B(L / 3, h * (i + 1) / 3, l), BOIS_CLAIR, (i - 1) * L / 3, h * (i + 1) / 6); }
    else if (k === 9) { po(0, 0, h, .04); T.pose(B(.04, h * .34, l), [.16, .22, .26], .05, h * .8); }                               // un panneau sans texte
    else { po(-a, 0, h + .2, .08); po(a, 0, h + .2, .08); T.pose(B(L, .015, .05), [.55, .40, .08], 0, h); }                            // la sangle tendue entre deux poteaux
    T.fin(); }
}

export function fiche(o, F) {
  const {fmt} = F, q = o.q, osm = "OpenStreetMap (© les contributeurs, ODbL)", ign = "LiDAR HD de l'IGN";
  if (o.k === "m") { const hs = q[9] ?? 2; return {titre: "Mât d'éclairage de terrain de sport",
    lignes: [["Hauteur", `${fmt(q[3], 1)} m, mesurée au LiDAR`], ["Herse de projecteurs", hs ? `${fmt(q[5], 1)} m de large, mesurée` : `tête trop ramassée pour être mesurée : largeur type de ${fmt(q[5], 1)} m`], ["Fût", q[6] ? "vu par le LiDAR" : "non vu par le LiDAR : le mât est placé sous sa herse"], ["Terrain le plus proche", q[7] < .5 ? "au bord" : `à ${fmt(q[7], 1)} m`], ["Mâts de même hauteur autour", q[8] ? String(q[8]) : "aucun : ce mât isolé est moins sûr"]],
    note: `Relevé sur le ${ign} : un amas de points haut, étroit et isolé, à moins de 40 m d'un terrain d'${osm}. Sa place et sa hauteur sont mesurées${hs === 2 ? ", la largeur et le sens de sa herse aussi" : hs === 1 ? ", la largeur de sa herse aussi ; le sens de la herse est supposé" : " ; la largeur et le sens de sa herse sont supposés"}. Le nombre de projecteurs, leur forme et le côté qu'ils éclairent (celui du terrain le plus proche) sont supposés.`}; }
  if (o.k === "g") return {titre: ["Grillage de court de tennis", "Pare-ballons", "Clôture haute de terrain de sport"][q[7]],
    lignes: [["Hauteur", `${fmt(q[6], 1)} m, mesurée au LiDAR`], ["Longueur vue", `${fmt(Math.hypot(q[2] - q[0], q[3] - q[1]))} m`]],
    note: `Le ${ign} voit ici une paroi mince, alignée sur le bord d'un terrain d'${osm} : sa place, sa longueur et sa hauteur sont mesurées. Le LiDAR traverse presque toujours les grillages : seul le morceau qu'il a vu est dessiné, pas le tour entier du terrain. Les poteaux et les lisses sont un dessin type ; le grillage lui-même, trop fin, n'est pas dessiné.`};
  if (o.k === "s") { const p = q[6], a = Math.min(...p), b = Math.max(...p);
    return {titre: "Module de skatepark", lignes: [["Skatepark", o.n || null], ["Longueur", `${fmt(q[4], 1)} m`], ["Largeur", `${fmt(q[5], 1)} m`], ["Hauteur", p.length > 1 ? `de ${fmt(a, 1)} à ${fmt(b, 1)} m le long du module, mesurée au LiDAR` : `${fmt(b, 1)} m, mesurée au LiDAR`], ["Relevé pour tenir sur la dalle", q[8] > .2 ? `${fmt(q[8], 1)} m` : null]],
      note: `Ce que le ${ign} voit dépasser du sol dans ce skatepark, dont le contour vient d'${osm} : un muret, une table, un plan incliné ou une barre. Sa place, son rectangle et sa hauteur au-dessus du sol voisin sont mesurés ; sa forme exacte et sa teinte de béton sont supposées.${q[8] > .2 ? ` La maquette dessine le skatepark comme une dalle plate, au niveau du haut de son sol : le module est posé dessus, ${fmt(q[8], 1)} m plus haut que son vrai pied.` : ""} Les bols et les courbes de béton, que le LiDAR classe comme du sol, ne sont pas redessinés, ni ce qui se trouve au fond d'un bol.`}; }
  const k = q[4], s = q[8], aire = q[9] >= 0;
  return {titre: aire ? "Agrès de plein air" : AGRES[k],
    lignes: [["Hauteur", `${fmt(q[7], 1)} m, ${s === 1 || s === 2 ? "mesurée au LiDAR" : "supposée"}`], ["Longueur", k === 9 ? null : `${fmt(q[5], 1)} m, ${aire || s === 2 && (k === 0 || k === 3 || k === 4) || s === 3 && k === 10 ? "mesurée" : "supposée"}`], ["Agrès de l'aire", aire ? o.n || null : null]],
    note: aire ? `Dans cette aire d'agrès d'${osm}, le ${ign} voit ce volume : sa place, sa longueur, sa largeur et sa hauteur sont mesurées. Le portique dessiné est une forme type : les barres réelles ne sont pas relevées.`
      : `${k === 9 ? "Ce panneau" : "Cet agrès"} est relevé dans ${osm}${k ? ", avec son genre" : ", sans son genre : c'est un portique type"}. ${s === 2 ? `Le ${ign} le voit à moins de 2 m du point relevé : sa place, sa hauteur et son sens sont mesurés.` : s === 1 ? `Sa place est celle d'OpenStreetMap ; sa hauteur est mesurée sur le ${ign} ; son sens est supposé.` : s === 3 ? `Sa place et son sens${k === 10 ? ", comme sa longueur," : ""} viennent du tracé d'OpenStreetMap ; sa hauteur est supposée.` : k === 9 ? "Sa place est celle d'OpenStreetMap ; ses dimensions et son sens sont supposés, et il est dessiné sans texte." : "Sa place est celle d'OpenStreetMap. Le LiDAR ne le voit pas : ses dimensions et son sens sont supposés."} Sa forme est un dessin type.`};
}
