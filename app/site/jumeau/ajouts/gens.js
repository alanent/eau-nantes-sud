// Chantier « gens » : des figurants immobiles (couches/ajouts/gens.json, écrit par app/scripts/ajouts/gens.py), assis sur les bancs, attablés, sur les terrains de sport, les aires de jeux, les marchés et les points de vue.
// Personne aux arrêts ni sur les quais de tram : circulation.js y dessine déjà les gens qui attendent.
// Ce sont des personnages IMAGINÉS : une silhouette de quelques prismes (51 triangles debout, 53 assis), sans visage ni trait reconnaissable. Seule leur place suit un relevé ; taille et teintes sont tirées au sort.
// Une ligne : [x, y, altitude des pieds, cap en degrés (0 = vers l'est), taille en cm, pose, teinte du haut, du bas, de la peau, des cheveux, genre de lieu, nom du lieu ou 0 ; pour un marché : ses jours et ses heures, ou 0].
export const HEURES = [7, 22];      // pas de figurants la nuit
const HAUTS = [[38, 52, 84], [110, 112, 116], [52, 54, 58], [186, 170, 142], [214, 210, 200], [116, 42, 48], [48, 82, 62], [104, 134, 168], [190, 150, 62], [170, 92, 64], [30, 30, 32], [86, 104, 122], [196, 150, 150], [106, 108, 74]],
  BAS = [[52, 70, 104], [34, 44, 66], [28, 28, 30], [88, 90, 94], [170, 152, 122], [92, 92, 66], [84, 62, 48], [30, 38, 60]],
  PEAUX = [[244, 214, 190], [228, 190, 160], [204, 160, 122], [170, 122, 86], [128, 86, 58], [88, 58, 40]],
  CHEVEUX = [[26, 22, 20], [58, 40, 28], [104, 74, 48], [184, 150, 96], [150, 80, 40], [160, 158, 154], [40, 30, 26]];
const ASSISE = .47;                 // hauteur du dessus d'un banc ou d'une chaise de la maquette
const POSES = ["debout", "assis", "en mouvement"];      // la pose du fichier : 0 à 2 pour un adulte, 3 à 5 pour un enfant
const OU = ["Sur un banc", "À une terrasse", "Sur un terrain de sport", "Sur une aire de jeux", "À une table de pique-nique", "Sur une place de marché", "À un point de vue"];      // dans l'ordre de « lieux », dans le fichier
const SOURCES = ["un banc relevé", "une terrasse déclarée", "un terrain de sport relevé", "une aire de jeux relevée", "une table de pique-nique relevée", "un marché relevé", "un point de vue relevé"];
const PLUS = ["", " La place exacte des tables et des chaises de la terrasse est supposée.", " Le ballon et la partie ne sont pas dessinés.", "", "", " Le marché ne se tient que certains jours ; ce figurant, lui, est là tous les jours, et les étals ne sont pas dessinés.", ""];

/** Un tronc de prisme à n pans, un pan face à l'avant : demi-largeurs (a0 vers l'avant, b0 vers le côté) en bas, (a1, b1) en haut, haut de h.
 *  Il monte de y = 0 à h, ou pend de −h à 0 (`pend`). `toit` ferme le dessus ; le dessous reste ouvert (il ne se voit pas). `pans` : les seuls pans à dessiner. */
function prisme(THREE, n, a0, b0, a1, b1, h, toit, pend, pans) {
  const k = 1 / Math.cos(Math.PI / n), y0 = pend ? -h : 0, y1 = pend ? 0 : h, P = [], N = [], bas = [], haut = [];
  for (let i = 0; i < n; i++) { const t = 2 * Math.PI * (i + .5) / n, c = Math.cos(t) * k, s = Math.sin(t) * k; bas.push([a0 * c, y0, b0 * s]); haut.push([a1 * c, y1, b1 * s]); }
  const tri = (a, b, c, ext) => { const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]]; let m = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; const l = Math.hypot(...m) || 1; m = m.map(w => w / l);
    if (m[0] * ext[0] + m[1] * ext[1] + m[2] * ext[2] < 0) { [b, c] = [c, b]; m = m.map(w => -w); } P.push(...a, ...b, ...c); N.push(...m, ...m, ...m); };
  for (let i = 0; i < n; i++) { if (pans && !pans.includes(i)) continue; const j = (i + 1) % n, t = 2 * Math.PI * (i + 1) / n, e = [Math.cos(t), 0, Math.sin(t)]; tri(bas[i], bas[j], haut[j], e); tri(bas[i], haut[j], haut[i], e); }
  if (toit) for (let i = 1; i + 1 < n; i++) tri(haut[0], haut[i], haut[i + 1], [0, 1, 0]);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute("normal", new THREE.BufferAttribute(new Float32Array(N), 3)); return g;
}

export function dessine(T, d, F) {
  const {THREE} = F, ton = l => l.map(c => F.ton(...c)), H = ton(HAUTS), B = ton(BAS), PE = ton(PEAUX), CH = ton(CHEVEUX), p = (...a) => prisme(THREE, ...a);
  /** La tête : trois pans de peau devant, deux pans et le dessus aux cheveux derrière (13 triangles). Aucun visage. */
  const tete = (h, k, peau, chev, x, y) => { const a = h * .053 * k, b = h * .05 * k, t = h * .15 * k; T.pose(p(5, a * .85, b * .85, a, b, t, false, false, [3, 4, 0]), peau, x, y); T.pose(p(5, a * .85, b * .85, a, b, t, true, false, [1, 2]), chev, x, y); };
  for (const q of d.gens) {
    const [x, y, z, cap, cm, pose, ih, ib, ip, ic] = q, h = cm / 100, enfant = pose >= 3, genre = pose % 3, k = enfant ? 1.22 : 1, haut = H[ih % H.length], bas = B[ib % B.length], peau = PE[ip % PE.length], chev = CH[ic % CH.length];
    const tronc = h * (enfant ? .35 : .37), cou = h * .02, ep = h * (enfant ? .12 : .135);      // du bassin aux épaules ; le cou ; la demi-largeur des épaules
    T.debut(q, x, z, -y, cap * Math.PI / 180);
    if (genre === 1) {                                              // assis : le bassin au-dessus de l'origine, les genoux vers l'avant
      const s = ASSISE, e = h * .08, g = h * .21, j = enfant ? Math.min(s + e, h * .33) : s + e;      // épaisseur des cuisses, avancée des genoux, longueur des jambes (les pieds d'un adulte touchent le sol, ceux d'un enfant pendent)
      T.pose(p(4, e / 2, h * .104, e / 2, h * .104, g + h * .1, false, false), bas, -h * .1, s + e / 2, 0, 0, 0, -Math.PI / 2);      // les cuisses, d'un bloc
      T.pose(p(4, h * .044, h * .1, h * .048, h * .104, j, true, true), bas, g - h * .04, s + e, 0);                              // les jambes
      T.pose(p(4, h * .066, h * .1, h * .07, ep, tronc, true, false), haut, -h * .045, s, 0);
      for (const c of [-1, 1]) T.pose(p(3, h * .025, h * .025, h * .031, h * .031, h * .3, false, true), haut, -h * .045, s + tronc - h * .015, c * (ep + h * .024), c * .1, 0, .62);      // les bras, les mains sur les cuisses
      tete(h, k, peau, chev, -h * .035, s + tronc + cou);
    } else {                                                        // debout, ou en mouvement : les jambes écartées d'avant en arrière, le buste un peu penché
      const m = genre === 2, a = m ? .42 : 0, jambe = h * (enfant ? .44 : .47), y0 = jambe * Math.cos(a) + (m ? h * .021 : 0), pen = m ? -.1 : 0;      // la hanche ; une jambe inclinée descend un peu plus bas que son axe
      for (const c of [-1, 1]) T.pose(p(4, h * .046, h * .042, h * .058, h * .052, jambe, false, true), bas, 0, y0, c * h * .054, 0, 0, c * a);
      T.pose(p(4, h * .066, h * .1, h * .07, ep, tronc, true, false), haut, 0, y0 - h * .02, 0, 0, 0, pen);
      const ex = -Math.sin(pen) * (tronc - h * .02), ey = y0 - h * .02 + Math.cos(pen) * (tronc - h * .02);      // les épaules
      for (const c of [-1, 1]) T.pose(p(3, h * .025, h * .025, h * .031, h * .031, h * .33, false, true), haut, ex, ey + h * .005, c * (ep + h * .024), c * .09, 0, m ? -c * .55 : .04);
      tete(h, k, peau, chev, ex + (m ? h * .01 : 0), y0 - h * .02 + Math.cos(pen) * tronc + cou);
    }
    T.fin();
  }
}

export function fiche(q, F) {
  const lieu = q[10];
  return {titre: "Figurant", lignes: [["Nature", "personnage imaginé"], ["Où", OU[lieu]], ["Lieu", q[11] || null], ["Jour de marché", q[12] ? `${q[12]} (OpenStreetMap)` : null], ["Silhouette", `${q[5] >= 3 ? "enfant" : "adulte"}, ${POSES[q[5] % 3]}`], ["Taille", `${F.fmt(q[4] / 100, 2)} m, tirée au sort`], ["Altitude des pieds", `${F.fmt(q[2], 1)} m NGF`]],
    note: `Personnage imaginé, posé là pour donner l'échelle et la vie : il ne représente personne et ne dit rien de la fréquentation réelle. Seule sa place suit un relevé : ${SOURCES[lieu]} dans OpenStreetMap (© les contributeurs, ODbL) ; son altitude vient du LiDAR HD de l'IGN. Sa taille, ses vêtements et sa posture sont tirés au sort.${PLUS[lieu]}`};
}
