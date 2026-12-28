// Pôle associatif Séraphine-de-Senlis, 2 rue de Vancouver : l'entrée, l'escalier et les deux salles d'activités de l'étage.
// Repère : x vers le nord, v vers l'ouest, y depuis le rez-de-chaussée (33,5 m NGF) ; origine à la porte du petit avant-corps, à l'est.
// Mesuré : emprise des trois corps (BD TOPO), toits en pente de 39 à 42 m et terrain plus haut de 2 m à l'ouest (LiDAR).
// Vu sur la photo : la grande salle, mur bleu canard, miroir et barre de danse, rideaux, fenêtre encadrée de bois, porte du coin, casiers, plafond brun, sol clair.
//   En remettant la photo en perspective, la salle fait 9,3 m sur 7 m : elle tient exactement dans la moitié ouest du corps sud. L'article donne 70 et 60 m².
// Supposé : l'entrée à l'est, le hall, l'escalier, la seconde salle (son mobilier, ses fenêtres), le mur sud de la grande salle.
import {Marche} from "../moteur.js";
import {MEUBLES} from "../meubles.js";
import {hasard, jour, lieuDe, mur, nappe, salle, tableau, volee} from "./outils.js";

const E1 = 2.6, H0 = 2.42, HS = 2.62, HAUTE = E1 + HS;                       // plancher de l'étage, plafonds
const XS = -13.9, XN = -4.6, VO = 15.8, VM = 8.75, VB = 8.6, VE = 2.7;       // les deux salles : sud, nord, ouest, cloison, est
const CX0 = -3.4, CX1 = 1.5, CV0 = 2.75, CV1 = 13.7;                         // le corps du milieu : hall et palier
const EX = .12, EV0 = 5.3, EV1 = 9.5;                                        // l'escalier
const HAUT = [0, 1, 0], BAS = [0, -1, 0], AV = [0, 0, -1], FO = [0, 0, 1];
const CANARD = 0x51868e, BLANC = 0xf3f1ed, SOL = 0xd6d0cb, CHENE = 0xd8a56e, CHENE2 = 0xc8925c, RIDEAU = 0x7d8890, BRUN = 0x7d7167, NOIR = 0x1d1f22, ALU = 0xb9bcbe, OCRE = 0xd6a437, PLAF = 0xb9a591;
/** Dalles lumineuses de la grande salle, placées d'après la photo. */
const DALLES_A = [[-12.6, 15], [-9.3, 15], [-6, 15], [-12.6, 13.5], [-8.7, 13.5], [-5.4, 13.5], [-11.1, 11.7], [-7.5, 11.7], [-12.6, 9.9], [-9.3, 9.9], [-6, 9.9]], DALLES_B = [[-12.3, 7.2], [-9.3, 7.2], [-6.3, 7.2], [-12.3, 4.2], [-9.3, 4.2], [-6.3, 4.2]];

/** Un rideau à plis, le long de x, suspendu à y1. */
function rideau(t, x0, x1, v, y0, y1, c, n = 1, m = .05) { const k = Math.max(3, Math.round((x1 - x0) / .13)), f = (s, q) => [x0 + (x1 - x0) * s, y0 + (y1 - y0) * q, v + n * (m + m * (.55 + .45 * (1 - q)) * Math.sin(s * k * 6.283) + .015 * Math.sin(s * 9 + q * 3))]; nappe(t, "tissu", f, k * 6, 4, c, [0, 0, n]); nappe(t, "tissu", (s, q) => { const p = f(s, q); return [p[0], p[1], p[2] - n * .012]; }, k * 6, 1, c, [0, 0, -n]); }
/** Plafond suspendu : dalles brunes en fibres de bois, joints clairs, dalles lumineuses. */
function plafond(t, x0, x1, v0, v1, y, dalles) {
  t.pan("tissu", [x0, y, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], BAS, PLAF, .9); for (let v = v0 + .6; v < v1; v += .6) t.pan("uni", [x0, y - .004, v - .008], [x1 - x0, 0, 0], [0, 0, .016], BAS, 0xe0d3c2); for (let x = x0 + 1.2; x < x1; x += 1.2) t.pan("uni", [x - .008, y - .005, v0], [.016, 0, 0], [0, 0, v1 - v0], BAS, 0xe0d3c2);
  for (const [x, v] of dalles) { t.boite("laque", x - .3, y - .02, v - .3, .6, .02, .6, 0xf2f2ee, "h"); t.pan("veille", [x - .27, y - .021, v - .27], [.54, 0, 0], [0, 0, .54], BAS, 0xfff8ee); }
}
const bouche = (t, x, v, y) => { t.boite("laque", x - .3, y - .012, v - .3, .6, .012, .6, 0xcfcac2, "h"); t.tour("laque", x, y - .03, v, [[.12, 0], [.15, .018]], 0xb9b5ae, 18); t.tour("laque", x, y - .031, v, [[.0, 0], [.12, .001]], 0xa7a39c, 18); };
const plinthe = (t, x0, x1, v, n, c) => t.boite("uni", x0, 0, n > 0 ? v : v - .012, x1 - x0, .09, .012, c, n > 0 ? "bf" : "ba");
/** Porte pleine blanche ; repère courant : gond en x = 0, le battant va vers +x. */
function battant(t, l = .92, c = 0xf0efec) { t.boite("laque", 0, .01, -.02, l, 2.06, .04, c, ""); for (const s of [-1, 1]) { t.barre("metal", [l - .1, 1.02, s * .02], [l - .1, 1.02, s * .065], .018, ALU); t.barre("metal", [l - .1, 1.02, s * .065], [l - .22, 1.02, s * .065], .018, ALU); t.boite("metal", l - .125, .9, s > 0 ? .02 : -.024, .05, .2, .004, ALU, ""); } }
function huisserie(t, s, w, v, n, c = 0xf0efec) { for (const x of [s - w / 2 - .05, s + w / 2]) t.boite("laque", x, 0, n > 0 ? v : v - .02, .05, 2.13, .02, c, "b"); t.boite("laque", s - w / 2 - .05, 2.08, n > 0 ? v : v - .02, w + .1, .05, .02, c, ""); }
/** Fenêtre à cadre de bois et châssis noir, dans un mur en v ; n : vers la salle. La vue ne suit pas le repère courant : on y ajoute la hauteur de l'étage. */
function fenetre(t, vitres, cote, o, v, n) {
  const p = .16, w = o.w, h = o.y1 - o.y0, x = o.s - w / 2; tableau(t, "bois", o, v - n * p, v, CHENE, true); (vitres[cote] ||= []).push([[x, E1 + o.y0, v - n * p], [w, 0, 0], [0, h, 0], [0, 0, n]]);
  for (const [a, b, l, e] of [[-.05, -.05, w + .1, .05], [-.05, h, w + .1, .05], [-.05, 0, .05, h], [w, 0, .05, h]]) t.boite("bois", x + a, o.y0 + b, n > 0 ? v : v - .02, l, e, .02, CHENE, ""); const z = v - n * p + (n > 0 ? 0 : -.05); for (const [a, b, l, e] of [[0, 0, w, .06], [0, h - .06, w, .06], [0, 0, .06, h], [w - .06, 0, .06, h], [w / 2 - .06, 0, .12, h]]) t.boite("metal", x + a, o.y0 + b, z, l, e, .05, NOIR, "");
}

// ------------------------------------------------------------------ la grande salle
const MIR = {s: -12.2, w: 2.9, y0: .1, y1: 2.2}, FEN = {s: -8.2, w: 2.1, y0: 1.1, y1: 2.28}, PC = {s: 15.18, w: .92, y0: 0, y1: 2.08}, PA = {s: 10.1, w: .95, y0: 0, y1: 2.08};
const ALC = [{s: -7.6, w: 1.35, y0: 0, y1: 2.15, c: 0xa6a4a0, p: .12}, {s: -5.5, w: .7, y0: 0, y1: 2.15, c: OCRE, p: .1}];
/** Le mur blanc du fond, ses deux renfoncements, le radiateur et la commande : dessiné deux fois, en vrai et dans le miroir. */
function murBlanc(t, v, n, r = 1) {
  mur(t, "enduit", XS, XN, 0, HS, v, n, ALC, r < 1 ? 0xd9d8d4 : BLANC, 1.2); for (const o of ALC) { tableau(t, "enduit", o, v - n * o.p, v, BLANC); t.pan("enduit", [o.s - o.w / 2, 0, v - n * o.p], [o.w, 0, 0], [0, o.y1, 0], [0, 0, n], o.c, 1); t.pan("uni", [o.s - o.w / 2, 0, Math.min(v, v - n * o.p)], [o.w, 0, 0], [0, 0, o.p], HAUT, SOL); }
  const pose = (x, y, l, h, p, c) => t.boite("laque", x, y, n > 0 ? v : v - p, l, h, p, c, ""); pose(-11.35, .25, .62, 1.85, .06, 0xf4f4f1); pose(-6.62, 1.35, .14, .1, .02, NOIR); pose(-9.6, 0, .32, HS, .14, BLANC); plinthe(t, XS, -8.28, v, n, 0xc9c6c0);
}
/** Ce que montre le miroir : la même salle, retournée. Une glace plate ne se calcule pas ici, on la remplace par une fenêtre sur ce double. */
function reflet(t) {
  const W = 2 * VO, x0 = XS, v = VO + .02; t.pan("uni", [x0, 0, v], [XN - x0, 0, 0], [0, 0, W - VM - v], HAUT, 0xcac4bf, 1.2); plafond(t, x0, XN, v, W - VM, HS, DALLES_A.map(([x, q]) => [x, W - q])); murBlanc(t, W - VM, -1, .9);
  t.pan("enduit", [x0, 0, v], [0, 0, W - VM - v], [0, HS, 0], [1, 0, 0], 0xd9d8d4, 1.2); t.pan("enduit", [XN, 0, v], [0, 0, W - VM - v], [0, HS, 0], [-1, 0, 0], CANARD, 1.2); casiers(t, XN - .4, W - 12.7, true);
  barreDanse(t, VO + .2, 1);
}
function barreDanse(t, v, n) { t.tube("bois", [[MIR.s - MIR.w / 2 - .1, 1, v], [MIR.s + MIR.w / 2 + .1, 1, v]], .021, 0xcf8a50, 10); for (const x of [MIR.s - MIR.w / 2 + .15, MIR.s, MIR.s + MIR.w / 2 - .15]) { t.boite("metal", x - .035, .92, n > 0 ? VO : v - .015, .07, .05, Math.abs(v - VO) + .015, 0xd8d8d6, ""); t.boite("metal", x - .045, .9, n > 0 ? VO : VO - .006, .09, .14, .006, 0xd8d8d6, ""); } }
/** Le meuble de rangement en bois : quatre rangs de casiers sur des portes. v : milieu ; il s'adosse au mur nord. */
function casiers(t, x, v, retourne = false) {
  const n = 4, w = .46, l = n * w, p = .4, h0 = 1.02, H = 2.42, c = 0xc08a56, V = v - l / 2; t.boite("bois", x, .08, V, p, h0 - .08, l, CHENE, "bd"); t.boite("uni", x + .05, 0, V + .02, p - .05, .08, l - .04, 0x3a2a1e, "bd"); t.pan("bois", [x + p - .02, h0, V], [0, 0, l], [0, H - h0, 0], [-1, 0, 0], 0xa87446);
  for (let i = 0; i <= n; i++) t.boite("bois", x, h0, V + i * w - (i === n ? .02 : i ? .01 : 0), p, H - h0, .02, i === 0 || i === n ? CHENE2 : c, "bd"); for (let j = 0; j <= 4; j++) t.boite("bois", x, h0 + j * (H - h0 - .02) / 4, V, p, .02, l, j === 4 || !j ? CHENE2 : c, "d");
  for (let i = 0; i < n; i++) { t.boite("bois", x - .016, .1, V + i * w + .004, .016, h0 - .11, w - .008, CHENE, "d"); const g = retourne ? .08 : w - .08; t.cylindre("metal", x - .02, h0 - .16, V + i * w + (i % 2 ? w - g : g), .012, .016, 0x4a3a2a, 8); }
}
function grandeSalle(t, vitres, M) {
  t.dans(0, E1, 0); t.pan("uni", [XS, 0, VM], [XN - XS, 0, 0], [0, 0, VO - VM], HAUT, SOL, 1); plafond(t, XS, XN, VM, VO, HS, DALLES_A); for (const [x, v] of [[-11.4, 13.5], [-11.4, 15], [-7.2, 13.5], [-10.2, 9.9]]) bouche(t, x, v, HS);
  // le long mur bleu canard : miroir, rideaux, fenêtre
  mur(t, "enduit", XS, XN, 0, HS, VO, -1, [MIR, FEN], CANARD, .8); plinthe(t, MIR.s + MIR.w / 2, XN, VO, -1, 0x426f76); fenetre(t, vitres, "h", FEN, VO, -1); rideau(t, -7.95, -7.1, VO - .05, .98, 2.36, BRUN, -1, .03); t.barre("metal", [-9.3, 2.37, VO - .08], [-7.0, 2.37, VO - .08], .016, 0x6a5a4a);
  tableau(t, "metal", MIR, VO - .008, VO + .02, 0x9aa5a6, true); for (const x of [MIR.s - .48, MIR.s + .49]) t.boite("metal", x - .002, MIR.y0, VO - .002, .004, MIR.y1 - MIR.y0, .004, 0xa9b4b4, "bh"); t.barre("metal", [XS, 2.31, VO - .1], [-9.6, 2.31, VO - .1], .02, 0xd3d5d5); for (let x = -13.6; x < -9.6; x += .98) t.boite("metal", x, 2.3, VO - .1, .02, .03, .1, 0xd3d5d5, "");
  rideau(t, -10.85, -9.72, VO - .03, .03, 2.3, RIDEAU, -1, .07); rideau(t, XS + .01, -13.55, VO - .03, .03, 2.3, RIDEAU, -1, .07); barreDanse(t, VO - .2, -1); for (const [x, y] of [[-6.15, .32], [-13.45, .32]]) t.boite("laque", x, y, VO - .01, .16, .08, .01, 0xf4f4f1, "a");
  t.dans(-5.75, .22, VO, Math.PI); t.boite("laque", 0, 0, 0, .5, 1.75, .07, 0xf4f4f1, "f"); for (let i = 1; i < 6; i++) t.boite("uni", i * .083, .03, .07, .004, 1.69, .001, 0xd2d2ce, "bhf"); t.fin(); t.barre("metal", [-5.72, .05, VO - .03], [-5.72, HS, VO - .03], .018, 0x2a7a7e);
  // le mur nord : porte du coin entrouverte, casiers, porte du palier
  t.dans(XN, 0, 0, Math.PI / 2); mur(t, "enduit", VM, VO, 0, HS, 0, 1, [PC, PA], CANARD, .8); for (const o of [PC, PA]) { tableau(t, "enduit", o, -.1, 0, 0xf0efec, true); huisserie(t, o.s, o.w, 0, 1); } plinthe(t, PA.s + .55, PC.s - .52, 0, 1, 0x426f76); t.boite("laque", 14.35, 1.2, 0, .08, .08, .012, 0xf4f4f1, "f"); t.boite("laque", 11, 1.2, 0, .08, .08, .012, 0xf4f4f1, "f"); t.fin();
  t.dans(XN - .02, 0, VO - .16, Math.PI + .16); battant(t); t.fin(); casiers(t, XN - .4, 12.7);
  // le petit sas derrière la porte du coin : peint de la même couleur, un rideau sombre et un carreau de jour
  const sx = XN + .1, sl = .95; t.pan("lino", [sx, 0, 14.6], [sl, 0, 0], [0, 0, 1.15], HAUT, SOL); t.pan("enduit", [sx, HS - .2, 14.6], [sl, 0, 0], [0, 0, 1.15], BAS, BLANC); for (const [v, n] of [[14.6, 1], [15.75, -1]]) t.pan("enduit", [sx, 0, v], [sl, 0, 0], [0, HS - .2, 0], [0, 0, n], CANARD); t.pan("enduit", [sx + sl, 0, 14.6], [0, 0, 1.15], [0, HS - .2, 0], [-1, 0, 0], CANARD); t.pan("enduit", [sx, 0, 14.6], [0, 0, 1.15], [0, HS - .2, 0], [1, 0, 0], CANARD); 
  t.boite("metal", sx + sl - .04, .1, 14.9, .04, 2.05, .8, 0x3a3c3e, "bd"); t.pan("ciel", [sx + sl - .041, .25, 14.97], [0, 0, .66], [0, 1.8, 0], [-1, 0, 0], [.55, .6, .63]); t.dans(sx + sl - .06, 0, 0, Math.PI / 2); rideau(t, 14.92, 15.3, 0, .05, 2.2, BRUN, 1, .03); t.fin();
  // les deux autres murs, blancs
  murBlanc(t, VM, 1); t.pan("enduit", [XS, 0, VM], [0, 0, VO - VM], [0, HS, 0], [1, 0, 0], BLANC, 1); t.dans(XS, 0, 0, -Math.PI / 2); plinthe(t, -VO, -VM, 0, 1, 0xc9c6c0); t.fin(); t.fin();
  M.bloc(XN - .2, 12.7, .22, .95, 0, E1, E1 + 2.4); M.bloc(-5.05, VO - .16, .46, .06, .1, E1, E1 + 2.1); M.bloc(MIR.s, VO - .12, 1.6, .12, 0, E1, E1 + 1.1); M.bloc(-10.3, VO - .1, .6, .1, 0, E1, E1 + 2);
}

// ------------------------------------------------------------------ la seconde salle, imaginée sur le même modèle
const FB = [{s: -11.6, w: 2.1, y0: .95, y1: 2.28}, {s: -7.2, w: 2.1, y0: .95, y1: 2.28}], PB = {s: 7.2, w: .95, y0: 0, y1: 2.08};
function chaise(t, x, v, a, c) { t.dans(x, 0, v, a); t.boite("laque", -.21, .43, 0, .42, .025, .42, c, ""); t.boite("laque", -.2, .62, -.03, .4, .26, .02, c, ""); for (const s of [-1, 1]) { t.barre("metal", [s * .19, 0, .4], [s * .18, .43, .36], .022, ALU); t.barre("metal", [s * .19, 0, -.02], [s * .18, .88, -.03], .022, ALU); } t.fin(); }
function table(t, x, v, l, p, c = 0xe9e6df) { t.boite("laque", x - l / 2, .715, v - p / 2, l, .028, p, c, ""); for (const i of [-1, 1]) for (const j of [-1, 1]) t.boite("metal", x + i * (l / 2 - .06) - .02, 0, v + j * (p / 2 - .06) - .02, .04, .715, .04, ALU, "bh"); }
function secondeSalle(t, vitres, M) {
  t.dans(0, E1, 0); t.pan("uni", [XS, 0, VE], [XN - XS, 0, 0], [0, 0, VB - VE], HAUT, SOL, 1); plafond(t, XS, XN, VE, VB, HS, DALLES_B); mur(t, "enduit", XS, XN, 0, HS, VE, 1, FB, BLANC, .9); for (const o of FB) { fenetre(t, vitres, "b", o, VE, 1); rideau(t, o.s + .55, o.s + 1.15, VE + .05, .85, 2.38, BRUN, 1, .03); } t.pan("enduit", [XS, 0, VB], [XN - XS, 0, 0], [0, HS, 0], AV, OCRE, 1); plinthe(t, XS, XN, VB, -1, 0xb98c2c); plinthe(t, XS, XN, VE, 1, 0xc9c6c0);
  t.pan("enduit", [XS, 0, VE], [0, 0, VB - VE], [0, HS, 0], [1, 0, 0], BLANC, 1); t.dans(XN, 0, 0, Math.PI / 2); mur(t, "enduit", VE, VB, 0, HS, 0, 1, [PB], BLANC, .9); tableau(t, "enduit", PB, -.1, 0, 0xf0efec, true); huisserie(t, PB.s, PB.w, 0, 1); t.fin();
  for (const [x, v] of [[-11.4, 5.4], [-8.2, 5.4]]) { for (const d of [-.7, .7]) table(t, x + d, v, 1.38, .8); for (const d of [-1, 0, 1]) for (const s of [-1, 1]) chaise(t, x + d, v + s * .78, s > 0 ? Math.PI : 0, [CANARD, OCRE, 0xb9b4ac][(d + 2 + (s > 0)) % 3]); M.bloc(x, v, 1.42, .75, 0, E1, E1 + .9); } t.boite("laque", -10.8, .95, VB - .03, 2.4, 1.2, .025, 0xf7f7f5, "a"); t.boite("metal", -10.8, .93, VB - .08, 2.4, .02, .08, ALU, ""); casiers(t, XN - .4, 4.2); M.bloc(XN - .2, 4.2, .22, .95, 0, E1, E1 + 2.4); t.fin();
}

// ------------------------------------------------------------------ le hall, l'escalier, le palier
function hall(t, vitres, M) {
  const W = CV1 - CV0; t.pan("lino", [CX0, 0, CV0], [CX1 - CX0, 0, 0], [0, 0, W], HAUT, 0xcfc9c2, 1); t.pan("lino", [-1.6, 0, 0], [3.1, 0, 0], [0, 0, CV0], HAUT, 0xcfc9c2, 1); t.boite("moquette", -1.2, 0, .25, 2.3, .012, 1.5, 0x38393c, "b");
  // plafonds : avant-corps, hall, trémie
  t.pan("enduit", [-1.6, H0, 0], [3.1, 0, 0], [0, 0, CV0], BAS, BLANC, 1); for (const [a, b, c, d] of [[CX0, EX - .06, CV0, CV1], [EX - .06, CX1, CV0, EV0 + .35], [EX - .06, CX1, EV1, CV1]]) t.pan("tissu", [a, H0, c], [b - a, 0, 0], [0, 0, d - c], BAS, PLAF, .9);
  for (const [x, v] of [[0, 1.4], [-1.8, 4], [-1.8, 7], [-1.8, 10], [-.6, 12.6]]) { t.boite("laque", x - .3, H0 - .02, v - .3, .6, .02, .6, 0xf2f2ee, "h"); t.pan("veille", [x - .27, H0 - .021, v - .27], [.54, 0, 0], [0, 0, .54], BAS, 0xfff8ee); }
  // la porte vitrée et les joues de l'avant-corps
  const p = {s: 0, w: 2, y0: 0, y1: 2.2}; mur(t, "enduit", -1.6, 1.5, 0, H0, 0, 1, [p], BLANC, .8); tableau(t, "metal", p, -.12, 0, NOIR, true); (vitres.b ||= []).push([[-1, 0, -.12], [2, 0, 0], [0, 2.2, 0], FO]); for (const x of [-1, -.04, .04 - .08, .93]) t.boite("metal", x, 0, -.12, .07, 2.2, .06, NOIR, "b"); for (const y of [0, 2.13]) t.boite("metal", -1, y, -.12, 2, .07, .06, NOIR, ""); for (const s of [-1, 1]) t.barre("metal", [s * .14, .85, -.03], [s * .14, 1.4, -.03], .03, ALU);
  t.pan("enduit", [-1.6, 0, 0], [0, 0, CV0], [0, H0, 0], [1, 0, 0], CANARD, .9); t.pan("enduit", [CX1, 0, 0], [0, 0, CV1], [0, H0, 0], [-1, 0, 0], BLANC, .9); t.pan("enduit", [CX0, 0, CV0], [-1.6 - CX0, 0, 0], [0, H0, 0], FO, BLANC, .9); t.pan("enduit", [CX0, 0, CV0], [0, 0, W], [0, H0, 0], [1, 0, 0], BLANC, .9); t.pan("enduit", [CX0, 0, CV1], [CX1 - CX0, 0, 0], [0, H0, 0], AV, CANARD, .9);
  // portes fermées du rez-de-chaussée, tableau d'affichage, banc, petit comptoir
  t.dans(CX0, 0, 0, -Math.PI / 2); for (const v of [5.2, 11.6]) { t.pan("laque", [-v - .46, 0, .012], [.92, 0, 0], [0, 2.06, 0], FO, 0xf0efec); huisserie(t, -v, .92, .012, 1, 0xd9d7d2); t.barre("metal", [-v + .2, 1.02, .05], [-v + .34, 1.02, .05], .018, ALU); } t.boite("bois", -9.6, 1.05, 0, 2.4, 1.05, .03, CHENE, "f"); t.pan("tissu", [-9.55, 1.1, .031], [2.3, 0, 0], [0, .95, 0], FO, 0x8f8a80); const r = hasard(298); for (let i = 0; i < 9; i++) { const x = -9.48 + (i % 5) * .45 + .05 * r(), y = i < 5 ? 1.58 : 1.16; t.boite("uni", x, y, .032, .27, .36, .003, [BLANC, 0xd98a5a, 0x7fb0b0, 0xe0c060, BLANC][r() * 5 | 0], "f"); t.pan("uni", [x + .04, y + .08, .0355], [.19, 0, 0], [0, .12, 0], FO, [CANARD, 0xb0483a, NOIR][r() * 3 | 0]); } t.fin();
  t.dans(CX0 + .02, 0, 8.4, -Math.PI / 2); t.boite("bois", -1.1, .42, .02, 2.2, .04, .4, CHENE, ""); for (const x of [-1.02, .94]) t.boite("bois", x, 0, .05, .08, .42, .34, CHENE2, "bh"); t.fin(); M.bloc(CX0 + .22, 8.4, .22, 1.1, 0, 0, .5);
  t.boite("bois", -2.6, 0, 12.3, 2.2, 1.05, .55, CHENE, "b"); t.boite("laque", -2.65, 1.05, 12.25, 2.3, .035, .65, 0xf2f1ed, ""); for (let i = 1; i < 8; i++) t.boite("uni", -2.6 + i * .275, .04, 12.296, .008, .98, .004, 0x7a4e2c, "a"); M.bloc(-1.5, 12.6, 1.15, .33, 0, 0, 1.1); for (const [x, c] of [[-2.3, 0xe0c060], [-2.0, 0x7fb0b0], [-1.7, 0xd98a5a]]) t.boite("uni", x, 1.085, 12.4, .2, .03, .28, c, "b");
  // l'escalier, droit, et son garde-corps
  volee(t, M, EX, CX1 - .02, EV0, EV1, 0, E1, "lino", 0xc2bbb3, 0xa49d95, {flanc: "enduit", marge: .3}); for (let i = 0; i < 15; i++) t.boite("metal", EX, (i + 1) * E1 / 15 + .001, EV0 + i * (EV1 - EV0) / 15 - .03, CX1 - .02 - EX, .004, .04, 0x3a3c3e, "b"); const cran = v => (v - EV0) / (EV1 - EV0) * E1; for (let i = 0; i < 9; i++) { const v = EV0 + .15 + i * .27; t.barre("metal", [EX + .03, cran(v), v], [EX + .03, Math.min(H0, cran(v) + 1), v], .02, NOIR); } t.barre("bois", [EX + .03, 1.05, EV0 + .1], [EX + .03, H0, EV0 + 2.35], .05, CHENE); t.barre("bois", [CX1 - .07, .95, EV0], [CX1 - .07, E1 + .95, EV1], .045, CHENE); M.bloc(EX, (EV0 + EV1) / 2, .04, (EV1 - EV0) / 2, 0, 0, 2.4);
}
function palier(t, vitres, M) {
  t.dans(0, E1, 0); const x1 = CX1, tr = [EX - .06, x1, EV0 + .35, EV1]; for (const [a, b, c, d] of [[CX0, tr[0], CV0, CV1], [tr[0], x1, CV0, tr[2]], [tr[0], x1, tr[3], CV1]]) t.pan("lino", [a, 0, c], [b - a, 0, 0], [0, 0, d - c], HAUT, SOL, 1); plafond(t, CX0, x1, CV0, CV1, HS, [[-1.8, 4.2], [-1.8, 7.8], [-1.2, 11.4], [.8, 7.4]]);
  // le chant de la trémie
  t.pan("enduit", [tr[0], H0 - E1, tr[2]], [0, 0, tr[3] - tr[2]], [0, E1 - H0, 0], [1, 0, 0], BLANC); t.pan("enduit", [tr[0], H0 - E1, tr[2]], [x1 - tr[0], 0, 0], [0, E1 - H0, 0], FO, BLANC); t.pan("enduit", [x1, H0 - E1, CV0], [0, 0, CV1 - CV0], [0, HS + E1 - H0, 0], [-1, 0, 0], CANARD, .9);
  const fe = {s: -1.2, w: 2.1, y0: .95, y1: 2.28}, fo = {s: -1, w: 2.1, y0: 1.1, y1: 2.28}; mur(t, "enduit", CX0, x1, 0, HS, CV0, 1, [fe], BLANC, .9); fenetre(t, vitres, "b", fe, CV0, 1); mur(t, "enduit", CX0, x1, 0, HS, CV1, -1, [fo], BLANC, .9); fenetre(t, vitres, "h", fo, CV1, -1);
  // le mur des salles et les deux passages
  t.dans(CX0, 0, 0, -Math.PI / 2); mur(t, "enduit", -CV1, -CV0, 0, HS, 0, 1, [{...PA, s: -PA.s}, {...PB, s: -PB.s}], BLANC, .9); for (const o of [PA, PB]) { tableau(t, "enduit", {...o, s: -o.s}, CX0 - XN - 2.4 + .1, 0, 0xe4e2dd, true); huisserie(t, -o.s, o.w, 0, 1); } for (const [v, c] of [[8.65, CANARD], [5.7, OCRE]]) { t.boite("laque", -v - .2, 1.35, 0, .4, .4, .012, c, "f"); t.boite("uni", -v - .11, 1.53, .012, .22, .04, .002, BLANC, "f"); } t.fin();
  // garde-corps au bord du vide
  const g = (A, B) => { const l = Math.hypot(B[0] - A[0], B[1] - A[1]), n = Math.round(l / .11); t.barre("bois", [A[0], 1.02, A[1]], [B[0], 1.02, B[1]], .05, CHENE); t.barre("metal", [A[0], .08, A[1]], [B[0], .08, B[1]], .025, NOIR); for (let i = 0; i <= n; i++) { const s = i / n, x = A[0] + (B[0] - A[0]) * s, v = A[1] + (B[1] - A[1]) * s; t.barre("metal", [x, 0, v], [x, 1.0, v], .016, NOIR); } }; g([tr[0] - .03, tr[2] - .03], [tr[0] - .03, tr[3]]); g([tr[0] - .03, tr[2] - .03], [x1, tr[2] - .03]);
  t.fin(); M.bloc(tr[0] - .03, (tr[2] + tr[3]) / 2, .04, (tr[3] - tr[2]) / 2, 0, E1 - .1, E1 + 1); M.bloc((tr[0] + x1) / 2, tr[2] - .03, (x1 - tr[0]) / 2, .04, 0, E1 - .1, E1 + 1);
}

export default l => {
  const M = new Marche(), lu = {coins: true, lueur: 2.2}, a = salle(XS, XN, VM, VO, E1, HAUTE, lu), b = salle(XS, XN, VE, VB, E1, HAUTE, lu), m = salle(XS, XN, VO + .02, 2 * VO - VM, E1, HAUTE, lu), h = salle(CX0, CX1, 0, CV1, 0, H0, lu), p = salle(CX0, CX1, CV0, CV1, H0, HAUTE, lu), s = salle(XN + .1, -3.5, 14.6, 15.8, E1, HAUTE, {}), L = [a, b, h, p, m, s];
  jour(a, [FEN.s - .35, E1 + 1.7, VO - .02], [.7, 0, 0], [0, .58, 0], AV, 1.2, 3, 2); jour(m, [FEN.s - .35, E1 + 1.7, VO + .04], [.7, 0, 0], [0, .58, 0], FO, 1.2, 3, 2); for (const o of FB) jour(b, [o.s, E1 + 1.6, VE + .02], [1, 0, 0], [0, .65, 0], FO, 1); jour(h, [0, 1.1, .02], [.95, 0, 0], [0, 1.05, 0], FO, 1); jour(p, [-1.2, E1 + 1.6, CV0 + .02], [1, 0, 0], [0, .65, 0], FO, 1); jour(p, [-1, E1 + 1.7, CV1 - .02], [1, 0, 0], [0, .58, 0], AV, 1); jour(s, [-3.6, E1 + 1.1, 15.3], [0, 0, .3], [0, .9, 0], [-1, 0, 0], .7);
  for (const [x, v] of DALLES_A) { a.lampes.push({p: [x, HAUTE - .12, v], f: 1.15, veille: true}); m.lampes.push({p: [x, HAUTE - .12, 2 * VO - v], f: 1.15, veille: true}); } for (const [x, v] of DALLES_B) b.lampes.push({p: [x, HAUTE - .12, v], f: 1.7, veille: true}); for (const [x, v] of [[0, 1.4], [-1.8, 4], [-1.8, 7], [-1.8, 10], [-.6, 12.6]]) h.lampes.push({p: [x, H0 - .12, v], f: 1.3, veille: true}); for (const [x, v] of [[-1.8, 4.2], [-1.8, 7.8], [-1.2, 11.4], [.8, 7.4]]) p.lampes.push({p: [x, HAUTE - .12, v], f: 1.5, veille: true}); s.lampes.push({p: [-4, HAUTE - .5, 15.2], f: .4, veille: true});
  // où l'on marche
  M.zone(-1.3, .3, 1.2, 3.1, 0); M.zone(CX0 + .3, CV0 + .3, CX1 - .3, EV0 - .05, 0); M.zone(CX0 + .3, CV0 + .3, EX - .3, CV1 - .3, 0); M.zone(CX0 + .3, CV0 + .3, EX - .36, CV1 - .3, E1); M.zone(CX0 + .3, CV0 + .3, CX1 - .3, EV0 + .02, E1); M.zone(CX0 + .3, EV1 + .02, CX1 - .3, CV1 - .3, E1); for (const o of [PA, PB]) M.zone(XN - .4, o.s - .2, CX0 + .4, o.s + .2, E1); M.zone(XS + .3, VM + .3, XN - .3, VO - .3, E1); M.zone(XS + .3, VE + .3, XN - .3, VB - .3, E1);
  return lieuDe(l, {M, L, top: HAUTE, rayon: 40, vues: ["b", "h"], sonde: c => c === "b" ? [0, -2] : [-8, VO + 2.5], porte: {x: 0, w: 2, h: 2.2, v: 0}, boite: {x0: XS, x1: CX1, v0: 0, v1: 2 * VO - VM + .3} /* le double du miroir reste à l'ombre */, debuts: [[-.3, 1.6, 0]], regards: [[-.06, 1]],
    mots: [[XS - .1, XN + .1, VO - .4, 2 * VO, E1, E1 + 2.4, "Le mur bleu canard et son miroir", "Un miroir, une barre de danse et de longs rideaux : la salle sert aux activités de mouvement. Dessiné d'après une photo de l'ouverture."],
      [XN - .6, XN + .1, 11.6, 13.8, E1, E1 + 2.6, "Les casiers", "Des casiers de bois au-dessus de placards, comme sur la photo. Leur nombre est estimé."],
      [XN - 1.2, -3.4, 14.4, 15.9, E1, E1 + 2.3, "La porte du coin", "Elle est ouverte sur la photo. Ce petit sas est simplifié et on n'y entre pas."],
      [XS - .1, XN + .1, VE - .3, VM - .05, E1, HAUTE, "La seconde salle", "L'article cite deux salles, de 70 et 60 mètres carrés. Celle-ci n'a pas été vue : couleurs, fenêtres et meubles sont supposés."],
      [CX0 - .1, CX1 + .1, 0, CV1, 0, H0, "L'entrée", "Supposée : aucune photo ne montre le hall ni l'escalier. Seule l'emprise des murs est mesurée."],
      [CX0 - .1, CX1 + .1, CV0 - .3, CV1 + .3, H0, HAUTE, "Le palier", "Version simplifiée et supposée. Le pôle a ouvert en septembre 2026, après plus d'un an de travaux."]],
    dessine(t, vitres) { const N = M.fait ? new Marche() : M; M.fait = true; t.piece = a; grandeSalle(t, vitres, N); t.piece = m; t.dans(0, E1, 0); reflet(t); t.fin(); t.piece = b; secondeSalle(t, vitres, N); t.piece = h; hall(t, vitres, N); t.piece = p; palier(t, vitres, N); }});
};
