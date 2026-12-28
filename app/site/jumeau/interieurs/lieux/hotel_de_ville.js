// Hôtel de ville de Nantes : un vestibule sur la cour d'honneur, puis la salle Paul-Bellamy, longue salle de réception le long du jardin.
// Mesuré (relevé LiDAR et emprise du bâtiment) : le corps du fond de la cour, profond de 11,55 m, où tout tient ; l'altitude de la cour et du jardin.
// Vu sur photo (deux vues, sans date) : boiseries à plis de serviette, poutres et frises peintes, solives, lustres dorés à globes, appliques, consoles et leurs ornements dorés, panneaux à arabesques,
// hautes fenêtres blanches à petits carreaux, chaises de cuir, miroir du fond et son meuble à dessus de marbre noir, vases, plantes, buste, parquet Versailles ciré, table nappée de violet, tapis de seuil.
// Déduit des photos : la largeur (6,40 m), la hauteur (4,20 m), une fenêtre tous les 2,10 m, un lustre toutes les deux poutres.
// Supposé : la place de la salle dans le bâtiment, son étage, sa longueur (neuf fenêtres), le mur du bout opposé au miroir, la porte d'entrée de la salle, tout le vestibule.
// Le miroir montre une copie retournée de la salle, bâtie derrière lui ; les reflets du parquet sont des lueurs placées sous un sol un peu transparent.
import * as THREE from "three";
import {LUM, Marche, matiere} from "../moteur.js";
import {MEUBLES} from "../meubles.js";
import {PLI, contour, force, hasard, jour, lieuDe, moulure, mur, nappe, salle, tableau} from "./outils.js";

const {PI, abs, cos, exp, hypot, max, min, round, sin} = Math, HAUT = [0, 1, 0], BAS = [0, -1, 0];
// teintes
const CHENE = 0xb97f38, CLAIR = 0xca9145, SOMBRE = 0x74481c, BRUN = 0x4b2b19, PLANCHE = 0x2f1a10, OR = 0xe0ab3c, BLANC = 0xf0eee4, CUIR = 0x2a1c1a, MARBRE = 0xe4d2b0, PIERRE = 0xece4d3, VERT = 0x35552a, CIRE = 0xf2d2a2;
// la salle : le miroir à XM, le bout opposé à XE, son image dans la glace à XO ; mur du vestibule à VS, mur des fenêtres à VN, vitres à VG
const XM = -16.05, XE = 3.45, VS = 3.9, VN = 10.3, VG = 11.14, VM = (VS + VN) / 2, XO = 2 * XM - XE, H = 4.2, HP = 3.65, HB = 3.6, PAS = 2.1, LE = 1.16;
const FENETRES = Array.from({length: 9}, (_, i) => XM + 1.35 + PAS * i), PILES = Array.from({length: 8}, (_, i) => XM + 2.4 + PAS * i), LUSTRES = [0, 2, 4, 6].map(i => PILES[i]);
const PORTE_JARDIN = 2, SANS_CHAISES = [0, 2, 7], PORTE = {s: 0, w: 1.6, y0: 0, y1: 2.6}, PORTE2 = FENETRES[1];
const TABLE = {x0: XM + 2.7, x1: XM + 7.7, v0: VS + .62, v1: VS + 1.6, h: .77}, MEUBLE = {l: 4.6, p: .62, h: .86}, GLACE = {l: 4.1, y0: .9, y1: 3.3};
// le vestibule
const VX = 7.4, V0 = .6, V1 = 3.5, HV = 4.4, ENTREE = {s: 0, w: 1.8, y0: 0, y1: 2.6, f: .9}, BAIES = [-5.4, 5.4].map(s => ({s, w: 1.24, y0: .9, y1: 2.98, f: .62}));

// ------------------------------------------------------------------ matières propres à la salle, dessinées dans une toile
/** Une matière de plus : toile de L × h pixels pour l × m mètres, rugosité, dessin(g, L, h). */
function etoffe(nom, L, h, l, m, rugosite, dessin) {
  const q = matiere(nom); if (q.userData.fait) return q;
  const c = document.createElement("canvas"); c.width = L; c.height = h; dessin(c.getContext("2d"), L, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.repeat.set(1 / l, 1 / m);
  q.map = t; q.roughness = rugosite; q.userData.fait = true; return q;
}
const trait = (g, c, l, f) => { g.strokeStyle = c; g.lineWidth = l; g.beginPath(); f(g); g.stroke(); }, rond = (g, x, y, a, b, c, tour = 0) => { g.fillStyle = c; g.beginPath(); g.ellipse(x, y, a, b, tour, 0, 7); g.fill(); };

/** Parquet Versailles : un cadre, et dedans un treillis de lames en biais. */
function parquet(g, n) {
  const r = hasard(12), tons = ["#a57c4e", "#b1875a", "#98704a", "#bb9364", "#a88055"], lame = (x, y, l, h) => {
    g.fillStyle = tons[r() * 5 | 0]; g.fillRect(x, y, l, h); const long = l > h; g.globalAlpha = .12; for (let i = 0; i < 9; i++) { g.fillStyle = i % 2 ? "#5e3c1e" : "#e8c593"; long ? g.fillRect(x, y + r() * h, l, 1.4) : g.fillRect(x + r() * l, y, 1.4, h); } g.globalAlpha = 1;
    g.strokeStyle = "rgba(60,34,16,.55)"; g.lineWidth = 1.4; g.strokeRect(x, y, l, h); };
  const e = n * .095, k = n * .2; g.save(); g.translate(n / 2, n / 2); g.rotate(PI / 4);
  for (let i = -5; i < 5; i++) for (let j = -5; j < 5; j++) { const x = i * k, y = j * k, m = k * .5; (i + j) % 2 ? (lame(x, y, k, m), lame(x, y + m, k, m)) : (lame(x, y, m, k), lame(x + m, y, m, k)); }
  for (let i = -4; i <= 4; i += 2) { lame(i * k - e / 2, -n, e, 2 * n); } for (let i = -4; i <= 4; i += 2) for (let j = -5; j < 5; j += 2) lame(j * k + k - k + e / 2, i * k - e / 2, 2 * k - e, e);
  g.restore(); lame(0, 0, n, e); lame(0, n - e, n, e); lame(0, e, e, n - 2 * e); lame(n - e, e, e, n - 2 * e); g.strokeStyle = "rgba(30,16,8,.85)"; g.lineWidth = 2.4; g.strokeRect(0, 0, n, n);
}
/** Les poutres : fond brun, filets rouges, rosaces vertes et entrelacs. */
function poutre(g, L, h) {
  g.fillStyle = "#54311d"; g.fillRect(0, 0, L, h); const r = hasard(5); g.globalAlpha = .1; for (let i = 0; i < 90; i++) { g.fillStyle = i % 2 ? "#2a150b" : "#8a5a38"; g.fillRect(0, r() * h, L, 1 + 2 * r()); } g.globalAlpha = 1;
  for (const [y, l, c] of [[h * .1, 5, "#b3402a"], [h * .15, 2, "#d08a58"], [h * .9, 6, "#b3402a"], [h * .85, 2, "#d08a58"]]) { g.fillStyle = c; g.fillRect(0, y, L, l); }
  const y = h / 2, b = h * .17; for (const x of [0, L]) { rond(g, x, y, h * .2, h * .2, "#2c2015"); rond(g, x, y, h * .165, h * .165, "#6d5a38"); rond(g, x, y, h * .12, h * .12, "#27382a"); rond(g, x, y, h * .05, h * .05, "#d9d3a8"); }
  for (const [c, l] of [["#21140c", 8], ["#8d7a4e", 3]]) for (const s of [-1, 1]) { trait(g, c, l, q => { q.moveTo(L * .17, y); for (let i = 0; i <= 40; i++) { const u = i / 40; q.lineTo(L * (.17 + .66 * u), y + s * b * sin(u * 2 * PI) * 1.05); } }); trait(g, c, l, q => { for (let i = 0; i <= 40; i++) { const u = i / 40; q.lineTo(L * (.2 + .6 * u), y - s * b * .62 * sin(u * PI * 3)); } }); }
  for (const x of [L * .5, L * .3, L * .7]) for (const s of [-1, 1]) rond(g, x, y + s * h * .24, 5, 5, "#8f9a62"); rond(g, L / 2, y, 7, 7, "#a9a56c");
}
/** Les panneaux entre les fenêtres : arabesques brunes sur fond d'or, symétriques. */
function arabesque(g, L, h) {
  const d = g.createLinearGradient(0, 0, L, 0); d.addColorStop(0, "#a87a34"); d.addColorStop(.5, "#c99c4c"); d.addColorStop(1, "#a87a34"); g.fillStyle = d; g.fillRect(0, 0, L, h); const r = hasard(31), c = L / 2, B = "#4a2c14", R = "#7c3a22";
  g.globalAlpha = .25; for (let i = 0; i < 900; i++) { g.fillStyle = i % 2 ? "#7a5420" : "#e6c37c"; g.fillRect(r() * L, r() * h, 3, 3); } g.globalAlpha = 1;
  for (let k = 0; k < 4; k++) { const y = h * (k + .5) / 4, p = h / 4; rond(g, c, y, L * .1, p * .13, R); rond(g, c, y, L * .055, p * .08, "#d8b060"); trait(g, B, 5, q => q.ellipse(c, y, L * .15, p * .19, 0, 0, 7)); rond(g, c, y + p * .5, L * .05, p * .06, B);
    for (const s of [-1, 1]) { for (const [a, b, e, f] of [[.1, .2, .36, .08], [.14, -.2, .38, -.05], [.06, .42, .3, .3], [.06, -.42, .32, -.3]]) { trait(g, B, 6, q => { q.moveTo(c + s * L * a * .4, y + p * b); q.bezierCurveTo(c + s * L * e, y + p * b * 1.25, c + s * L * (e + .1), y + p * f, c + s * L * e * .72, y + p * f); }); rond(g, c + s * L * e * .72, y + p * f, 9, 9, B); }
      for (let i = 0; i < 9; i++) rond(g, c + s * L * (.14 + .3 * r()), y + p * (r() - .5) * .95, 5 + 9 * r(), 4 + 4 * r(), i % 3 ? B : R, r() * 3); } }
}
/** La tenture du mur du vestibule : un tissage doré, chiné. */
function tenture(g, n) {
  g.fillStyle = "#b98f50"; g.fillRect(0, 0, n, n); const r = hasard(8), T = ["#d9b878", "#9a7238", "#c9a262", "#8a6430", "#e2c68e"]; for (let j = 0; j < 128; j++) for (let i = 0; i < 128; i++) { const u = i / 128, w = j / 128, m = .5 + .5 * cos(2 * PI * (u + w) * 2) * cos(2 * PI * (u - w) * 2); g.globalAlpha = .2 + .4 * r(); g.fillStyle = T[r() < .35 + .4 * m ? (r() * 2 | 0) * 2 : 1 + (r() * 2 | 0) * 2]; g.fillRect(i * n / 128, j * n / 128, n / 128 - .6, n / 128 - .6); } g.globalAlpha = 1;
}
/** Marbre noir veiné de blanc. */
function marbreNoir(g, n) {
  g.fillStyle = "#1d1a1d"; g.fillRect(0, 0, n, n); const r = hasard(77); for (let i = 0; i < 46; i++) { let x = r() * n, y = r() * n, a = r() * 6; g.globalAlpha = .12 + .4 * r(); trait(g, i % 4 ? "#8d8478" : "#d8d0c4", .6 + 1.4 * r(), q => { q.moveTo(x, y); for (let k = 0; k < 9; k++) { a += (r() - .5) * 1.3; x += cos(a) * 22; y += sin(a) * 22; q.lineTo(x, y); } }); } g.globalAlpha = 1;
}
function matieres() {
  const sol = etoffe("hdv_parquet", 512, 512, 1.05, 1.05, .46, parquet); etoffe("hdv_poutre", 512, 256, 1.05, .55, .6, poutre); etoffe("hdv_arabesque", 256, 1024, .52, 2.36, .8, arabesque); etoffe("hdv_tenture", 512, 512, .8, .8, .95, tenture); etoffe("hdv_marbre", 256, 256, .9, .9, .24, marbreNoir);
  // le parquet ciré : d'autant plus transparent qu'on le regarde en biais, pour laisser voir les lueurs posées dessous
  if (!sol.transparent) { const avant = sol.onBeforeCompile; sol.transparent = true; sol.onBeforeCompile = s => { avant(s); s.fragmentShader = s.fragmentShader.replace("#include <opaque_fragment>", "diffuseColor.a = mix(.95, .5, pow(1. - abs(dot(normalize(vViewPosition), normal)), 2.));\n#include <opaque_fragment>"); }; sol.customProgramCacheKey = () => "hdv_parquet"; }
  // les lueurs : rouge des sommets = clarté des fenêtres, vert = lustres et appliques, bleu = halo des globes ; elles s'ajoutent
  const l = matiere("hdv_lueur"); if (!l.userData.fait) { l.userData.fait = true; Object.assign(l, {transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide}); l.onBeforeCompile = s => { Object.assign(s.uniforms, LUM); s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nuniform vec3 uCiel, uVeille;").replace("#include <opaque_fragment>", "outgoingLight = vColor.r * uCiel * vec3(.8, .95, 1.1) + vColor.g * (.5 + uVeille) * vec3(1., .74, .34) + vColor.b * pow(abs(dot(normal, normalize(vViewPosition))), 4.) * (.5 + uVeille) * vec3(1., .70, .30);\n#include <opaque_fragment>"); }; l.customProgramCacheKey = () => "hdv_lueur"; }
}

// ------------------------------------------------------------------ boiseries. Repère courant : le mur à v = 0, la salle vers +v
/** Panneau à plis de serviette, large de l, centré sur a : ondes verticales, dans un cadre. */
function plis(t, a, y0, y1, l, v = 0, c = CLAIR) {
  const n = max(3, round(l / .115)), w = l - .14; const onde = s => abs(sin(PI * n * s)) ** .8; nappe(t, "bois", (s, k) => [a - w / 2 + w * s, y0 + .07 + (y1 - y0 - .14) * k, v + .004 + .03 * onde(s)], n * 4, 1, s => force(c, .5 + .56 * onde(s)), [0, 0, 1]);
  cadre(t, a, y0, y1, l, .07, .034, v, c);
}
function cadre(t, a, y0, y1, l, e = .07, p = .03, v = 0, c = CHENE) { for (const x of [a - l / 2, a + l / 2 - e]) t.boite("bois", x, y0, v, e, y1 - y0, p, c, "f"); for (const y of [y0, y1 - e]) t.boite("bois", a - l / 2 + e, y, v, l - 2 * e, e, p, c, "fgd"); }
/** Corniche ou plinthe : [hauteur, épaisseur, saillie] empilées. */
const profil = (t, a, b, y, L, c = CHENE, sans = "f", m = "bois") => { for (const [dy, h, p] of L) { const n = max(1, round((b - a) / 1.2)); for (let i = 0; i < n; i++) t.boite(m, a + (b - a) * i / n, y + dy, 0, (b - a) / n, h, p, c, sans + (i ? "g" : "") + (i < n - 1 ? "d" : "")); } };
/** Médaillon ovale sculpté dans un cadre creux. */
function medaillon(t, a, y, v, l, h) {
  t.pan("bois", [a - l / 2, y - h / 2, v + .002], [l, 0, 0], [0, h, 0], [0, 0, 1], SOMBRE); cadre(t, a, y - h / 2, y + h / 2, l, .022, .02, v, CHENE);
  nappe(t, "bois", (s, k) => { const b = s * 2 * PI, q = k * .30; return [a + l * q * cos(b), y + h * 1.14 * q * sin(b), v + .028 - .02 * k * k]; }, 16, 2, CLAIR, [0, 0, 1], true);
  t.tube("bois", Array.from({length: 17}, (_, i) => [a + l * .345 * cos(i / 16 * 2 * PI), y + h * .39 * sin(i / 16 * 2 * PI), v + .016]), .014, CHENE, 4); for (const s of [-1, 1]) for (const q of [-1, 1]) t.tour("bois", a + s * l * .36, y + q * h * .39 - .02, v + .012, [[.028, 0], [.02, .04]], CHENE, 6);
}
/** Globe d'ampoule, sans ajouter de lumière : celle-ci est donnée à la salle une fois pour toutes. */
const ampoule = (t, x, y, v, r = .054) => t.tour("veille", x, y - r, v, Array.from({length: 6}, (_, i) => [r * sin(i / 5 * PI) + 1e-4, r - r * 1.15 * cos(i / 5 * PI)]), 0xffedc4, 8);

/** Halo doux autour d'un groupe de globes : une bulle qui s'efface vers ses bords. */
const aura = (t, x, y, v, l, h, k) => { const q = t.de("hdv_lueur"), n = 14, m = 8, o = q.n; for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { const a = i / n * 2 * PI, b = j / m * PI, X = sin(b) * cos(a), Y = -cos(b), Z = sin(b) * sin(a), e = hypot(X / l, Y / h, Z / l); t.som(q, x + l * X, y + h * Y, v + l * Z, X / l / e, Y / h / e, Z / l / e, 0, 0, [0, 0, k]); }
  for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const a = o + j * (n + 1) + i, b = a + n + 1; q.I.push(a, b + 1, b, a, a + 1, b + 1); } };

function lustre(t, x, v) {
  t.dans(x, 0, v); t.tour("or", 0, HP - .06, 0, [[.03, 0], [.07, .03], [.07, .06]], OR, 12); for (let y = HP - .08; y > 3.36; y -= .055) t.tour("or", 0, y - .045, 0, [[.004, 0], [.017, .022], [.004, .045]], OR, 6);
  t.tour("or", 0, 2.2, 0, [[.001, 0], [.022, .03], [.012, .06], [.03, .08], [.095, .13], [.125, .2], [.115, .28], [.06, .34], [.035, .38], [.05, .42], [.075, .48], [.075, .54], [.04, .58], [.05, .66], [.03, .72], [.065, .78], [.065, .84], [.035, .88], [.055, .96], [.03, 1.04], [.012, 1.12], [.02, 1.16], [.004, 1.19]], OR, 14); aura(t, 0, 2.95, 0, 1.05, .62, .3);
  for (const [n, R, y, d, e] of [[8, .66, 2.72, .24, 0], [8, .47, 3.0, .17, .39]]) for (let i = 0; i < n; i++) {
    const a = e + i / n * 2 * PI, c = cos(a), s = sin(a), P = Array.from({length: 9}, (_, k) => { const u = k / 8, q = .05 + (R - .05) * (u < .5 ? u * 1.25 : .625 + (u - .5) * .75); return [c * q, y - d * sin(u * PI * 1.12) * (1 - .25 * u) + .05 * u, s * q]; }), [fx, fy, fv] = P[8];
    t.tube("or", P, .012, OR, 5); t.tube("or", [[c * .06, y + .06, s * .06], [c * R * .3, y + .1, s * R * .3], [c * R * .42, y + .02, s * R * .42], [c * R * .32, y - .03, s * R * .32]], .009, OR, 4);
    t.tour("or", fx, fy, fv, [[.01, 0], [.054, .024], [.015, .034], [.016, .085]], OR, 8); ampoule(t, fx, fy + .125, fv); }
  t.fin();
}
function applique(t, y) {
  nappe(t, "hdv_lueur", (s, k) => [.62 * k * cos(s * 2 * PI), y + .08 + .55 * k * sin(s * 2 * PI), .1], 14, 5, (s, k) => [0, .3 * (1 - k * k) ** 2, 0], [0, 0, 1], true); // la clarté sur le mur
  t.tour("or", 0, y - .2, .03, [[.004, 0], [.03, .05], [.018, .1], [.04, .16], [.02, .24], [.03, .28], [.002, .34]], OR, 8); for (const [a, p] of [[-.21, .1], [-.075, .19], [.075, .19], [.21, .1]]) { t.tube("or", [[0, y - .08, .04], [a * .5, y - .13, .04 + p * .5], [a * .95, y - .1, p], [a, y - .02, p]], .009, OR, 5); t.tour("or", a, y - .02, p, [[.006, 0], [.035, .015], [.012, .02], [.013, .055]], OR, 8); ampoule(t, a, y + .09, p, .05); }
}
/** Le grand ornement doré posé sur chaque console : pieds en volute, boule, vase, flèche. */
function fleche(t, y) {
  t.tour("or", 0, y, 0, [[.07, .05], [.085, .1], [.05, .16], [.035, .2], [.06, .24], [.072, .285], [.06, .33], [.03, .365], [.055, .4], [.06, .44], [.026, .48], [.02, .55], [.06, .58], [.062, .6], [.028, .63], [.042, .68], [.047, .72], [.012, 1.08], [.024, 1.1], [.02, 1.13], [.002, 1.18]], OR, 10);
  for (const a of [.5, PI - .5, PI + .7, 2 * PI - .7]) { const c = cos(a), s = sin(a); t.tube("or", [[.05, .15], [.13, .13], [.19, .05], [.24, .02], [.27, .055], [.245, .09], [.22, .065]].map(([q, h]) => [c * q, y + h, s * q * .62]), .019, OR, 5); }
}
function console_(t) {
  const l = .88, p = .43, h = .86; t.boite("hdv_marbre", -l / 2 - .02, h - .035, 0, l + .04, .035, p + .03, 0xffffff, "f"); t.boite("bois", -l / 2, h - .085, 0, l, .05, p + .012, CHENE, "fh"); t.boite("bois", -l / 2 + .005, .2, 0, l - .01, h - .285, p - .02, CHENE, "fhb"); t.boite("bois", -l / 2, 0, 0, l, .035, p, SOMBRE, "fb");
  for (const s of [-1, 1]) { t.boite("bois", s * (l / 2 - .06) - .06, 0, p - .12, .12, h - .085, .12, CHENE, "hb"); t.boite("bois", s * (l / 2 - .065) - .075, 0, p - .13, .15, .07, .145, CHENE, "b"); t.boite("bois", s * (l / 2 - .035) - .025, 0, 0, .05, .24, p - .1, CHENE, "hbf"); }
  medaillon(t, 0, .53, p - .02, .3, .42); for (const s of [-1, 1]) cadre(t, s * .235, .3, .75, .13, .02, .012, p - .02); // le tablier chantourné
  t.boite("bois", -l / 2 + .12, .035, .1, l - .24, .2, .01, 0x1c100a, "f"); nappe(t, "bois", (s, k) => [(s - .5) * (l - .24), .25 - k * (.045 + .05 * abs(sin(s * 3 * PI)) + .02 * cos(s * 2 * PI)), p - .02], 24, 1, CHENE, [0, 0, 1], true);
}
function chaise(t) {
  const l = .43; for (const s of [-1, 1]) { t.tour("bois", s * (l / 2 - .025), 0, .42, [[.024, 0], [.024, .06], [.012, .08], [.027, .15], [.014, .22], [.026, .29], [.024, .4]], SOMBRE, 6); t.barre("bois", [s * (l / 2 - .025), 0, .02], [s * (l / 2 - .025), .44, .05], .036, SOMBRE); t.barre("bois", [s * (l / 2 - .025), .44, .05], [s * (l / 2 - .03), .98, -.02], .036, SOMBRE); t.boite("bois", s * (l / 2 - .025) - .013, .1, .04, .026, .035, .37, SOMBRE, "af"); }
  t.boite("bois", -l / 2 + .02, .16, .405, l - .04, .035, .026, SOMBRE, "gd"); t.boite("laque", -l / 2, .4, .02, l, .085, .44, CUIR, "b"); t.boite("bois", -l / 2 + .02, .93, -.03, l - .04, .05, .035, SOMBRE, "gd"); nappe(t, "laque", (s, k) => [(s - .5) * (l - .07), .53 + .4 * k, .06 - .065 * k + .014 * sin(PI * s)], 4, 2, CUIR, [0, 0, 1]); nappe(t, "bois", (s, k) => [(s - .5) * (l - .07), .53 + .4 * k, .035 - .065 * k], 1, 1, SOMBRE, [0, 0, -1], true);
}
/** Large feuille arquée, partant du centre dans la direction a. */
const feuille = (t, x, y, v, a, L, dresse, l, c) => { const C = cos(a), S = sin(a); nappe(t, "feuille", (s, k) => { const u = k * L, r = u * cos(dresse) + .25 * k * k * L * .6, h = u * sin(dresse) - .55 * k * k * L * cos(dresse), w = (s - .5) * l * sin(PI * min(1, .12 + k * .9)) ** .7; return [x + C * r - S * w, y + h - abs(s - .5) * -.05, v + S * r + C * w]; }, 2, 5, c, [C * -.3, 1, S * -.3]); };
function vase(t, x, y, v, r) {
  t.boite("or", x - .11, y, v - .11, .22, .035, .22, 0xc89a4c, "b"); t.tour("or", x, y + .035, v, [[.095, 0], [.09, .02], [.04, .06], [.034, .1], [.055, .12], [.075, .13], [.12, .16], [.125, .2], [.105, .215], [.112, .3], [.13, .37], [.165, .41], [.17, .425], [.13, .42]], 0xd0a558, 20); t.tour("feuille", x, y + .44, v, [[.13, 0], [.09, .03], [0, .035]], 0xc9bfa0, 12);
  for (let i = 0; i < 15; i++) feuille(t, x, y + .45, v, i * 2.4 + r() * .4, .34 + .16 * r(), 1.32 - .05 * i, .1, i % 3 ? VERT : 0x4a7034);
}
function ficus(t, x, v, r, h = 1.75) {
  t.tour("laque", x, 0, v, [[.13, 0], [.14, .02], [.19, .46], [.2, .47], [.18, .47], [.17, .42], [0, .42]], 0x333b44, 18); for (let i = 0; i < 3; i++) t.tube("bois", [[x, .4, v], [x + .05 * cos(i * 2.1), .8, v + .05 * sin(i * 2.1)], [x + .14 * cos(i * 2.1), 1.35, v + .14 * sin(i * 2.1)]], .012, 0x5a4632, 5);
  for (let i = 0; i < 330; i++) { const a = r() * 2 * PI, u = 2 * r() - 1, q = .36 * Math.cbrt(r()) * Math.sqrt(1 - u * u) + .02, X = x + q * cos(a), Y = 1.22 + (h - 1.22) * u, V = v + q * sin(a), b = r() * 6.3, l = .045 + .035 * r(), d = -.3 - .5 * r(), A = [X, Y, V], B = [X + l * cos(b) - .3 * l * sin(b), Y + l * d * .6, V + l * sin(b) + .3 * l * cos(b)], C = [X + 1.9 * l * cos(b), Y + 1.9 * l * d, V + 1.9 * l * sin(b)], D = [X + l * cos(b) + .3 * l * sin(b), Y + l * d * .6, V + l * sin(b) - .3 * l * cos(b)], N = [cos(a) * .6, .6, sin(a) * .6]; t.tri("feuille", [A, B, C, A, C, D], [0x2f4a26, 0x3f5e2e, 0x24391f][i % 3], [N, N, N, N, N, N]); }
}
/** Le buste : piédouche, épaules coupées, cou, tête coiffée, deux mèches qui tombent. Une évocation, pas une copie. */
function buste(t, y) {
  const m = "uni", c = MARBRE, li = (T, w) => { let i = 0; while (i < T.length - 2 && w > T[i + 1][0]) i++; const [a, p] = T[i], [b, q] = T[i + 1], u = max(0, min(1, (w - a) / (b - a))), k = u * u * (3 - 2 * u); return p.map((z, j) => z + (q[j] - z) * k); };
  t.boite(m, -.125, y, -.095, .25, .04, .19, c, "b"); t.boite(m, -.09, y + .04, -.065, .18, .11, .13, c, "bh"); t.boite(m, -.115, y + .15, -.085, .23, .03, .17, c, ""); const Y = y + .18, G = [[0, [.095, .068, 0]], [.04, [.15, .085, .01]], [.1, [.198, .1, .012]], [.145, [.2, .092, .002]], [.185, [.15, .078, -.008]], [.21, [.095, .068, -.01]], [.235, [.066, .06, 0]], [.32, [.06, .058, .012]], [.37, [.062, .06, .02]]];
  nappe(t, m, (s, k) => { const b = s * 2 * PI + PI, [a, p, d] = li(G, k * .37); return [a * sin(b), Y + .37 * k, d + p * cos(b)]; }, 32, 18, c, p => [p[0], .02, p[2]]);
  const C = [0, Y + .43, .03], g = (x, a, l) => exp(-(((x - a) / l) ** 2)), pas = (a, b, x) => { const u = max(0, min(1, (x - a) / (b - a))); return u * u * (3 - 2 * u); };
  // la tête : plus de points du côté du visage ; les creux sont un peu ombrés
  const angle = k => k < .16 ? -1.565 + k / .16 * .565 : k > .84 ? .6 + (k - .84) / .16 * .965 : -1 + (k - .16) / .68 * 1.6;
  nappe(t, m, (s, k) => { const w = s - .5, h = 2 * PI * (.35 * w + 2.6 * w ** 3), f = angle(k), A = abs(h), face = 1 - pas(.95, 1.2, A), ch = max(pas(.5, .66, f), pas(1, 1.2, A) * pas(-1.1, -.6, f));
    const nez = .034 * g(h, 0, .15) * pas(.32, -.14, f) * pas(-.33, -.2, f), yeux = -.02 * g(A, .37, .2) * g(f, .1, .11) + .011 * g(A, .37, .12) * g(f, .08, .06), sourcil = .008 * g(f, .27, .07) * g(A, .35, .32), bouche = .013 * g(h, 0, .2) * (g(f, -.40, .055) + g(f, -.56, .055)) - .006 * g(f, -.48, .035) * g(h, 0, .24), menton = .012 * g(f, -.82, .16) * g(h, 0, .3);
    const q = (nez + yeux + sourcil + bouche + menton) * face + ch * (.022 + .009 * sin(13 * A + 5 * sin(6 * f)) + .012 * g(f, .82, .2) * (1 - g(h, 0, .16))), X = .078 + q, YY = .118 + q, Z = .098 + q; return [C[0] + X * sin(h) * cos(f), C[1] + YY * sin(f), C[2] + Z * cos(h) * cos(f)]; }, 48, 34, (s, k) => { const w = s - .5, h = 2 * PI * (.35 * w + 2.6 * w ** 3), f = angle(k), A = abs(h), poil = max(pas(.5, .66, f), pas(1, 1.2, A) * pas(-1.1, -.6, f));
    return force(c, 1 - .34 * g(A, .37, .15) * (g(f, .19, .045) + .7 * g(f, .0, .035)) - .4 * g(f, -.48, .035) * g(h, 0, .24) - .16 * g(f, -.66, .05) * g(h, 0, .2) - .2 * g(A, .14, .05) * g(f, -.2, .08) - .3 * poil * (.5 - .5 * sin(13 * A + 5 * sin(6 * f)))); }, p => [p[0], p[1] - C[1], p[2] - C[2]]);
  t.tube(m, Array.from({length: 26}, (_, i) => { const a = PI + i / 24 * 2 * PI; return [.088 * sin(a), C[1] + .078 - .022 * cos(a), C[2] + .102 * cos(a) - .004]; }), .01, c, 6);
  for (const s of [-1, 1]) { t.coussin(m, s * .042, C[1] + .1, C[2] + .045, .07, .05, .075, .025, c); // les mèches, plus fines en descendant
    for (const [d, L, e] of [[0, .27, .024], [.03, .22, .026]]) nappe(t, m, (q, u) => { const b = q * 2 * PI, x = s * (.078 + .045 * u * u + .008 * sin(u * 12)), a = e * (1 - .55 * u ** 2) * (1 + .14 * sin(u * 20 + b)); return [x + a * cos(b), C[1] - .02 - L * u, C[2] + .004 - d + .075 * u + a * sin(b)]; }, 8, 18, c, p => [p[0] - s * (.078 + .045 * ((C[1] - .02 - p[1]) / L) ** 2), .001, p[2] - C[2] - .004 + d - .075 * (C[1] - .02 - p[1]) / L]); }
}

export default l => {
  matieres(); const M = new Marche(), S = salle(XM, XE, VS, VN, 0, H, {lueur: 1.55}), V = salle(-VX, VX, V0, V1, 0, HV, {lueur: 2}), HB2 = 2.38;
  for (const x of FENETRES) jour(S, [x, 2.08, VG - .02], [.5, 0, 0], [0, 1.45, 0], [0, 0, -1], .2, 1, 2); for (const x of LUSTRES) for (const s of [-1, 1]) S.lampes.push({p: [x + .28 * s, 2.86, VM + .2 * s], f: 5.2, veille: true}); for (const x of PILES) S.lampes.push({p: [x, HB2 + .06, VN - .24], f: .62, veille: true});
  jour(V, [0, 1.75, V0 - .3], [.8, 0, 0], [0, 1.7, 0], [0, 0, 1], .7, 1, 2); for (const b of BAIES) jour(V, [b.s, 2.2, V0 - .3], [.55, 0, 0], [0, 1.25, 0], [0, 0, 1], .8, 1, 2); for (const x of [-4.4, 0, 4.4]) V.lampes.push({p: [x, 3.25, 2.05], f: 5, veille: true});
  jour(V, [0, 1.3, V1], [.75, 0, 0], [0, 1.25, 0], [0, 0, -1], 1, 1, 1, S); jour(S, [0, 1.3, VS], [.75, 0, 0], [0, 1.25, 0], [0, 0, 1], 1, 1, 1, V);
  // la salle vue dans la glace : mêmes fenêtres et mêmes lampes, retournées autour de x = XM
  const G = {...S, x0: XO, x1: XM}, vire = ([x, y, v]) => [2 * XM - x, y, v]; G.baies = S.baies.map(b => ({...b, p: vire(b.p), pts: b.pts.map(vire)})); G.lampes = S.lampes.map(k => ({...k, p: vire(k.p)}));
  // où l'on marche
  M.zone(-VX + .4, V0 + .32, VX - .4, V1 - .32, 0); M.zone(-.5, V1 - .4, .5, VS + .5, 0); M.zone(XM + .32, VS + .34, XE - .32, VN - .3, 0); for (const i of SANS_CHAISES) M.zone(FENETRES[i] - .3, VN - .4, FENETRES[i] + .3, VG - .32, 0);
  for (const x of PILES) M.bloc(x, VN - .22, .44, .22, 0, 0, 2.2); M.bloc(XM + .32, VM, .33, MEUBLE.l / 2, 0, 0, 2); M.bloc(XM + 1.25, VM + .35, .3, .62, 0, 0, .8); M.bloc((TABLE.x0 + TABLE.x1) / 2, (TABLE.v0 + TABLE.v1) / 2, (TABLE.x1 - TABLE.x0) / 2 + .05, (TABLE.v1 - TABLE.v0) / 2 + .05, 0, 0, 1.3); for (const v of [VS + .5, VN - .62]) M.bloc(XM + .55, v, .2, .2, 0, 0, 2); for (const s of [-1, 1]) M.bloc(s * 2.75, V1 - .3, .65, .2, 0, 0, .6);

  return lieuDe(l, {M, L: [S, V, G], top: 4.4, rayon: 30, vues: ["h", "b"], sonde: c => c === "h" ? [-6, 13.6] : [0, -1.6], porte: {x: 0, w: 1.8, h: 3.4, v: 0}, boite: {x0: XO, x1: VX, v0: 0, v1: VG}, debuts: [[0, 1.75, 0]],
    // écrans invisibles : le soleil n'entre que par les fenêtres, ni par le toit ni par les murs pleins, copie du miroir comprise
    coques: [[XO - .4, XE + .4, H + .03, H + .4, VS - .1, VG + .3], [XO - .4, XO - .1, 0, H + .1, VS - .1, VG + .3], [XE + .1, XE + .4, 0, H + .1, VS - .1, VG + .3], [XO - .1, -VX - .1, 0, H + .1, VS - .4, VS - .1], [-VX - .4, VX + .4, HV + .03, HV + .4, 0, VS - .1], [-VX - .4, -VX - .1, 0, HV + .1, 0, VS - .1], [VX + .1, VX + .4, 0, HV + .1, 0, VS - .1]],
    mots: [[XO, XM - .02, 3, 12, -6, 5, "Le miroir du fond", "Il double la longueur de la salle, avec ses lustres et ses fenêtres. Le reflet est ici une copie simplifiée de la salle."],
      [XM, XM + .7, VM - .4, VM + .4, .8, 1.75, "Buste de Marianne", "Ce buste clair, coiffé à l'antique, est posé devant le miroir. Sa forme est simplifiée."],
      [XM - .1, XM + .8, VS, VN, -1, 3.5, "Le fond de la salle", "Un long meuble de chêne à médaillons, couvert de marbre noir, porte deux vases dorés. Le grand miroir occupe le mur au-dessus."],
      [TABLE.x0 - .2, TABLE.x1 + .2, TABLE.v0 - .15, TABLE.v1 + .2, .02, 1.4, "Une table de réception", "Elle est nappée de violet et garnie de verres, comme sur la photo. La salle sert aux réceptions de la ville."],
      [XM, XE, VS, VN, 2.15, 3.62, "Les lustres dorés", "Quatre lustres de laiton à deux rangs de globes. Deux sont visibles sur la photo ; les autres suivent le même rythme."],
      [XM, XE, VS - .1, VN + 1, 3.6, 5, "Le plafond peint", "Les poutres brunes portent des rosaces et des entrelacs, soulignés de filets rouges. Le motif est redessiné et simplifié."],
      [XM, XE, VN - .6, VG + .2, .1, 3.7, "Fenêtres et boiseries", "Entre les hautes fenêtres : panneaux à arabesques, appliques, consoles et grands ornements dorés. Le chêne est sculpté en plis de serviette."],
      [XM, XE, VS - .4, VG + .2, -6, 5, "Salle Paul-Bellamy", "Elle porte le nom de Paul Bellamy, maire de Nantes de 1910 à 1928. Version simplifiée d'après deux photos : sa place dans le bâtiment et sa longueur sont supposées."],
      [-VX - .5, VX + .5, -1, VS, -2, 6, "Vestibule", "Aucune photo n'a servi ici : ce vestibule sur la cour d'honneur est supposé. Seule la place des murs vient des relevés."]],
    dessine(t, vitres) { const r = hasard(1910); t.piece = S; t.de("hdv_lueur"); fond(t); const debut = new Map([...t.m].map(([k, q]) => [k, [q.n, q.I.length]])), vh = vitres.h ||= [];
      fenetres(t, vh); murSud(t); bout(t); plafond(t); sols(t); const service = mobilier(t, r); reflete(t, debut, G, vh); service(); vestibule(t, V, vitres.b ||= []); }});
};

/** Recopie dans la glace tout ce qui a été dessiné depuis « debut ». */
function reflete(t, debut, G, vh) {
  for (const [nom, q] of t.m) { const [n0, i0] = debut.get(nom) || [0, 0], n1 = q.n, i1 = q.I.length, d = n1 - n0, k = nom === "hdv_lueur" || nom === "veille" ? .9 : .84;
    for (let i = n0; i < n1; i++) { const a = 3 * i; q.P.push(2 * XM - q.P[a], q.P[a + 1], q.P[a + 2]); q.N.push(-q.N[a], q.N[a + 1], q.N[a + 2]); q.U.push(q.U[2 * i], q.U[2 * i + 1]); q.C.push(q.C[a] * k, q.C[a + 1] * k, q.C[a + 2] * k); q.R.push(G); q.n++; }
    for (let i = i0; i < i1; i += 3) q.I.push(q.I[i] + d, q.I[i + 2] + d, q.I[i + 1] + d); }
  for (const [A, U, W, N] of vh.slice()) vh.push([[2 * XM - A[0], A[1], A[2]], [-U[0], U[1], U[2]], W, N]);
}

/** Le mur du miroir : boiserie, grand cadre, meuble, vases, buste. Le mur percé n'est pas recopié dans la glace, son mobilier l'est. */
function fond(t) {
  t.dans(XM, 0, VM, PLI.g); const L = (VN - VS) / 2; mur(t, "bois", -L, L, 0, H, 0, 1, [{s: 0, w: GLACE.l, y0: GLACE.y0, y1: GLACE.y1}], CHENE, .8); t.pan("bois", [-L, -4.6, 0], [2 * L, 0, 0], [0, 4.6, 0], [0, 0, 1], SOMBRE, 1); t.fin();
}
function bout(t) {
  const L = (VN - VS) / 2; t.dans(XM, 0, VM, PLI.g); // le mur du miroir : ce qui dépasse
  const e = .13, g = GLACE.l / 2; for (const s of [-1, 1]) { t.boite("bois", s * (g + e / 2) - e / 2, .86, 0, e, GLACE.y1 - .86 + e, .07, CLAIR, "f"); t.boite("bois", s * (g + .02) - .02, .86, 0, .04, GLACE.y1 - .86 + .04, .1, CHENE, "f"); const a = s * (g + e + (L - g - e) / 2), l = L - g - e - .06; plis(t, a, .16, 1.98, l); plis(t, a, 2.32, HB - .16, l); cadre(t, a, 2.02, 2.28, l, .05, .02); profil(t, min(s * (g + e), s * L), max(s * (g + e), s * L), 0, [[0, .14, .035]]); }
  t.boite("bois", -g, GLACE.y1, 0, 2 * g, e, .07, CLAIR, "f"); t.boite("bois", -g, GLACE.y1, 0, 2 * g, .04, .1, CHENE, "f"); profil(t, -L, L, HB - .12, [[0, .07, .09], [.07, .06, .13]]);
  { const {l, p, h} = MEUBLE, n = 8, w = (l - .16) / n; t.boite("hdv_marbre", -l / 2 - .03, h - .04, 0, l + .06, .04, p + .04, 0xffffff, "f"); t.boite("bois", -l / 2, h - .12, 0, l, .08, p + .02, CLAIR, "f"); t.boite("bois", -l / 2 + .02, .09, 0, l - .04, h - .21, p - .03, CHENE, "fhb"); t.boite("bois", -l / 2 - .015, 0, 0, l + .03, .1, p + .015, CHENE, "fb"); for (let i = 0; i < n; i++) medaillon(t, -l / 2 + .08 + w * (i + .5), .42, p - .03, w - .16, .5); for (let i = 0; i <= n; i++) t.boite("bois", -l / 2 + .08 + w * i - .045, .1, p - .03, .09, h - .22, .025, CLAIR, "fhb"); }
  const r = hasard(3); for (const s of [-1, 1]) vase(t, s * 1.12, MEUBLE.h, .33, r); t.dans(.05, 0, .36); buste(t, MEUBLE.h); t.fin(); for (const x of [-.32, .42]) for (const v of [.06, .58]) t.boite("metal", x - .002, MEUBLE.h, v - .002, .004, .8, .004, 0x70747a, "b"); for (const v of [.06, .58]) t.barre("metal", [-.32, MEUBLE.h + .8, v], [.42, MEUBLE.h + .8, v], .004, 0x70747a); for (const x of [-.32, .42]) t.barre("metal", [x, MEUBLE.h + .8, .06], [x, MEUBLE.h + .8, .58], .004, 0x70747a);
  t.boite("bois", -.95, 0, .97, 1.2, .13, .56, CLAIR, "b"); t.fin(); // l'estrade basse devant le meuble
  // le bout opposé : supposé, lambris et porte double fermée
  t.dans(XE, 0, VM, PLI.d); mur(t, "bois", -L, L, 0, H, 0, 1, [], CHENE, .8); for (const a of [-2.55, -1.65, 1.65, 2.55]) { plis(t, a, .16, 1.98, .8); plis(t, a, 2.32, HB - .16, .8); cadre(t, a, 2.02, 2.28, .8, .05, .02); } porteBois(t, 0, 1.7, 2.55); cadre(t, 0, 2.8, HB - .16, 1.9, .07, .03); profil(t, -L, L, HB - .12, [[0, .07, .09], [.07, .06, .13]]); for (const [a, b] of [[-L, -1.02], [1.02, L]]) profil(t, a, b, 0, [[0, .14, .035]]); t.fin();
}
/** Porte de chêne fermée, à deux vantaux, avec son chambranle. */
function porteBois(t, a, l, h, c = CHENE) { const e = .13; t.pan("bois", [a - l / 2, 0, .012], [l, 0, 0], [0, h, 0], [0, 0, 1], c, .7); for (const s of [-1, 1]) { t.boite("bois", a + s * (l / 2 + e / 2) - e / 2, 0, 0, e, h + e, .075, CLAIR, "fb"); for (const [y0, y1] of [[.12, .85], [.97, h - .1]]) { cadre(t, a + s * l / 4, y0, y1, l / 2 - .09, .05, .035, 0, CLAIR); cadre(t, a + s * l / 4, y0 + .1, y1 - .1, l / 2 - .29, .02, .028, 0, SOMBRE); } } t.boite("bois", a - l / 2, h, 0, l, e, .075, CLAIR, "f"); t.boite("bois", a - .006, 0, .012, .012, h, .004, 0x1c100a, "fbh"); t.tour("or", a + .07, 1.0, .055, [[.001, 0], [.026, .02], [.026, .035], [.001, .055]], OR, 10); }

/** Le mur des fenêtres : embrasures lambrissées, menuiseries blanches, piles ornées. */
function fenetres(t, vh) {
  const P = VG - VN, h = LE / 2, y0 = .56, y1 = HB - .02; FENETRES.forEach((x, i) => { t.dans(x, 0, VN, PLI.h); const jardin = i === PORTE_JARDIN;
    for (const s of [-1, 1]) { t.pan("bois", [s * h, 0, -P], [0, 0, P], [0, HB, 0], [-s, 0, 0], CHENE, .5); t.dans(s * h, 0, -P / 2, s > 0 ? PI / 2 : -PI / 2); plis(t, 0, 1.0, 2.04, P - .1); plis(t, 0, 2.34, HB - .1, P - .1); cadre(t, 0, 2.08, 2.3, P - .1, .05, .02); cadre(t, 0, .14, .94, P - .1, .07, .02); t.fin(); }
    t.pan("bois", [-h, HB, -P], [LE, 0, 0], [0, 0, P], BAS, CHENE, .6); if (!jardin) { t.pan("bois", [-h, 0, -P + .06], [LE, 0, 0], [0, y0, 0], [0, 0, 1], CHENE, .5); cadre(t, 0, .1, y0 - .05, LE - .1, .07, .02, -P + .06); }
    t.boite("laque", -h, y0 - .04, -P, LE, .045, jardin ? .07 : .12, jardin ? BLANC : CHENE, "f"); if (jardin) { t.pan("laque", [-h, 0, -P + .04], [LE, 0, 0], [0, y0, 0], [0, 0, 1], BLANC, .5); for (const s of [-1, 1]) for (const k of [0, 1]) t.boite("laque", s * h * .5 + (k ? .17 : -.21), .09, -P + .04, .04, .38, .015, BLANC, "f"); }
    vh.push([[x + h, y0, VG], [-LE, 0, 0], [0, y1 - y0, 0], [0, 0, -1]]); const b = (a, y, l, k, p = .05) => t.boite("laque", a, y, -P + .004, l, k, p, BLANC, "f"), m = 2.12, e = .055; for (const s of [-1, 1]) b(s > 0 ? h - e : -h, y0, e, y1 - y0, .06); b(-h, y0, LE, .06); b(-h, y1 - .05, LE, .05); b(-h, m - .06, LE, .12, .075); b(-.045, y0, .09, y1 - y0, .07); for (const s of [-1, 1]) b(s * (h + .0) / 2 - .012, y0, .024, y1 - y0, .035); for (let k = 1; k < 5; k++) b(-h, y0 + .06 + (m - y0 - .12) * k / 5 - .011, LE, .022, .034); for (let k = 1; k < 4; k++) b(-h, m + .06 + (y1 - m - .11) * k / 4 - .011, LE, .022, .034);
    t.boite("metal", -.012, 1.16, -P + .07, .024, .13, .03, 0xc9c4b4, "f"); t.boite("or", -.05, 1.24, -P + .1, .1, .018, .018, OR, ""); if (jardin) { t.boite("laque", -.18, 3.36, -P + .09, .36, .15, .04, BLANC, "f"); t.pan("veille", [-.16, 3.375, -P + .132], [.32, 0, 0], [0, .12, 0], [0, 0, 1], 0x3fae7a); } t.fin(); });
  // les piles, et les deux demi-piles des bouts
  const lp = PAS - LE; for (const x of PILES) { t.dans(x, 0, VN, PLI.h); t.pan("bois", [-lp / 2, 0, 0], [lp, 0, 0], [0, H, 0], [0, 0, 1], CHENE, .45); for (const s of [-1, 1]) { t.boite("bois", s * .37 - .095, 0, 0, .19, 3.46, .075, CLAIR, "f"); t.boite("bois", s * .37 - .055, .95, .075, .11, 2.36, .016, CHENE, "f"); t.boite("bois", s * .268 - .014, .86, 0, .028, 2.42, .055, CHENE, "f"); }
    t.pan("hdv_arabesque", [-.26, .86, .012], [.52, 0, 0], [0, 2.36, 0], [0, 0, 1], 0xffffff, .3, [0, 0]); for (const [y, a, p, q] of [[3.22, .3, .05, .05], [3.27, .33, .09, .04], [3.31, .36, .125, .04]]) t.boite("bois", -a, y, 0, 2 * a, q, p, CLAIR, "f"); profil(t, -lp / 2, lp / 2, HB - .13, [[0, .07, .095], [.07, .07, .13]], CLAIR); console_(t); t.dans(0, 0, .22); fleche(t, .86); t.fin(); applique(t, 2.38); t.fin(); }
  for (const [a, b] of [[XM, FENETRES[0] - h], [FENETRES[8] + h, XE]]) { const m = (a + b) / 2, l = b - a; t.dans(m, 0, VN, PLI.h); t.pan("bois", [-l / 2, 0, 0], [l, 0, 0], [0, H, 0], [0, 0, 1], CHENE, .5); plis(t, 0, .16, 1.98, l - .08); plis(t, 0, 2.32, HB - .16, l - .08); cadre(t, 0, 2.02, 2.28, l - .08, .05, .02); profil(t, -l / 2, l / 2, HB - .13, [[0, .07, .095], [.07, .07, .13]], CLAIR); profil(t, -l / 2, l / 2, 0, [[0, .14, .03]]); t.fin(); }
  t.pan("bois", [XM, HB, VN], [XE - XM, 0, 0], [0, H - HB, 0], [0, 0, -1], BRUN, .8);
}

/** Le mur du vestibule : soubassement, tenture entre pilastres, la porte d'où l'on vient et une seconde, fermée. */
function murSud(t) {
  t.dans(0, 0, VS); mur(t, "bois", XM, XE, 0, H, 0, 1, [PORTE], CHENE, .6); const e = .14, P = [XM, ...PILES, XE]; for (const s of [-1, 1]) t.boite("bois", s * (.8 + e / 2) - e / 2, 0, 0, e, 2.6 + e, .08, CLAIR, "fb"); t.boite("bois", -.8, 2.6, 0, 1.6, e, .08, CLAIR, "f");
  for (const x of PILES) if (abs(x) > 1) { t.boite("bois", x - .11, 0, 0, .22, HB - .1, .075, CLAIR, "fb"); t.boite("bois", x - .06, 1.12, .075, .12, 2.2, .014, CHENE, "f"); }
  for (let i = 0; i + 1 < P.length; i++) { const a = P[i] + (i ? .11 : 0), b = P[i + 1] - (i + 2 < P.length ? .11 : 0), m = (a + b) / 2, l = b - a; if (abs(m) < .8) { cadre(t, 0, 2.84, HB - .2, 1.7, .06, .03); continue; }
    if (abs(m - PORTE2) < .5) { porteBois(t, m, 1.24, 2.45); cadre(t, m, 2.72, HB - .2, 1.5, .06, .03); continue; }
    profil(t, a, b, 0, [[0, .15, .035]]); profil(t, a, b, .96, [[0, .06, .06], [.06, .035, .085]], CLAIR); const n = max(1, round(l / .5)); for (let k = 0; k < n; k++) plis(t, a + l * (k + .5) / n, .2, .92, l / n - .04); t.pan("hdv_tenture", [a, 1.055, .014], [l, 0, 0], [0, 2.32, 0], [0, 0, 1], 0xffffff, .45); cadre(t, m, 1.055, 3.4, l, .05, .04, 0, CLAIR); }
  profil(t, XM, XE, HB - .13, [[0, .07, .095], [.07, .07, .13]], CLAIR); t.boite("laque", PORTE2 - .18, 3.28, 0, .36, .15, .06, BLANC, "f"); t.pan("veille", [PORTE2 - .16, 3.295, .062], [.32, 0, 0], [0, .12, 0], [0, 0, 1], 0x3fae7a); t.fin();
  t.dans(0, 0, VS); tableau(t, "bois", PORTE, 0, V1 - VS, CHENE, true); t.fin();
}

/** Poutres peintes, frises, solives. */
function plafond(t) {
  const W = VN - VS, h = H - HP, l = .15; t.pan("planches", [XM, H, VS], [XE - XM, 0, 0], [0, 0, W], BAS, PLANCHE, .7);
  for (const x of PILES) { for (const s of [-1, 1]) t.pan("hdv_poutre", [x + s * l, HP, VS], [0, 0, W], [0, h, 0], [s, 0, 0], 0xffffff, .4, [0, 0]); t.pan("bois", [x - l, HP, VS], [2 * l, 0, 0], [0, 0, W], BAS, 0x9c7048, .4); for (const s of [-1, 1]) t.boite("bois", x + s * (l + .012) - .012, HP, VS, .024, .035, W, 0x8a3a24, "f"); }
  for (const [v, n] of [[VS + .12, 1], [VN - .12, -1]]) { t.pan("hdv_poutre", [XM, HP, v], [XE - XM, 0, 0], [0, h, 0], [0, 0, n], 0xffffff, .5, [0, 0]); t.pan("bois", [XM, HP, min(v, v - n * .12)], [XE - XM, 0, 0], [0, 0, .12], BAS, 0x9c7048, .6); }
  for (const [x, n] of [[XM + .1, 1], [XE - .1, -1]]) { t.pan("hdv_poutre", [x, HP, VS], [0, 0, W], [0, h, 0], [n, 0, 0], 0xffffff, .5, [0, 0]); t.pan("bois", [min(x, x - n * .1), HP, VS], [.1, 0, 0], [0, 0, W], BAS, 0x9c7048, .6); }
  const B = [XM + .1, ...PILES.flatMap(x => [x - l, x + l]), XE - .1]; for (let i = 0; i < B.length; i += 2) for (let v = VS + .26; v < VN - .2; v += .235) { const L = B[i + 1] - B[i]; t.pan("bois", [B[i], H - .12, v - .055], [L, 0, 0], [0, 0, .11], BAS, BRUN); // les flancs regardent presque vers le bas : le soleil du dehors n'y accroche pas de lueurs parasites
    for (const s of [-1, 1]) t.pan("bois", [B[i], H - .12, v + s * .055], [L, 0, 0], [0, .12, 0], [0, -.98, s * .2], 0x2c180d); }
}

/** Le parquet, puis tout ce que sa cire renvoie : lueurs des fenêtres, des lustres, des appliques. */
function sols(t) {
  const W = VN - VS, L = XE - XM; t.pan("hdv_parquet", [XM, 0, VS], [L, 0, 0], [0, 0, W], HAUT, CIRE, .5); for (const x of FENETRES) t.pan("hdv_parquet", [x - LE / 2, 0, VN], [LE, 0, 0], [0, 0, VG - VN], HAUT, CIRE, .5);
  t.pan("bois", [XM, -4.6, VS], [L, 0, 0], [0, 0, VG - VS], HAUT, SOMBRE, 1); t.pan("bois", [XM, -4.6, VS], [L, 0, 0], [0, 4.6, 0], [0, 0, 1], SOMBRE, 1); t.pan("bois", [XM, -4.6, VG], [L, 0, 0], [0, 4.6, 0], [0, 0, -1], SOMBRE, 1); t.pan("bois", [XE, -4.6, VS], [0, 0, VG - VS], [0, 4.6, 0], [-1, 0, 0], SOMBRE, 1);
  const bosse = u => max(0, 1 - (2 * u - 1) ** 2) ** 1.5; for (const x of FENETRES) nappe(t, "hdv_lueur", (s, k) => [x + (s - .5) * 1.45, -.3 - 3.7 * k, VN], 8, 8, (s, k) => [.34 * bosse(s) * bosse(k) ** .5, 0, 0], [0, 0, -1], true);
  for (const x of LUSTRES) for (let i = 0; i < 3; i++) { const c = cos(i * PI / 3), z = sin(i * PI / 3); nappe(t, "hdv_lueur", (s, k) => [x + (s - .5) * 1.9 * c, -1.3 - 3.2 * k, VM + (s - .5) * 1.9 * z], 8, 10, (s, k) => [0, .42 * bosse(s) * bosse(k), 0], [0, 0, -1], true); }
  for (const x of PILES) nappe(t, "hdv_lueur", (s, k) => [x + (s - .5) * .9, -1.5 - 1.9 * k, VN - .15], 6, 8, (s, k) => [0, .65 * bosse(s) * bosse(k), 0], [0, 0, -1], true);
}

function mobilier(t, r) {
  for (const x of LUSTRES) lustre(t, x, VM); FENETRES.forEach((x, i) => { if (!SANS_CHAISES.includes(i)) for (const s of [-1, 1]) { t.dans(x + s * .26, 0, VG - .2, PLI.h); chaise(t); t.fin(); } });
  t.boite("moquette", FENETRES[PORTE_JARDIN] - .62, 0, VN - 1.0, 1.24, .012, 1.0, 0x2a3038, "b"); ficus(t, XM + .55, VS + .5, r, 1.7); ficus(t, XM + .55, VN - .62, r, 1.85); t.dans(XM + .04, 0, VN - .2, PLI.g); MEUBLES.extincteur(t); t.fin();
  // la table : plateau, nappe qui tombe en plis, puis le service
  const {x0, x1, v0, v1, h} = TABLE, a = (x1 - x0) / 2, b = (v1 - v0) / 2, cx = (x0 + x1) / 2, cv = (v0 + v1) / 2, NA = 0x78385f; t.pan("tissu", [x0, h, v0], [2 * a, 0, 0], [0, 0, 2 * b], HAUT, NA, .5);
  const R = .035, tour = [], serre = (x, c, d) => max(c - d, min(c + d, x)); // le tour de la table, coins arrondis : [x, v, normale x, normale v, proximité d'un coin]
  for (const [c, d, a0] of [[1, 1, 0], [-1, 1, 1], [-1, -1, 2], [1, -1, 3]]) { for (let i = 0; i < 6; i++) { const q = (a0 + i / 5) * PI / 2; tour.push([cx + c * (a - R) + R * cos(q), cv + d * (b - R) + R * sin(q), cos(q), sin(q), 1]); } const long = a0 % 2 ? b : a, n = round(2 * (long - R) / .06), [X, Y, nx, nv] = tour.at(-1); for (let i = 1; i < n; i++) { const w = 2 * (long - R) * i / n; tour.push([X + w * (a0 === 0 ? -1 : a0 === 2 ? 1 : 0), Y + w * (a0 === 1 ? -1 : a0 === 3 ? 1 : 0), nx, nv, exp(-(min(w, 2 * (long - R) - w) / .1))]); } }
  tour.push(tour[0]); nappe(t, "tissu", (s, k) => { const i = round(s * (tour.length - 1)), [x, v, nx, nv, coin] = tour[i], d = i === tour.length - 1 ? 0 : i, pli = k * (.014 + .012 * sin(d * 1.55) + .009 * sin(d * .63) + .05 * coin); return [x + nx * pli, h - (h - .03) * k, v + nv * pli]; }, tour.length - 1, 4, NA, p => [p[0] - serre(p[0], cx, a - R), .001, p[2] - serre(p[2], cv, b - R)]);
  t.boite("bois", x0 + .06, 0, v0 + .06, 2 * a - .12, .03, 2 * b - .12, SOMBRE, "bh"); return () => { const verre = (x, v) => { t.tour("metal", x, h, v, [[.028, 0], [.004, .01], [.004, .075], [.028, .1], [.033, .15], [.028, .19]], 0xd8d4c8, 7); t.tour("laque", x, h + .098, v, [[.026, 0], [.031, .035], [0, .036]], 0xc77a2a, 7); };
  for (let i = 0; i < 9; i++) for (let j = 0; j < 4; j++) verre(x1 - 2.9 + i * .1 + .02 * r(), v0 + .18 + j * .11 + .01 * r()); for (const x of [x1 - 1.35, x1 - 3.6]) { t.tour("metal", x, h, cv + .08, [[.12, 0], [.02, .02], [.02, .12], [.24, .135], [.25, .15], [0, .14]], 0xd0ccc0, 20); for (let i = 0; i < 9; i++) t.tour("tissu", x + .15 * cos(i * .7), h + .148, cv + .08 + .15 * sin(i * .7), [[.028, 0], [.03, .02], [.018, .034], [0, .036]], [0xc98a4a, 0xa8482e, 0xd9b46a][i % 3], 8); }
  for (const [x, v] of [[x1 - .5, v0 + .25], [x1 - 1.9, v0 + .22], [x0 + .6, cv]]) { t.boite("laque", x - .13, h, v - .09, .26, .1, .18, 0x8a8c90, "b"); for (let i = 0; i < 12; i++) feuille(t, x + .1 * (r() - .5), h + .1, v, i * 2.4, .13 + .1 * r(), 1.2 - .05 * i, .035, i % 2 ? 0x4c6b3a : VERT); } };
}

/** Le vestibule, supposé : pierre claire, sol de dalles, portes de chêne. */
function vestibule(t, V, vb) {
  t.piece = V; const W = V1 - V0, T = [ENTREE, ...BAIES]; t.dans(0, 0, V0); mur(t, "tuffeau", -VX, VX, 0, HV, 0, 1, T, PIERRE, 1); for (const o of T) { tableau(t, "tuffeau", o, 0, -.42, PIERRE, o.y0 > 0); moulure(t, "tuffeau", o, .015, .05, PIERRE, .06); }
  // vitres et menuiseries de la cour
  for (const o of T) { const h = o.w / 2, y1 = o.y1 + o.f; vb.push([[o.s - h, o.y0, V0 - .4], [o.w, 0, 0], [0, y1 - o.y0, 0], [0, 0, 1]]); const b = (x, y, l, k, p = .05, c = o === ENTREE ? SOMBRE : BLANC, m = o === ENTREE ? "bois" : "laque") => t.boite(m, x, y, -.39, l, k, p, c, "f"); b(o.s - .04, o.y0, .08, y1 - o.y0, .07); b(o.s - h, o.y1 - .05, o.w, .1, .07); b(o.s - h, o.y0, o.w, .09); for (const s of [-1, 1]) { b(o.s + s * (h - .035) - .035, o.y0, .07, o.y1 - o.y0); b(o.s + s * h / 2 - .012, o.y0, .024, o.y1 + o.f * .8 - o.y0, .035); } for (let y = o.y0 + .5; y < o.y1 - .2; y += .5) b(o.s - h, y, o.w, .024, .035); t.tube(o === ENTREE ? "bois" : "laque", contour(o).slice(1, -1).map(([s, y]) => [o.s + (s - o.s) * .97, y - .02, -.36]), .035, o === ENTREE ? SOMBRE : BLANC, 6); }
  { const h = ENTREE.w / 2; t.boite("bois", -h, 0, -.38, 2 * h, .95, .06, SOMBRE, "fb"); for (const s of [-1, 1]) cadre(t, s * h / 2, .12, .85, h - .16, .06, .025, -.32, CHENE); } t.fin();
  t.dans(0, 0, V1, PLI.h); mur(t, "tuffeau", -VX, VX, 0, HV, 0, 1, [PORTE], PIERRE, 1); const e = .2; for (const s of [-1, 1]) { t.boite("tuffeau", s * (.8 + e / 2) - e / 2, 0, 0, e, 2.6 + e, .07, PIERRE, "fb"); t.boite("bois", s * 1.4 - .39, .02, .075, .78, 2.54, .045, CHENE, ""); for (const [y0, y1] of [[.14, .9], [1.02, 2.46]]) cadre(t, s * 1.4, y0, y1, .66, .05, .02, .12, CLAIR); } t.boite("tuffeau", -.8, 2.6, 0, 1.6, e, .07, PIERRE, "f"); for (const [y, h, p, a] of [[2.8, .1, .1, 1.05], [2.9, .08, .16, 1.12]]) t.boite("tuffeau", -a, y, 0, 2 * a, h, p, PIERRE, "f"); t.fin();
  for (const [v, a] of [[V0, 0], [V1, PLI.h]]) { t.dans(0, 0, v, a); for (const x of [-7.1, -3.9, -2.1, 2.1, 3.9, 7.1]) { t.boite("tuffeau", x - .2, 0, 0, .4, .3, .13, PIERRE, "fb"); t.boite("tuffeau", x - .16, .3, 0, .32, 3.4, .09, PIERRE, "fb"); t.boite("tuffeau", x - .2, 3.7, 0, .4, .16, .14, PIERRE, "f"); } profil(t, -VX, VX, 3.86, [[0, .2, .06], [.2, .1, .12], [.3, .12, .2]], PIERRE, "f", "tuffeau"); for (const [p, q] of a ? [[-VX, -1.85], [1.85, VX]] : [[-VX, -1.05], [1.05, VX]]) profil(t, p, q, 0, [[0, .16, .03]], PIERRE, "f", "tuffeau"); t.fin(); }
  for (const s of [-1, 1]) { t.dans(s * VX, 0, (V0 + V1) / 2, s < 0 ? PLI.g : PLI.d); mur(t, "tuffeau", -W / 2, W / 2, 0, HV, 0, 1, [], PIERRE, 1); porteBois(t, 0, 1.5, 2.5); profil(t, -W / 2, W / 2, 3.86, [[0, .2, .06], [.2, .1, .12], [.3, .12, .2]], PIERRE, "f", "tuffeau"); t.fin(); }
  t.pan("dalles", [-VX, 0, V0], [2 * VX, 0, 0], [0, 0, W], HAUT, 0xd9d0be, .8); t.pan("dalles", [-.9, 0, V0 - .42], [1.8, 0, 0], [0, 0, .42], HAUT, 0xd9d0be); t.boite("moquette", -.8, 0, V0 + .15, 1.6, .012, .9, 0x3a3530, "b"); t.pan("enduit", [-VX, HV, V0], [2 * VX, 0, 0], [0, 0, W], BAS, 0xf4f0e6, .8);
  for (const x of [-4.4, 0, 4.4]) { t.barre("or", [x, HV, 2.05], [x, 3.55, 2.05], .012, OR); t.tour("or", x, 3.02, 2.05, [[.001, 0], [.03, .03], [.12, .06], [.12, .08]], OR, 12); t.tour("or", x, 3.46, 2.05, [[.13, 0], [.05, .06], [.012, .1]], OR, 12); for (let i = 0; i < 6; i++) t.barre("or", [x + .118 * cos(i * PI / 3), 3.08, 2.05 + .118 * sin(i * PI / 3)], [x + .125 * cos(i * PI / 3), 3.47, 2.05 + .125 * sin(i * PI / 3)], .012, OR); for (let i = 0; i < 3; i++) ampoule(t, x + .05 * cos(i * 2.1), 3.25, 2.05 + .05 * sin(i * 2.1), .035); }
  for (const s of [-1, 1]) { t.boite("bois", s * 2.75 - .62, .4, V1 - .48, 1.24, .05, .36, CHENE, ""); for (const x of [-.5, .5]) t.boite("bois", s * 2.75 + x - .04, 0, V1 - .44, .08, .4, .28, SOMBRE, "bh"); }
}
