// Les lieux marquants qu'on visite, avec leurs portes dans la ville. Le reste (lieux.js, lieux/) n'est chargé qu'à la première visite.
// Repère d'un lieu : origine (E, N) en mètres dans le repère du jumeau, azimut du regard en entrant, altitude du sol intérieur ;
// x va vers la droite, v vers le fond. L'azimut est compté depuis l'est, dans le sens inverse des aiguilles d'une montre.
export function cadre(E, N, az, base) { const a = az * Math.PI / 180, I = [Math.cos(a), Math.sin(a)], u = [I[1], -I[0]]; return {base, angle: Math.atan2(u[1], u[0]), I, monde: (x, v) => [E + u[0] * x + I[0] * v, -(N + u[1] * x + I[1] * v)], local: (X, Z) => { const e = X - E, n = -Z - N; return [e * u[0] + n * u[1], e * I[0] + n * I[1]]; }}; }
/** portes : [x, v, altitude du seuil dehors, sens d'entrée (0 : droit devant), x et v de la même porte vue du dedans]. On ressort par la plus proche. */
const lieu = (cle, titre, noms, ori, portes) => { const P = cadre(...ori), l = {cle, titre, noms, ori, portes: [], entrees: []}; for (const [x, v, y = P.base, tour = 0, xi = x, vi = v] of portes) { const s = Math.sin(tour), c = Math.cos(tour), [X, Z] = P.monde(x, v), [Xs, Zs] = P.monde(x - 2.4 * s, v - 2.4 * c), [X0, Z0] = P.monde(0, 0), [Xd, Zd] = P.monde(-s, -c); l.portes.push([X, y, Z]); l.entrees.push({dedans: [xi, vi], debut: [xi + 2.2 * s, vi + 2.2 * c, y - P.base], regard: [s, c], sortie: [Xs, y + .6, Zs, Math.atan2(Xd - X0, -(Zd - Z0))]}); } return l; };
export const LIEUX = [
  lieu("pommeraye", "Passage Pommeraye", ["pommeraye"], [635.1, 829.5, 151.4, 7.3], [[0, 0], [0, 102.8, 15.5, Math.PI], [20.6, 60.6, 11.38, -Math.PI / 2, 21, 56]]),
  lieu("cathedrale", "Cathédrale Saint-Pierre-et-Saint-Paul", ["cathédrale", "cathedrale"], [1282.33, 1345.46, 10.55, 18.9], [[0, 0]]),
  lieu("graslin", "Théâtre Graslin", ["graslin"], [393.75, 854.25, 85.4, 22.85], [[0, 0]]),
  lieu("palais", "Palais de justice", ["palais de justice", "palais_de_justice"], [410.7, 235.72, -84.34, 8.85], [[0, 0]]),
  lieu("nefs", "Les Nefs et les Machines de l'île", ["nefs", "machines de l'île", "elephant", "éléphant"], [148, 75, -76.49, 6.2], [[-3.4, 0], [5.75, 40, 6.2, -Math.PI / 2]]),
  lieu("musee", "Musée d'Arts", ["musée d'arts", "musee d'arts", "musee_arts", "beaux-arts"], [1571.37, 1449.9, 116.8, 19.42], [[0, 0]]),
  lieu("saint_nicolas", "Basilique Saint-Nicolas", ["saint-nicolas", "saint_nicolas"], [743.0, 1025.96, 88.9, 12.3], [[0, 0]]),
  lieu("sainte_croix", "Église Sainte-Croix", ["sainte-croix", "sainte_croix"], [1010.38, 1037.35, 3.8, 10.5], [[0, 0]]),
  lieu("memorial", "Mémorial de l'abolition de l'esclavage", ["mémorial de l'abolition", "memorial de l'abolition", "memorial_abolition"], [117.8, 410, 109.97, 3.4], [[71.3, -5.2, 3.4, -Math.PI / 2], [-22.05, -4.7, 7.42, 0, -20.3, -5.2]]),
  lieu("chateau", "Château, Grand Gouvernement", ["château", "chateau"], [1350.52, 1119.18, 157.5, 15.42], [[0, 0, 12.9]]),
  lieu("cigale", "La Cigale", ["la cigale", "cigale"], [401.87, 789.23, -72, 19.65], [[0, 0, 19.55]]),
  lieu("lieu_unique", "Le Lieu Unique", ["lieu unique", "lieu_unique"], [1652, 1023.21, -96, 8.2], [[0, 0]]),
  lieu("tour_lu", "Tour LU", ["tour lu", "tour_lu"], [1614.31, 1016, -30, 8.1], [[0, 0]]),
  lieu("nid", "Le Nid, bar de la tour Bretagne", ["le nid", "tour bretagne", "tour_bretagne"], [721, 1304.6, 130.3, 120.85], [[0, 12.5, 20.9, Math.PI, 6.3, -.7]]),
  lieu("cinematographe", "Le Cinématographe", ["cinématographe", "cinematographe"], [793.9, 1442.5, 155.3, 6.7], [[0, 0]]),
  lieu("cite_des_congres", "Cité des congrès, grand auditorium", ["cité des congrès", "cite des congres", "cite_des_congres"], [1858.62, 761.87, -63.25, 8.72], [[0, 0]]),
  lieu("gare_nantes", "Gare de Nantes", ["gare_mezzanine", "mezzanine de la gare"], [1893.77, 1222.53, -77.4, 8.5], [[1.82, 0, 8.45], [5.5, 149.05, 8.0, Math.PI], [85.2, 129.7, 8.1, -2.075]]),
  lieu("saint_donatien", "Basilique Saint-Donatien-et-Saint-Rogatien", ["saint-donatien", "saint_donatien", "donatien"], [1975.463, 2502.39, 51.813, 26.4], [[0, 0, 26.3]]),
  lieu("bon_port", "Église Notre-Dame-de-Bon-Port", ["bon-port", "bon_port", "bon port"], [-123.32, 529.94, 108.7, 12.4], [[0, 0, 12.2]]),
  lieu("immaculee", "Chapelle de l'Immaculée", ["immaculée", "immaculee", "minimes"], [1605.45, 1309.2, 15.7, 12.3], [[0, 0]]),
  lieu("maille_breze", "Le Maillé-Brézé", ["maillé-brézé", "maille-breze", "maille_breze", "maillé brézé"], [-331.3, 183.19, 223.52, 8.3], [[15.6, -.4, 7.1, -Math.PI / 2, 3, 0]]),
];
