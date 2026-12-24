// Chantier « quais » : ce qui est posé au bord de l'eau (couches/ajouts/quais.json, écrit par app/scripts/ajouts/quais.py).
// Places : OpenStreetMap. Altitudes : sol du LiDAR, tablier des ponts de la maquette, niveau fixe des biefs. Portique d'écluse : nuage du LiDAR. Les formes sont des modèles types, sans lettre ni pictogramme ; chaque fiche dit ce qui est mesuré et ce qui est supposé.
// Ce qui flotte sur la Loire (bouées de chenal, objets des pontons flottants) est dans balises.js.
const OSM = "© les contributeurs d'OpenStreetMap, ODbL", PI = Math.PI;
const ORANGE = [.75, .13, .02], BLANC = [.78, .78, .76], ROUGE = [.55, .03, .03], VERT = [.02, .25, .08], JAUNE = [.78, .52, .02], BLEU = [.03, .10, .38], GRIS = [.30, .31, .32], BETON = [.42, .41, .38], FONTE = [.045, .045, .05], PIEU = [.16, .12, .08];
const POSE = ["au sol", "au bord du quai", "sur un pont", "sur un ponton"], LUEUR = [[.05, .75, .2], [.85, .05, .04], [.9, .4, .03], [.9, .7, .05], [.85, .85, .8]], NOMFEU = ["vert", "rouge", "orange", "jaune", "blanc"];
const FORMES = ["Un losange jaune", "Deux losanges jaunes", "Un panneau rouge, blanc, rouge", "Un losange rouge et blanc", "Un losange rouge et blanc", "Un losange vert et blanc", "Un losange vert et blanc", "Un carré blanc bordé de rouge, barré", "Un carré blanc bordé de rouge", "Un carré bleu"];

/** Une bouée couronne dans son support, sur un poteau ; elle regarde vers l'avant. */
function couronne(T, F, y0 = 0) {
  const {B, Y, THREE} = F; T.pose(Y(.04, 1.05, 6), GRIS, 0, y0 + .52); T.pose(B(.1, .84, .84), ROUGE, 0, y0 + 1.42);
  for (let k = 0; k < 8; k++) T.pose(new THREE.TorusGeometry(.3, .07, 5, 2, PI / 4), k % 2 ? BLANC : ORANGE, .1, y0 + 1.42, 0, 0, PI / 2, k * PI / 4);
}
/** Un totem d'arrêt de navette fluviale : une lame sombre à tête claire. */
function totem(T, F, y0 = 0) { const {B} = F; T.pose(B(.3, .06, .7), GRIS, 0, y0 + .03); T.pose(B(.12, 2.2, .5), [.03, .09, .13], 0, y0 + 1.16); T.pose(B(.13, .4, .51), BLANC, 0, y0 + 2.46); T.pose(B(.14, .08, .52), [.02, .30, .32], 0, y0 + 2.2); }
/** Un demi-losange dressé, face vers l'avant : c = -1 la moitié gauche, 1 la droite. */
const demi = (F, c) => F.prisme([[.5, 0], [0, c * .5], [-.5, 0]], 0, .06);
/** Le panneau lui-même, centré en (x, y), tourné vers l'avant. */
function plaque(T, F, f, x, y) {
  const {B} = F, lz = (c, g, z) => T.pose(demi(F, c), g, x, y, z, 0, 0, PI / 2);
  if (f === 0) { lz(-1, JAUNE, 0); lz(1, JAUNE, 0); }
  else if (f === 1) for (const z of [-.55, .55]) { lz(-1, JAUNE, z); lz(1, JAUNE, z); }
  else if (f === 2) { T.pose(B(.06, .3, 1.2), ROUGE, x, y + .3); T.pose(B(.06, .3, 1.2), BLANC, x, y); T.pose(B(.06, .3, 1.2), ROUGE, x, y - .3); }
  else if (f <= 6) { const a = f <= 4 ? ROUGE : VERT, g = f % 2 === 0; lz(-1, g ? a : BLANC, 0)      /* la moitié blanche (ou verte) du côté de la passe */; lz(1, g ? BLANC : a, 0); }
  else { T.pose(B(.05, 1, 1), f === 9 ? BLEU : ROUGE, x - .03, y); T.pose(B(.05, f === 9 ? .5 : .76, f === 9 ? .5 : .76), BLANC, x, y); if (f === 7) T.pose(B(.055, .1, 1.02), ROUGE, x + .005, y, 0, PI / 4); }
}
/** Une bouée de navigation, posée sur l'eau (y = 0 à la surface). g : [type, couleur, forme, voyant]. */
function bouee(T, F, g, feu) {
  const {Y, S, B} = F, c = [VERT, ROUGE, JAUNE, GRIS][g[1]]; let h = 0;
  if (g[2] === 3) { T.pose(S(.4, 8), c, 0, .1); return; }
  if (g[2] === 4) { T.pose(Y(.09, 3.6, 6), c, 0, 1.2); h = 3; }
  else { T.pose(Y(.75, .9, 10), c, 0, -.05);
    if (g[2] === 0) { T.pose(Y(.62, 1.5, 10, .12), c, 0, 1.15); h = 1.9; } else if (g[2] === 1) { T.pose(Y(.5, 1.3, 10), c, 0, 1.05); h = 1.7; } else { T.pose(Y(.2, 2.4, 8), c, 0, 1.6); h = 2.8; } }
  if (feu) { T.pose(Y(.1, .2, 6), LUEUR[Math.min(g[1] + (g[1] === 2 ? 1 : 0), 4)], 0, h + .1); h += .2; }
  if (g[3]) { T.pose(Y(.025, .5, 5), c, 0, h + .25); h += .5;
    if (g[3] === 1) T.pose(Y(.24, .42, 8, 0), c, 0, h + .21); else if (g[3] === 2) { T.pose(B(.06, .7, .1), c, 0, h + .25, 0, PI / 4); T.pose(B(.06, .7, .1), c, 0, h + .25, 0, -PI / 4); } else T.pose(Y(.2, .36, 8), c, 0, h + .18); }
}

export function dessine(T, d, F) {
  const {B, Y, S, ton} = F;
  for (const q of d.c || []) { const [x, y, cap, wg, wd, P, col] = q, z0 = P[1], c = ton(...col), w = wg + wd, zc = (wd - wg) / 2; T.debut({g: "c", q}, x, z0, -y, cap);      // une cale : des dalles qui suivent le sol relevé, du bas vers le haut
    const p1 = Math.max(.08, (P[3] - P[1]) / (P[2] - P[0])), l0 = 1.5 / p1, a0 = Math.atan(p1); T.pose(B(Math.hypot(l0, 1.5) + .1, .16, w), c, -l0 / 2, -.75 + .02, zc, 0, 0, a0);      // le bas, sous l'eau : prolongé selon la même pente (supposé)
    for (let i = 0; i + 3 < P.length; i += 2) { const s0 = P[i], h0 = P[i + 1] - z0, s1 = P[i + 2], h1 = P[i + 3] - z0; T.pose(B(Math.hypot(s1 - s0, h1 - h0) + .12, .16, w), c, (s0 + s1) / 2, (h0 + h1) / 2 + .02, zc, 0, 0, Math.atan2(h1 - h0, s1 - s0)); }
    T.fin(); }
  for (const q of d.s || []) { T.debut({g: "s", q}, q[0], q[2], -q[1], q[3]); couronne(T, F); T.fin(); }
  for (const q of d.e || []) { T.debut({g: "e", q}, q[0], q[2], -q[1], q[3]); totem(T, F); T.fin(); }
  for (const q of d.f || []) { const [x, y, z, h, , k, , dir] = q, L = LUEUR[k]; T.debut({g: "f", q}, x, z, -y, 0);      // un feu de rive : un fût, une lanterne de sa couleur
    if (h > 4) { T.pose(B(.9, .25, .9), BETON, 0, .12); T.pose(Y(.2, h - .6, 8, .13), BLANC, 0, (h - .6) / 2); T.pose(Y(.55, .06, 8), GRIS, 0, h - .62); T.pose(dir ? B(.4, .5, .4) : Y(.2, .5, 8), L, 0, h - .3); T.pose(Y(.24, .08, 8, .05), GRIS, 0, h - .02); }
    else { T.pose(Y(.07, h - .28, 6), BLANC, 0, (h - .28) / 2); T.pose(Y(.12, .24, 8), L, 0, h - .16); T.pose(Y(.14, .06, 8, .03), GRIS, 0, h - .02); }
    T.fin(); }
  for (const q of d.p || []) { const [x, y, z, cap, f, m, h, , , , n, maree] = q; T.debut({g: "p", q}, x, z, -y, cap);      // un panneau de navigation : accroché à la face d'un pont, ou en haut d'un poteau
    if (m === 2) plaque(T, F, f, .05, -.7);
    else { if (!n) { if (m === 6) T.pose(Y(.16, h + (maree ? 5 : 1.5), 8), PIEU, 0, (h - (maree ? 5 : 1.5)) / 2); else T.pose(Y(.05, h, 6), GRIS, 0, h / 2); }
      plaque(T, F, f, .1 + .001 * n, Math.max(.55, h - .5 - 1.08 * n)); }
    T.fin(); }
  for (const q of d.g || []) { const [x, y, cap, w, zh, , , pa, pl, z0, z1, zt] = q, a = .35, lf = w / 2 / Math.cos(a) + .1, H = zh + 3, VANT = [.05, .09, .08]; T.debut({g: "g", q}, x, zh, -y, cap);      // une porte d'écluse, le repère au haut des murs du sas
    if (zt) { const h = zt - zh, hb = Math.min(2.5, h * .2);      // sous un portique vu au LiDAR : une porte levante. Deux piles sur les murs, une traverse au sommet, la porte fermée entre les murs (formes supposées, emprise et sommet mesurés)
      for (const [a0, a1] of [[z0, Math.max(-w / 2, z0 + .8)], [Math.min(w / 2, z1 - .8), z1]]) T.pose(B(pl, h - hb + .6, a1 - a0), BETON, pa, (h - hb - .6) / 2, (a0 + a1) / 2);
      T.pose(B(pl + .3, hb, z1 - z0 + .3), BETON, pa, h - hb / 2, (z0 + z1) / 2); T.pose(B(.5, H, w + .5), VANT, pa, -H / 2, 0); }
    else for (const c of [-1, 1]) { T.pose(B(.4, H, lf), VANT, -w / 4 * Math.tan(a), -H / 2 - .25, c * w / 4, 0, c * a); T.pose(B(1., .1, lf), GRIS, -w / 4 * Math.tan(a), -.2, c * w / 4, 0, c * a); T.pose(Y(.22, H + .3, 8), VANT, 0, -H / 2 - .1, c * w / 2); }      // sans portique : deux vantaux busqués, la pointe vers l'amont (supposés)
    T.fin(); }
  for (const q of d.y || []) { T.debut({g: "y", q}, q[0], q[2], -q[1], 0); bouee(T, F, q[3], false); T.fin(); }
  for (const q of d.k || []) { const [x, y, z, cap, L, , h] = q, r = Math.min(.2, Math.max(.12, h * .22)), yb = Math.max(.45, h - r); T.debut({g: "k", q}, x, z, -y, cap);      // un canon : le fût sur son affût
    T.pose(Y(r, L, 10, r * .68), FONTE, 0, yb, 0, 0, 0, -PI / 2 + .06); T.pose(S(r * 1.05, 8), FONTE, -L / 2, yb - .03); T.pose(B(L * .5, .14, .46), F.BOIS, -L * .12, yb - r - .07); T.pose(B(L * .42, yb - r - .2, .4), F.BOIS, -L * .12, (yb - r - .14) / 2 + .03);
    for (const c of [-1, 1]) T.pose(Y(.3, .07, 10), F.BOIS, -L * .05, .3, c * .27, PI / 2); T.fin(); }
}

export function fiche(o, F) {
  const {fmt} = F, q = o.q, ngf = z => `${fmt(z, 1)} m NGF`;
  if (o.g === "s") { const m = q[4] % 10; return {titre: "Bouée de sauvetage", lignes: [["Posée", POSE[m]], ["Altitude du pied", ngf(q[2]) + (m === 2 ? ", celle du tablier du pont" : m === 3 ? ", celle du ponton dessiné" : ", lue sur le sol du LiDAR")], ["Tournée", q[4] >= 20 ? "vers le bord du pont le plus proche (supposé)" : q[4] >= 10 ? "sens inconnu : elle est dessinée tournée vers l'est" : m === 2 ? "vers le vide (supposé)" : "vers l'eau (supposé)"]],
    note: `Sa place vient d'OpenStreetMap (${OSM}). ${m === 1 ? "Le point tombait au pied du quai : elle est posée sur le sol le plus haut à moins de 1,5 m. " : m === 2 ? (q[4] >= 20 ? "" : "Elle est ramenée contre le bord du tablier de la maquette, dont elle était à moins de 2,5 m. ") : ""}Sa forme est un modèle type, de taille supposée : une bouée couronne orange et blanche dans son support, sur un poteau.`}; }
  if (o.g === "e") return {titre: "Embarcadère" + (q[5] ? " " + q[5] : ""), lignes: [["Réseau", q[6] || null], ["Altitude du pied", ngf(q[2]) + ", lue sur le sol du LiDAR"]],
    note: `La place et le nom de l'arrêt viennent d'OpenStreetMap (${OSM}). Le totem est un modèle type de 2,7 m, supposé : sans nom ni logo, et son sens n'est pas connu.`};
  if (o.g === "c") { const P = q[5], L = P.at(-2), dz = P.at(-1) - P[1], w = q[3] + q[4]; return {titre: q[8] || "Cale de mise à l'eau", lignes: [["Longueur hors de l'eau", q[11] ? `plus de ${fmt(L, 0)} m : seule cette part, dans la zone détaillée de la maquette, est dessinée` : `${fmt(L, 0)} m, le jour du vol du LiDAR`], ["Pente", `${fmt(100 * dz / L, 0)} %, mesurée au LiDAR`], ["Dénivelé", `${fmt(dz, 1)} m, de ${fmt(P[1], 1)} à ${fmt(P.at(-1), 1)} m NGF`],
      ["Largeur", q[7] === 2 ? `${fmt(w, 0)} m, d'après son contour dans OpenStreetMap` : w >= 19.5 ? "plus de 20 m (la bande relevée s'arrête à 10 m de chaque côté de l'axe)" : `${fmt(w, 0)} m : le sol de même niveau de part et d'autre de l'axe, au LiDAR`], ["Revêtement", ({concrete: "béton", metal: "métal", asphalt: "enrobé", paving_stones: "pavés"})[q[9]] ? ({concrete: "béton", metal: "métal", asphalt: "enrobé", paving_stones: "pavés"})[q[9]] + ", d'après OpenStreetMap" : null]],
      note: `Sa place vient d'OpenStreetMap (${OSM}). ${q[7] === 2 ? "Son axe et sa largeur viennent de son contour dans OpenStreetMap ; sa pente est lue" : "Son axe, sa pente et sa largeur sont lus"} sur le sol du LiDAR HD de l'IGN, là où la cale était hors de l'eau le jour du vol${q[7] === 2 ? "" : " : une bande de sol qui monte d'une pente régulière ; ses bords réels ne sont pas relevés"}. ${q[10] ? "Sa teinte est supposée : la photo aérienne n'y montre que des feuillages." : "Sa teinte est celle de la photo aérienne."}${q[11] ? " Elle continue au-delà de la zone détaillée de la maquette." : ""} Le bas, sous l'eau, est prolongé selon la même pente : supposé.`}; }
  if (o.g === "f") return {titre: "Feu de navigation " + NOMFEU[q[5]], lignes: [["Hauteur du support", `${fmt(q[3], 1)} m, ${q[4] ? "vue au LiDAR" : "supposée"}`], ["Élévation du feu", q[8] ? `${fmt(q[8], 0)} m au-dessus de l'eau, d'après OpenStreetMap` : null], ["Portée", q[9] ? `${fmt(q[9], 0)} milles marins, d'après OpenStreetMap` : null], ["Rythme", q[6] || null], ["Genre", q[7] ? "feu de direction" : null]],
    note: `Sa place, sa couleur${q[6] ? " et son rythme" : ""} viennent d'OpenStreetMap (${OSM}). ${q[4] ? "La hauteur est celle de ce que le LiDAR HD de l'IGN voit dépasser du sol à moins de 1,5 m de ce point : sans doute le support du feu, sans certitude. " : ""}Sa forme est un modèle type : un fût blanc et une lanterne. Il ne clignote pas dans la maquette.`};
  if (o.g === "p") { const m = q[5]; return {titre: "Panneau de navigation", lignes: [["Signifie", q[7] ? q[7][0].toLowerCase() + q[7].slice(1) : null], ["Vitesse", q[8] || null], ["Forme", FORMES[q[4]].toLowerCase()], ["Fixé", m === 2 ? "à la face du pont" : m === 6 ? "sur un pieu, dans l'eau" : q[10] ? "sur le poteau d'un autre panneau" : "sur un poteau"], ["Hauteur du support", m === 2 ? null : `${fmt(q[6], 1)} m, ${q[9] ? "mesurée au LiDAR" : "supposée"}`]],
      note: `Sa place et ce qu'il signifie viennent d'OpenStreetMap (${OSM}). C'est un panneau de la signalisation des voies navigables ; sa forme et ses couleurs sont celles de son genre, sa taille (1 m) est supposée et son pictogramme n'est pas dessiné. ${q[4] >= 3 && q[4] <= 6 ? `Le côté de la moitié ${q[4] <= 4 ? "rouge" : "verte"} n'est écrit nulle part : il est supposé, d'après la règle générale (${q[4] <= 4 ? "le blanc" : "le vert"} du côté de la passe). ` : ""}${m === 2 ? "Il est ramené sur le bord du tablier de la maquette, le milieu 0,7 m sous le dessus : hauteur supposée." : m === 6 ? "Son support est supposé : un pieu ; son sens n'est pas connu." : "Il regarde vers l'eau : supposé."}`}; }
  if (o.g === "g") return {titre: "Porte d'écluse" + (q[5] ? " · " + q[5].replace("Ecluse", "Écluse") : ""), lignes: [["Côté", q[6] ? "amont" : "aval"], ["Largeur du sas", `${fmt(q[3], 1)} m, mesurée au LiDAR entre les murs`], ["Haut des murs du sas", `${fmt(q[4], 1)} m NGF, mesuré au LiDAR`],
      ["Portique", q[11] ? `${fmt(q[10] - q[9], 1)} m de large et ${fmt(q[8], 1)} m de profond, mesuré au LiDAR` : null], ["Sommet du portique", q[11] ? `${fmt(q[11], 1)} m NGF, soit ${fmt(q[11] - q[4], 0)} m au-dessus des murs, mesuré au LiDAR` : null]],
    note: `Sa place vient d'OpenStreetMap (${OSM}). ` + (q[11] ? "Le LiDAR HD de l'IGN voit un portique au-dessus de la porte : sans doute celui d'une porte levante, qui monte entre deux piles. Sa largeur, sa profondeur et son sommet sont mesurés ; sa forme (deux piles et une traverse), sa teinte et la porte elle-même, dessinée fermée du haut des murs jusqu'à 3 m sous le zéro des altitudes, sont supposées."
      : "Le LiDAR ne voit pas les portes elles-mêmes : deux vantaux busqués sont dessinés, pointe vers l'amont, du haut des murs jusqu'à 3 m sous le zéro des altitudes. Leur forme, leur hauteur et leur position fermée sont supposées.")};
  if (o.g === "y") return {titre: "Bouée jaune", lignes: [["Forme", "sphérique, d'après OpenStreetMap"], ["Niveau de l'eau", ngf(q[2]) + ", fixe"]],
    note: `Sa place, sa couleur et sa forme viennent d'OpenStreetMap (${OSM}) : une marque spéciale, qui signale une zone particulière. Sa taille (0,8 m) est supposée. Elle flotte sur un bief dont le niveau ne change pas.`};
  return {titre: "Canon", lignes: [["Longueur", `${fmt(q[4], 1)} m, ${q[5] ? "mesurée au LiDAR, à 0,5 m près" : "supposée"}`], ["Hauteur", q[5] ? `${fmt(q[6], 1)} m, mesurée au LiDAR` : null], ["Sens", q[5] ? "celui de l'objet vu au LiDAR ; la bouche peut être de l'autre côté" : "supposé"]],
    note: `Sa place vient d'OpenStreetMap (${OSM}). Sa forme est un modèle type : un fût de fonte sur un affût de bois.`};
}
