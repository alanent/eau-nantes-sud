// Les tombes basses et les croix (couches/ajouts/cimetieres.json, écrit par app/scripts/ajouts/cimetieres.py).
// Les dalles sont relevées une à une, par un programme, sur la photo aérienne de l'IGN : place, orientation, dimensions et teinte en viennent ; leur hauteur est supposée. Environ une sur huit est fausse.
// Les croix, les oratoires et les statues votives viennent d'OpenStreetMap ; leur hauteur vient du LiDAR quand il les a vus, leur forme est une forme type. Aucun nom de défunt, aucune inscription.
export function dessine(T, d, F) {
  const {B, Y, THREE, lin, GRANIT, PIERRE, BOIS, ACIER, NOIR} = F, H = d.h, BAS = .3;      // les flancs descendent de 30 cm sous le sol, pour ne laisser aucun jour sur une pente
  // Une dalle : une boîte sans fond (dix triangles), longue de L vers l'avant, large de l.
  const dalle = (L, l) => { const x = L / 2, z = l / 2, P = [], N = [], f = (a, c, e, g, n) => { for (const p of [a, c, e, a, e, g]) { P.push(p[0], p[1], p[2]); N.push(n[0], n[1], n[2]); } };
    f([-x, H, -z], [-x, H, z], [x, H, z], [x, H, -z], [0, 1, 0]); f([x, -BAS, -z], [x, H, -z], [x, H, z], [x, -BAS, z], [1, 0, 0]); f([-x, -BAS, z], [-x, H, z], [-x, H, -z], [-x, -BAS, -z], [-1, 0, 0]);
    f([x, -BAS, z], [x, H, z], [-x, H, z], [-x, -BAS, z], [0, 0, 1]); f([-x, -BAS, -z], [-x, H, -z], [x, H, -z], [x, -BAS, -z], [0, 0, -1]);
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute("normal", new THREE.BufferAttribute(new Float32Array(N), 3)); return g; };
  const D = d.d; let k = 0;
  for (const [nom, x0, y0, z0, n] of d.cim) for (let i = 0; i < n; i++, k += 7) {
    const L = D[k + 4] / 10, l = D[k + 5] / 10, t = D[k + 6], q = {c: nom, L, l, h: H};
    const c = [.5 * lin((t >> 10 & 31) * 8 + 4) + .2, .5 * lin((t >> 5 & 31) * 8 + 4) + .19, .5 * lin((t & 31) * 8 + 4) + .17];      // la teinte de la photo, adoucie comme celle des monuments hauts
    T.debut(q, x0 + D[k] / 10, z0 + D[k + 2] / 100, -(y0 + D[k + 1] / 10), D[k + 3] * Math.PI / 180); T.pose(dalle(L, l), c); T.fin(); }
  for (const q of d.croix) { const [x, y, z, h, , genre, mat, cap] = q, c = [GRANIT, GRANIT, BOIS, ACIER][mat] || GRANIT; T.debut(q, x, z, -y, cap < 0 ? 0 : cap * Math.PI / 180);
    if (genre === 0) { const s = Math.min(3, h / 3.5), p = 1.05 * s, e = Math.max(.1, Math.min(.45, h * .055)), b = Math.min(2.4, Math.max(.45, h * .34));      // croix : deux marches, un dé, un fût, un bras ; le tout grandit avec la hauteur
      T.pose(B(1.3 * s, .2 * s, 1.3 * s), PIERRE, 0, .1 * s); T.pose(B(.9 * s, .25 * s, .9 * s), PIERRE, 0, .325 * s); T.pose(B(.55 * s, .6 * s, .55 * s), PIERRE, 0, .75 * s);
      T.pose(B(e, h - p, e), c, 0, (h + p) / 2); T.pose(B(e, e, b), c, 0, h - Math.max(b * .45, e)); }
    else if (genre === 2) { const p = h * .5, w = Math.min(1.6, Math.max(.4, h * .2)); F.socle(T, w, p, PIERRE); F.robe(T, c, p, h - p); }      // statue : un socle, une silhouette drapée, sans visage
    else { const w = Math.min(.8, Math.max(.45, h * .3)), t = Math.min(.5, h * .18);      // oratoire : un pilier, une niche sombre, un toit en pointe
      T.pose(B(w, h - t, w), PIERRE, 0, (h - t) / 2); T.pose(B(.04, (h - t) * .3, w * .55), NOIR, w / 2, (h - t) * .72); T.pose(Y(w * .8, t, 4, 0), GRANIT, 0, h - t / 2, 0, 0, Math.PI / 4); }
    T.fin(); }
}
export function fiche(q, F) {
  if (!Array.isArray(q)) return {titre: "Tombe", lignes: [["Lieu", q.c || null], ["Dalle", `${F.fmt(q.L, 1)} m sur ${F.fmt(q.l, 1)} m, relevée sur la photo aérienne`], ["Hauteur", `${F.fmt(q.h, 2)} m, supposée`]],
    note: "Dalle repérée par un programme sur la photo aérienne de l'IGN (BD ORTHO, 20 cm par pixel), dans le contour du cimetière de la BD TOPO : sa place, son orientation, ses dimensions et sa teinte viennent de la photo ; sa hauteur est supposée. Le repérage se trompe parfois : environ une dalle sur huit est une tache claire du sol prise pour une tombe. Les tombes sombres, à l'ombre ou sous les arbres ne sont pas relevées : il en manque beaucoup. Aucun nom n'est relevé."};
  const h = q[4] === 3 ? `${F.fmt(q[3], 1)} m, supposée : le LiDAR HD de l'IGN ne voit là qu'un socle ou un muret de ${F.fmt(q[9] || 0, 1)} m` : `${F.fmt(q[3], 1)} m, ${["supposée", "plus haut point vu par le LiDAR HD de l'IGN", "d'après OpenStreetMap"][q[4]] || "supposée"}`, mat = [null, "pierre", "bois", "métal"][q[6]];
  if (q[5] === 0) return {titre: "Croix", lignes: [["Hauteur", h], ["Matière", mat], ["Orientation", q[7] < 0 ? "supposée" : "d'après OpenStreetMap"]],
    note: "Sa place vient d'OpenStreetMap (© les contributeurs, ODbL). Sa forme est une forme type (marches, fût, bras) : le détail de la croix n'est pas relevé, et aucune inscription n'est dessinée. Une croix fine peut échapper au LiDAR : sa hauteur est alors supposée."};
  if (q[5] === 2) return {titre: q[8] || "Statue votive", lignes: [["Hauteur avec le socle", h], ["Matière", mat]],
    note: "Sa place vient d'OpenStreetMap (© les contributeurs, ODbL). Le socle et la silhouette sont des formes types, sans visage : la statue elle-même n'est pas relevée, et le partage entre socle et statue est supposé."};
  return {titre: "Oratoire", lignes: [["Nom", q[8] || null], ["Hauteur", h], ["Matière", mat]],
    note: "Sa place vient d'OpenStreetMap (© les contributeurs, ODbL). Sa forme est une forme type (pilier, niche, toit en pointe) : elle est supposée. Les statuettes logées dans les façades ne sont pas dessinées."};
}
