// Théâtre 100 Noms, dans le Hangar à bananes : un petit foyer, puis la salle rouge et or.
// Repère : l'origine est au milieu d'une baie du côté de la Loire ; x va vers le sud-ouest, v vers l'intérieur du hangar, y depuis le sol (7,15 m NGF).
// Mesuré : la longueur, la largeur et la hauteur du hangar (LiDAR et maquette du dehors).
// Vu sur la seule photo disponible : le rideau, le cadre de scène en anse de panier, les galeries à médaillons et croisillons, les arcades rouges,
//   le plafond peint à lampes rondes, la poutre rouge décalée, les rangs de fauteuils, l'allée de gauche et ses colonnes, le couloir mauve.
//   Les cotes sont déduites de la perspective : un fauteuil de 60 cm, un œil à 3,4 m du sol.
// Supposé : la travée du hangar, tout le foyer, l'arrière de la salle et son gradin (la photo est prise de là-haut), ce qu'il y a derrière le rideau.
import {Marche} from "../moteur.js";
import {PLI, garde, jour, lieuDe, mele, meuble, moulure, mur, nappe, salle, tableau, volee} from "./outils.js";

const HA = [0, 1, 0], BAS = [0, -1, 0], AV = [0, 0, 1];
const CREME = 0xf6d892, IVOIRE = 0xfbeccb, OR = 0xd49422, ORP = 0xe2ac44, SAUMON = 0xd9844e, ROUGE = 0x9c1220, VELOURS = 0x8c1420, TAPIS = 0xa3141e, MARBRE = 0xecd9cd, NOIR = 0x17161a, MAUVE = 0x6b4a86;
// foyer de v = 0 à VF ; salle de V0 à VS (mur de scène) ; XG et XD : murs de gauche et de droite ; BG et BD : bord des galeries
const VF = 6.6, V0 = 6.9, VS = 23, XG = -6.5, XD = 4.9, XC = (XG + XD) / 2, H = 4.75, HF = 3.9, BG = -4.25, BD = 4.15, YB = 2.5, RAIL = 3.45, VB = 19.6, PAS = 2.8;
const SCENE = .9, CADRE = {s: 0, w: 7.2, y0: SCENE, y1: 3.45, f: .78}, GRAND = {s: 0, w: 7.95, y0: 0, y1: 3.4, f: 1.2};
const PORTE = {s: 0, w: 4.4, y0: 0, y1: 3.3}, PASSAGE = {s: -5.35, w: 1.7, y0: 0, y1: 2.15};
// les rangs : i = 0 devant la scène ; à partir du huitième, chaque rang monte d'une marche de gradin
const RANG = .97, V1 = 21.1, MONTE = .29, PLATS = 7, RANGS = 13, vRang = i => V1 - RANG * i, yRang = i => MONTE * Math.max(0, i - PLATS + 1), VG = vRang(PLATS) + .87, VH = vRang(RANGS - 1) - .1, YH = yRang(RANGS - 1), XE = -4.1, XM = -3.2;
const LAMPES = [19.8, 17, 14.2, 11.4, 8.6].flatMap(v => [[XC - 2.5, v], [XC + 2.5, v]]);

/** Un quadrillage de losanges posé sur un mur (repère du mur) ; « garde » choisit les morceaux à dessiner. */
function croisillons(t, x0, x1, y0, y1, v, pas, e, c, garde_ = null, nom = "uni") {
  const N = Array(6).fill(AV), trait = (a, b, ya, yb) => { const l = Math.hypot(b - a, yb - ya), p = -(yb - ya) / l * e / 2, q = (b - a) / l * e / 2; t.tri(nom, [[a + p, ya + q, v], [b + p, yb + q, v], [b - p, yb - q, v], [a + p, ya + q, v], [b - p, yb - q, v], [a - p, ya - q, v]], c, N); };
  for (const d of [1, -1]) for (let k = -Math.ceil((y1 - y0) / pas) - 1; k * pas < x1 - x0 + y1 - y0; k++) {
    const x = x0 + k * pas, au = y => d > 0 ? x + y - y0 : x + y1 - y; let ya = d > 0 ? y0 + Math.max(0, x0 - x) : y1 - Math.min(y1 - y0, x1 - x), yb = d > 0 ? y0 + Math.min(y1 - y0, x1 - x) : y1 - Math.max(0, x0 - x);
    if (yb - ya < .01) continue; if (!garde_) { trait(au(ya), au(yb), ya, yb); continue; }
    const n = Math.ceil((yb - ya) / (pas / 2)); for (let i = 0; i < n; i++) { const p = ya + (yb - ya) * i / n, q = ya + (yb - ya) * (i + 1) / n; if (garde_(au((p + q) / 2), (p + q) / 2)) trait(au(p), au(q), p, q); }
  }
}
/** Un médaillon doré : un soleil de feuilles, avec deux petits rinceaux. */
function medaillon(t, x, y, v, r, c = OR, ailes = true) {
  nappe(t, "or", (s, k) => { const a = -s * 6.28319, q = r * k * (1 - .2 * k * (.5 - .5 * Math.cos(9 * a))); return [x + q * Math.cos(a), y + q * Math.sin(a), v + .055 * Math.sqrt(Math.max(0, 1 - k)) + .025 * k * (1 - k) * (1 + Math.cos(9 * a))]; }, 36, 4, c, AV);
  if (ailes) for (const s of [-1, 1]) t.tube("or", Array.from({length: 9}, (_, i) => { const a = i / 8 * 4.6; return [x + s * (r * .8 + .17 * Math.sin(a) * (1 - i / 14) + .02 * i), y - .1 + .12 * (1 - Math.cos(a)), v + .015]; }), .018, c, 5);
}
/** Un encadrement de baguettes. */
function baguettes(t, x0, x1, y0, y1, v, e, c, nom = "uni") { for (const [x, y, l, h] of [[x0, y0, x1 - x0, e], [x0, y1 - e, x1 - x0, e], [x0, y0 + e, e, y1 - y0 - 2 * e], [x1 - e, y0 + e, e, y1 - y0 - 2 * e]]) t.boite(nom, x, y, v, l, h, .02, c, "f"); }
/** Une feuille d'acanthe simplifiée : trois lobes dorés, pour les chapiteaux et les consoles. */
function console_(t, x, y, v, k = 1) { t.coussin("or", x, y, v + .05 * k, .24 * k, .1 * k, .12 * k, .04 * k, OR); t.tour("or", x, y - .3 * k, v + .02, [[.015 * k, 0], [.05 * k, .08 * k], [.07 * k, .2 * k], [.11 * k, .3 * k]], ORP, 8, 1, .9); for (const s of [-1, 1]) t.tour("or", x + s * .1 * k, y - .07 * k, v + .07 * k, [[.001, 0], [.045 * k, .03 * k], [.045 * k, .08 * k], [.001, .11 * k]], OR, 7); }
/** Un balustre doré tourné. */
const quille = (t, x, y, v, h, c = ORP) => t.tour("uni", x, y, v, [[.045, 0], [.045, h * .08], [.022, h * .16], [.055, h * .42], [.022, h * .78], [.045, h * .9], [.045, h]], c, 8);

/** Un fauteuil de velours, tourné vers +v : dossier aux épaules rondes, assise, accoudoirs. */
const DOS = [[-.25, .36], [-.265, .78], [-.235, .9], [-.15, .965], [0, .985], [.15, .965], [.235, .9], [.265, .78], [.25, .36]];
function fauteuil(t, x, y, v) {
  const n = DOS.length, L = [], NL = [], T = [], NT = []; for (const [e, s, k] of [[0, -1, 1], [.1, 1, .95]]) for (let i = 1; i + 1 < n; i++) for (const p of [DOS[0], DOS[i], DOS[i + 1]]) { L.push([x + p[0] * k, y + .36 + (p[1] - .36) * k, v + e - .08 * (p[1] - .36)]); NL.push([0, 0, s]); }
  for (let i = 0; i + 1 < n; i++) { const [a, b] = [DOS[i], DOS[i + 1]], d = [-(b[1] - a[1]), b[0] - a[0], 0], l = Math.hypot(d[0], d[1]), m = d.map(q => q / l), P = (p, e) => [x + p[0], y + p[1], v + e - .08 * (p[1] - .36)]; T.push(P(a, 0), P(b, 0), P(b, .1), P(a, 0), P(b, .1), P(a, .1)); for (let j = 0; j < 6; j++) NT.push(m); }
  t.tri("velours", L, VELOURS, NL); t.tri("velours", T, 0x5c0c16, NT); t.boite("velours", x - .24, y + .36, v + .08, .48, .13, .42, VELOURS, "bf"); for (const s of [-1, 1]) t.boite("uni", x + s * .285 - .025, y, v, .05, .62, .44, 0x4a1a14, "bf"); t.boite("uni", x - .26, y + .28, v, .52, .08, .02, 0x4a1a14, "a");
}

export default l => {
  const M = new Marche(), fo = salle(XG, XD, 0, VF, 0, HF, {lueur: 1.6}), sa = salle(XG, XD, V0, VS, 0, H, {lueur: 1.95}), co = salle(XG, BG - .15, VS, 27.4, 0, YB, {lueur: 1.2}), L = [fo, sa, co];
  jour(fo, [0, 1.65, .05], [2.1, 0, 0], [0, 1.6, 0], AV, .8, 2, 2); jour(sa, [PASSAGE.s, 1.1, V0], [.85, 0, 0], [0, 1.05, 0], AV, 1, 1, 1, fo); jour(fo, [PASSAGE.s, 1.1, VF], [.85, 0, 0], [0, 1.05, 0], [0, 0, -1], 1, 1, 1, sa); jour(co, [-5.45, 1.2, VS], [1, 0, 0], [0, 1.1, 0], AV, 1, 1, 1, sa);
  for (const [x, v] of LAMPES) sa.lampes.push({p: [x, H - .3, v], f: 2.6, veille: true}); for (const s of [-1, 1]) for (let i = 0; i < 5; i++) { const x = s < 0 ? XG + .35 : XD - .35, v = VB - PAS * i; sa.lampes.push({p: [x, 1.95, v], f: .42, veille: true, haut: 1.6}, {p: [x, 3.95, v], f: .42, veille: true, haut: 1.4}); }
  for (const x of [-2.4, 0, 2.4]) sa.lampes.push({p: [x, 1.5, 22.2], f: 1.5, veille: true}); sa.lampes.push({p: [0, 4.2, 20.6], f: 2.6, veille: true}); for (const v of [8.5, 12, 15.5, 18.6]) sa.lampes.push({p: [-5.4, 2.1, v], f: .7, veille: true, haut: 2.3}); co.lampes.push({p: [-5.4, 2.1, 25], f: 1.6, veille: true}); for (const x of [-3.9, -.8, 2.3]) fo.lampes.push({p: [x, HF - .3, 3.3], f: 3, veille: true});

  // ------------------------------------------------ où l'on marche
  M.zone(XG + .3, .3, XD - .3, VF - .3, 0); M.zone(PASSAGE.s - .55, VF - .5, PASSAGE.s + .55, V0 + .5, 0); M.zone(XG + .35, V0 + .3, XE - .2, VS - .3, 0); M.zone(XG + .35, vRang(0) + .5, XD - .3, VS - .45, 0); M.zone(XG + .35, VS - .5, BG - .45, 27.1, 0);
  M.zone(XE - .4, VG - .1, XM - .1, VG + .78, 0); volee(null, M, XE, XM, VG, VH, 0, YH, "", 0, 0, {marge: .28}); M.zone(XE + .3, V0 + .3, BD - .3, VH + .05, YH); garde(M, XE, V0, XE, VG - .1, -1, 3, .04);
  for (let i = 0; i < PLATS - 1; i++) M.bloc(.05, vRang(i) + .25, 4.05, .26, 0, 0, 1); for (let i = PLATS; i < RANGS; i++) M.bloc((XM + BD) / 2 + .1, vRang(i) + .25, (BD - XM) / 2, .3, 0, 0, yRang(i) + 1); M.bloc((XM + BD) / 2, (VG + VH) / 2, (BD - XM) / 2 - .05, (VG - VH) / 2 - .3, 0, 0, 3.4); M.bloc((XE + BD) / 2 + .5, vRang(PLATS - 1) + .2, 3.6, .3, 0, 0, 1);
  for (const v of COLONNES) M.bloc(BG - .05, v, .1, .1, 0, 0, 2.3); for (const [x, v] of SOLO) M.bloc(x, v + .2, .27, .27, 0, 0, 1); garde(M, BD, vRang(RANGS - 1) - .6, BD, V0, 1.5, 3.6, .06);
  M.bloc(2.9, 4.9, 1.45, .35, 0, 0, 1.1); M.bloc(XG + .35, 2.6, .3, 1.3, 0, 0, .9); meuble(fo, M, "ficus", {h: 1.8}, 4.3, 0, .55, 0, 5); meuble(fo, M, "ficus", {h: 1.7}, -5.9, 0, .5, 0, 9); for (const [x, g] of [[-2.9, 3], [-1.1, 8]]) fo.meubles.push({nom: "cadre", o: {l: .95, h: 1.3, y: 1.15, dore: true}, x, y: 0, v: VF, a: Math.PI, g});

  return lieuDe(l, {M, L, top: H, rayon: 30, vues: ["b"], sonde: () => [0, -1.4], porte: {x: 0, w: 4.4, h: 3.3, v: 0}, boite: {x0: XG, x1: XD, v0: 0, v1: 27.5}, coques: [[XG - .3, XD + .3, H + .1, H + .3, -.1, 27.8], [XG - .4, XG - .2, 0, H + .2, 0, 27.8], [XD + .2, XD + .4, 0, H + .2, 0, 27.8], [XG - .3, PORTE.s - 2.2, 0, H, -.3, -.1], [PORTE.s + 2.2, XD + .3, 0, H, -.3, -.1], [-2.2, 2.2, 3.3, H, -.3, -.1], [XG - .3, XD + .3, 0, H, 27.5, 27.7]],
    mots: [[-4.2, XD, 22, 25, -1, 4.8, "La scène", "Un grand rideau rouge dans un cadre blanc et or, comme dans les théâtres à l'italienne. Il reste fermé : aucune photo ne montre ce qu'il y a derrière."], [XG - .2, XD + .2, V0, VS, 4.35, 5, "Le plafond", "Des lampes rondes au centre de cercles peints, et une poutre rouge qui n'est pas dans l'axe de la scène."],
      [XG, BG + .15, V0, 20, 2.25, 4.4, "Les galeries", "Des soleils dorés et des croisillons décorent les balcons des deux côtés. On ne peut pas y monter ici."], [BD - .15, XD + .2, V0, 20, 2.25, 4.4, "Les galeries", "Des soleils dorés et des croisillons décorent les balcons des deux côtés. On ne peut pas y monter ici."], [XM - 1, BD, V0, VG, -1, 3, "Le gradin", "L'arrière de la salle est supposé. Montez : on retrouve la vue de la photo qui a servi de modèle."],
      [BG + .1, BD, VG, 22, -1, 1.4, "Les fauteuils", "Des rangs de fauteuils de velours rouge. Leur nombre exact n'est pas connu ici."], [XG - .2, BG, VS, 28, -1, 2.4, "Le couloir", "Le couloir mauve et la porte rouge se devinent sur la photo. Leur longueur est supposée."], [XG - .2, XD + .2, -.4, V0, -1, 4, "Le foyer", "Ce foyer est imaginé : aucune photo ne le montre. La place du théâtre dans le Hangar à bananes est supposée aussi."], [XG - .3, XD + .3, V0, VS, -1, 5, "La salle", "Version simplifiée, d'après une seule photo. Le théâtre est installé dans l'ancien hangar où mûrissaient les bananes des Antilles."]],
    dessine(t, vitres) { foyer(t, fo, vitres); salleRouge(t, sa); scene(t, sa, co); }});
};
const COLONNES = [18.4, 14.6, 10.8], SOLO = [[-4.62, 17.95], [-4.7, 17.05]];

// ------------------------------------------------ le foyer (supposé)
function foyer(t, fo, vitres) {
  t.piece = fo; const L = XD - XG; t.pan("tapis", [XG, 0, 0], [L, 0, 0], [0, 0, VF], HA, TAPIS, 1); t.pan("enduit", [XG, HF, 0], [L, 0, 0], [0, 0, VF], BAS, IVOIRE, 1); mur(t, "enduit", XG, XD, 0, HF, 0, 1, [PORTE], CREME, 1); mur(t, "enduit", XG, XD, 0, HF, VF, -1, [PASSAGE], CREME, 1);
  for (const [x, s] of [[XG, 1], [XD, -1]]) t.pan("enduit", [x, 0, 0], [0, 0, VF], [0, HF, 0], [s, 0, 0], CREME, 1);
  // la baie vitrée, la Loire derrière
  tableau(t, "enduit", PORTE, 0, -.3, CREME); (vitres.b ||= []).push([[-2.2, 0, -.26], [4.4, 0, 0], [0, 3.3, 0], AV]); for (let i = 0; i <= 4; i++) t.boite("metal", -2.2 + i * 1.08, 0, -.24, .08, 3.3, .08, 0x33363a, "b"); for (const y of [0, 2.25, 3.22]) t.boite("metal", -2.2, y, -.24, 4.4, .08, .08, 0x33363a, ""); for (const s of [-1, 1]) t.boite("or", s * .12 - .015, .95, -.15, .03, .5, .04, OR, "");
  // le soubassement, la corniche
  for (const [x0, x1, v, a] of [[XG, -2.25, 0, 0], [2.25, XD, 0, 0], [-XD, 4.45, VF, 1], [6.25, -XG, VF, 1]]) { t.dans(0, 0, v, a ? Math.PI : 0); plinthe(t, x0, x1); t.fin(); } t.dans(XG, 0, 0, PLI.g); plinthe(t, -VF, 0); t.fin(); t.dans(XD, 0, 0, PLI.d); plinthe(t, 0, VF); t.fin();
  for (const [x, v, l, p] of [[XG, 0, L, .14], [XG, VF - .14, L, .14], [XG, 0, .14, VF], [XD - .14, 0, .14, VF]]) t.boite("uni", x, HF - .2, v, l, .2, p, ORP, "h"); for (const x of [-3.9, -.8, 2.3]) lampe(t, x, HF, 3.3);
  // la porte de la salle : deux battants rouges ouverts, un cadre doré
  tableau(t, "uni", PASSAGE, VF, V0, ROUGE); t.pan("tapis", [PASSAGE.s - .85, 0, VF], [1.7, 0, 0], [0, 0, V0 - VF], HA, TAPIS); for (const s of [-1, 1]) t.boite("or", PASSAGE.s + s * .92 - .07, 0, VF - .06, .14, 2.3, .06, OR, "ba"); t.boite("or", PASSAGE.s - .99, 2.15, VF - .06, 1.98, .15, .06, OR, "a"); for (const s of [-1, 1]) t.boite("velours", PASSAGE.s + s * .87 + (s < 0 ? -.8 : 0), .02, VF - .1, .8, 2.08, .04, ROUGE, ""); t.boite("veille", PASSAGE.s - .3, 2.42, VF - .05, .6, .2, .05, 0x2ab060, "a");
  // le comptoir des billets, une banquette, un miroir
  t.boite("uni", 1.45, 0, 4.55, 2.9, 1.02, .7, CREME, "b"); t.boite("marbre", 1.38, 1.02, 4.5, 3.04, .05, .8, MARBRE, ""); t.dans(0, 0, 4.55, Math.PI); for (const x of [-4.2, -3.25, -2.3]) { baguettes(t, x, x + .8, .2, .88, 0, .03, OR, "or"); medaillon(t, x + .4, .54, .004, .15, OR, false); } t.fin(); t.boite("uni", 2.3, 1.07, 4.85, .36, .26, .04, NOIR, "b"); t.boite("carton", 3.4, 1.07, 4.7, .24, .05, .3, IVOIRE, "b");
  t.coussin("velours", XG + .36, .2, 2.6, .6, .26, 2.6, .06, VELOURS); t.coussin("velours", XG + .1, .42, 2.6, .16, .5, 2.6, .06, VELOURS); t.boite("bois", XG + .08, 0, 1.4, .5, .2, 2.4, 0x2e1712, "b"); t.dans(XG, 0, 2.6, PLI.g); baguettes(t, -1.1, 1.1, 1.25, 2.9, 0, .09, OR, "or"); t.pan("miroir", [-1.02, 1.33, .008], [2.04, 0, 0], [0, 1.49, 0], AV, 0xdfe4e6); medaillon(t, 0, 2.95, .02, .2); t.fin();
}
const plinthe = (t, x0, x1) => { t.boite("uni", x0, 0, 0, x1 - x0, .16, .03, ORP, "bf"); t.boite("uni", x0, .92, 0, x1 - x0, .06, .04, OR, "f"); };
const lampe = (t, x, y, v, R = .39) => { t.cylindre("veille", x, y - .15, v, R, .13, 0xfff3dc, 26, false); t.tour("veille", x, y - .15, v, [[.001, 0], [R, .001]], 0xfff6e6, 26); t.cylindre("metal", x, y - .05, v, R * .8, .05, 0xd8d8d6, 20, false); };

// ------------------------------------------------ la salle
function salleRouge(t, sa) {
  t.piece = sa; const L = XD - XG, D = VS - V0; t.pan("tapis", [XG, 0, V0], [L, 0, 0], [0, 0, D], HA, TAPIS, .9);
  // le plafond peint : des caissons entre une poutre rouge et des poutres dorées, un cercle brun autour de chaque lampe
  nappe(t, "enduit", (s, k) => [XG + L * s, H, V0 + D * k], 34, 46, (s, k) => { const x = s * L, v = k * D, g = .5 + .25 * Math.sin(x * 1.9 + Math.sin(v * 1.3) * 1.5) + .25 * Math.sin(v * 2.3 + Math.sin(x * 1.1) * 1.7); return mele(0xefcda0, 0xdaa47c, g); }, BAS);
  for (const [x, v] of LAMPES) { nappe(t, "enduit", (s, k) => { const a = s * 6.28319, q = .3 + 1.0 * k; return [x + q * 1.12 * Math.cos(a), H - .006, v + q * Math.sin(a)]; }, 48, 14, (s, k) => { const a = s * 6.28319, q = .3 + k, f = .5 + .5 * Math.cos(12 * a), anneau = (z, e) => Math.exp(-(((q - z) / e) ** 2)); return mele(mele(0xf0d2a8, 0x9c6e54, Math.min(1, .8 * anneau(.62, .05) + .75 * anneau(1.0, .06) + .55 * f * anneau(.82, .1))), 0xe4b88e, k ** 5); }, BAS, true); lampe(t, x, H, v); }
  t.boite("uni", XC - .28, H - .27, V0, .56, .27, D, 0xb0383a, "hfa"); for (const s of [-1, 1]) t.boite("uni", XC + s * .28 - (s < 0 ? .035 : 0), H - .1, V0, .035, .1, D, 0x8c2a2c, "hfa");
  for (let i = 0; i < 6; i++) { const v = 21.2 - PAS * i; for (const [a, b] of [[XG, XC - .28], [XC + .28, XD]]) { t.boite("uni", a, H - .23, v - .12, b - a, .23, .24, 0xcfa552, "hgd"); for (const s of [-1, 1]) t.boite("uni", a, H - .08, v + s * .15 - .03, b - a, .08, .06, 0xe0cc98, "hgd"); } } for (const x of [XG, XD - .3]) t.boite("uni", x, H - .23, V0, .3, .23, D, 0xc2a566, "hfa"); t.boite("metal", -2.2, H - .02, 13.85, 1.05, .02, .7, 0x4a3a2a, "h"); for (let i = 0; i < 7; i++) t.boite("metal", -2.15 + i * .14, H - .032, 13.88, .03, .012, .64, 0x2a211a, "h");
  // les deux côtés : arcades de velours rouge sur deux étages, entre des pilastres dorés et éclairés
  const centres = [0, 1, 2, 3].map(i => VB - PAS * (i + .5)), bas = c => ({s: c, w: 2.12, y0: .95, y1: 1.72, f: .42}), haut = c => ({s: c, w: 2.12, y0: 2.75, y1: 3.75, f: .42});
  for (const s of [-1, 1]) { t.dans(s < 0 ? XG : XD, 0, 0, s < 0 ? PLI.g : PLI.d); const T = centres.map(c => s * c), X = (a, b) => s < 0 ? [-b, -a] : [a, b], [m0, m1] = X(V0, VS), trous = T.flatMap(c => [bas(c), haut(c)]); mur(t, "enduit", m0, m1, 0, H, 0, 1, trous, CREME, .8);
    for (const o of trous) { tableau(t, "uni", o, -.12, 0, ORP, true, 6); t.pan("velours", [o.s - o.w / 2, o.y0, -.12], [o.w, 0, 0], [0, o.y1 + o.f - o.y0, 0], AV, ROUGE, .7); moulure(t, "uni", o, .01, .045, IVOIRE, .07, 6, 5); }
    for (const c of T) { const g = c - 1.12, d = c + 1.12; t.boite("uni", g, .84, 0, d - g, .08, .06, OR, "f"); t.boite("uni", g, 0, 0, d - g, .14, .04, OR, "bf"); t.pan("uni", [g, .17, .004], [d - g, 0, 0], [0, .64, 0], AV, 0xe3c07c); croisillons(t, g + .04, d - .04, .19, .79, .012, .12, .022, OR, x => Math.abs(x - c) > .3); t.pan("uni", [c - .3, .17, .01], [.6, 0, 0], [0, .64, 0], AV, CREME); baguettes(t, c - .3, c + .3, .17, .81, .012, .03, OR); t.tube("or", Array.from({length: 17}, (_, i) => [c + .19 * Math.cos(i / 8 * Math.PI), .49 + .21 * Math.sin(i / 8 * Math.PI), .02]), .028, OR, 5); }
    for (let i = 0; i < 5; i++) { const x = s * (VB - PAS * i); for (const [a, b] of [[0, 2.28], [2.52, H - .24]]) { t.boite("uni", x - .19, a, 0, .38, b - a, .09, IVOIRE, "bhf"); t.boite("uni", x - .13, a + .2, .09, .26, b - a - .55, .012, CREME, "bhf"); const y = b - .12; console_(t, x, y, .1, 1.15); t.boite("veille", x - .035, y - .78, .105, .07, .3, .03, 0xffe2a6, "f"); t.boite("or", x - .06, y - .82, .1, .12, .04, .07, OR, "f"); for (let k = 0; k < (a ? 1 : 2); k++) t.coussin("or", x, a + .5 + .28 * k, .11, .1, .2, .04, .018, OR); } }
    decorPorte(t, s * (VB + VS + .05) / 2); t.fin(); }
  galerie(t, -1); galerie(t, 1);
  for (const v of COLONNES) { t.tour("marbre", BG - .05, 0, v, [[.14, 0], [.14, .06], [.095, .12], [.085, 1.2], [.075, 2.12]], MARBRE, 16); t.tour("or", BG - .05, 2.1, v, [[.08, 0], [.1, .04], [.15, .18], [.15, .2]], OR, 14); }
  // les fauteuils et le gradin
  for (let i = 0; i < RANGS; i++) { const y = yRang(i), v = vRang(i), k = i % 2, n = 13 - k; for (let j = 0; j < n; j++) { const x = (j - (n - 1) / 2) * .62; if (i >= PLATS - 1 && x < XM + .3) continue; fauteuil(t, x, y, v); } if (i < PLATS) continue; t.pan("tapis", [XM, y, i === RANGS - 1 ? V0 : v - .1], [XD - XM, 0, 0], [0, 0, i === RANGS - 1 ? VH + RANG - V0 : RANG], HA, TAPIS, 1); t.pan("bois", [XM, y - MONTE, v + .87], [XD - XM, 0, 0], [0, MONTE, 0], AV, 0x5a2620, 1); t.boite("or", XM, y - .03, v + .85, XD - XM, .03, .03, OR, "bf"); }
  for (const [x, v] of SOLO) fauteuil(t, x, 0, v); volee(t, null, XE, XM, VG, VH, 0, YH, "tapis", TAPIS, 0x7a1018, {flanc: "uni", dessous: 0}); t.pan("tapis", [XE, YH, V0], [XM - XE, 0, 0], [0, 0, VH - V0], HA, TAPIS, 1); t.pan("uni", [XE, 0, V0], [0, 0, VH - V0], [0, YH, 0], [-1, 0, 0], 0xe3c07c, .8);
  for (const [A, B] of [[[XE, YH + .95, V0], [XE, YH + .95, VH]], [[XE, YH + .95, VH], [XE, .95, VG]]]) { t.barre("uni", A, B, .06, ROUGE); const n = Math.round((B[2] - A[2]) / .32); for (let i = 0; i <= n; i++) { const v = A[2] + (B[2] - A[2]) * i / n, y = A[1] + (B[1] - A[1]) * i / n; t.barre("or", [XE, y - .95 + (B[1] < A[1] && i ? .08 : 0), v], [XE, y, v], .025, OR); } }
  // le mur du fond, derrière le gradin (supposé) : la même écriture, plus simple
  mur(t, "enduit", XG, XD, 0, H, V0, 1, [PASSAGE], CREME, .9); for (const x of [-1.9, .7, 3.3]) { const o = {s: x, w: 2.0, y0: YH + .55, y1: YH + 1.9, f: .4}; nappe(t, "velours", (s, k) => { const q = 1 - (2 * s - 1) ** 2; return [x - 1 + 2 * s, o.y0 + (o.y1 - o.y0 + o.f * Math.sqrt(Math.max(0, q))) * k, V0 + .015]; }, 16, 3, ROUGE, AV, true); moulure(t, "uni", o, V0 + .02, .05, OR, .02, 6, 5); } for (const s of [-1, 1]) t.boite("or", PASSAGE.s + s * .92 - .07, 0, V0, .14, 2.2, .05, OR, "bf"); t.boite("or", PASSAGE.s - .99, 2.15, V0, 1.98, .12, .05, OR, "f");
}
/** Près de la scène, sur les deux murs : une fausse porte de marbre sous un fronton doré. */
function decorPorte(t, c) {
  t.pan("marbre", [c - 1.42, .16, .006], [2.84, 0, 0], [0, 4.3, 0], AV, MARBRE, .9); t.boite("uni", c - 1.45, 0, 0, 2.9, .16, .06, ORP, "bf");
  for (const s of [-1, 1]) { for (const [a, b] of [[1.0, 1.36], [.08, .44]]) { const x0 = s > 0 ? c + a : c - b, o = {s: x0 + .18, w: .36, y0: .55, y1: a > .5 ? 3.5 : 2.55, f: .2}; moulure(t, "uni", o, .015, .022, SAUMON, 0, 5, 4); t.boite("uni", o.s - .2, .5, .006, .4, .045, .03, OR, "f"); } t.tour("uni", c + s * .74, .16, .13, [[.12, 0], [.12, .14], [.085, .2], [.075, 1.6], [.07, 2.7]], IVOIRE, 14); console_(t, c + s * .74, 2.98, .12, 1); t.coussin("or", c + s * .74, 1.1, .2, .1, .22, .05, .02, OR); }
  const Y = 3.2; t.boite("uni", c - 1.02, Y - .12, 0, 2.04, .14, .28, OR, "f"); croisillons(t, c - .62, c + .62, 2.72, Y - .14, .02, .1, .02, OR); const P = [[-1.12, Y], [1.12, Y], [0, Y + .78]], g = (p, q, e, d, col) => t.barre("uni", [c + p[0], p[1], d], [c + q[0], q[1], d], e, col, e); t.tri("marbre", P.map(p => [c + p[0], p[1], .09]), 0xf0d9b4, [AV, AV, AV]); for (const [e, d, col] of [[.17, .12, ORP], [.07, .24, OR]]) { g(P[0], P[1], e, d, col); g(P[0], [.02, P[2][1]], e, d, col); g([-.02, P[2][1]], P[1], e, d, col); } medaillon(t, c, Y + .3, .1, .15, OR, false);
}
/** La galerie d'un côté : plancher, garde-corps à médaillons et croisillons, lisse de velours, retour à balustres au bout. */
function galerie(t, s) {
  const x0 = s < 0 ? XG : BD, x1 = s < 0 ? BG : XD, xb = s < 0 ? BG : BD, D = VB - V0; t.boite("enduit", x0, YB - .2, V0, x1 - x0, .2, D, 0xecdcb4, "hgdf"); t.pan("tapis", [x0, YB, V0], [x1 - x0, 0, 0], [0, 0, D], HA, TAPIS, 1.2); t.pan("uni", [xb + s * .06, YB, V0], [0, 0, D], [0, RAIL - YB, 0], [s, 0, 0], ORP, 1.5);
  t.dans(xb, 0, 0, s < 0 ? PLI.g : PLI.d); const X = v => s * v, seg = (a, b) => [Math.min(X(a), X(b)), Math.abs(b - a)], [m0] = seg(V0, VB); t.pan("uni", [m0, YB - .2, 0], [D, 0, 0], [0, RAIL - YB + .2, 0], AV, CREME, .8);
  t.boite("uni", m0, YB - .2, 0, D, .1, .1, ORP, "f"); t.tube("or", Array.from({length: 2}, (_, i) => [m0 + D * i, YB - .2, .09]), .035, OR, 6); for (let v = V0 + .1; v < VB; v += .2) t.boite("or", X(v) - .07, YB - .23, .08, .14, .06, .06, OR, "f"); t.boite("uni", m0, YB - .06, 0, D, .035, .06, SAUMON, "f"); t.boite("uni", m0, RAIL - .16, 0, D, .05, .07, ORP, "f"); t.boite("velours", m0, RAIL - .08, -.12, D, .1, .26, ROUGE, "");
  // des panneaux en alternance : un soleil doré, puis un croisillon, séparés par de fins montants
  const y0 = YB + .02, y1 = RAIL - .2; let v = VB - .12, k = 0; while (v > V0 + .4) { const w = Math.min(k % 2 ? 1.35 : 1.0, v - V0 - .05), [a] = seg(v - w, v); if (w > .5) { baguettes(t, a + .1, a + w - .1, y0 + .03, y1 - .03, 0, .035, SAUMON); if (k % 2) medaillon(t, a + w / 2, (y0 + y1) / 2, .01, .24); else { t.pan("uni", [a + .135, y0 + .065, .004], [w - .27, 0, 0], [0, y1 - y0 - .13, 0], AV, 0xe0a878); croisillons(t, a + .135, a + w - .135, y0 + .065, y1 - .065, .012, .105, .024, CREME); } } for (const e of [.02, .055]) t.boite("uni", X(v) - .012 - s * e, y0 - .02, 0, .024, y1 - y0 + .04, .035, SAUMON, "bhf"); v -= w; k++; } t.fin();
  // le bout, vers la scène
  t.boite("uni", x0, YB - .2, VB, x1 - x0, .2, .06, ORP, "f"); t.boite("velours", x0, RAIL - .08, VB - .1, x1 - x0, .1, .2, ROUGE, ""); const n = Math.max(3, Math.round((x1 - x0) / .2)); for (let i = 0; i < n; i++) quille(t, x0 + (x1 - x0) * (i + .5) / n, YB, VB - .02, RAIL - YB - .08); if (s > 0) for (let i = 0; i < 2; i++) { t.boite("uni", BD - .2, RAIL - .3 - i * .2, VB + .1 + i * .02, .16, .15, .24, NOIR, ""); t.pan("veille", [BD - .19, RAIL - .29 - i * .2, VB + .345 + i * .02], [.14, 0, 0], [0, .13, 0], AV, 0x6a6a74); }
  if (s < 0) for (const v of [18, 15.4, 12.8, 10.2]) for (const d of [-.45, .45]) { t.dans(BG - .75, YB, v + d, -Math.PI / 2); fauteuil(t, 0, 0, -.5); t.fin(); }
}

// ------------------------------------------------ le mur de scène, le rideau, la loge et le couloir de gauche
function scene(t, sa, co) {
  t.piece = sa; const E = BG - .15; t.dans(0, 0, VS, Math.PI);       // repère du mur : x inversé, v vers la salle
  mur(t, "uni", -XD, -E, 0, H, 0, 1, [CADRE], 0xe6c37e, .5); tableau(t, "uni", CADRE, 0, -.45, IVOIRE, false, 14); const dedans = (o, x, y) => Math.abs(x) < o.w / 2 && (y < o.y1 || y < o.y1 + o.f * Math.sqrt(Math.max(0, 1 - (2 * x / o.w) ** 2)));
  croisillons(t, -4, 4, 3.2, H - .1, .014, .13, .024, OR, (x, y) => dedans(GRAND, x, y) && !dedans({...CADRE, w: CADRE.w + .24, f: CADRE.f + .1}, x, y)); croisillons(t, -XD, -E, 4.42, H, .012, .11, .022, OR, (x, y) => !dedans(GRAND, x, y)); moulure(t, "uni", CADRE, .03, .06, ORP, .05, 16, 6); moulure(t, "or", CADRE, .06, .028, OR, .13, 16, 5); moulure(t, "uni", GRAND, .05, .14, IVOIRE, 0, 16, 8); moulure(t, "uni", GRAND, .03, .05, CREME, .13, 16, 6);
  // la guirlande dorée du sommet, les pilastres et leurs cartouches
  const ys = CADRE.y1 + CADRE.f; for (const s of [-1, 1]) { t.tube("or", Array.from({length: 15}, (_, i) => { const u = i / 14, x = s * (.15 + 1.45 * u); return [x, CADRE.y1 + CADRE.f * Math.sqrt(1 - (x / 3.6) ** 2) + .14 + .05 * Math.sin(u * 13), .1]; }), .05, OR, 6); for (const u of [.3, .62, 1]) medaillon(t, s * (.15 + 1.45 * u), CADRE.y1 + CADRE.f * Math.sqrt(1 - ((.15 + 1.45 * u) / 3.6) ** 2) + .15, .1, .1, OR, false); } medaillon(t, 0, ys + .2, .1, .24); t.coussin("or", 0, ys + .06, .16, .16, .2, .08, .035, ORP);
  for (const s of [-1, 1]) { const x = s * 4.22; t.boite("uni", x - .17, 0, 0, .34, 4.42, .06, IVOIRE, "bf"); t.boite("uni", x - .2, 0, 0, .4, .22, .09, ORP, "bf"); baguettes(t, x - .13, x + .13, .3, 4.32, .06, .018, ORP); for (const y of [1.7, 2.75, 3.75]) { t.coussin("or", x, y, .08, .13, .34, .04, .018, OR); medaillon(t, x, y + .17, .09, .085, ORP, false); t.tour("or", x, y - .1, .08, [[.001, 0], [.03, .05], [.001, .12]], OR, 6); } } t.boite("uni", -4.86, 0, 0, .44, 4.42, .03, CREME, "bf"); medaillon(t, -4.64, 2.6, .03, .12, OR, false);
  // le nez de scène, noir, ses deux blocs et sa marche ; le rideau et la lumière qui tombe dessus
  t.pan("uni", [-3.6, 0, .02], [7.2, 0, 0], [0, SCENE, 0], AV, NOIR, .8); t.boite("planches", -3.6, SCENE - .04, -.5, 7.2, .04, .56, 0x2a2628, "bf"); for (const s of [-1, 1]) t.boite("uni", s * 3.4 - .2, 0, .02, .4, SCENE + .42, .3, NOIR, "bf"); for (let i = 0; i < 2; i++) t.boite("uni", -.55, 0, .02, 1.1, .32 * (2 - i), .28 * (i + 1), 0x232227, "bf"); t.pan("velours", [-3.7, SCENE, -.62], [7.4, 0, 0], [0, 3.5, 0], AV, 0x3a0810);
  nappe(t, "velours", (u, k) => { const x = -3.68 + 7.36 * u, a = .5 + .5 * Math.sin(x * 2.1 + 1); return [x + .02 * Math.sin(k * 5 + x * 3), SCENE + 3.45 * k, -.3 + (.075 + .03 * a) * Math.sin(x * 21 + .7 * Math.sin(x * 3.1)) * (1.05 - .3 * k)]; }, 300, 12, (u, k) => { const x = -3.68 + 7.36 * u, pli = Math.sin(x * 21 + .7 * Math.sin(x * 3.1)), tache = Math.exp(-(((x + .3) / 1.5) ** 2) - ((k - .55) / .33) ** 2) + .55 * Math.exp(-(((Math.abs(x) - 2.6) / .7) ** 2) - ((k - .5) / .3) ** 2); return mele(mele(0x7c0c1a, 0xe8203c, .5 + .5 * pli), 0xffc4c8, Math.min(.75, .62 * tache * (.55 + .45 * pli))); }, AV); t.fin();

  // à gauche de la scène : la loge à balustres au-dessus, le couloir mauve en dessous
  const W = E - XG; t.boite("uni", XG, YB - .2, VS, W, .3, .12, ORP, ""); t.boite("uni", XG, RAIL - .12, VS, W, .1, .2, ORP, ""); for (let i = 0; i < 9; i++) quille(t, XG + W * (i + .5) / 9, YB + .1, VS + .1, RAIL - YB - .22); t.boite("uni", XG, 4.35, VS, W, H - 4.35, .1, CREME, "h"); t.pan("tapis", [XG, YB + .1, VS + .05], [W, 0, 0], [0, 0, 1], HA, TAPIS); t.pan("enduit", [XG, YB, VS], [0, 0, 1.1], [0, H - YB, 0], [1, 0, 0], ORP); t.pan("enduit", [E, YB, VS], [0, 0, 1.1], [0, H - YB, 0], [-1, 0, 0], ORP); t.pan("enduit", [XG, H, VS], [W, 0, 0], [0, 0, 1.1], BAS, CREME); nappe(t, "velours", (u, k) => [XG + W * u, YB + (H - YB) * k, VS + .95 + .05 * Math.sin(u * 60)], 60, 2, 0x3a0c18, [0, 0, -1]);
  t.piece = co; t.pan("tapis", [XG, 0, VS], [W, 0, 0], [0, 0, 4.4], HA, TAPIS, 1); t.pan("enduit", [XG, YB - .2, VS], [W, 0, 0], [0, 0, 4.4], BAS, 0xd8cbd8, 1); t.pan("enduit", [XG, 0, VS], [0, 0, 4.4], [0, YB, 0], [1, 0, 0], MAUVE, .8); t.pan("enduit", [E, 0, VS], [0, 0, 4.4], [0, YB, 0], [-1, 0, 0], MAUVE, .8); t.pan("enduit", [XG, 0, 27.4], [W, 0, 0], [0, YB, 0], [0, 0, -1], MAUVE, .8); for (let v = VS + .35; v < 27; v += .55) t.boite("uni", XG, 0, v, .015, YB - .2, .02, 0x4a3260, "bhg");
  t.boite("uni", -5.5, 0, 27.32, .95, 2.08, .06, 0xb01a24, "ba"); t.boite("uni", -5.58, 0, 27.35, 1.11, 2.16, .04, IVOIRE, "ba"); t.boite("metal", -5.4, 1, 27.27, .16, .03, .05, 0xb9bcc0, "a"); t.boite("uni", XG, 0, VS, .02, .12, 4.4, 0x3a2650, "bg"); t.cylindre("veille", -5.4, YB - .26, 25, .16, .06, 0xfff0d8, 16, false); t.tour("veille", -5.4, YB - .26, 25, [[.001, 0], [.16, .001]], 0xfff0d8, 16);
}
