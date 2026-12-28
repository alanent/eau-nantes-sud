// Chantier : les grues de chantier présentes le jour du vol du LiDAR HD (couches/ajouts/grues.json, écrit par app/scripts/ajouts/grues.py).
// Mesurés dans le nuage de points : la place du fût, son côté et son orientation quand il se voit, la hauteur et l'épaisseur de la flèche, sa portée, sa direction ce jour-là,
// le relèvement de son bout, la contre-flèche, le sommet, le côté de la cabine quand il est net.
// Supposés (forme type) : la teinte, le dessin du treillis, la forme de la cabine, le lest, le chariot, le crochet, le massif au pied.
// Une ligne : [x, y, altitude du pied, cap de la flèche (degrés, 0 = est, sens inverse des aiguilles), hauteur sous flèche près du fût, épaisseur au fût, épaisseur au bout, portée, contre-flèche, sommet, côté du fût,
//   fût (1 vu et mesuré, 2 vu mais côté supposé, 0 non vu), vue deux fois, angle des faces du fût par rapport à la flèche (degrés, sens inverse des aiguilles), relèvement du bout de la flèche, cabine (1 à gauche, -1 à droite, 0 non vue), 1 si la grue du nouvel hôpital a été déplacée vers l'ouest]
const JAUNE = [.56, .36, .03], ROUGE = [.36, .05, .035], BETON = [.42, .41, .38], CLAIR = [.60, .60, .57];
const teinte = q => (Math.abs(Math.round(q[0] * 7 + q[1] * 13)) % 3 ? JAUNE : ROUGE), pointe = q => q[9] - q[4] - q[5] > 2;
export function dessine(T, d, F) {
  const {B, Y, ACIER, NOIR, VITRE} = F;
  // une barre de section e entre deux points du repère de l'objet (x vers le bout de la flèche, y vers le haut, z vers la droite)
  const barre = (c, e, x0, y0, z0, x1, y1, z1) => { const dx = x1 - x0, dy = y1 - y0, dz = z1 - z0, L = Math.hypot(dx, dy, dz); T.pose(B(L, e, e), c, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, 0, Math.atan2(-dz, dx), Math.asin(dy / L)); };
  for (const q of d.g) { const [x, y, z, cap, hb, e0, e1, av, ar, hs, lf, , , af = 0, rel = 0, cab = 0] = q, c = teinte(q), a = lf / 2, w = .65, ht = hb - 1.3; T.debut(q, x, z, -y, cap * Math.PI / 180);
    // le fût, tourné de son angle propre (la flèche tourne, lui non) : un point (px, pz) du carré va en R(px, pz)
    const th = af * Math.PI / 180, co = Math.cos(th), si = Math.sin(th), R = (px, pz) => [px * co + pz * si, pz * co - px * si], diag = (x0, z0, y0, x1, z1, y1) => { const [ax, az] = R(x0, z0), [bx, bz] = R(x1, z1); barre(c, .11, ax, y0, az, bx, y1, bz); };
    T.pose(B(lf + 3.2, .7, lf + 3.2), BETON, 0, .15, 0, 0, th);      // le massif au pied
    for (const [sx, sz] of [[1, 1], [1, -1], [-1, -1], [-1, 1]]) { const [mx, mz] = R(sx * a, sz * a); T.pose(B(.2, ht, .2), c, mx, ht / 2, mz, 0, th); }      // quatre montants et des diagonales en zigzag
    const n = Math.max(4, Math.round(ht / Math.max(4.2, lf * 2.4))), p = ht / n;
    for (let i = 0; i < n; i++) { const y0 = i * p, y1 = y0 + p, s = i % 2 ? 1 : -1; diag(-s * a, a, y0, s * a, a, y1); diag(s * a, -a, y0, -s * a, -a, y1); diag(a, s * a, y0, a, -s * a, y1); diag(-a, -s * a, y0, -a, s * a, y1); }
    const [ex, ez] = R(a - .35, 0); T.pose(Y(.03, ht - 1, 4), ACIER, ex, ht / 2, ez);      // l'échelle, d'un trait
    T.pose(Y(a * 1.25, 1.3, 10), ACIER, 0, hb - .65);      // la couronne qui tourne
    T.pose(B(lf * .8, e0 + .5, Math.min(lf * .62, 1.3)), c, 0, hb + (e0 + .5) / 2);      // la tourelle, dans l'épaisseur de la flèche
    const g = cab === -1 ? 1 : -1, zc = g * (a + 1.05);      // la cabine, du côté où le LiDAR la montre (à gauche quand il ne le montre pas : le cas le plus fréquent ici), et ses vitres
    T.pose(B(1.9, 2.1, 1.5), CLAIR, a + .5, hb - 1.15, zc); T.pose(B(.08, 1.2, 1.3), VITRE, a + 1.47, hb - .95, zc); T.pose(B(1.5, 1.1, .08), VITRE, a + .6, hb - .9, zc + g * .77);
    // la flèche : deux membrures basses, une membrure haute qui descend vers le bout, des diagonales sur les deux flancs, des traverses dessous ; le tout relevé vers le bout, comme mesuré
    const x0 = lf * .4, m = Math.max(6, Math.round((av - x0) / 3.6)), pas = (av - x0) / m, bas = u => hb + .1 + rel * u / av, haut = u => hb + e0 + (e1 - e0) * (u - x0) / (av - x0) + rel * u / av;
    barre(c, .2, 0, bas(0), w, av, bas(av), w); barre(c, .2, 0, bas(0), -w, av, bas(av), -w); barre(c, .22, x0, haut(x0), 0, av - .4, haut(av), 0); barre(c, .14, av - .4, haut(av), 0, av, bas(av) + .1, 0);
    for (let i = 0; i < m; i++) { const u0 = x0 + i * pas, u1 = u0 + pas, um = (u0 + u1) / 2;
      barre(c, .1, u0, bas(u0), w, um, haut(um), 0); barre(c, .1, um, haut(um), 0, u1, bas(u1), w); barre(c, .1, u0, bas(u0), -w, um, haut(um), 0); barre(c, .1, um, haut(um), 0, u1, bas(u1), -w);
      if (i % 2 === 0) T.pose(B(.1, .1, 2 * w), c, u1, bas(u1), 0); }
    // la contre-flèche : deux poutres, un plancher, un garde-corps, le treuil et le lest au bout
    T.pose(B(ar, .34, .2), c, -ar / 2, hb + .17, w); T.pose(B(ar, .34, .2), c, -ar / 2, hb + .17, -w); T.pose(B(ar - .6, .06, 2 * w), ACIER, -ar / 2, hb + .36, 0);
    for (const s of [1, -1]) { T.pose(B(ar - 1, .05, .05), c, -ar / 2, hb + 1.4, s * (w + .1)); for (let u = 1.5; u < ar - .5; u += 3.2) T.pose(B(.05, 1.05, .05), c, -u, hb + .88, s * (w + .1)); }
    T.pose(B(1.9, 1.3, 1.2), ACIER, -Math.min(ar * .45, 7), hb + 1.03, 0); const lest = Math.min(3.2, ar * .2);
    T.pose(B(lest, 2.5, 2 * w + .5), BETON, -ar + lest / 2 + .25, hb - .55, 0); T.pose(B(.06, 2.52, 2 * w + .52), ACIER, -ar + lest / 2 + .25, hb - .55, 0);
    if (pointe(q)) {      // une pointe au-dessus de la tourelle (vue au LiDAR) et ses tirants (tracé type)
      barre(c, .2, .8, hb + e0, w * .8, 0, hs, 0); barre(c, .2, .8, hb + e0, -w * .8, 0, hs, 0); barre(c, .2, -1.2, hb + .3, 0, 0, hs, 0);
      barre(ACIER, .07, 0, hs, 0, av * .55, haut(av * .55), 0); barre(ACIER, .07, 0, hs, 0, -ar + 1.5, hb + .4, 0); }
    else T.pose(B(.5, .5, .5), c, 0, hs - .25);
    // le chariot rangé près du fût, crochet relevé (place supposée : la position hors service)
    const xc = Math.min(av * .25, lf + 7), yc = bas(xc) - .1; T.pose(B(1.5, .3, 2 * w + .2), ACIER, xc, yc - .2, 0); T.pose(Y(.02, 5, 4), NOIR, xc, yc - 2.8, 0); T.pose(B(.5, .7, .25), c, xc, yc - 5.6, 0); T.pose(Y(.1, .5, 5, .03), NOIR, xc, yc - 6.2, 0);
    T.fin(); }
}
const ROSE = ["l'est", "le nord-est", "le nord", "le nord-ouest", "l'ouest", "le sud-ouest", "le sud", "le sud-est"];
export function fiche(q, F) {
  const [, , , cap, hb, , , av, ar, hs, lf, vu, deux, , rel = 0, cab = 0, place = 0] = q, m = v => `${F.fmt(v, 1)} m`;
  return {titre: "Grue de chantier", lignes: [["Hauteur sous la flèche", `${m(hb)} près du fût, mesurée au LiDAR`], ["Sommet", `${m(hs)} au-dessus du sol, mesuré`], ["Portée de la flèche", `${m(av)}, mesurée`], ["Contre-flèche", `${m(ar)}, mesurée`],
      ["Bout de la flèche", rel >= .5 ? `${m(rel)} plus haut que près du fût, mesuré : la flèche est cintrée vers le haut` : null],
      ["Flèche tournée vers", `${ROSE[((Math.round(cap / 45) % 8) + 8) % 8]}, le jour du vol`], ["Forme", pointe(q) ? "avec une pointe au-dessus de la flèche ; les tirants sont un tracé type" : "flèche à plat, sans pointe au-dessus"],
      ["Fût", vu === 1 ? `vu au LiDAR : environ ${m(lf)} de côté, mesuré` : vu ? `vu au LiDAR ; côté de ${m(lf)} supposé` : `non vu par le LiDAR ; posé sous la tourelle, dans l'axe de la flèche ; côté de ${m(lf)} supposé`],
      ["Cabine", cab ? `à ${cab === 1 ? "gauche" : "droite"} de la flèche, comme la montre le LiDAR ; sa forme est supposée` : null],
      ["Vue deux fois", deux ? "la flèche a tourné de quelques degrés entre deux passages de l'avion ; on montre le passage le plus net" : null]],
    note: place ? "Le chantier de l'ouest de l'île, à côté du nouvel hôpital. Cette grue a la forme et la taille d'une grue mesurée en mars-avril 2024 sur l'hôpital, alors en construction ; elle est posée ici, 100 m plus à l'ouest, d'après le signalement d'un utilisateur du jumeau. "
      + "Sa place, sa direction et le nombre de grues d'aujourd'hui ne sont donc pas mesurés. Source de la forme : LiDAR HD de l'IGN."
      : "Cette grue était là le jour du vol du LiDAR HD de l'IGN (mars-avril 2024) : elle a pu être démontée depuis. Sa place, ses hauteurs, sa portée et la direction de sa flèche ce jour-là sont mesurées dans le nuage de points. "
      + "La teinte, le dessin du treillis, la cabine, le lest, le chariot, le crochet et le massif au pied sont supposés (forme type). Source : LiDAR HD de l'IGN."};
}
