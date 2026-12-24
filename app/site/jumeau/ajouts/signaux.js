// Chantier « signaux » (couches/ajouts/signaux.json, écrit par app/scripts/ajouts/signaux.py) : panneaux routiers, ralentisseurs, portiques, poteaux électriques et de téléphone, postes et armoires électriques.
// Les places viennent d'OpenStreetMap, l'axe et la largeur des rues de la BD TOPO de l'IGN, le sol et quelques hauteurs du LiDAR HD. Un panneau se reconnaît à sa forme et à ses couleurs : aucun lettrage.
// Un poste relevé par un simple point n'est dessiné que là où le LiDAR voit une boîte ; un portique, que là où le LiDAR le voit (voir le script).
const NOMS = ["Panneau stop", "Panneau cédez le passage", "Panneau de danger", "Panneau d'interdiction", "Panneau de sens interdit", "Panneau d'obligation", "Panneau de stationnement interdit", "Panneau d'indication", "Panneau de priorité", "Panonceau", "Panneau d'entrée ou de sortie d'agglomération", "Panneau à messages variables", "Panneau", "Radar automatique"];
const RAL = ["Ralentisseur (bosse courte)", "Ralentisseur en dos d'âne", "Plateau surélevé", "Coussins berlinois", "Îlot central", "Écluse (rétrécissement de la chaussée)", "Chicane", "Ralentisseur"];
const RAD = Math.PI / 180;

export function dessine(T, d, F) {
  const {B, Y, THREE, ton} = F, BLANC = [.8, .8, .8], ROUGE = ton(196, 18, 28), BLEU = ton(0, 72, 160), JAUNE = ton(246, 196, 0), DOS = [.30, .31, .32], GALVA = [.40, .41, .42], SOMBRE = [.02, .02, .022], ENROBE = [.085, .085, .09], BORDURE = [.46, .46, .44];
  /** Un maillage fait d'une liste de triangles [x, y, z, x, y, z…], à facettes. */
  const geo = P => { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3)); g.computeVertexNormals(); return g; };
  const tube = (r, h, n = 5, r2 = r) => new THREE.CylinderGeometry(r2, r, h, n, 1, true);          // un mât sans ses deux bouts : deux fois moins de triangles
  /** Une plaque plane à l'abscisse x, tournée vers l'avant (face = 1) ou vers l'arrière (-1) : contour convexe [[z, y]…]. */
  const plaque = (c, x, face = 1) => { const P = []; for (let i = 1; i < c.length - 1; i++) { const t = [c[0], c[i], c[i + 1]], s = (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]); if ((s > 0) !== (face < 0)) t.reverse(); for (const [z, y] of t) P.push(x, y, z); } return geo(P); };
  const poly = (n, r, y, a0 = 0, k = 1) => Array.from({length: n}, (_, i) => [Math.cos(a0 + i * 2 * Math.PI / n) * r * k, y + Math.sin(a0 + i * 2 * Math.PI / n) * r * k]);
  const rect = (l, h, y, k = 0) => [[-l / 2 + k, y - h / 2 + k], [l / 2 - k, y - h / 2 + k], [l / 2 - k, y + h / 2 - k], [-l / 2 + k, y + h / 2 - k]];
  /** La bordure d'un panneau : l'anneau plan entre deux contours de même nombre de sommets, tourné vers l'avant. */
  const anneau = (c, e, x) => { const P = [], n = c.length; for (let i = 0; i < n; i++) { const j = (i + 1) % n, q = [[c[i], c[j], e[j]], [c[i], e[j], e[i]]]; for (const t of q) { const s = (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]); if (s > 0) t.reverse(); for (const [z, y] of t) P.push(x, y, z); } } return geo(P); };
  /** Les panneaux : hauteur de chaque forme, puis ses plaques centrées à la hauteur y : un dos gris, une bordure et un fond dans le même plan (rien ne se superpose). */
  const HAUT = [.7, .62, .62, .65, .65, .65, .65, .55, .75, .2, .4, 1., .6, .5];
  function forme(k, y, t) {
    const pan = (c, e, bord, fond) => { T.pose(plaque(c, -.012, -1), DOS); if (e) { T.pose(anneau(c, e, .012), bord); T.pose(plaque(e, .012), fond); } else T.pose(plaque(c, .012), fond); }, R3 = .8 * t / Math.sqrt(3);
    if (k === 0) { const r = .35 * t / Math.cos(Math.PI / 8); pan(poly(8, r, y, Math.PI / 8), poly(8, r * .9, y, Math.PI / 8), BLANC, ROUGE); }
    else if (k === 1 || k === 2) { const a = k === 1 ? -Math.PI / 2 : Math.PI / 2, yc = y + (k === 1 ? 1 : -1) * R3 * .25; pan(poly(3, R3, yc, a), poly(3, R3 * .6, yc, a), ROUGE, BLANC); }
    else if (k === 3) pan(poly(12, .325 * t, y), poly(12, .325 * t * .72, y), ROUGE, BLANC);
    else if (k === 4) { pan(poly(12, .325 * t, y), null, null, ROUGE); T.pose(B(.02, .11 * t, .46 * t), BLANC, .012, y); }
    else if (k === 5) pan(poly(12, .325 * t, y), poly(12, .325 * t * .93, y), BLANC, BLEU);
    else if (k === 6) pan(poly(12, .325 * t, y), poly(12, .325 * t * .76, y), ROUGE, BLEU);
    else if (k === 7) pan(rect(.55 * t, .55 * t, y), rect(.55 * t, .55 * t, y, .03 * t), BLANC, BLEU);
    else if (k === 8) pan(poly(4, .375 * t, y), poly(4, .375 * t * .78, y), BLANC, JAUNE);
    else if (k === 9) pan(rect(.55 * t, .2 * t, y), null, null, BLANC);
    else if (k === 10) { T.pose(anneau(rect(1., .4, y), rect(1., .4, y, .035), .012), ROUGE); T.pose(plaque(rect(1., .4, y, .035), .012), BLANC); T.pose(anneau(rect(1., .4, y), rect(1., .4, y, .035), -.012), ROUGE); T.pose(plaque(rect(1., .4, y, .035), -.012, -1), BLANC); }          // entrée d'un côté, sortie de l'autre
    else if (k === 11) { T.pose(B(.22, 1., 1.8), [.16, .16, .17], -.05, y); T.pose(B(.06, .8, 1.6), SOMBRE, .05, y); }
    else if (k === 13) { T.pose(B(.32, .5, .36), [.33, .34, .35], 0, y); T.pose(B(.06, .26, .24), SOMBRE, .15, y + .05); }
    else pan(rect(.6 * t, .6 * t, y), rect(.6 * t, .6 * t, y, .03 * t), [.45, .45, .45], BLANC);
  }
  for (const q of d.p || []) { const [x, y, z, cap, , , t, L] = q, bas = L[0] === 11 ? 3.2 : L[0] === 13 ? 2.6 : t < 1 ? 1.4 : 2.2, H = L.map(k => HAUT[k] * (k > 9 ? 1 : t)), tout = H.reduce((a, b) => a + b + .04, 0);
    T.debut({k: "p", q}, x, z, -y, cap * RAD); const r = L[0] === 11 ? .09 : .035, hm = bas + tout - (L[0] === 11 || L[0] === 13 ? .1 : H[0] * .3); T.pose(tube(r, hm + .3), GALVA, -.014 - r, hm / 2 - .15);
    let yy = bas + tout; for (let i = 0; i < L.length; i++) { yy -= H[i] / 2 + .02; forme(L[i], yy, t); yy -= H[i] / 2 + .02; } T.fin(); }

  /** Un tronc de pyramide posé sur la chaussée : long de l (x), large de w (z), haut de h, rampes de rx en long (r1 du côté +x, s'il diffère ; 0 : pas de rampe, le bout est droit) et de rz en travers, jupe de 25 cm sous le sol ; centré en (xc, zc). */
  const tronc = (P, l, w, h, rx, rz, xc = 0, zc = 0, r1 = rx) => { const a = [[-l / 2, -w / 2], [l / 2, -w / 2], [l / 2, w / 2], [-l / 2, w / 2]], b = [[-l / 2 + rx, -w / 2 + rz], [l / 2 - r1, -w / 2 + rz], [l / 2 - r1, w / 2 - rz], [-l / 2 + rx, w / 2 - rz]], v = ([x, z], y) => [x + xc, y, z + zc], quad = (p, q, r, s) => P.push(...p, ...q, ...r, ...p, ...r, ...s);
    quad(v(b[0], h), v(b[3], h), v(b[2], h), v(b[1], h)); for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; quad(v(a[i], 0), v(b[i], h), v(b[j], h), v(a[j], 0)); quad(v(a[i], -.25), v(a[i], 0), v(a[j], 0), v(a[j], -.25)); } };
  /** Les triangles blancs d'une rampe : n triangles, la base en bas de la rampe (x = xb), la pointe vers le haut (x = xh, hauteur h). */
  const dents = (P, n, w, xb, xh, h, zc = 0) => { const pas = w / n, b = Math.min(.8, pas * .62); for (let i = 0; i < n; i++) { const z = zc - w / 2 + pas * (i + .5), e = .02; P.push(xb + (xh - xb) * .08, h * .08 + e, z - b / 2, xb + (xh - xb) * .08, h * .08 + e, z + b / 2, xb + (xh - xb) * .92, h * .92 + e, z); } };
  for (const q of d.r || []) { const [x, y, z, cap, g, L, W, h, pl, pt, s] = q, C = [], M = [], K = []; T.debut({k: "r", q}, x, z + .01, -y, cap * RAD);
    if (g <= 2 || g === 7) { const rx = g === 2 ? Math.min(1.2, L * .25) : L * .42, n = Math.max(2, Math.min(6, Math.round(W / 1.4))), r0 = s & 16 ? 0 : rx, r1 = s & 32 ? 0 : rx;          // un bout qui rejoint un autre plateau (carrefour surélevé) : ni rampe ni triangles
      tronc(C, L, W, h, r0, 0, 0, 0, r1); if (r0) dents(M, n, W * .9, -L / 2, -L / 2 + rx, h); if (r1) dents(M, n, W * .9, L / 2, L / 2 - rx, h); }
    else if (g === 3) { for (const zc of W >= 5.5 ? [-W / 4, W / 4] : [0]) { tronc(C, L, 1.8, h, .6, .35, 0, zc); dents(M, 2, 1.1, -L / 2, -L / 2 + .6, h, zc); dents(M, 2, 1.1, L / 2, L / 2 - .6, h, zc); } }
    else if (g === 4) tronc(K, L, Math.max(.8, Math.min(1.6, W * .28)), h, .5, .08);
    else if (g === 5) { const e = Math.max(.5, Math.min(1.5, (W - 3.2) / 2)); for (const s of [-1, 1]) tronc(K, L, e, h, .8, .06, 0, s * (W / 2 - e / 2)); }
    else { const e = Math.max(.6, Math.min(1.8, W * .3)); for (const s of [-1, 1]) tronc(K, L / 2, e, h, .8, .06, s * L / 4, s * (W / 2 - e / 2)); }
    const rx = -Math.atan(pt / 1000), rz = Math.atan(pl / 1000); if (C.length) T.pose(geo(C), ENROBE, 0, 0, 0, rx, 0, rz); if (M.length) T.pose(geo(M), BLANC, 0, 0, 0, rx, 0, rz); if (K.length) T.pose(geo(K), BORDURE, 0, 0, 0, rx, 0, rz); T.fin(); }

  for (const q of d.g || []) { const [x1, y1, z1, x2, y2, z2, h] = q, L = Math.hypot(x2 - x1, y2 - y1), z = Math.min(z1, z2); T.debut({k: "g", q}, (x1 + x2) / 2, z, -(y1 + y2) / 2, Math.atan2(y2 - y1, x2 - x1));
    for (const u of [-L / 2, L / 2]) T.pose(B(.3, h + .4, .3), GALVA, u, h / 2 - .2); for (const dy of [-.08, -.62]) T.pose(B(L + .3, .1, .1), GALVA, 0, h + dy); const n = Math.max(2, Math.round(L / 1.2)); for (let i = 0; i <= n; i++) T.pose(B(.06, .5, .06), GALVA, -L / 2 + L * i / n, h - .35); T.fin(); }

  const BETON = [.36, .35, .33], BOISP = [.16, .11, .07], METAL = [.30, .31, .32];
  for (const q of d.e || []) { const [x, y, z, cap, h, , g, m] = q; T.debut({k: "e", q}, x, z, -y, cap * RAD); const mat = m || [1, 3, 2, 3][g];          // matière non relevée : béton pour l'électricité, bois pour le téléphone (supposé)
    if (mat === 3) T.pose(Y(.12, h + .3, 6, .08), BOISP, 0, h / 2 - .15); else if (mat === 2) T.pose(Y(.11, h + .3, 6, .07), METAL, 0, h / 2 - .15); else T.pose(Y(.2, h + .3, 4, .11), BETON, 0, h / 2 - .15, 0, 0, Math.PI / 4);
    if (g === 0) { T.pose(B(.08, .08, 1.1), METAL, 0, h - .3); for (const s of [-1, 1]) T.pose(tube(.035, .16, 4), [.5, .5, .48], 0, h - .18, s * .48); } T.fin(); }

  const TEINTES = [[.40, .39, .34], ton(58, 92, 70), [.28, .28, .29], [.68, .68, .66], ton(96, 70, 50)];
  for (const q of d.a || []) { const [x, y, z, cap, L, P, h, , emp, , c] = q, col = TEINTES[c] || TEINTES[0], som = col.map(v => v * .6); T.debut({k: "a", q}, x, z, -y, cap * RAD);
    T.pose(B(L, h + .3 - .08, P), col, 0, (h - .08 - .3) / 2); T.pose(B(L + .14, .08, P + .14), som, 0, h - .04); if (!emp || L < 4) T.pose(B(Math.min(1.6, L * .55), Math.min(1.9, h * .8), .04), som, 0, Math.min(1.9, h * .8) / 2 + .05, P / 2 + .01); T.fin(); }
}

export function fiche(o, F) {
  const q = o.q, m = (v, n = 1) => F.fmt(v, n), OSM = "OpenStreetMap (© les contributeurs, ODbL)", H = ["supposée", "mesurée au LiDAR HD de l'IGN", "d'après OpenStreetMap"];
  if (o.k === "p") { const [, , , , sens, pl, t, L, code] = q, k = L[0], caisson = k === 11 || k === 13;
    return {titre: NOMS[k], lignes: [["Code du panneau", code || null], ["Sur le même mât", L.length > 1 ? L.slice(1).map(i => NOMS[i].toLowerCase()).join(", ") : null],
      ["Sens", k === 10 ? "les deux faces sont dessinées : l'entrée d'un côté, la sortie de l'autre" : [pl === 1 ? "inconnu : aucune rue relevée à côté, il est tourné vers l'est par défaut" : "inconnu : il est posé dans l'axe de la rue, d'un côté choisi par défaut", pl === 1 ? "supposé : face aux véhicules qui longent ce bord de la rue" : "supposé : face aux véhicules qui vont vers le carrefour le plus proche", "d'après OpenStreetMap (étiquette de direction)", "celui du sens unique de la rue"][sens]],
      ["Place", pl === 1 ? "celle d'OpenStreetMap" : `supposée : au bord droit de la chaussée (${pl === 0 ? "largeur de la BD TOPO de l'IGN" : `largeur supposée de ${t < 1 ? 2 : 5} m`}). OpenStreetMap donne le point de la rue où la règle s'applique, pas le mât : la place est approchée, à quelques mètres près`],
      ["Taille", caisson ? `forme type, supposée : un caisson ${k === 11 ? "sombre" : "gris"} sur un mât` : t < 1 ? "petit modèle des pistes cyclables, supposé" : "gamme courante en ville, supposée"]],
      note: `Signalé par ${OSM}.${k > 1 || pl === 1 ? "" : t < 1 ? " OpenStreetMap relève ici la règle, pas le panneau : sur une piste cyclable, elle n'est souvent que peinte au sol, et le panneau est alors imaginé." : k === 1 ? " OpenStreetMap relève ici la règle, pas le panneau : sur place, il peut n'y avoir qu'une ligne pointillée peinte au sol, et le panneau est alors imaginé." : " OpenStreetMap relève ici la règle : le panneau lui-même n'a pas été vérifié."} ${caisson ? "Rien n'est écrit dessus." : k === 12 ? "Son modèle n'est pas reconnu : il est dessiné comme un panneau blanc type, sans lettre ni chiffre." : "Le panneau est dessiné par sa forme et ses couleurs, sans lettre ni chiffre."} Axe des rues : BD TOPO de l'IGN ; sol : LiDAR HD de l'IGN.`}; }
  if (o.k === "r") { const [, , , , g, L, W, h, , , s] = q, type = g >= 4 && g <= 6;
    return {titre: RAL[g], lignes: [["Longueur", `${m(L)} m, ${s & 1 ? "d'après le tracé d'OpenStreetMap" : "supposée (forme type)"}`], ["Largeur de la chaussée", `${m(W)} m, ${s & 8 ? "d'après OpenStreetMap" : s & 2 ? "d'après la BD TOPO de l'IGN" : "supposée"}`],
      ["Hauteur", `${m(h * 100, 0)} cm, supposée`], ["Sens", s & 4 ? "celui de la rue" : "inconnu : aucune rue relevée à côté"], ["Rampes", s & 48 ? ((s & 48) === 48 ? "aucune, car ses deux bouts rejoignent" : "une seule, car l'autre bout rejoint") + " un autre plateau (carrefour ou rue surélevés)" : null]],
      note: `Signalé par ${OSM}. ${type ? "Sa forme exacte n'est pas relevée : les bordures dessinées sont une forme type, imaginée." : g === 3 ? "Le nombre de coussins et leur taille sont une forme type ; les triangles blancs sont le marquage habituel, non relevé." : "On suppose qu'il couvre toute la largeur de la chaussée ; les triangles blancs sont le marquage habituel, non relevé."} Sol et pentes : LiDAR HD de l'IGN (le plan qui suit au mieux le sol).`}; }
  if (o.k === "g") return {titre: "Portique de signalisation", lignes: [["Portée", `${m(Math.hypot(q[3] - q[0], q[4] - q[1]))} m, d'après le tracé d'OpenStreetMap`], ["Hauteur", `${m(q[6])} m, ${H[q[7]]}`]],
    note: `Sa place vient d'${OSM}, qui ne dit pas ce qu'il porte.${q[7] ? " Le LiDAR HD de l'IGN le voit à cet endroit." : " Sa hauteur est supposée."} La forme est un modèle type ; aucun panneau n'y est dessiné.`};
  if (o.k === "e") { const [, , , , h, s, g, mat, lampe] = q;
    return {titre: ["Poteau électrique", "Poteau de téléphone", "Pylône électrique", "Poteau de ligne (électricité ou téléphone)"][g], lignes: [["Hauteur", `${m(h)} m, ${H[s]}`], ["Matière", [`${["béton", "bois", "métal", "bois"][g]}, supposée`, "béton", "métal", "bois"][mat]], ["Éclairage", lampe ? "il porte aussi un lampadaire, qui n'est pas dessiné ici" : null]],
      note: `Sa place vient d'${OSM}.${s === 1 ? " Hauteur : le plus haut point que le LiDAR voit à moins de 70 cm de cette place." : ""} La forme est un modèle type ; les fils ne sont pas dessinés${g === 0 ? " et le sens de la traverse est supposé (en travers de la rue)" : ""}.`}; }
  const [, , , , L, P, h, s, emp, g, , nom] = q;
  return {titre: (g === 1 ? "Transformateur électrique" : g === 2 ? "Groupe électrogène" : emp === 2 && L < 2.2 ? "Armoire électrique" : emp ? "Poste électrique" : "Armoire ou poste électrique") + (nom ? ` « ${nom} »` : ""), lignes: [["Emprise", `${m(L)} m sur ${m(P)} m, ${emp === 2 ? "mesurée au LiDAR HD de l'IGN" : emp ? "d'après le contour d'OpenStreetMap" : "supposée (armoire type) ; orientation supposée, le long de la rue"}`], ["Hauteur", `${m(h)} m, ${H[s]}`]],
    note: `Signalé par ${OSM}.${emp === 2 ? " OpenStreetMap n'en donne qu'un point : la place, l'emprise et le sens sont ceux de la boîte que le LiDAR voit à cet endroit." : s ? "" : " Le LiDAR ne le distingue pas de ce qui l'entoure (arbres, toit voisin) : sa hauteur est supposée."} La teinte et la porte sont supposées.`};
}
