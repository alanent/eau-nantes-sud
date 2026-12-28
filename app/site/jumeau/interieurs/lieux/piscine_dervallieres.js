// Piscine des Dervallières, à Nantes : le nouveau bassin couvert de 25 m, d'après la photo publiée par la métropole pour la réouverture de 2026.
// Repère : origine à l'angle sud-ouest de la nouvelle halle ; x vers l'est, v vers le nord (la grande fenêtre est au sud, à v = 0), y depuis la plage.
// Mesuré (BD TOPO) : le contour de la halle, avec son côté courbe au nord-est, et sa hauteur. Le relevé laser date d'avant les travaux : il ne donne rien sur ce bâtiment.
// Tiré de la photo par le calcul (les plots, tous les 2,50 m, et les deux lignes de fanions donnent l'échelle) : place du bassin, fenêtre, portes, cloison de bois, treillis tous les 3,55 m, hauteurs. Précision : un demi-mètre.
// Vu : eau miroir bleu-vert, treillis blancs, tôle claire nervurée, bois clair, six plots blancs, lignes d'eau rouges et bleues, fanions bleus et blancs.
// Supposé : le côté ouest vitré (il figure ainsi sur l'image de synthèse du projet), la galerie derrière, le bout nord, la profondeur au petit bain, l'éclairage, l'altitude.
import * as THREE from "three";
import {LUM, Marche, matiere} from "../moteur.js";
import {hasard, jour, lieuDe, nappe, salle, teinte} from "./outils.js";

const HA = [0, 1, 0], BAS = [0, -1, 0], PI = Math.PI, BETON = 0xacbbbb, BLANC = 0xf1f4f3, BOIS = 0xe3c08c, SOMBRE = 0x23282b, INOX = 0xc9d0d3, PLAGE = 0xcfd5d3, MARINE = 0x1d2f7a, ROUGE = 0xb3202c, BLEU = 0x2f7fc0, ACIER = 0xdcebea;
// ------------------------------------------------ les mesures
const X0 = .35, X1 = 22.3, V0 = .3, V1 = 33.2, HT = 5.1, HB = 2.75, B = {x0: 3.9, x1: 18.9, v0: 3.2, v1: 28.2}, EAU = -.03;       // murs, tôle, haut du bois et des vitres, bassin, niveau de l'eau
const COURBE = [[X1, 25], [20.25, 27.8], [18.9, 30.4], [18.1, 32.5], [17.9, V1]];                                                    // le côté courbe, vu du dedans
const est = v => { if (v <= 25) return X1; for (let i = 0; i + 1 < COURBE.length; i++) { const [a, p] = COURBE[i], [b, q] = COURBE[i + 1]; if (v <= q + 1e-6) return a + (b - a) * (v - p) / (q - p); } return 17.9; };
const FERMES = Array.from({length: 9}, (_, i) => 3.5 + 3.55 * i), LIGNES = [1, 2, 3, 4, 5].map(i => B.x0 + 2.5 * i), PORTES = [[4.9, 6.7], [15.2, 16.4]], GAL = -3.1;

export default l => {
  const M = new Marche(), g = salle(X0, X1, V0, V1, 0, HT, {lueur: 1.75}), w = salle(GAL, X0, 1.2, 25, 0, 2.7), k = salle(X1, 25.6, 4.4, 7.2, 0, 2.6);
  jour(g, [14.3, 1.4, V0], [7.9, 0, 0], [0, 1.3, 0], [0, 0, 1], .9, 5, 2); jour(g, [3.85, 1.35, V0], [1.5, 0, 0], [0, 1.3, 0], [0, 0, 1], .6, 2, 1); jour(g, [X0, 1.4, 13], [0, 0, 10.5], [0, 1.3, 0], [1, 0, 0], .28, 5, 1);
  jour(w, [GAL + 1.5, 2.6, 13], [1, 0, 0], [0, 0, 11], [0, -1, 0], .5, 1, 5); for (const v of [4, 10, 16, 22]) w.lampes.push({p: [-1.4, 2.5, v], f: 1.6, veille: true}); k.lampes.push({p: [24.5, 2.3, 5.8], f: .45, veille: true});
  for (const v of [5.3, 12.4, 19.5, 26.6]) for (const x of [5, 11.4, 17.8]) g.lampes.push({p: [x, 4.2, v], f: 3.1, veille: true});

  // ------------------------------------------------ où l'on marche : la plage, tout autour du bassin
  const e = .28; M.forme([[[X0, V0], [X1, V0], ...COURBE, [X0, V1]], [[B.x0 - e + .3, B.v0 - e + .3], [B.x1 + e - .3, B.v0 - e + .3], [B.x1 + e - .3, B.v1 + e - .3], [B.x0 - e + .3, B.v1 + e - .3]]], 0);
  for (let i = 0; i < 6; i++) M.bloc(B.x0 + 1.25 + 2.5 * i, 2.75, .33, .32, 0, 0, .6); M.bloc(1.35, 1.5, .4, .3, 0, 0, .8); M.bloc(.75, 13, .25, 1.6, 0, 0, .5); M.bloc(21.9, 11.5, .25, 1.6, 0, 0, .5); M.bloc(21.8, 21.5, .42, .9, 0, 0, 1.5); for (const [x, v] of POTEAUX) M.bloc(x, v, .05, .05, 0, 0, 2);

  return lieuDe(l, {M, L: [g, w, k], top: 5.6, rayon: 30, vues: ["b"], sonde: () => [13, -1.4], boite: {x0: GAL, x1: 25.8, v0: 0, v1: V1 + .3},
    mots: [[B.x0, B.x1, B.v0, B.v1, -2, .4, "Le bassin de 25 mètres", "Six couloirs séparés par des lignes d'eau rouges et bleues. La ville annonce 1,80 mètre de profondeur au plus. La pente du fond est supposée."],
      [B.x0, B.x1, 2, 3.4, 0, .9, "Les plots de départ", "Six plots blancs, un par couloir. Leur écart de 2,50 mètres a servi à retrouver les dimensions de la salle sur la photo."],
      [6, X1, -.2, .6, 0, 2.9, "La grande fenêtre", "Elle longe presque tout le mur du sud et donne sur les arbres. L'eau calme en renvoie l'image."],
      [0, 6, -.2, .6, 0, 2.9, "Les portes vitrées", "Elles sont visibles sur la photo. Ce qu'il y a derrière n'est pas connu : on sort ici directement dehors."],
      [GAL - .1, X0 + .1, 0, 26, 0, 2.9, "Le côté vitré", "Supposé : il vient d'une image de synthèse du projet. La galerie et ses portes sont inventées pour fermer la vue."],
      [-4, 27, -1, 35, 3.3, 6, "La charpente", "Des poutres en treillis d'acier blanc portent une tôle nervurée. Il y en a une tous les 3,50 mètres environ."],
      [17, 23, 25, 34, 0, 4, "Le mur courbe", "Le contour du bâtiment s'arrondit de ce côté. L'habillage intérieur est supposé."],
      [-4, 27, -1, 35, -2, 6, "Piscine des Dervallières", "Le nouveau bassin couvert, en 2026. Intérieur simplifié d'après une seule photo. Vestiaires, accueil et bassins de plein air ne sont pas montrés."]],
    dessine(t, vitres) { miroir(t); const r = hasard(2026); t.piece = g; bassin(t); murs(t, r, vitres); plafond(t); plage(t, r); t.piece = w; galerie(t); t.piece = k; reserve(t); }});
};
const POTEAUX = [[2.9, 8.2], [19.9, 8.2], [2.9, 23.2], [19.7, 23.2]];

// ------------------------------------------------------------------ l'eau
const EAU_V = "varying vec3 vP; varying vec3 vC; void main() { vP = position; vC = (inverse(modelMatrix) * vec4(cameraPosition, 1.)).xyz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }";
const EAU_F = `varying vec3 vP; varying vec3 vC; uniform vec3 uCiel, uVeille, uMini; uniform vec4 uB;
float raie(float a, float l, float f) { return 1. - smoothstep(l, l + f, abs(a)); }
void main() {
  vec3 I = normalize(vP - vC); float c = max(-I.y, .001); vec2 q = vP.xz;
  vec3 n = normalize(vec3(.012 * sin(q.x * 3.1 + 1.7 * sin(q.y * 1.3)) + .006 * sin(q.y * 7.), 1., .012 * sin(q.y * 2.7 + 1.9 * sin(q.x * 1.1))));
  vec3 R = refract(I, n, .75); float t = 1.6 / -R.y;
  for (int i = 0; i < 2; i++) { float v = -(vP.z + R.z * t); t = mix(1.8, 1.25, smoothstep(uB.z + 4., uB.w - 3., v)) / -R.y; }
  float tx = ((R.x > 0. ? uB.y : uB.x) - vP.x) / R.x, tz = ((R.z > 0. ? -uB.z : -uB.w) - vP.z) / R.z, m = min(tx, tz); bool mur = m < t; t = min(t, m);
  vec3 p = vP + R * t; float f = .006 + .004 * t + .012 * length(vP - vC) * .12, fin = exp(-length(vP - vC) * .16);
  vec3 a = vec3(.42, .66, .67); float g1 = mur ? p.y : p.z, g2 = mur && tz < tx ? p.x : mur ? p.z : p.x;
  float j = max(raie(fract(g1 * 8.) - .5, .03, .06), raie(fract(g2 * 4.) - .5, .015, .03)); a *= 1. - .16 * j * fin;
  float k = (p.x - uB.x) / 2.5, axe = (fract(k) - .5) * 2.5, v = -p.z; float bande = raie(axe, .125, f) * step(uB.z + 2., v) * step(v, uB.w - 2.);
  bande = max(bande, raie(axe, .5, f) * max(raie(v - uB.z - 2., .125, f), raie(v - uB.w + 2., .125, f))); if (mur) bande = tz < tx ? raie(axe, .125, f) * step(p.y, -.3) : 0.;
  a = mix(a, vec3(.022, .10, .13), bande * (.25 + .75 * smoothstep(.05, .45, c))); if (mur) a *= .8;
  vec3 l = uCiel * .085 + uVeille * .075 + uMini, col = (a * exp(-t * vec3(.55, .10, .085)) + vec3(.0, .05, .06) * (1. - exp(-t * .5))) * l;
  float fr = clamp(.05 + .85 * pow(1. - c, 2.7), 0., .9); gl_FragColor = vec4(col, 1. - fr);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
/** L'eau calme : toute la salle est dessinée une seconde fois, retournée sous la surface, et la surface la laisse voir d'autant plus que le regard est rasant. */
function miroir(t) {
  const maille = t.maille.bind(t); t.maille = () => {
    const e = maille(), pose = o => { const q = new THREE.Mesh(o.geometry, o.material); q.scale.y = -1; q.position.y = 2 * EAU; q.raycast = () => {}; q.renderOrder = o.material.transparent ? -2 : 0; e.g.add(q); return q; };
    for (const o of e.l) { if (o.name === "bassin") { o.material = new THREE.ShaderMaterial({vertexShader: EAU_V, fragmentShader: EAU_F, uniforms: {uCiel: LUM.uCiel, uVeille: LUM.uVeille, uMini: LUM.uMini, uB: {value: new THREE.Vector4(B.x0, B.x1, B.v0, B.v1)}}, transparent: true, depthWrite: false}); o.castShadow = o.receiveShadow = false; o.renderOrder = -1; } else pose(o); }
    // les vitres arrivent après : on retourne aussi leur image, vue par un œil placé sous l'eau
    const add = e.g.add.bind(e.g); e.g.add = (...L) => { add(...L); for (const o of L) if (o.name === "vitre") { const q = pose(o), m = o.material; q.material = new THREE.ShaderMaterial({uniforms: m.uniforms, vertexShader: "varying vec3 vP; varying vec3 vN; varying float vE; void main() { vec4 p = modelMatrix * vec4(position, 1.); vP = (modelMatrix * vec4(position.x, -position.y, position.z, 1.)).xyz; vE = (modelMatrix * vec4(0., 0., 0., 1.)).y; vP.y = 2. * vE - p.y; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * p; }", fragmentShader: m.fragmentShader.replace("void main() {", "varying float vE; void main() { vec3 oeil = vec3(cameraPosition.x, 2. * vE - cameraPosition.y, cameraPosition.z);").replace(/vP - cameraPosition/, "vP - oeil").replace(/cameraPosition - uSonde/, "oeil - uSonde")}); } return e.g; };
    return e; };
}
/** Tube fin à trois pans. */
function fer(t, nom, A, C, e, c) {
  const f = [C[0] - A[0], C[1] - A[1], C[2] - A[2]], l = Math.hypot(...f); if (l < .01) return; const q = t.de(nom), o = q.n; for (let i = 0; i < 3; i++) f[i] /= l; let S = Math.abs(f[1]) > .9 ? [0, f[2], -f[1]] : [-f[2], 0, f[0]]; const n = Math.hypot(...S); S = S.map(k => k / n); const H = [S[1] * f[2] - S[2] * f[1], S[2] * f[0] - S[0] * f[2], S[0] * f[1] - S[1] * f[0]]; c = teinte(c);
  for (const P of [A, C]) for (let i = 0; i < 3; i++) { const g = i * 2.0944 + 1.5708, x = Math.cos(g), y = Math.sin(g), N = [0, 1, 2].map(j => S[j] * x + H[j] * y); t.som(q, P[0] + N[0] * e, P[1] + N[1] * e, P[2] + N[2] * e, ...N, i * .1, P === A ? 0 : l, c); }
  for (let i = 0; i < 3; i++) { const j = (i + 1) % 3; q.I.push(o + i, o + 3 + j, o + 3 + i, o + i, o + j, o + 3 + j); }
}
function bassin(t) {
  t.pan("bassin", [B.x0, EAU, B.v0], [B.x1 - B.x0, 0, 0], [0, 0, B.v1 - B.v0], HA, BLANC, 5);
  // la goulotte : une grille sombre tout autour, un liseré clair, des repères blancs
  const L = B.x1 - B.x0, W = B.v1 - B.v0, cote = (x, v, a, l) => { t.dans(x, 0, v, a); t.pan("carrelage", [0, EAU - .05, 0], [l, 0, 0], [0, .05 - EAU, 0], [0, 0, 1], 0x3d6f78, 3); t.pan("laque", [-.06, .004, -.06], [l + .12, 0, 0], [0, 0, .06], HA, 0xe8eeec, 3); t.pan("uni", [-.32, .006, -.32], [l + .64, 0, 0], [0, 0, .26], HA, 0x3b474b, 3); for (let s = -.25; s < l + .25; s += .12) t.pan("uni", [s, .009, -.31], [.035, 0, 0], [0, 0, .24], HA, 0x7d898c); for (let s = 1.25; s < l; s += 2.5) t.pan("laque", [s - .09, .011, -.27], [.18, 0, 0], [0, 0, .14], HA, BLANC); t.fin(); };
  cote(B.x0, B.v0, 0, L); cote(B.x1, B.v0, PI / 2, W); cote(B.x1, B.v1, PI, L); cote(B.x0, B.v1, -PI / 2, W);
  // lignes d'eau : des flotteurs en chapelet, rouges aux deux bouts, bleus au milieu
  for (const x of LIGNES) { const P = [], n = 220, q = t.de("laque"); let o = -1; for (let i = 0; i <= n; i++) { const v = B.v0 + .15 + (W - .3) * i / n, R = i % 2 ? .068 : .05, bout = Math.min(v - B.v0, B.v1 - v), c = teinte(bout < 5 ? ROUGE : BLEU), d = q.n; for (let j = 0; j <= 7; j++) { const a = j / 7 * 2 * PI, C = Math.cos(a), S = Math.sin(a); t.som(q, x + R * C, EAU + .012 + R * S, v, C, S, 0, j * .1, i, c); } if (o >= 0) for (let j = 0; j < 7; j++) q.I.push(o + j, o + j + 1, d + j + 1, o + j, d + j + 1, d + j); o = d; } for (const v of [B.v0, B.v1]) t.boite("metal", x - .04, -.03, v - .06, .08, .05, .12, INOX, "b"); }
}

// ------------------------------------------------------------------ les murs
/** Bardage de bois clair le long d'un segment, tourné vers la salle ; plinthe claire en bas. */
function bardage(t, A, C, y1 = HB, lattes = false, plinthe = .42) {
  const l = Math.hypot(C[0] - A[0], C[1] - A[1]); t.dans(A[0], 0, A[1], Math.atan2(C[1] - A[1], C[0] - A[0])); if (plinthe) { t.pan("enduit", [0, 0, .03], [l, 0, 0], [0, plinthe, 0], [0, 0, 1], 0xc3cbca, 2); t.pan("enduit", [0, plinthe, 0], [l, 0, 0], [0, 0, .03], HA, 0xc3cbca, 2); } if (lattes) t.pan("enduit", [0, plinthe, .01], [l, 0, 0], [0, y1 - plinthe, 0], [0, 0, 1], 0x7d5f3c, 1.5);
  if (lattes) for (let s = .02; s < l - .04; s += .115) t.boite("bois", s, plinthe, .01, .062, y1 - plinthe, .05, BOIS, "bfh"); else { const n = Math.max(1, Math.round(l / .15)), p = l / n, r = hasard(l * 1000 | 0); for (let i = 0; i < n; i++) { const k = .9 + .14 * r(); t.pan("uni", [i * p, plinthe, .012], [p - .008, 0, 0], [0, y1 - plinthe, 0], [0, 0, 1], teinte(BOIS).map(z => z * k), 1.3); t.pan("uni", [(i + 1) * p - .008, plinthe, .012], [.008, 0, 0], [0, y1 - plinthe, 0], [0, 0, 1], 0x8f7046, 1.3); } } t.fin();
}
function murs(t, r, vitres) {
  const haut = (A, C, y0 = HB) => { const l = Math.hypot(C[0] - A[0], C[1] - A[1]); t.dans(A[0], 0, A[1], Math.atan2(C[1] - A[1], C[0] - A[0])); t.pan("enduit", [0, y0, 0], [l, 0, 0], [0, HT - y0, 0], [0, 0, 1], BETON, 2); t.fin(); };
  // le sud : la grande fenêtre, le poteau blanc, les lattes, les portes vitrées
  haut([X0, V0], [X1, V0]); const F0 = 6.75, P0 = 2.35, P1 = 5.4; vitres.b = [[[F0, 0, V0 - .1], [X1 - F0, 0, 0], [0, HB, 0], [0, 0, 1]], [[P0, 0, V0 - .1], [P1 - P0, 0, 0], [0, HB - .08, 0], [0, 0, 1]]];
  for (const x of [F0, X1 - .06, ...[1, 2, 3, 4].map(i => F0 + (X1 - F0) * i / 4.88)]) t.boite("laque", x, 0, V0 - .1, .06, HB, .1, 0xdfe6e4, "bf"); t.boite("laque", F0, 0, V0 - .1, X1 - F0, .05, .12, 0xdfe6e4, "bf"); t.pan("laque", [F0, HB, V0 - .1], [X1 - F0, 0, 0], [0, 0, .1], BAS, 0xdfe6e4); t.boite("enduit", F0 - .42, 0, V0 - .1, .42, HB, .14, BLANC, "bf");
  bardage(t, [P1 + .06, V0], [F0 - .42, V0], HB, true, .3); bardage(t, [X0, V0], [P0 - .06, V0], HB, true, .3); for (const x of [P0 - .06, 3.4, P1]) t.boite("laque", x, 0, V0 - .1, .07, HB, .14, 0xe4e9e7, "bf"); t.boite("laque", P0, HB - .09, V0 - .1, P1 - P0, .09, .14, 0xe4e9e7, "f"); t.boite("laque", 3.47, 0, V0 - .1, P1 - 3.47, .07, .12, 0xe4e9e7, "bf"); for (const x of [4.1, 4.75]) t.boite("laque", x, .07, V0 - .08, .035, HB - .15, .05, 0xaeb8b8, "bf"); t.boite("metal", 3.24, .95, V0 + .06, .03, .36, .04, INOX, ""); t.boite("laque", P0 + .05, .02, V0 - .06, .05, HB - .12, .05, 0xaeb8b8, "bf"); t.boite("laque", 3.33, .02, V0 - .06, .05, HB - .12, .05, 0xaeb8b8, "bf");
  // l'est : bois clair, une réserve ouverte, des portes à fleur
  haut([X1, V0], [X1, 25]); const D = [[V0, 1.4], [2, PORTES[0][0]], [PORTES[0][1], PORTES[1][0]], [PORTES[1][1], 25]]; for (const [a, b] of D) bardage(t, [X1, a], [X1, b]); t.pan("laque", [X1 + .02, 0, 1.4], [0, 0, .6], [0, HB, 0], [-1, 0, 0], 0x6f7a7c); t.boite("metal", X1 - .03, 0, 1.68, .04, HB, .05, INOX, "bd");
  const [a, b] = PORTES[0]; t.boite("enduit", X1 - .04, 0, a, .3, HB, .42, 0x8d9797, "bd"); t.boite("laque", X1 - .02, 0, PORTES[1][0], .06, HB, PORTES[1][1] - PORTES[1][0], 0xd7bd92, "bd"); t.pan("uni", [X1 - .025, .02, PORTES[1][0] + .02], [0, 0, 1.16], [0, .1, 0], [-1, 0, 0], INOX); t.boite("metal", X1 - .07, 1, PORTES[1][0] + .12, .05, .16, .05, INOX, "d"); t.pan("laque", [X1 - .022, 2.1, 7.3], [0, 0, .25], [0, .3, 0], [-1, 0, 0], BLANC); void b;
  t.boite("enduit", X1 - .32, 0, 7.1, .3, .36, 2.6, 0xc9d1d0, "bd"); for (let i = 0; i < 5; i++) t.pan("uni", [X1 - .325, .1 + i * .035, 7.3], [0, 0, 1.5], [0, .016, 0], [-1, 0, 0], 0x6f7a7c);
  // le mur courbe et le bout nord (supposés)
  for (let i = 0; i + 1 < COURBE.length; i++) { haut(COURBE[i], COURBE[i + 1]); bardage(t, COURBE[i], COURBE[i + 1]); } haut([17.9, V1], [X0, V1]); for (const [p, q] of [[17.9, 9.1], [6.9, X0]]) bardage(t, [p, V1], [q, V1]); t.boite("laque", 6.9, 0, V1 - .05, 2.2, HB, .05, 0x8d9797, "bh"); for (const s of [6.98, 8.03]) { t.pan("laque", [s, .04, V1 - .055], [.99, 0, 0], [0, 2.3, 0], [0, 0, -1], 0xd9e0de); t.pan("veille", [s + .3, 1.1, V1 - .06], [.39, 0, 0], [0, .9, 0], [0, 0, -1], [.05, .07, .07]); t.boite("metal", s + (s < 7.5 ? .86 : .08), 1, V1 - .1, .05, .2, .04, INOX, "a"); } t.pan("veille", [7.7, 2.45, V1 - .056], [.6, 0, 0], [0, .2, 0], [0, 0, -1], [.02, .25, .09]);
  // l'horloge du bout nord, sans chiffres
  nappe(t, "laque", (s, k) => [12.8 + .42 * k * Math.cos(s * 2 * PI), 3.5 + .42 * k * Math.sin(s * 2 * PI), V1 - .03], 24, 1, BLANC, [0, 0, -1], true); for (let i = 0; i < 12; i++) { const g = i * PI / 6; t.barre("uni", [12.8 + .33 * Math.cos(g), 3.5 + .33 * Math.sin(g), V1 - .04], [12.8 + .39 * Math.cos(g), 3.5 + .39 * Math.sin(g), V1 - .04], .018, SOMBRE); } for (const [g, l, c] of [[.9, .3, ROUGE], [2.4, .24, SOMBRE], [4, .34, BLEU]]) t.barre("uni", [12.8, 3.5, V1 - .045], [12.8 + l * Math.cos(g), 3.5 + l * Math.sin(g), V1 - .045], .02, c);
  // l'ouest : de grandes vitres entre des poteaux blancs (supposé)
  haut([X0, V1], [X0, V0]); bardage(t, [X0, V1], [X0, 23.9]); bardage(t, [X0, 2.2], [X0, V0]); t.pan("laque", [X0 - .2, HB, 2.2], [.2, 0, 0], [0, 0, 21.7], BAS, 0xdfe6e4); const n = 5, p = 21.7 / n; for (let i = 0; i <= n; i++) t.boite("enduit", X0 - .2, 0, 2.2 + i * p - (i === n ? .3 : 0), .26, HB, .3, BLANC, "b"); for (let i = 0; i < n; i++) { const u = 2.5 + i * p, q = p - (i === n - 1 ? .6 : .3); nappe(t, "voile", (s, k) => [X0 - .1, .05 + (HB - .1) * k, u + q * s], 1, 1, 0xbfd2d0, [1, 0, 0], true); for (const [z, e] of [[0, .05], [q / 2 - .025, .05], [q - .05, .05]]) t.boite("laque", X0 - .13, 0, u + z, .06, HB, e, 0xdfe6e4, "b"); for (const y of [0, HB - .06]) t.boite("laque", X0 - .13, y, u, .06, .06, q, 0xdfe6e4, "b"); }
}

// ------------------------------------------------------------------ la tôle nervurée et les treillis
function plafond(t) {
  // fond de tôle, puis les nervures, dans le sens de la longueur
  const U = [...Array.from({length: 11}, (_, j) => V0 + (25 - V0) * j / 10), ...COURBE.slice(1).map(p => p[1])]; for (let j = 0; j + 1 < U.length; j++) { const a = U[j], b = U[j + 1]; nappe(t, "uni", (s, k) => { const v = a + (b - a) * k; return [X0 + (est(v) - X0) * s, HT, v]; }, 6, 1, 0x4a6a6d, BAS, true); }
  for (let x = X0 + .1; x < X1; x += .3) { let f = V1; if (x > 17.9) { f = 25; while (f < V1 && est(f + .2) > x + .3) f += .2; } const n = Math.max(1, Math.round((f - V0) / 4)); for (let i = 0; i < n; i++) { const a = V0 + (f - V0) * i / n, l = (f - V0) / n; t.pan("laque", [x, HT - .075, a], [.15, 0, 0], [0, 0, l], BAS, 0xcddfde); for (const [z, s] of [[x, -1], [x + .15, 1]]) t.pan("laque", [z, HT - .075, a], [0, 0, l], [0, .075, 0], [s, 0, 0], 0x9bb2b2); } }
  // treillis : membrures carrées, diagonales tous les 1,55 m
  for (const v of FERMES) { const x1 = est(v) - .02, h = HT - .16, b = 3.5, p = 3.1; if (v > V1 - .5) continue; t.barre("laque", [X0, h, v], [x1, h, v], .13, ACIER); t.barre("laque", [X0, b, v], [x1, b, v], .12, ACIER); for (const x of [X0, x1 - .02]) for (const y of [b - .16, h - .2]) t.boite("laque", x, y, v - .16, .03, .34, .32, 0xf0f6f5, ""); for (let x = X1 + .05; x > X0 + .3; x -= p) for (const s of [-1, 1]) { let A = [x, b, v], C = [x + s * p / 2, h, v]; const lim = X => { const k = (X - A[0]) / (C[0] - A[0]); C = [X, b + (h - b) * k, v]; }; if (A[0] > x1) { if (C[0] > x1) continue; const k = (x1 - A[0]) / (C[0] - A[0]); A = [x1, b + (h - b) * k, v]; } else if (C[0] > x1) lim(x1); if (C[0] < X0) lim(X0); if (Math.abs(C[0] - A[0]) > 1) t.barre("laque", A, C, .07, ACIER); } }
  // quelques barres de contreventement sous la tôle
  for (const [x, y, z, w] of [[X0, 3.5, 7.8, 7.05], [7.8, 7.05, X0, 10.6], [X1, 3.5, 14.9, 7.05], [14.9, 7.05, X1, 10.6], [X0, 17.7, 7.8, 21.25], [X1, 17.7, 14.9, 21.25]]) t.tube("laque", [[x, HT - .2, y], [z, HT - .2, w]], .055, 0xc3d2d1, 7);
  // luminaires en ligne sur les membrures (supposés)
  for (const v of [5.3, 12.4, 19.5, 26.6]) for (const x of [5, 11.4, 17.8]) { t.boite("laque", x - .75, 4.52, v - .07, 1.5, .07, .14, 0xd9dfde, "h"); t.pan("veille", [x - .72, 4.517, v - .05], [1.44, 0, 0], [0, 0, .1], BAS, [.95, 1, 1]); for (const s of [-.6, .6]) fer(t, "metal", [x + s, 4.58, v], [x + s, HT - .05, v], .008, INOX); }
}

// ------------------------------------------------------------------ la plage et ses objets
function plage(t, r) {
  for (const [a, b, c, d] of [[X0 - .2, B.x0, V0 - .1, V1], [B.x1, X1, V0 - .1, 25], [B.x0, B.x1, V0 - .1, B.v0], [B.x0, 17.9, B.v1, V1]]) t.pan("carrelage", [a, 0, c], [b - a, 0, 0], [0, 0, d - c], HA, PLAGE, 2); nappe(t, "carrelage", (s, k) => { const v = 25 + (V1 - 25) * k, a = v < B.v1 ? B.x1 : 17.9; return [a + (est(v) - a) * s, 0, v]; }, 2, 24, PLAGE, HA, true); t.pan("carrelage", [17.9, 0, B.v1], [1, 0, 0], [0, 0, .6], HA, PLAGE);
  // six plots blancs
  for (let i = 0; i < 6; i++) { t.dans(B.x0 + 1.25 + 2.5 * i, 0, 2.75); t.boite("laque", -.3, 0, -.3, .6, .5, .5, BLANC, "b"); t.boite("laque", -.34, .5, -.34, .68, .09, .66, 0xe3e9e8, ""); t.pan("uni", [-.3, .594, -.28], [.6, 0, 0], [0, 0, .54], HA, 0x9fb0b2); for (const y of [.2, .36]) t.pan("uni", [-.29, y, .205], [.58, 0, 0], [0, .008, 0], [0, 0, 1], 0x8f9b9c); t.pan("uni", [-.18, .1, .205], [.36, 0, 0], [0, .03, 0], [0, 0, 1], SOMBRE); for (const s of [-1, 1]) t.barre("metal", [s * .22, .42, .24], [s * .22, .42, .34], .03, INOX); t.barre("metal", [-.24, .42, .34], [.24, .42, .34], .03, INOX); t.fin(); }
  // échelles d'inox
  for (const [x, v, s] of [[B.x1, 4.3, 1], [B.x0, 4.3, -1], [B.x1, 26.8, 1], [B.x0, 26.8, -1]]) for (const z of [-.27, .27]) t.tube("metal", [[x + s * .55, 0, v + z], [x + s * .55, .62, v + z], [x + s * .46, .8, v + z], [x + s * .3, .86, v + z], [x + s * .08, .8, v + z], [x - s * .04, .6, v + z], [x - s * .05, EAU, v + z]], .021, INOX, 7);
  // fanions bleus et blancs, à cinq mètres de chaque bout
  for (let i = 0; i < 2; i++) { const [[x0, v], [x1]] = [POTEAUX[2 * i], POTEAUX[2 * i + 1]], y = s => 2.0 - .1 * 4 * s * (1 - s), n = Math.round((x1 - x0) / .425); for (const x of [x0, x1]) { t.cylindre("metal", x, 0, v, .025, 2.02, INOX, 8); t.cylindre("metal", x, 0, v, .11, .02, INOX, 12); } for (let j = 0; j < n; j++) { const a = j / n, b = (j + 1) / n, X = x0 + (x1 - x0) * (a + b) / 2, Y = y((a + b) / 2); fer(t, "tissu", [x0 + (x1 - x0) * a, y(a), v], [x0 + (x1 - x0) * b, y(b), v], .006, BLANC); const q = t.de("feuille"), o = q.n, c = teinte(j % 2 ? MARINE : 0xe9eef0), d = .03 * (r() - .5); for (const [dx, dy, dv] of [[-.11, 0, 0], [.11, 0, 0], [0, -.31, d]]) t.som(q, X + dx, Y + dy, v + dv, 0, .2, .98, dx, dy, c); q.I.push(o, o + 1, o + 2); } }
  // table et chaise près des portes, bancs, chariot de planches
  t.boite("laque", .95, .72, 1.25, .8, .04, .5, 0x4a5457, ""); for (const [x, v] of [[.98, 1.28], [1.68, 1.28], [.98, 1.7], [1.68, 1.7]]) t.boite("metal", x, 0, v, .035, .72, .035, 0x5f6a6d, "bh"); t.boite("laque", 1.15, .76, 1.42, .3, .02, .22, BLANC, "b"); t.boite("tissu", 1.15, .44, 1.95, .42, .05, .42, 0x39434a, ""); t.boite("tissu", 1.15, .55, 2.34, .42, .36, .04, 0x39434a, ""); for (const [x, v] of [[1.17, 1.97], [1.52, 1.97], [1.17, 2.32], [1.52, 2.32]]) t.boite("metal", x, 0, v, .03, .44, .03, INOX, "bh");
  for (const [x, v] of [[.52, 11.4], [21.68, 9.9]]) { for (let i = 0; i < 3; i++) t.boite("bois", x + i * .15, .42, v, .13, .045, 3.2, BOIS, ""); for (const e of [.3, 1.55, 2.8]) t.boite("metal", x + .03, 0, v + e, .37, .42, .05, INOX, "bh"); }
  t.dans(21.8, 0, 21.5); for (const x of [-.38, .34]) for (const v of [-.8, .76]) t.boite("metal", x, .08, v, .04, 1.3, .04, INOX, "b"); for (const y of [.15, .6, 1.05]) { t.boite("metal", -.38, y, -.8, .76, .025, 1.6, INOX, ""); for (let i = 0; i < 14; i++) t.boite("laque", -.28 + .06 * r(), y + .025, -.72 + i * .102, .5, .3, .035, [BLEU, ROUGE, 0xe6c22f, BLEU, 0x3aa39a, 0xe6e9ea][(r() * 6) | 0], "b"); } for (const x of [-.36, .36]) for (const v of [-.78, .78]) t.cylindre("uni", x, 0, v, .05, .09, SOMBRE, 8); t.fin();
}

// ------------------------------------------------------------------ derrière : la galerie supposée, la réserve sombre
function galerie(t) {
  const x0 = GAL, x1 = X0 - .2, v0 = 1.2, v1 = 25, H = HB; t.pan("carrelage", [x0, 0, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], HA, 0xbfc7c5, 2.5); t.pan("enduit", [x0, H, v0], [x1 - x0, 0, 0], [0, 0, v1 - v0], BAS, 0xe4e8e6, 2.5); for (const [v, n] of [[v0, 1], [v1, -1]]) t.pan("enduit", [x0, 0, v], [x1 - x0, 0, 0], [0, H, 0], [0, 0, n], 0xd6dcda, 2); bardage(t, [x0, v1], [x0, v0], H, false, .1);
  for (let i = 0; i < 6; i++) { const v = 3 + i * 3.8; t.boite("laque", x0, 0, v, .06, 2.1, 1, 0xdfe5e3, "bg"); t.boite("metal", x0 + .06, 1, v + .1, .04, .05, .14, INOX, "g"); } for (const v of [4, 10, 16, 22]) { t.pan("veille", [-2.1, H - .01, v - 1], [.12, 0, 0], [0, 0, 2], BAS, [.7, .75, .73]); } for (const v of [6, 14, 20]) { t.boite("bois", x0 + .75, .42, v, .4, .05, 1.8, BOIS, ""); for (const e of [.2, 1.5]) t.boite("metal", x0 + .78, 0, v + e, .34, .42, .05, INOX, "bh"); }
}
function reserve(t) {
  const [a, b] = PORTES[0], x = X1 + .02, D = 25.4, v0 = 4.5, v1 = 7.1, C = 0x4a4f52; t.pan("carrelage", [x - .1, 0, v0], [D - x + .1, 0, 0], [0, 0, v1 - v0], HA, 0x7a8485, 1.5); t.pan("enduit", [x, HB, v0], [D - x, 0, 0], [0, 0, v1 - v0], BAS, C, 1.5); t.pan("enduit", [D, 0, v0], [0, 0, v1 - v0], [0, HB, 0], [-1, 0, 0], C, 1.5); for (const [v, n] of [[v0, 1], [v1, -1]]) t.pan("enduit", [x, 0, v], [D - x, 0, 0], [0, HB, 0], [0, 0, n], C, 1.5); for (const [p, q] of [[v0, a], [b, v1]]) t.pan("enduit", [x, 0, p], [0, 0, q - p], [0, HB, 0], [1, 0, 0], C);
  t.tube("laque", Array.from({length: 40}, (_, i) => { const g = i / 39 * 6 * PI, R = .32 - .004 * i; return [23.4 + R * Math.cos(g), .05 + i * .004, 5.8 + R * Math.sin(g)]; }), .03, 0xd9b21f, 5); for (const y of [.5, 1.1, 1.7]) { t.boite("metal", 24.8, y, 4.7, .55, .03, 2.2, 0x8d9799, ""); for (let i = 0; i < 5; i++) t.boite("laque", 24.9, y + .03, 4.8 + i * .42, .35, .2 + .05 * (i % 3), .3, [BLEU, 0x5f6a6d, ROUGE, 0xd9dfde, 0x3aa39a][(i + (y * 10 | 0)) % 5], "b"); }
}
