// Chantier « voirie » (couches/ajouts/voirie.json, écrit par app/scripts/ajouts/voirie.py) : glissières de sécurité, entrées de parking, totems d'autopartage,
// bennes et points d'apport, stations de mesure. La place de chaque objet vient d'OpenStreetMap, son altitude du LiDAR ; les formes sont des formes types,
// sans lettrage ni marque, et chaque fiche dit ce qui est mesuré et ce qui est supposé. Les champs de chaque ligne sont décrits en tête du script.
const R = Math.PI / 180, GALVA = [.40, .41, .42], BETON = [.38, .37, .34], OMBRE = [.012, .012, .016], SOMBRE = [.07, .075, .08], CLAIR = [.50, .51, .49], PETROLE = [.035, .13, .16], BAC = [.045, .075, .06],
  BRUN = [.17, .095, .045], JAUNE = [.36, .28, .06], BLANC = [.66, .66, .63], BITUME = [.02, .02, .022], FONTE = [.10, .10, .105];

export function dessine(T, d, F) {
  const {B, Y, S, BOIS, PIERRE, BRONZE} = F, t = d.t || [], debut = (g, q, cap = 0) => T.debut({g, q, t}, q[0], q[2], -q[1], cap * R);
  // les glissières : un poteau à chaque point (tous les 4 m), une lisse de l'un à l'autre, qui suit la pente
  for (const q of d.gl || []) { const h = q[3], bois = q[5], c = bois ? BOIS : GALVA, p = q[7], P = [[0, 0, 0]]; for (let i = 0; i < p.length; i += 3) P.push([p[i], p[i + 2], -p[i + 1]]);
    debut("gl", q);
    for (let i = 0; i < P.length; i++) { const a = P[i], b = P[Math.min(i + 1, P.length - 1)], o = P[Math.max(i - 1, 0)], ry = Math.atan2(-(b[2] - o[2]), b[0] - o[0]);
      T.pose(bois ? B(.16, h + .25, .16) : B(.1, h + .25, .1), c, a[0], a[1] + (h - .35) / 2, a[2], 0, ry);
      if (i === P.length - 1) break;
      const v = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(...v);
      T.pose(bois ? B(l + .16, .2, .12) : B(l + .1, .3, .15), c, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + h - (bois ? .12 : .15), (a[2] + b[2]) / 2, 0, Math.atan2(-v[2], v[0]), Math.asin(v[1] / l)); }
    T.fin(); }
  // les entrées de parking : un portique bas de béton, l'ouverture sombre au fond ; x regarde vers le dedans du parking
  for (const q of d.pk || []) { const sens = q[4] || 0, hc = q[5] || 2.1, w = 3, H = hc + .3, D = sens === 2 ? .6 : 1.4;
    debut("pk", q, q[3]);
    for (const s of [-1, 1]) T.pose(B(D, H + .4, .22), BETON, -D / 2, (H - .4) / 2, s * (w / 2 + .11));
    T.pose(B(D + .1, .3, w + .64), BETON, -D / 2 - .05, hc + .15, 0); T.pose(B(.06, hc + .4, w), OMBRE, sens === 2 ? -.28 : -D + .45, (hc - .4) / 2, 0);
    if (sens !== 2) T.pose(B(.2, H + .4, w + .44), BETON, .1, (H - .4) / 2, 0);
    T.fin(); }
  // les totems d'autopartage : une lame haute, le long de la rue
  for (const q of d.ap || []) { debut("ap", q, q[3]); T.pose(B(.7, .05, .34), SOMBRE, 0, .025, 0); T.pose(B(.5, 2.25, .12), PETROLE, 0, 1.175, 0); T.pose(B(.52, .36, .14), CLAIR, 0, 1.95, 0); T.fin(); }
  // les bennes : une borne à biodéchets, ou un bac roulant à quatre roues ; x regarde la rue
  for (const q of d.bn || []) { const g = q[4] || 0; debut("bn", q, q[3]);
    if (g === 2) { T.pose(B(.75, 1.15, .8), CLAIR, 0, .575, 0); T.pose(B(.8, .1, .85), BRUN, 0, 1.2, 0); T.pose(B(.04, .26, .5), SOMBRE, .38, .93, 0); }
    else { T.pose(B(.76, .9, 1.24), BAC, 0, .63, 0); T.pose(B(.84, .09, 1.32), g === 3 ? JAUNE : SOMBRE, 0, 1.125, 0); for (const a of [-1, 1]) for (const b of [-1, 1]) T.pose(Y(.09, .06, 6), FONTE, a * .27, .09, b * .5, Math.PI / 2); }
    T.fin(); }
  // les stations de mesure, selon leur forme
  for (const q of d.st || []) { const f = q[4], m = q[5] || 0, h = q[6] || 0, w = q[10] || 2.5, l = q[11] || 3; debut("st", q, q[3]);
    if (f === 0 || m === 3) { const a = .9, b = .6, L = Math.hypot(a, b);                      // la boucle : un losange de traits de scie, et le regard du compteur
      for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) T.pose(B(L + .08, .04, .09), BITUME, sx * a / 2, .05, sz * b / 2, 0, Math.atan2(sx * sz * b, a));
      T.pose(B(.42, .04, .42), FONTE, 0, .05, b + .55); }
    if (f === 1) { T.pose(B(.14, h, .14), SOMBRE, 0, h / 2, f === 1 && m === 3 ? -1.2 : 0); T.pose(B(.17, .2, .2), CLAIR, 0, h - .16, m === 3 ? -1.2 : 0); }
    else if (f === 2 && q[13] === 2) { T.pose(B(.05, .05, .34), GALVA, 0, h, .17); T.pose(B(.24, .4, .3), CLAIR, 0, h, .42);      // fixé à un poteau de la ligne aérienne, dessiné par le chantier « rail » : le boîtier seul, au bout d'une patte
      if (m === 5) { T.pose(Y(.015, .45, 5), GALVA, 0, h + .42, .42); T.pose(S(.07, 6), SOMBRE, 0, h + .66, .42); } }
    else if (f === 2) { T.pose(Y(.06, h, 6, .04), GALVA, 0, h / 2, 0); T.pose(B(.24, .4, .3), CLAIR, .17, Math.min(h - .35, 3.2), 0);
      if (m === 5) { T.pose(Y(.015, .45, 5), GALVA, 0, h + .22, 0); T.pose(S(.07, 6), SOMBRE, 0, h + .46, 0); } }
    else if (f === 3) { T.pose(B(.46, .1, .86), BETON, 0, .05, 0); T.pose(B(.4, h - .1, .8), CLAIR, 0, .1 + (h - .1) / 2, 0); T.pose(B(.44, .05, .84), SOMBRE, 0, h + .02, 0); }
    else if (f === 4) { if (q[12]) T.pose(Y(.3, q[12] + .6, 8), FONTE, 0, -(q[12] + .6) / 2, 0);      // au bord d'un quai : un tube descend jusqu'au fond (supposé)
      T.pose(B(w, h + .2, l), CLAIR, 0, (h - .2) / 2, 0); T.pose(B(w + .2, .08, l + .2), SOMBRE, 0, h + .04, 0); T.pose(B(.04, Math.min(1.95, h - .2), .85), SOMBRE, w / 2 + .01, Math.min(1.95, h - .2) / 2, 0);
      if (m === 4) { T.pose(Y(.03, 1., 5), GALVA, w / 4, h + .58, l / 4); T.pose(S(.09, 6), GALVA, w / 4, h + 1.1, l / 4); } }
    else if (f === 5) { for (const a of [-1, 1]) for (const b of [-1, 1]) T.pose(Y(.025, 1.3, 5), GALVA, a * .2, .65, b * .18); T.pose(B(.5, .45, .46), BLANC, 0, 1.52, 0); T.pose(B(.6, .05, .56), BLANC, 0, 1.77, 0); }
    else if (f === 6) { const e = Math.min(h - .2, 2.6); T.pose(Y(.22, h + 4, 8), FONTE, 0, (h - 4) / 2, 0); T.pose(Y(.25, .08, 8), SOMBRE, 0, h + .04, 0); T.pose(B(.03, e, .2), BLANC, .23, h - .1 - e / 2, 0); }
    else if (f === 7) { T.pose(B(.14, h + .2, .42), PIERRE, 0, (h - .2) / 2, 0); T.pose(B(.02, .22, .26), BRONZE, .08, h - .25, 0); }
    else if (f === 8) { T.pose(Y(.045, h, 6, .03), GALVA, 0, h / 2, 0); T.pose(B(.5, .025, .025), GALVA, 0, h - .25, 0); T.pose(B(.025, .025, .5), GALVA, 0, h - .25, 0); T.pose(B(.34, .12, .015), SOMBRE, -.08, h + .08, 0, 0, .6); T.pose(S(.035, 6), GALVA, 0, h, 0); }
    T.fin(); }
}

const OSM = "© les contributeurs d'OpenStreetMap, ODbL", LIDAR = "LiDAR HD de l'IGN";
const MESURE = ["non précisée", "le passage des vélos", "le passage des piétons", "le passage des vélos et des piétons", "la qualité de l'air", "la qualité de l'air et le vent", "le temps qu'il fait", "la direction du vent", "le niveau de l'eau", "le niveau des plus hautes eaux connues", "la circulation"],
  TITRE = ["Station de mesure", "Compteur de vélos", "Compteur de piétons", "Compteur de vélos et de piétons", "Station de mesure de l'air", "Capteur d'air et de vent", "Station météo", "Girouette", "Mesure du niveau de l'eau", "Repère de crue", "Capteur de trafic"],
  FORME = ["boucle noyée dans le sol : le losange et le regard sont des formes types (supposées)", "borne type (supposée)", "mât et boîtier types (supposés)", "armoire type (supposée)", "cabine, d'après son contour dans OpenStreetMap", "abri blanc sur pieds, forme type (supposée)",
    "pieu planté dans l'eau, forme type ; l'échelle blanche est supposée", "stèle type (supposée) : le vrai repère n'est pas relevé", "mât à girouette type (supposé)"];

export function fiche(o, F) {
  const {g, q, t} = o, n = (v, k = 1) => F.fmt(v, k), nom = i => (i && t[i - 1]) || null;
  if (g === "gl") return {titre: q[5] ? "Glissière de sécurité en bois" : "Glissière de sécurité",
    lignes: [["Longueur", `${n(q[6], 0)} m, d'après le tracé`], ["Hauteur", `${n(q[3])} m, ${q[4] ? "mesurée au LiDAR" : "supposée"}`], ["Matière", q[5] ? "bois, d'après OpenStreetMap" : "acier, supposée"], ["Poteaux", `${q[7].length / 3 + 1}, un tous les 4 m (supposé)`]],
    note: `Son tracé vient d'OpenStreetMap (${OSM}) ; chaque poteau est posé sur le sol du ${LIDAR}. La lisse et les poteaux sont une forme type : la vraie glissière n'est pas relevée.`};
  if (g === "pk") { const dep = q[10] || 0;
    return {titre: ["Entrée de parking", "Entrée de parking souterrain", "Entrée de parking à étages"][q[7] || 0],
      lignes: [["Nom", nom(q[9])], ["Accès", [null, "privé", "réservé aux clients", "ouvert au public", "fermé", "réservé aux taxis"][q[8] || 0]], ["Hauteur libre", `${n(q[5] || 2.1)} m, ${q[6] ? "d'après OpenStreetMap" : "supposée"}`], ["Largeur", "3 m, supposée"],
        ["Sens", ["supposé : le portique regarde la rue la plus proche", "d'après le contour du parking dans OpenStreetMap", "d'après la façade la plus proche, sur la carte des bâtiments", "d'après la voie d'accès tracée dans OpenStreetMap", "d'après la rampe que le LiDAR a relevée : l'entrée est au bas de la pente"][q[4] || 0]],
        ["Place", dep >= .3 ? `ramenée de ${n(dep)} m contre la façade` : null]],
      note: `Sa place vient d'OpenStreetMap (${OSM}), son altitude du ${LIDAR}. Le portique de béton est une forme type : ${q[4] === 4 ? "la vraie entrée et sa porte ne sont pas relevées ; la rampe, elle, est dans le relief du LiDAR" : "la vraie entrée, sa porte et sa rampe ne sont pas relevées"}.`}; }
  if (g === "ap") { const dep = q[7] || 0;
    return {titre: "Station d'autopartage",
      lignes: [["Nom", nom(q[6])], ["Réseau", nom(q[5]) && `${nom(q[5])}, d'après OpenStreetMap`], ["Voitures", q[4] ? `${q[4]} place${q[4] > 1 ? "s" : ""}, d'après OpenStreetMap` : null], ["Totem", "2,3 m de haut, forme type (supposée)"],
        ["Place", dep ? `ramené de ${n(dep)} m ${[null, "au bord de la place de stationnement, côté trottoir", "au bord de la chaussée", "au bord de la place tracée dans OpenStreetMap, côté trottoir"][q[8] || 1]} (supposé)` : q[9] ? "au point donné par OpenStreetMap, qui le dit à préciser" : "au point donné par OpenStreetMap"]],
      note: `La station vient d'OpenStreetMap (${OSM}). Le totem est une forme type, sans marque, tourné selon la rue la plus proche : sa vraie place sur le trottoir et les voitures ne sont pas relevées.`}; }
  if (g === "bn") { const k = q[4] || 0, hl = q[5] || 0;
    return {titre: ["Point d'apport de déchets", "Conteneur à ordures", "Borne à biodéchets", "Conteneur de tri"][k],
      lignes: [["Déchets", ["non précisés", "ordures ménagères, d'après OpenStreetMap", "déchets alimentaires, d'après OpenStreetMap", "emballages et papier, d'après OpenStreetMap"][k]], ["Forme", k === 2 ? "borne type de 1,25 m (supposée)" : "bac roulant type de 1,2 m (supposé)"],
        [`Vu au LiDAR`, hl ? `un objet haut de ${n(hl)} m à cet endroit` : "rien de net à cet endroit"], ["Sens", q[6] ? "d'après le contour tracé dans OpenStreetMap" : "tourné vers la rue la plus proche (supposé)"]],
      note: `Sa place vient d'OpenStreetMap (${OSM}), son altitude du ${LIDAR}. Le conteneur est une forme type : le vrai modèle, sa taille et son nombre ne sont pas relevés.`}; }
  const f = q[4], m = q[5] || 0, h = q[6] || 0;
  return {titre: TITRE[m],
    lignes: [["Nom", nom(q[8])], ["Mesure", m ? `${MESURE[m]}, d'après OpenStreetMap` : "non précisée dans OpenStreetMap"], ["Sens compté", [null, "un sens", "les deux sens"][q[9] || 0]], ["Forme", q[13] === 2 ? "boîtier type (supposé)" : FORME[f] + (m === 3 ? ", avec une boucle au sol" : "")],
      ["Support", [null, "un lampadaire, d'après OpenStreetMap : seul un mât type est dessiné", "un poteau de la ligne aérienne du tramway, d'après OpenStreetMap : seul le boîtier est dessiné, le poteau a son propre dessin", "un poteau de caténaire, d'après OpenStreetMap : seul un mât type est dessiné"][q[13] || 0]],
      ["Hauteur", f === 0 ? null : q[13] === 2 ? `boîtier à ${n(h)} m du sol, supposé` : f === 6 && q[7] ? `${n(h)} m au-dessus de l'eau le jour du relevé, d'après un ouvrage que le LiDAR voit à moins de 2,5 m du point` : `${n(h)} m, ${q[7] ? "mesurée au LiDAR" : "supposée"}`], ["Emprise", f === 4 ? `${n(q[10])} m sur ${n(q[11])} m, d'après OpenStreetMap` : null], ["Pied", q[12] ? `posée au niveau du quai (LiDAR) ; le tube qui descend de ${n(q[12])} m vers l'eau est supposé` : null]],
    note: `Sa place vient d'OpenStreetMap (${OSM}), son altitude du ${LIDAR}. ${f === 0 ? "Sur place, on ne voit souvent que des traits de scie dans le bitume : l'appareil est sous la chaussée." : f === 7 ? "Le repère lui-même n'est pas relevé : la stèle est une forme type." : f === 4 ? "Son emprise vient d'OpenStreetMap ; sa hauteur et son aspect sont supposés." : "L'appareil lui-même n'est pas relevé : ce qui est dessiné est une forme type."}`};
}
