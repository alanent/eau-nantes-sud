// École nationale supérieure d'architecture de Nantes : la galerie Loire, au rez-de-chaussée du petit bâtiment du quai, pendant l'exposition de 2014.
// Repère : l'origine est au milieu du petit côté est ; x va vers la Loire (nord), v vers l'ouest, y depuis le sol (6,70 m NGF).
// Mesuré (BD TOPO et LiDAR) : le plan en trapèze du bâtiment, 37 m de long, 12,50 m de large à l'est et 24 m à l'ouest, et l'altitude du sol. Le vitrage nord est 2 m en retrait de ce contour, d'après les photos et le toit plus bas à cet endroit.
// Vu sur les deux photos de 2014, et calé en perspective sur ce plan : deux files de poteaux d'acier, à 7 m de la façade sud et à 5,30 m de la façade nord, qui se rejoignent à l'est ;
//   le noyau gris-bleu entre les deux files et sa porte d'ascenseur ; les façades vitrées, leur traverse à 2,90 m, les croix d'acier du bout ;
//   le plafond de tôle, les poutres, les longs réflecteurs blancs ; le sol gris foncé ; les grandes pièces de l'exposition.
// Supposé : le dessin de la façade est et sa porte, l'arrière du noyau, les pièces cachées sur les photos, les cotes exactes des objets.
// Non modélisé : le grand bâtiment de l'école, ses rampes et son toit (aucune photo disponible).
import {Marche} from "../moteur.js";
import {PLI, force, garde, hasard, jour, lieuDe, mele, nappe, salle} from "./outils.js";

const HA = [0, 1, 0], BAS = [0, -1, 0], AV = [0, 0, 1], TAU = 6.28319;
const ACIER = 0x9ba9b4, ACIER2 = 0x8493a0, MUR = 0xa3b0bb, CLAIR = 0xc6ccd1, TOLE = 0x818d95, SOL = 0x606265, BOIS = 0xdcc09a, BOIS2 = 0xb08d64, OR = 0xc79a2c, NOIR = 0x1b1d20, ROUGE = 0xc01520, PIERRE = 0xc6bfb0;
// XS : vitrage sud ; XN : vitrage nord au ras de l'entrée, puis la façade s'écarte de TH ; VW : le bout ouest ; HT : la tôle ; HP : le dessous des poutres
const XS = -6.1, XN = 4.1, VW = 36.8, HT = 5.72, HP = 5.12, TH = .3037, ST = Math.sin(TH), CT = Math.cos(TH), LN = VW / CT, nord = v => XN + v * ST / CT, XO = nord(VW), T1 = 2.9, PAS = 6.1, V1 = 7.4, S1 = 6.1, XF = .9, RETRAIT = 5.27;
/** Un point du repère de la façade nord : s le long du vitrage, r en retrait vers la salle. */
const N = (s, r) => [XN + s * ST - r * CT, s * CT + r * ST];
const POT_S = [0, 1, 2, 3, 4].map(k => [XF, V1 + PAS * k]), POT_N = [1, 2, 3, 4].map(k => N(S1 + PAS * k, RETRAIT));
// le noyau : l'ascenseur et les pièces de service, entre les deux files de poteaux
const NOYAU = [[1.16, 21.7], [2.4, 20.15], [4.72, 19.42], [6.52, 25.35], [1.16, 25.55]];
const MUR0 = -3.9, MUR1 = XO - 2.05, VM = VW - .35;
const VILLE = {x: 9.26, v: 27.15, rx: 2.4, rv: 4.45};

export default l => {
  const M = new Marche(), g = salle(XS - .3, XO + .3, -.3, VW + .3, 0, HT, {lueur: 2}), L = [g];
  // le jour entre par les quatre côtés ; les tubes du plafond restent allumés
  for (let k = 0; k < 6; k++) { jour(g, [XS, 2.8, 3 + 6.15 * k], [0, 0, 2.9], [0, 2.4, 0], [1, 0, 0], .62, 2, 2); const [x, v] = N(3.2 + 6.4 * k, 0); jour(g, [x, 2.8, v], [3 * ST, 0, 3 * CT], [0, 2.4, 0], [-CT, 0, ST], .62, 2, 2); }
  jour(g, [-1, 2.8, 0], [4.9, 0, 0], [0, 2.4, 0], AV, .6, 3, 2); jour(g, [(XS + MUR0) / 2, 2.8, VW], [1, 0, 0], [0, 2.4, 0], [0, 0, -1], .7, 1, 2); jour(g, [(XO + MUR1) / 2, 2.8, VW], [1, 0, 0], [0, 2.4, 0], [0, 0, -1], .7, 1, 2);
  for (const v of [4, 11, 18, 25, 32]) g.lampes.push({p: [-2.6, 4.7, v], f: 4.2, veille: true}); for (const s of [6, 13, 20, 27, 34]) { const [x, v] = N(s, 2.7); g.lampes.push({p: [x, 4.7, v], f: 4.2, veille: true}); } g.lampes.push({p: [6.5, 4.4, 33.6], f: 2.6, veille: true}, {p: [10, 4.5, 34.2], f: 2.6, veille: true});

  // ------------------------------------------------ où l'on marche
  M.forme([[[XS, 0], [XN, 0], [XO, VM], [XS, VM]], NOYAU], 0, .35); M.zone(-.75, -.3, .75, .8, 0);
  for (const [x, v] of [...POT_S, ...POT_N]) M.bloc(x, v, .2, .2, 0, 0, 5); M.bloc(...SARCO.o, 1.35, .62, SARCO.a, 0, 1.6); M.bloc(-2.5, 19, .5, 4.3, 0, 0, 1.3); for (const s of [-1, 1]) for (const z of [15.6, 21.4]) M.bloc(-2.5 + s * 1.5, z, .8, 1.6, 0, 0, 1);
  { const [x, v] = N(11.5, 1.45); M.bloc(x, v, .7, 1.95, -TH, 0, 1.3); } M.bloc(2.0, 16.6, 1.05, .15, -.35, 0, 2.2); M.bloc(5.4, 15.4, .45, .45, 0, 0, 1); M.bloc(7.0, 17.6, .4, .4, 0, 0, 1.4); M.bloc(2.9, 3.4, .75, .4, 0, 0, 1.2); M.bloc(-4.3, 27.4, .6, 1.3, 0, 0, .9); M.bloc(6.9, 21.2, .1, .1, 0, 0, 3);
  for (const [dv, r] of [[-3.7, 1.3], [-2.5, 1.98], [-1.2, 2.31], [0, 2.4], [1.2, 2.31], [2.5, 1.98], [3.7, 1.3]]) M.bloc(VILLE.x + dv * ST, VILLE.v + dv * CT, r - .12, .45, -TH, 0, 1.4); M.bloc(XO - 1.5, VM - 1.2, .25, .25, 0, 0, .9);

  return lieuDe(l, {M, L, top: HT, rayon: 45, vues: ["d", "g"], sonde: c => c === "d" ? [N(20, -2.6)[0], N(20, -2.6)[1]] : [XS - 2.5, 16], porte: {x: 0, w: 1.8, h: 2.8, v: 0}, boite: {x0: XS, x1: XO, v0: 0, v1: VW}, debuts: [[0, 1.7, 0]], coques: [[XS - .4, XO, HT + .1, HT + 1.5, -.2, VW + .2]],
    mots: [[-5, .4, 3.2, 7.6, -1, 1.7, "Une cuve de pierre", "Un ancien sarcophage posé sur un socle gris, au premier plan d'une photo de 2014. Il ne se trouve plus forcément ici."],
      [-5.6, .8, 13, 25, -1, 1.6, "Un bateau d'aviron", "Une coque longue et fine sur deux tréteaux, avec ses rames à pales bleues. Sa forme est simplifiée."],
      [VILLE.x - 3.4, VILLE.x + 3.4, 22.6, 31.8, -1, 1.6, "Une ville en bois", "Une grande maquette ronde : un amphithéâtre au centre, des gradins, des tours en cône. Elle est redessinée ici avec beaucoup moins de détails."],
      [-2, 16, VM - .5, VW, .2, 4, "Les tableaux au cadre doré", "Les photos montrent deux grands cadres dorés sur ce mur. Les images sont remplacées par de simples couleurs."],
      [1, 6.7, 19.2, 25.7, -1, 5.8, "Le noyau", "Un bloc gris-bleu entre les deux files de poteaux. On y voit une porte d'ascenseur. L'arrière du bloc est supposé."],
      [XS - .5, XO + .5, -.5, VW + .5, 4.5, 6, "Le plafond", "Rien n'est caché : la tôle, les poutres d'acier, les câbles et de longs réflecteurs blancs."],
      [XS - .5, XO + .5, -.5, VW + .5, -1, 6, "La galerie Loire", "La salle d'exposition de l'école d'architecture, au bord du quai. Elle est montrée comme en 2014. Le plan est mesuré ; la porte et le côté est sont supposés. L'accès du public aujourd'hui n'est pas vérifié, et les rampes et le toit de l'école ne sont pas modélisés."]],
    dessine(t, vitres) { t.piece = g; enveloppe(t, vitres); plafond(t); exposition(t); maquette(t); }});
};
const SARCO = {o: [-2.5, 5.5], a: .63};

// ------------------------------------------------ l'ossature et les vitrages
/** Un profil d'acier en H, debout : deux ailes et une âme ; a : l'angle de l'âme. */
function profil(t, x, v, y0, y1, a, l = .42, p = .42, c = ACIER) { t.dans(x, 0, v, a); const h = y1 - y0; for (const s of [-1, 1]) t.boite("laque", -l / 2, y0, s * (p / 2 - .02) - .02, l, h, .04, c, "bh"); t.boite("laque", -.012, y0, -p / 2 + .04, .024, h, p - .08, ACIER2, "bhfa"); t.fin(); }
/** Une poutre en I entre deux points, sous la tôle. */
function poutre(t, A, B, y, h, l = .2, c = ACIER) { const dx = B[0] - A[0], dv = B[1] - A[1], L = Math.hypot(dx, dv); t.dans(A[0], y, A[1], Math.atan2(dv, dx)); t.boite("laque", 0, 0, -l / 2, L, .03, l, c, "gd"); t.boite("laque", 0, .03, -.02, L, h - .03, .04, ACIER2, "gdbh"); t.boite("laque", 0, h - .03, -l / 2, L, .03, l, c, "gdh"); t.fin(); }
/** Une façade vitrée, le long de x de a à b, dans le repère courant (v vers la salle) ; poteaux : leurs places ; portes : travées à double battant. */
function vitrage(t, vue, P, a, b, poteaux, {portes = [], croix = [], impostes = true, trou = null} = {}) {
  poteaux = [...poteaux].sort((p, q) => p - q); const seg = [a, ...poteaux.filter(p => p > a + .3 && p < b - .3), b], n = P(0, 1).map((q, i) => q - P(0, 0)[i]), pan = (x0, x1, y0, y1) => { const A = P(x0, 0), B = P(x1, 0); vue.push([[A[0], y0, A[1]], [B[0] - A[0], 0, B[1] - A[1]], [0, y1 - y0, 0], [n[0], 0, n[1]]]); }, k = (x, y, l, h, v = 0, p = .07, c = ACIER) => t.boite("laque", x, y, v, l, h, p, c, "");
  pan(a, b, .08, HT - .1); k(a, 0, b - a, .09, -.02, .11); k(a, HP - .06, b - a, .12, -.02, .1); k(a, T1, b - a, .2, .02, .14); k(a, T1 - .04, b - a, .04, -.02, .22, ACIER2); t.boite("laque", a, HP + .06, -.03, b - a, HT - HP - .06, .05, ACIER2, "gdhf");
  for (let i = 0; i + 1 < seg.length; i++) { const x0 = seg[i], w = seg[i + 1] - x0, m = Math.max(1, Math.round(w / 1.55)), e = w / m, porte = portes.includes(i);
    for (let j = 0; j <= m; j++) { const x = x0 + e * j; if (trou && Math.abs(x - trou) < .4) { k(x - .035, T1, .07, HP - T1); continue; } k(x - .035, .09, .07, T1 - .09); k(x - .035, T1 + .2, .07, HP - T1 - .2); }
    if (impostes) for (let j = 0; j < m; j++) if ((i + j) % 2) { k(x0 + e * j + .03, 4.3, e - .06, .06); k(x0 + e * j + e * .5, 4.36, .05, HP - 4.42); }
    if (porte) { const j = Math.floor(m / 2) - 1, x = x0 + e * j; for (const [q, s] of [[x, 1], [x + 2 * e, -1]]) { k(Math.min(q, q + s * e) + .03, .09, e - .06, .12, .01, .06); k(Math.min(q, q + s * e) + .03, 2.3, e - .06, .08, .01, .06); k(q + s * (e - .1) - .03, .95, .06, .16, .06, .05, 0xc9ced2); } }
    if (croix.includes(i)) for (const [y0, y1] of [[.1, T1], [T1 + .2, HP]]) t.barre("laque", [seg[i + (croix.sens < 0 ? 1 : 0)], y1, .16], [seg[i + (croix.sens < 0 ? 0 : 1)], y0, .16], .16, ACIER, .1); }
  for (const p of poteaux) if (p > a - .1 && p < b + .1) profil(t, p, .2, 0, HP, 0, .3, .3);
}
function enveloppe(t, vitres) {
  const ouest = (vitres.d ||= []), sud = (vitres.g ||= []);
  nappe(t, "beton", (s, k) => { const v = VW * k; return [XS + (nord(v) - XS) * s, 0, v]; }, 24, 36, SOL, HA);
  // sud, nord : poteaux tous les 6,10 m ; est : la porte d'entrée ; ouest : deux bandes vitrées de part et d'autre du mur
  const ps = [1.3, ...POT_S.map(p => p[1])], pn = [.3, ...[0, 1, 2, 3, 4].map(k => S1 + PAS * k), 34.4];
  t.dans(XS, 0, 0, PLI.g); { const c = [0]; c.sens = 1; vitrage(t, sud, (s, r) => [XS + r, -s], -VW, 0, ps.map(v => -v), {portes: [2, 4], croix: c}); } t.fin();
  t.dans(XN, 0, 0, Math.PI / 2 - TH); { const c = [6]; c.sens = -1; vitrage(t, ouest, N, 0, LN, pn, {portes: [3, 6], croix: c}); } t.fin();
  vitrage(t, ouest, (x, r) => [x, r], XS, XN, [-2.3, 2.3], {}); for (const s of [-1, 1]) { t.boite("metal", s * .1 - .02, .8, .06, .04, .6, .05, 0xc9ced2, ""); } t.boite("veille", -.3, T1 + .24, .04, .6, .18, .05, 0x3fae6a, "f"); t.boite("tapis", -1.2, .004, .3, 2.4, .012, 1.5, 0x3a3d40, "b");
  for (const [a, b] of [[XS, MUR0], [MUR1, XO]]) { t.dans(0, 0, VW, Math.PI); vitrage(t, ouest, (x, r) => [-x, VW - r], -b, -a, [], {impostes: false}); t.fin(); }
  // le mur du fond et ses tranches, puis le noyau
  t.pan("enduit", [MUR0, 0, VM], [MUR1 - MUR0, 0, 0], [0, HT, 0], [0, 0, -1], CLAIR, .9); for (const [x, s] of [[MUR0, -1], [MUR1, 1]]) t.pan("enduit", [x, 0, VM], [0, 0, VW - VM], [0, HT, 0], [s, 0, 0], CLAIR); t.boite("uni", MUR0, 0, VM - .015, MUR1 - MUR0, .09, .015, 0x7d868d, "bf");
  NOYAU.forEach((A, i) => { const B = NOYAU[(i + 1) % NOYAU.length], L = Math.hypot(B[0] - A[0], B[1] - A[1]); t.dans(A[0], 0, A[1], Math.atan2(B[1] - A[1], B[0] - A[0])); t.pan("enduit", [0, 0, 0], [L, 0, 0], [0, HT, 0], [0, 0, -1], MUR, .8); t.boite("uni", 0, 0, -.02, L, .1, .02, 0x74818c, "bf");
    if (i === 0) { t.boite("metal", .45, 0, -.05, 1.12, 2.35, .05, 0x7f868b, "b"); for (const s of [0, 1]) t.boite("metal", .53 + s * .49, .02, -.06, .47, 2.2, .02, 0xaeb4b8, "b"); t.boite("metal", 1.68, 1.05, -.03, .1, .28, .03, 0xc7ccd0, ""); t.boite("uni", 1.66, 2.5, -.02, .1, .62, .02, 0xd0452e, ""); }
    if (i === 4) { t.boite("laque", .1, 2.2, -.24, 3.7, .16, .24, 0xb9c3cb, ""); for (const x of [1.3]) { t.boite("laque", x, 0, -.03, 1, 2.15, .03, 0x93a1ad, "b"); t.boite("metal", x + .84, 1.02, -.09, .1, .03, .06, 0xd0d4d7, ""); } }
    if (i === 2) { t.boite("laque", 3.2, 0, -.03, 1.8, 2.15, .03, 0x93a1ad, "b"); t.boite("uni", 4.095, 0, -.032, .01, 2.15, .003, NOIR, ""); } t.fin(); });
  for (const [x, v] of POT_S) profil(t, x, v, 0, HP, 0); for (const [x, v] of POT_N) profil(t, x, v, 0, HP, -TH);
  // la descente rouge sombre du coin, l'alarme, l'extincteur du premier poteau
  { const [x, v] = N(LN - .75, .42); t.cylindre("laque", x, 0, v, .055, HT, 0x4a1c1e, 10, false); const [a, b] = N(LN - 2.6, .1); t.boite("laque", a - .08, 1.35, b - .08, .13, .22, .13, 0xc8202a, ""); }
  t.cylindre("laque", XF, .55, V1 - .3, .085, .42, 0xc8202a, 12); t.tour("laque", XF, .97, V1 - .3, [[.085, 0], [.04, .08], [.03, .16], [0, .17]], NOIR, 10); t.tube("laque", [[XF, 1.1, V1 - .3], [XF + .12, 1.12, V1 - .36], [XF + .13, .8, V1 - .38]], .012, NOIR, 5); t.boite("uni", XF - .1, 1.2, V1 - .205, .2, .2, .01, 0xd8dcdf, "");
}

// ------------------------------------------------ le plafond : tôle, poutres, réflecteurs blancs
function plafond(t) {
  nappe(t, "tole", (s, k) => { const v = VW * k; return [XS + (nord(v) - XS) * s, HT, v]; }, 20, 30, TOLE, BAS); const F1 = N(S1 + PAS * 5, RETRAIT), a0 = POT_S[0];
  // poutres principales, au droit des poteaux, et une plus fine entre deux ; les longerons des deux files, avec leurs goussets
  for (let k = -1; k < 5; k++) for (const d of [0, 1]) { const v = V1 + PAS * (k + d / 2), h = d ? .3 : .5; if (v > .5 && v < VM) poutre(t, [XS + .2, v], [Math.max(XF, v < V1 ? nord(v) - .3 : XF), v], HT - h - .05, h, d ? .14 : .24); const s = S1 + PAS * (k + d / 2); if (s > 5 && s * CT < VW - .4) { const A = N(s, .2), B = N(s, RETRAIT); if (B[1] < VM) poutre(t, A, B, HT - h - .05, h, d ? .14 : .24); } }
  poutre(t, [XF, .1], [XF, VM], HT - .52, .47, .24); poutre(t, a0, F1[1] < VM ? F1 : N((VM - RETRAIT * ST) / CT, RETRAIT), HT - .52, .47, .24); for (const [x, v] of POT_S.slice(1, 3)) { const s = (x - XN + RETRAIT * CT) / ST; poutre(t, [x, v], POT_N[Math.min(3, POT_S.findIndex(p => p[1] === v) - 1)] || N(s, RETRAIT), HT - .42, .37, .18); }
  const gousset = (x, v, a) => { t.dans(x, 0, v, a); t.barre("laque", [.12, HP - .55, 0], [.75, HT - .5, 0], .13, ACIER, .16); t.fin(); }; for (const [x, v] of POT_S) { gousset(x, v, Math.PI); gousset(x, v, Math.PI / 2); gousset(x, v, -Math.PI / 2); } for (const [x, v] of POT_N) { gousset(x, v, -TH); gousset(x, v, Math.PI / 2 - TH); gousset(x, v, -Math.PI / 2 - TH); }
  // un réflecteur : une longue tôle blanche suspendue, deux tubes dessous
  const reflecteur = (x, v, a, L) => { t.dans(x, 4.93, v, a); t.boite("uni", -L / 2, 0, -.3, L, .035, .6, 0xc3ccd2, ""); for (const s of [-1, 1]) { const c = s * (L / 2 - .95); t.boite("laque", c - .72, -.07, -.09, 1.44, .07, .18, 0xf1f3f3, "h"); t.boite("veille", c - .68, -.082, -.06, 1.36, .012, .12, 0xf4f7fa, "h"); t.barre("metal", [c, .03, 0], [c, HT - 4.95, 0], .012, NOIR); } t.fin(); };
  for (let k = 0; k < 17; k++) { const v = 1.75 + PAS / 3 * k; if (v < VM - .5) reflecteur(-2.7, v, 0, 5.2); const s = 6.65 + PAS / 3 * k, [x, z] = N(s, 2.7); if (s < 36.2) reflecteur(x, z, -TH, 4.3); }
  // câbles et conduits le long des files, projecteurs
  for (const [r, y, d] of [[.03, 4.98, -.3], [.018, 5.02, -.38], [.018, 5.04, .32]]) { t.tube("metal", [[XF + d, y, .4], [XF + d, y, VM]], r, 0x6d747a, 6); const A = N(S1 + 1, RETRAIT + d), B = N(33.5, RETRAIT + d); t.tube("metal", [[A[0], y, A[1]], [B[0], y, B[1]]], r, 0x6d747a, 6); }
  for (const [x, v, a] of [[-.4, 10, .6], [XF - .3, 16, 2.4], [3.9, 14.6, -.4], [7.4, 24, -.9], [8.9, 32, 1.3], [-.2, 28.5, 2.6]]) { t.dans(x, 4.62, v, a); t.barre("metal", [0, .4, 0], [0, .12, 0], .02, NOIR); t.barre("laque", [0, .1, -.12], [0, -.12, .16], .15, NOIR, .15); t.fin(); }
}

// ------------------------------------------------ les grandes pièces de l'exposition
/** Un bloc de pierre usé, long selon x ; coupe : [[z, y]…], du bas d'un côté au bas de l'autre. */
function pierre(t, L, coupe, y0, c, usure, g) {
  let n = coupe.length - 1; const r = hasard(g), ph = [r() * 6, r() * 6, r() * 6], use = (x, y, z) => usure * (Math.sin(x * 5 + ph[0]) * Math.sin(y * 9 + ph[1]) + .6 * Math.sin(x * 13 + z * 11 + ph[2]) + .35 * Math.sin(x * 31 + y * 27)), teinte = (s, k, p) => force(c, .8 + .2 * Math.sin(p[0] * 7 + ph[0]) * Math.sin(p[1] * 8 + p[2] * 5) + .14 * Math.sin(p[0] * 23 + p[1] * 3) * Math.sin(p[1] * 17 + p[2] * 9) + .16 * (r() - .5));
  nappe(t, "beton", (s, k) => { const q = Math.min(n - 1e-6, k * n), i = q | 0, f = q - i, z = coupe[i][0] + (coupe[i + 1][0] - coupe[i][0]) * f, y = coupe[i][1] + (coupe[i + 1][1] - coupe[i][1]) * f, x = L * (s - .5), u = use(x, y, z), b = 1 - .05 * Math.max(0, Math.abs(2 * s - 1) - .92) / .08; return [x * (1 + u * .3), y0 + y * b + u, (z + u * Math.sign(z)) * b]; }, 34, n * 3, teinte, p => [0, p[1] - y0 - .15, p[2] * 1.4]);
  coupe = [...coupe, coupe[0]]; n++; for (const s of [-1, 1]) nappe(t, "beton", (a, k) => { const q = Math.min(n - 1e-6, k * n), i = q | 0, f = q - i, z = coupe[i][0] + (coupe[i + 1][0] - coupe[i][0]) * f, y = coupe[i][1] + (coupe[i + 1][1] - coupe[i][1]) * f, x = s * L / 2, u = use(x, y, z), m = coupe[0][1] + .15; return [x * (1 + u * .3 * a) + s * (.012 * (1 - a) + .01 * Math.sin(k * 9 + a * 7) * a * (1 - a)), y0 + (m + (y * .95 + u - m) * a), (z + u * Math.sign(z)) * .95 * a]; }, 5, n * 3, teinte, [s, 0, 0]);
}
/** Un tableau : cadre doré à trois gorges, toile en dégradés. (x, y) : coin bas gauche, posé contre le mur du fond, tourné vers la salle. */
function tableau(t, x, y, l, h, couleur) {
  t.dans(x, y, VM - .02, 0); for (const [e, w, p, c] of [[0, .12, .13, OR], [.12, .07, .08, 0x9a7420], [.19, .09, .1, 0xd8b046], [.28, .05, .05, 0x7c5c18]]) { const q = [[e, e, l - 2 * e, w], [e, h - e - w, l - 2 * e, w], [e, e + w, w, h - 2 * e - 2 * w], [l - e - w, e + w, w, h - 2 * e - 2 * w]]; for (const [a, b, c_, d] of q) t.boite("or", a, b, -p, c_, d, p, c, "a"); }
  nappe(t, "uni", (s, k) => [.32 + (l - .64) * s, .32 + (h - .64) * k, -.03], 72, 44, couleur, [0, 0, -1], true); t.fin();
}
function exposition(t) {
  // la cuve de pierre, son couvercle posé sur des cales, le socle gris
  t.dans(SARCO.o[0], 0, SARCO.o[1], SARCO.a); t.boite("uni", -1.32, 0, -.56, 2.64, .33, 1.12, 0x50555b, "b"); t.boite("uni", -.01, .02, -.563, .012, .3, .003, NOIR, ""); pierre(t, 2.12, [[-.36, 0], [-.4, .1], [-.42, .34], [-.41, .58], [-.3, .6], [.3, .6], [.41, .58], [.42, .34], [.4, .1], [.36, 0]], .33, PIERRE, .012, 5);
  for (const x of [-.7, .1, .75]) for (const s of [-1, 1]) t.boite("bois", x, .93, s * .36 - .07, .16, .05, .14, 0xb08e5e, "b"); pierre(t, 2.2, [[-.4, 0], [-.45, .05], [-.44, .17], [-.33, .3], [-.12, .36], [.12, .36], [.33, .3], [.44, .17], [.45, .05], [.4, 0]], .985, 0xcec8ba, .016, 11); t.pan("uni", [-1.05, .975, -.4], [2.1, 0, 0], [0, 0, .8], BAS, 0x4a453d); t.fin();
  // le bateau d'aviron, sur ses tréteaux, les rames appuyées dessus ; un tapis noir en pointe
  t.tri("tapis", [[-5.4, .012, 14.2], [.3, .012, 11.2], [.2, .012, 18.4], [-5.4, .012, 14.2], [.2, .012, 18.4], [-2.2, .012, 23.6]], 0x26282b, Array(6).fill(HA)); t.dans(-2.5, 0, 19, Math.PI / 2);
  { const D = 4.1, w = s => .27 * Math.max(.02, 1 - Math.abs(2 * s - 1) ** 2.6), f = (s, k, e) => { const a = Math.PI * k; return [D * (2 * s - 1), 1.03 + .06 * Math.abs(2 * s - 1) ** 3 - (.2 - e) * Math.sin(a) * (.35 + .65 * w(s) / .27), (w(s) - e * .6) * Math.cos(a)]; }; nappe(t, "bois", (s, k) => f(s, k, 0), 40, 10, 0x9a5428, p => [0, p[1] - 1.12, p[2] * 2]); nappe(t, "bois", (s, k) => f(s, k, .015), 40, 8, 0xc98a4c, p => [0, 1.12 - p[1], -p[2] * 2]); for (const s of [-1, 1]) { nappe(t, "bois", (q, k) => { const x = s * (2.2 + 1.9 * q); return [x, 1.045 + .06 * (x / D) ** 3 * s, w((x / D + 1) / 2) * (2 * k - 1)]; }, 10, 2, 0xd8a868, HA); } }
  for (const x of [-1.6, 1.6]) { for (const s of [-1, 1]) for (const e of [-.22, .22]) t.barre("laque", [x + e, 0, s * .36], [x + e * .4, .82, s * .12], .035, 0xe8eaeb); for (const s of [-1, 1]) t.barre("laque", [x - .2, .16, s * .32], [x + .2, .16, s * .32], .025, 0xe8eaeb); t.boite("laque", x - .12, .8, -.3, .24, .035, .6, 0xe8eaeb, ""); }
  for (const s of [-1, 1]) for (let i = 0; i < 4; i++) { const x = -3.4 + i * 2 + (s > 0 ? .4 : 0), A = [x + .5, 1.5, -s * .35], B = [x - .4, .52, s * 1.72], C = [x - .5, .26, s * 2.24]; t.barre("metal", [x + .1, 1.04, s * .2], [x + .1, 1.14, s * .72], .025, 0xb9c0c6); t.tube("bois", [A, B], .021, 0x4a4038, 6); t.tube("bois", [A, A.map((q, j) => q + (B[j] - q) * .16)], .027, 0x22262b, 6); const n = [1, 0, 0], u = [C[1] - B[1], C[2] - B[2]], q = (a, b, e = 0) => [B[0] + a * (C[0] - B[0]) + e, B[1] + u[0] * a - u[1] * b, B[2] + u[1] * a + u[0] * b];
    t.tri("feuille", [q(-.1, -.04), q(.1, -.17), q(.1, .17), q(.1, -.17), q(1, -.21), q(1, .21), q(.1, -.17), q(1, .21), q(.1, .17)], 0x1f62c4, Array(9).fill(n)); for (const e of [-.006, .006]) t.tri("feuille", [q(.5, .15, e), q(.62, .15, e), q(.86, 0, e), q(.5, .15, e), q(.86, 0, e), q(.74, 0, e), q(.5, -.15, e), q(.62, -.15, e), q(.86, 0, e), q(.5, -.15, e), q(.86, 0, e), q(.74, 0, e)], 0xd42a38, Array(12).fill(n)); }
  t.fin(); t.boite("laque", -4.9, 0, 26.2, 1.2, .75, 2.4, 0xe0ac1c, "b");
  // la grande feuille rouge, en deux morceaux
  t.dans(2, 0, 16.6, -.35); { const f = i => { if (i <= 24) { const a = i / 24 * Math.PI; return [1.02 * Math.cos(a), 1.22 + .9 * Math.sin(a) ** .85]; } const k = (i - 24) / 24, s = k < .5 ? -1 : 1, q = k < .5 ? 2 * k : 2 - 2 * k; return [s * 1.02 * (1 - q ** 1.75), 1.22 - 1.2 * q]; }, P = Array.from({length: 49}, (_, i) => f(i)); for (const [z, n] of [[-.05, -1], [.05, 1]]) { const T = []; P.slice(0, -1).forEach((p, i) => T.push([0, 1.2, z], [...p, z], [...P[i + 1], z])); t.tri("uni", T, ROUGE, T.map(() => [0, 0, n])); } P.slice(0, -1).forEach((p, i) => { const q = P[i + 1], d = [q[1] - p[1], p[0] - q[0]], L = Math.hypot(...d) || 1; t.pan("laque", [p[0], p[1], -.05], [q[0] - p[0], q[1] - p[1], 0], [0, 0, .1], [d[0] / L, d[1] / L, 0], 0x8e1018); }); t.boite("laque", -1, 1.42, -.075, 2, .05, .02, 0x7c0c14, "a"); for (const s of [-1, 1]) t.barre("metal", [s * .4, .9, .05], [s * .45, 0, .5], .03, NOIR); } t.fin();
  // un long cylindre de métal sur son berceau de bois clair
  { const [x, v] = N(11.5, 1.45); t.dans(x, 0, v, Math.PI / 2 - TH); const n = 20, R = q => .3 * Math.sqrt(Math.max(0, 1 - Math.max(0, Math.abs(q) - .72) ** 2 / .0784)); nappe(t, "metal", (s, k) => { const q = 2 * s - 1, a = k * TAU; return [1.85 * q, .98 + R(q) * Math.cos(a), R(q) * Math.sin(a)]; }, 34, n, 0x565b60, p => [0, p[1] - .98, p[2]]); for (const q of [-.9, .1, 1.0]) t.dans(q, .98, 0, Math.PI / 2).tube("metal", Array.from({length: 19}, (_, i) => [.306 * Math.cos(i / 18 * TAU), .306 * Math.sin(i / 18 * TAU), 0]), .012, 0x3c4044, 4).fin();
    for (const s of [-1, 1]) { t.boite("bois", -1.6, .06, s * .42 - .04, 3.2, .1, .08, 0xdcbb84, ""); t.boite("bois", -1.6, .62, s * .42 - .04, 3.2, .1, .08, 0xdcbb84, ""); for (const q of [-1.5, -.05, 1.4]) t.boite("bois", q, 0, s * .42 - .05, .1, .82, .1, 0xd4b078, "b"); t.barre("bois", [-1.4, .14, s * .42], [-.05, .64, s * .42], .07, 0xdcbb84); t.barre("bois", [1.4, .14, s * .42], [.05, .64, s * .42], .07, 0xdcbb84); } for (const q of [-1.5, -.05, 1.4]) t.boite("bois", q, .56, -.42, .1, .12, .84, 0xdcbb84, ""); t.fin(); }
  // le rocher doré, la forme d'ivoire sur sa boîte, une pierre au bout d'une tige, la vitrine
  const caillou = (x, y, v, r, c, g, m = "uni") => nappe(t, m, (s, k) => { const a = s * TAU, b = k * Math.PI, d = r * (1 + .1 * Math.sin(3 * a + g) * Math.sin(b) + .08 * Math.sin(2 * b * 2 + g) + .05 * Math.sin(7 * a) * Math.sin(b) ** 2); return [x + d * 1.15 * Math.sin(b) * Math.cos(a), y - d * Math.cos(b), v + d * Math.sin(b) * Math.sin(a)]; }, 22, 14, (s, k, p) => mele(c, 0x7a5a1a, .25 + .25 * Math.sin(p[0] * 14 + g) * Math.sin(p[1] * 17)), p => [p[0] - x, p[1] - y, p[2] - v]);
  caillou(5.3, .36, 15.3, .37, 0xd6a636, 1); caillou(5.72, .24, 15.6, .24, 0xcf9d30, 4); caillou(6.9, 2.75, 21.2, .22, 0xa99a80, 2, "beton"); t.barre("metal", [6.9, 0, 21.2], [6.9, 2.6, 21.2], .025, NOIR); t.cylindre("metal", 6.9, 0, 21.2, .18, .02, NOIR, 16);
  t.boite("bois", 6.7, 0, 17.3, .6, .38, .6, 0x6e3423, "b"); nappe(t, "enduit", (s, k) => { const a = s * TAU, y = .38 + 1.0 * k, r = .1 + .32 * Math.sin(Math.PI * Math.min(1, k * 1.02)) ** .7 * (.5 + .7 * k); return [7 - .16 * Math.sin(k * 3) + r * Math.cos(a), y, 17.6 + .4 * r * Math.sin(a)]; }, 20, 14, 0xd8cbae, p => [p[0] - 7, .01, p[2] - 17.6]);
  { const [x, v, L, D, H] = [2.2, 3.05, 1.4, .7, 1.05], G = 0x2a8c80; t.boite("laque", x, 0, v, L, .5, D, 0xe3e6e6, "b"); for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) t.boite("laque", x + a * (L - .012), .5, v + b * (D - .012), .012, H - .5, .012, G, ""); for (const [A, U, W, n] of [[[x, .5, v], [L, 0, 0], [0, H - .5, 0], [0, 0, -1]], [[x, .5, v + D], [L, 0, 0], [0, H - .5, 0], AV], [[x, .5, v], [0, 0, D], [0, H - .5, 0], [-1, 0, 0]], [[x + L, .5, v], [0, 0, D], [0, H - .5, 0], [1, 0, 0]], [[x, H, v], [L, 0, 0], [0, 0, D], HA]]) t.pan("voile", A, U, W, n, 0xbfe6de); for (const [a, b, c, d] of [[x, v, L, .012], [x, v + D - .012, L, .012], [x, v, .012, D], [x + L - .012, v, .012, D]]) t.boite("laque", a, H - .006, b, c, .014, d, G, ""); for (let i = 0; i < 6; i++) t.barre("bois", [x + .15 + .2 * i, .53, v + .14], [x + .22 + .19 * i, .55, v + .56], .035, i % 2 ? 0x8a6a48 : 0xb89468); }
  // sur le mur du fond : la tempête au nord, une toile claire au sud, un petit cadre ; une chaise pliante noire près du vitrage
  // des crêtes blanches en désordre sur un vert sombre, sous un ciel de plomb
  const vague = (x, y) => Math.sin(x * 9 + 2.6 * Math.sin(y * 7 + x * 3)) * Math.sin(y * 13 + x * 4); tableau(t, MUR1 - 5.8, .36, 4.8, 3.16, (s, k) => { const h = .5 + .07 * Math.sin(s * 7 + 1) + .05 * Math.sin(s * 15 + 2), w = vague(s, k), ciel = mele(mele(0x343943, 0x7b7e8a, .5 + .5 * Math.sin(s * 5 - k * 6 + 1.4 * Math.sin(k * 9))), 0xa5a0ac, .3 * Math.max(0, w)); if (k > h) return ciel; let e = 0; for (const [y, p, q, l] of [[.0, 9, 1, .07], [.13, 13, 3, .055], [.25, 11, 5.2, .06], [.37, 17, .4, .05]]) e = Math.max(e, (1 - Math.abs(h - y - .045 * Math.sin(s * p + q) - .03 * Math.sin(s * p * 2.3 + q * 2) - k) / l) * (.35 + .65 * Math.sin(s * p * .6 + q) ** 2)); return mele(mele(0x182a30, 0x3a7370, .5 + .5 * w), 0xe4ebe9, Math.max(0, Math.min(1, e))); });
  tableau(t, -1.1, .36, 4.3, 3.1, (s, k) => mele(mele(0xe5ddca, 0xcfc4a8, .5 + .5 * vague(s * .7, k * .6)), 0xb9a88a, .3 * Math.max(0, Math.sin(k * 5 + s * 2)))); t.boite("laque", 5.9, 2.7, VM - .04, .3, .3, .04, NOIR, "a"); t.pan("uni", [5.94, 2.74, VM - .042], [.22, 0, 0], [0, .22, 0], [0, 0, -1], 0xb9d0c0); t.pan("uni", [6, 2.8, VM - .044], [.1, 0, 0], [0, .1, 0], [0, 0, -1], 0x2e7a5c);
  t.dans(XO - 1.5, 0, VM - 1.2, 2.5); for (const s of [-1, 1]) { t.barre("metal", [s * .21, 0, -.22], [s * .2, .84, .2], .022, NOIR); t.barre("metal", [s * .19, 0, .24], [s * .19, .46, -.18], .022, NOIR); } t.boite("laque", -.2, .44, -.2, .4, .03, .38, NOIR, ""); t.boite("laque", -.2, .66, .1, .4, .18, .03, NOIR, ""); t.fin();
}

// ------------------------------------------------ la ville en bois
/** Tout est rond ou presque : r de 0 à 1, l'ovale est plus long dans le sens de la salle ; a = 0 vers la Loire, π/2 vers le mur du fond. */
function maquette(t) {
  const {x, v, rx, rv} = VILLE, P = (r, a, y) => [r * rx * Math.cos(a), y, r * rv * Math.sin(a)], dehors = p => [p[0], .001, p[2]], dedans = p => [-p[0], .001, -p[2]], O = .32; t.dans(x, 0, v, -TH);
  /** Un secteur d'anneau plein, de r0 à r1 et de a0 à a1, entre deux hauteurs. */
  const arc = (r0, r1, a0, a1, y0, y1, c = BOIS, n = Math.max(3, Math.ceil((a1 - a0) * 7))) => { const A = s => a0 + (a1 - a0) * s; nappe(t, "enduit", (s, k) => P(r0 + (r1 - r0) * k, A(s), y1), n, 1, c, HA, true); nappe(t, "enduit", (s, k) => P(r1, A(s), y0 + (y1 - y0) * k), n, 1, BOIS2, dehors); if (r0 > .01) nappe(t, "enduit", (s, k) => P(r0, A(s), y0 + (y1 - y0) * k), n, 1, BOIS2, dedans); if (a1 - a0 < 6.2) for (const [a, s] of [[a0, 1], [a1, -1]]) { const p = P(r0, a, y0), q = P(r1, a, y0); t.pan("enduit", p, [q[0] - p[0], 0, q[2] - p[2]], [0, y1 - y0, 0], [s * Math.sin(a), 0, -s * Math.cos(a)], BOIS2); } };
  /** Un cercle vrai, posé quelque part : tambours, tours, cuvettes. */
  const rond = (cx, cv, prof, c = BOIS, n = 26) => prof.slice(1).forEach((q, i) => t.tour("enduit", cx, O, cv, [prof[i], q], Math.abs(q[0] - prof[i][0]) < .3 * Math.abs(q[1] - prof[i][1]) ? (q[1] < prof[i][1] ? 0x9c7a54 : mele(BOIS, BOIS2, .55)) : c, n));
  const marches = (cx, cv, a, l, L, h0, h1, n = 12) => { t.dans(cx, O, cv, a); for (let i = 0; i < n; i++) { const y = h0 + (h1 - h0) * (i + 1) / n, d = L / n; t.pan("uni", [-l / 2, y, i * d], [l, 0, 0], [0, 0, d], HA, i % 2 ? 0xe9e7e0 : 0xb9b5aa); t.pan("uni", [-l / 2, 0, i * d], [l, 0, 0], [0, y, 0], [0, 0, h1 > h0 ? -1 : 1], 0xcfcac0); } for (const s of [-1, 1]) t.tri("enduit", [[s * l / 2, 0, 0], [s * l / 2, h0, 0], [s * l / 2, h1, L], [s * l / 2, 0, 0], [s * l / 2, h1, L], [s * l / 2, 0, L]], BOIS2, Array(6).fill([s, 0, 0])); t.fin(); };
  // le plateau, son bord, les terrasses en couronne et leurs coupures
  arc(0, 1, 0, TAU, 0, O, BOIS, 56);
  for (let k = 0; k < 8; k++) { const a = k * TAU / 8 + .39 - TAU / 16, m = k === 1 || k === 2; arc(.9, 1.008, a + .06, a + .72, O - .05, O + (m ? .3 : .22)); arc(.78, .9, a + .1, a + .66, O, O + .14); arc(.64, .78, a + .16, a + .4, O, O + .08); }
  for (let k = 0; k < 8; k++) { const a = k * TAU / 8 + .39 + .05, [px, , pv] = P(.86, a, 0), d = Math.atan2(-px, pv) + Math.PI; marches(px, pv, d, .42, .74, .15, .02, 10); const [qx, , qv] = P(.62, a, 0); marches(qx, qv, d, .36, .62, .12, .015, 9); }
  // sur les places, de chaque côté : des cours en creux, bordées de murets, et de longs escaliers blancs en biais
  for (const s of [-1, 1]) for (let i = 0; i < 5; i++) { const z = -2.0 + i * .98, u = s * (1.62 - .1 * Math.abs(i - 2)); for (const [a, b, l, p] of [[-.42, -.3, .84, .05], [-.42, .25, .84, .05], [s < 0 ? -.42 : .37, -.25, .05, .5]]) t.boite("enduit", u + a, O, z + b, l, .11, p, BOIS2, "b"); marches(u - s * .62, z - .42, s * .62, .3, .72, .015, .15, 11); if (i % 2) t.boite("enduit", u - .12, O, z - .14, .26, .07, .24, BOIS, "b"); }
  // au centre : un socle allongé, l'amphithéâtre dans sa couronne, puis le tambour fendu
  nappe(t, "enduit", (s, k) => [1.0 * k * Math.cos(s * TAU), O + .08, -.35 + 1.95 * k * Math.sin(s * TAU)], 40, 1, BOIS, HA, true); nappe(t, "enduit", (s, k) => [Math.cos(s * TAU), O + .08 * k, -.35 + 1.95 * Math.sin(s * TAU)], 40, 1, BOIS2, p => [p[0], .001, p[2] + .35]);
  const cuvette = (cv, R, h, n, fond) => { const p = [[R, 0], [R, h], [R * .84, h]]; for (let i = 0; i < n; i++) { const r = R * .84 - (R * .84 - fond) * i / n, y = h - (h - .1) * (i + 1) / n; p.push([r, y + .02], [r - (R * .84 - fond) / n, y]); } p.push([.001, p.at(-1)[1]]); rond(0, cv, p, BOIS, 40); };
  cuvette(.55, .86, .34, 11, .26); for (let i = 0; i < 8; i++) { const a = i / 8 * TAU + .2; t.boite("enduit", .79 * Math.cos(a) - .06, O + .34, .55 + .79 * Math.sin(a) - .06, .12, .08, .12, BOIS2, "b"); } 
  cuvette(-1.0, .72, .46, 4, .42); for (const s of [-1, 1]) { rond(s * .32, -.82, [[.23, .1], [.23, .4], [.16, .4], [.16, .16], [.001, .16]], BOIS, 18); t.boite("enduit", s * .32 - .19, O + .1, -1.36, .38, .26, .09, BOIS, "b"); } t.boite("uni", -.035, O + .02, -1.74, .07, .445, .05, 0x3a2a1a, ""); t.boite("enduit", -.05, O + .1, -1.62, .08, .24, 1.2, 0xe8c592, "b");
  // les tours en cône : deux grosses à fente au fond, quatre fines, des troncs bas ; de petits tambours
  const cone = (r, a, R, h, s = .55) => { const [cx, , cv] = P(r, a, 0); rond(cx, cv, [[R * 1.3, 0], [R * 1.3, .12], [R * 1.02, .12], [R, .14], [R * s, h], [R * s * .72, h], [R * s * .66, h - .06], [.001, h - .06]]); return [cx, cv]; };
  for (const s of [0, 1]) { const A = a => s ? Math.PI - a : a; for (const [r, a, R, h, k] of [[.82, 1.0, .3, 1.0, .7], [.6, .98, .18, .82, .5], [.78, -.5, .24, .92, .5], [.73, .38, .4, .4, .6], [.86, -.98, .34, .3, .62]]) { const [cx, cv] = cone(r, A(a), R, h, k); if (r === .8 && h > 1) t.barre("uni", [cx, O + .14, cv - R * 1.0], [cx, O + h, cv - R * .63], .05, 0x3a2a1a, .02); } for (const [r, a] of [[.52, 1.32], [.62, 1.22], [.66, .12], [.6, -.62], [.87, .74], [.87, -.05], [.44, -1.12]]) { const [cx, , cv] = P(r, A(a), 0); rond(cx, cv, [[.2, 0], [.2, .16], [.15, .16], [.15, .22], [.1, .22], [.1, .1], [.001, .1]], BOIS, 18); } }
  // devant : deux arcs de gradins blancs, comme des ailes
  for (const [a0, a1] of [[-Math.PI / 2 - .42, -Math.PI / 2 - .07], [-Math.PI / 2 + .07, -Math.PI / 2 + .42]]) for (let i = 0; i < 4; i++) { arc(.66 + .05 * i, .71 + .05 * i, a0, a1, O, O + .32 - .07 * i, i ? 0xe2dccd : BOIS, 8); }
  t.fin();
}
