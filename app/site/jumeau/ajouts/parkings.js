// Les parkings de surface (couches/ajouts/parkings.json, écrit par app/scripts/ajouts/parkings.py).
// Les véhicules sont ceux que le LiDAR de l'IGN a vus le jour du vol : place, cap, longueur, largeur et hauteur mesurés ; la forme est un modèle type (caisse et habitacle, ou fourgon),
// l'avant est supposé du côté opposé à l'habitacle (du côté du capot pour un fourgon), la teinte vient de la photo aérienne, prise un autre jour.
// Les places sont les contours d'OpenStreetMap, en traits posés 4 cm au-dessus du sol : les côtés dans le sens de la longueur seulement (les séparations), les quatre côtés en bleu pour les places réservées aux personnes handicapées.
const VERRE = [.035, .045, .055], BAS = [.025, .025, .028], TRAIT = [.62, .62, .58], BLEU = [.10, .22, .50];

/** Une face à quatre coins, tournée vers `vers` (un point du côté d'où on la regarde, donné par sa direction depuis le centre de la face). */
function faces(THREE, quads) {
  const P = [], N = [];
  for (const [q, d] of quads) { const [a, b, c, e] = q, u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]]; let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; const l = Math.hypot(...n) || 1; n = n.map(k => k / l);
    const dehors = n[0] * d[0] + n[1] * d[1] + n[2] * d[2] >= 0, t = dehors ? [a, b, c, a, c, e] : [a, c, b, a, e, c]; if (!dehors) n = n.map(k => -k); for (const p of t) { P.push(p[0], p[1], p[2]); N.push(n[0], n[1], n[2]); } }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute("normal", new THREE.BufferAttribute(new Float32Array(N), 3)); return g;
}
/** Un tronc de pyramide sans fond : en bas de x0 à x1 sur la demi-largeur w0 à la hauteur y0, en haut de x2 à x3 sur w1 à y1. `dessus` : avec ou sans la face du haut. */
function tronc(THREE, x0, x1, w0, y0, x2, x3, w1, y1, dessus = true) {
  const a = [[x0, y0, -w0], [x1, y0, -w0], [x1, y0, w0], [x0, y0, w0]], b = [[x2, y1, -w1], [x3, y1, -w1], [x3, y1, w1], [x2, y1, w1]];
  const q = [[[a[0], a[1], b[1], b[0]], [0, 0, -1]], [[a[2], a[3], b[3], b[2]], [0, 0, 1]], [[a[1], a[2], b[2], b[1]], [1, 0, 0]], [[a[3], a[0], b[0], b[3]], [-1, 0, 0]]]; if (dessus) q.push([[b[0], b[1], b[2], b[3]], [0, 1, 0]]); return faces(THREE, q);
}
/** Le bas de caisse sombre, de chaque côté : il fait lire les roues et le vide sous la voiture. */
const bas = (THREE, a, w, h) => faces(THREE, [[[[-a, 0, -w], [a, 0, -w], [a, h, -w], [-a, h, -w]], [0, 0, -1]], [[[-a, 0, w], [a, 0, w], [a, h, w], [-a, h, w]], [0, 0, 1]]]);
const GENRE = v => v[4] > 7 ? 2 : v[6] >= 1.9 ? 1 : 0;

export function dessine(T, d, F) {
  const {THREE, ton} = F;
  // ------------------------------------------------------------ les véhicules
  for (let i = 0; i < d.v.length; i += 9) {
    const v = [d.v[i] / 10, d.v[i + 1] / 10, d.v[i + 2] / 100, d.v[i + 3], d.v[i + 4] / 10, d.v[i + 5] / 10, d.v[i + 6] / 10, d.v[i + 7]], [x, y, z, cap, L, l, H, t] = v, q = {v, p: d.p[d.v[i + 8]]};      // t : la teinte sur 12 bits, et le bit 12 quand le véhicule sort d'une rangée serrée découpée
    let c = ton((t >> 8 & 15) * 17, (t >> 4 & 15) * 17, (t & 15) * 17); const gris = .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; c = c.map(k => Math.min(.62, Math.max(.035, gris + (k - gris) * .7)));      // teinte de la photo, un peu adoucie
    T.debut(q, x, z, -y, cap * Math.PI / 180); const a = L / 2, w = l / 2 - .04, g = GENRE(v);
    if (g === 0) { const yc = Math.min(.62 * H, H - .42), court = L < 4.1, r0 = court ? -.47 : -.37, r1 = court ? -.42 : -.29;      // une voiture : la caisse, l'habitacle vitré en retrait vers l'arrière, le toit
      T.pose(tronc(THREE, -a, a, w, .16, -a + .06, a - .1, w - .05, yc), c); T.pose(tronc(THREE, r0 * L, .16 * L, w - .1, yc, r1 * L, .02 * L, w - .26, H, false), VERRE); T.pose(faces(THREE, [[[[r1 * L, H, -w + .26], [.02 * L, H, -w + .26], [.02 * L, H, w - .26], [r1 * L, H, w - .26]], [0, 1, 0]]]), c);
      T.pose(bas(THREE, a - .25, w - .03, .17), BAS); }
    else { const yc = Math.min(1.15, .5 * H), nez = g === 2 ? .35 : Math.min(1.1, .22 * L), pente = g === 2 ? .25 : .55, xf = y => a - nez - pente * (y - yc) / (H - yc) + .03;      // un fourgon, un car ou un camion : une boîte, le pare-brise en pente à l'avant
      T.pose(tronc(THREE, -a, a, w, .2, -a, a - (g === 2 ? 0 : .08), w, yc), c); T.pose(tronc(THREE, -a, a - nez, w, yc, -a, a - nez - pente, w - .06, H), c);
      T.pose(faces(THREE, [[[[xf(yc + .08), yc + .08, -w + .14], [xf(yc + .08), yc + .08, w - .14], [xf(H - .12), H - .12, w - .18], [xf(H - .12), H - .12, -w + .18]], [1, .4, 0]]]), VERRE); T.pose(bas(THREE, a - .3, w - .03, .21), BAS); }
    T.fin();
  }
  // ------------------------------------------------------------ le tracé des places : un trait par côté, une seule fois quand deux places se touchent
  const vus = new Set(), cle = (a, b) => { const k = a.map(n => Math.round(n * 4)).join(","), m = b.map(n => Math.round(n * 4)).join(","); return k < m ? k + ";" + m : m + ";" + k; };
  for (const e of d.e) { const [g, x0, y0, z0] = e, p = [[0, 0, 0]]; for (let i = 4; i < e.length; i += 3) p.push([e[i] / 10, e[i + 1] / 10, e[i + 2] / 100]);
    const lg = p.map((a, i) => Math.hypot(p[(i + 1) % p.length][0] - a[0], p[(i + 1) % p.length][1] - a[1])), ig = lg.indexOf(Math.max(...lg)), ax = [(p[(ig + 1) % p.length][0] - p[ig][0]) / (lg[ig] || 1), (p[(ig + 1) % p.length][1] - p[ig][1]) / (lg[ig] || 1)];
    const cotes = []; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length], k = cle([x0 + a[0], y0 + a[1]], [x0 + b[0], y0 + b[1]]); if (lg[i] < .3 || (g !== 1 && Math.abs((b[0] - a[0]) * ax[0] + (b[1] - a[1]) * ax[1]) < .8 * lg[i])) continue; cotes.push([a, b, vus.has(k)]); vus.add(k); }      // une place ordinaire : les côtés dans le sens du plus grand, les séparations d'avec les voisines
    const neufs = cotes.filter(c => !c[2]), l = neufs.length ? neufs : cotes; if (!l.length) continue;
    T.debut({e}, x0, z0, -y0, 0);                                    // repère de l'objet : x l'est, y le haut, z le sud
    T.pose(faces(THREE, l.map(([a, b]) => { const n = Math.hypot(b[0] - a[0], b[1] - a[1]), u = [(b[0] - a[0]) / n, (b[1] - a[1]) / n], k = .06, r = .06; return [[[a[0] - u[0] * r - u[1] * k, a[2] + .04, -(a[1] - u[1] * r + u[0] * k)], [b[0] + u[0] * r - u[1] * k, b[2] + .04, -(b[1] + u[1] * r + u[0] * k)], [b[0] + u[0] * r + u[1] * k, b[2] + .04, -(b[1] + u[1] * r - u[0] * k)], [a[0] - u[0] * r + u[1] * k, a[2] + .04, -(a[1] - u[1] * r - u[0] * k)]], [0, 1, 0]]; })), g === 1 ? BLEU : TRAIT);
    T.fin(); }
}

export function fiche(q, F) {
  const {fmt} = F;
  if (q.e) { const e = q.e, p = [[0, 0]]; for (let i = 4; i < e.length; i += 3) p.push([e[i] / 10, e[i + 1] / 10]); let s = 0; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length]; s += a[0] * b[1] - b[0] * a[1]; }
    const m2 = Math.abs(s) / 2;
    return {titre: ["Place de stationnement", "Place réservée aux personnes handicapées", "Place de livraison", "Place réservée aux secours"][e[0]] || "Place de stationnement", lignes: [["Surface du contour", `${fmt(m2)} m²`], ["Remarque", m2 > 30 ? "ce contour est grand : il regroupe sans doute plusieurs places" : null]],
      note: "Le contour de cette place vient d'OpenStreetMap (© les contributeurs, ODbL) ; il est posé sur le sol du LiDAR HD de l'IGN. Le trait est un marquage type : la peinture réelle, sa couleur et ses côtés peints ne sont pas relevés. " + (e[0] === 1 ? "La maquette trace les quatre côtés en bleu pour repérer ces places : c'est son choix." : "La maquette ne trace que les côtés dans le sens de la longueur, les séparations entre places.")}; }
  const v = q.v, p = q.p || [], g = GENRE(v), serre = v[7] >> 12 & 1;
  return {titre: "Véhicule présent le jour du vol", lignes: [["Genre", ["voiture", "fourgon ou utilitaire", "camion ou grand fourgon"][g] + ", d'après ses dimensions"], ["Longueur", `${fmt(v[4], 1)} m`], ["Largeur", `${fmt(v[5], 1)} m` + (serre ? " (garé flanc contre flanc avec ses voisins : mesure moins sûre)" : "")], ["Hauteur", `${fmt(v[6], 1)} m`], ["Parking", p[0] || null], ["Accès au parking", [null, "public", "privé", "réservé aux clients ou aux visiteurs", "livraisons"][p[1] || 0]], ["Places du parking", p[2] ? fmt(p[2]) : null]],
    note: "Ce véhicule était garé là le jour du vol du LiDAR HD de l'IGN : sa place, son cap, sa longueur, sa largeur et sa hauteur sont mesurés dans le nuage de points. Le LiDAR ne voit pas toujours le véhicule en entier (les vitres ne renvoient presque rien) : la longueur peut être un peu courte. Ce n'est pas le stationnement du moment. Sa forme est un modèle type, son genre est déduit de ses dimensions et son avant est supposé. Sa teinte est celle de la photo aérienne de l'IGN à cet endroit, prise un autre jour : ce n'est pas forcément la sienne. Le contour, le nom, l'accès et le nombre de places du parking viennent d'OpenStreetMap (© les contributeurs, ODbL)."};
}
