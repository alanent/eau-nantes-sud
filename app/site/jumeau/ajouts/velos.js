// Chantier « velos » : les stationnements pour vélos d'OpenStreetMap que Nantes Métropole n'a pas relevés (couches/ajouts/velos.json, écrit par app/scripts/ajouts/velos.py).
// Un objet = un stationnement : [x, y, z, genre, n, places, cap, sens, pente, couvert, accès, L, l, h, mesures, nom, contour] ; voir l'en-tête du script.
// La place et le nombre de places viennent d'OpenStreetMap ; les formes sont des modèles types (arceau de 0,8 m, un pour deux places, un tous les 0,9 m), sans marque ni lettrage.
const PAS = .9, PAS_POT = 1.5, TROTTOIR = .07;      // comme le reste du mobilier, tout est posé 7 cm au-dessus du sol du LiDAR : le trottoir de la maquette est relevé ; les pieds descendent dessous
export function dessine(T, d, F) {
  const {B, Y, THREE, prisme} = F, ALU = [.45, .46, .46], GRIS = [.16, .17, .18], TOLE = [.30, .31, .32], VERRE = [.10, .15, .17], PORTE = [.36, .38, .37];
  const tube = (r, h) => new THREE.CylinderGeometry(r, r, h, 3, 1, true);      // un tube à trois pans, sans bouts : 6 triangles
  const arceau = (x, y, k = 1) => { const w = .38 * k, h = .8 * k, r = .022 + .01 * k; T.pose(tube(r, h + .2), ALU, x, y + h / 2 - .1, -w); T.pose(tube(r, h + .2), ALU, x, y + h / 2 - .1, w); T.pose(tube(r, 2 * w + r), ALU, x, y + h, 0, Math.PI / 2); };
  const rang = (n, pas, p, f) => { for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * pas; f(x, p * x); } };
  for (const q of d.v) { const [x, y, z, g, n, , cap, , pc, , , L, l, h, , , ct] = q, p = pc / 100, a = cap * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a);
    T.debut(q, x, z + TROTTOIR, -y, a);                                         // l'avant de l'objet (x) suit la rangée
    const tour = ct && ct.map(([e, m]) => [e * ca + m * sa, e * sa - m * ca]);      // le contour d'OpenStreetMap, tourné dans le repère de l'objet
    if (g === 0) rang(n, PAS, p, (u, v) => arceau(u, v));
    else if (g === 5) rang(n, PAS, p, (u, v) => arceau(u, v, .3));   // points d'attache : de petits anneaux au sol
    else if (g === 1) rang(n, PAS_POT, p, (u, v) => { T.pose(Y(.05, 1.2, 5), GRIS, u, v + .4); T.pose(B(.05, .05, .36), ALU, u, v + .72); });
    else if (g === 2) { const k = Math.max(2, Math.round(L / 1.2) + 1), t = Math.atan(p);      // une barre sur ses pieds, qui suit la pente ; une lisse basse quand c'est un râtelier bas
      T.pose(B(L, .05, .05), ALU, 0, h, 0, 0, 0, t); if (h < .6) T.pose(B(L, .04, .04), ALU, 0, .14, 0, 0, 0, t);
      for (let i = 0; i < k; i++) { const u = (i / (k - 1) - .5) * (L - .1); T.pose(tube(.03, h + .2), ALU, u, p * u + h / 2 - .1, 0); } }
    else if (g === 3) {                                              // abri fermé : tôle en bas, vitrage au-dessus, toit plat
      if (tour) { T.pose(prisme(tour, -.2, 1.1), TOLE); T.pose(prisme(tour, 1.1, h - .1), VERRE); T.pose(prisme(tour, h - .1, h), GRIS); }
      else { T.pose(B(L, 1.3, l), TOLE, 0, .45); T.pose(B(L - .06, h - 1.2, l - .06), VERRE, 0, (h + 1.) / 2); T.pose(B(L + .2, .1, l + .2), GRIS, 0, h - .05); } }
    else if (g === 4) { rang(n, L / n, 0, u => { T.pose(B(L / n - .05, h + .15, l), PORTE, u, h / 2 - .075); }); T.pose(B(L + .08, .06, l + .08), GRIS, 0, h); }      // boxes : une caisse par vélo
    else if (g === 6) { rang(n, PAS, p, (u, v) => arceau(u, v));     // un toit sur quatre poteaux, au-dessus des arceaux
      if (tour) T.pose(prisme(tour, h - .1, h), GRIS); else T.pose(B(L, .1, l), GRIS, 0, h - .05);
      for (const [u, v] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) T.pose(B(.08, h + .1, .08), GRIS, u * (L / 2 - .15), h / 2 - .1, v * (l / 2 - .15)); }
    T.fin(); }
}
const ACCES = [null, "libre", "toléré", "réservé aux clients", "privé", "réservé aux abonnés", "sur autorisation", "réservé aux visiteurs", "réservé aux étudiants et au personnel"];
const SENS = ["inconnue", "le long de la rue la plus proche, supposée", "le long de la façade voisine, supposée", "celle du tracé d'OpenStreetMap", "mesurée au LiDAR", "lue sur la photo aérienne", "côte à côte avec le stationnement voisin, supposée"];
export function fiche(q, F) {
  const [, , , g, n, places, , o, , couv, acc, L, l, h, m, nom] = q, f = v => F.fmt(v, 1), s = k => k > 1 ? "s" : "";
  const titre = (n > 1 ? ["Arceaux à vélos", "Potelets à vélos", , , "Boxes à vélos", "Points d'attache pour vélos", "Arceaux à vélos sous abri"] : ["Arceau à vélos", "Potelet à vélos", , , "Box à vélos", "Point d'attache pour vélos", "Arceau à vélos sous abri"])[g] || ["", "", "Râtelier à vélos", "Abri à vélos fermé"][g];
  const taille = m & 1 ? "d'après le tracé d'OpenStreetMap" : m & 32 ? "approximatives : le LiDAR ne voit qu'une partie du toit" : m & 2 ? "mesurées au LiDAR" : m & 8 ? "lues sur la photo aérienne" : "supposées";
  const piece = ["arceau", "potelet", null, null, "box", "anneau", "arceau"][g], pluriel = ["arceaux", "potelets", null, null, "boxes", "anneaux", "arceaux"][g];
  const parPiece = g === 4 || g === 5 ? 1 : 2, voulu = places ? Math.ceil(places / parPiece) : 0;
  const dessin = !piece ? null : `${n} ${n > 1 ? pluriel : piece}` + (!places ? ", nombre supposé" : n < voulu ? " seulement : la rangée dessinée est plus courte que la vraie" : parPiece === 2 ? ", un pour deux places" : "");
  return {titre, lignes: [
    ["Nom", nom || null],
    ["Genre", m & 16 ? "non précisé par OpenStreetMap : des arceaux sont supposés" : null],
    ["Places", places ? `${places}, d'après OpenStreetMap` : "nombre non relevé"],
    ["Dessiné", dessin],
    ["Couvert", couv === 2 ? null : couv === 0 ? "non" : g === 3 || g === 4 || g === 6 ? "oui" : "oui d'après OpenStreetMap ; ce qui le couvre n'est pas dessiné ici"],
    ["Accès", ACCES[acc]],
    ["Longueur", g !== 2 ? null : `${f(L)} m` + (m & 1 ? ", d'après le tracé d'OpenStreetMap" : L < (places ? Math.min(10, Math.max(1.2, places * .35)) : 2) - .2 ? " seulement : la barre dessinée s'arrête avant un mur ou une marche du terrain" : places ? ", supposée d'après le nombre de places" : ", supposée")],
    ["Dimensions", g === 3 || g === 4 || g === 6 ? `${f(L)} m sur ${f(l)} m, ${taille}` : null],
    ["Hauteur", g === 3 || g === 4 || g === 6 ? `${f(h)} m, ${m & 4 ? "mesurée au LiDAR" : "supposée"}` : null],
    ["Orientation", o === 4 && m & 32 ? "approximative, d'après le LiDAR" : SENS[o]]],
    note: "Sa place" + (places ? " et son nombre de places viennent" : " vient") + " d'OpenStreetMap (© les contributeurs d'OpenStreetMap, ODbL) ; le sol, du LiDAR HD de l'IGN" + (m & 8 ? " ; ses dimensions, de la photo aérienne de l'IGN. " : ". ")
      + ["La forme est un arceau type de 0,8 m de haut, un tous les 0,9 m : elle est supposée.", "La forme est un potelet type de 1 m, un tous les 1,5 m : elle est supposée.", "La forme est une barre type : elle est supposée.", "L'abri est dessiné fermé, tôle et vitrage : son aspect est supposé.", "Les boxes sont des caisses types, une par vélo : leur aspect est supposé.", "Les anneaux sont dessinés plus gros qu'en vrai pour rester visibles : leur forme est supposée.", "Le toit est une dalle type sur quatre poteaux ; les arceaux dessous sont un modèle type, un tous les 0,9 m."][g]};
}
