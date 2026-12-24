// Chantier « rue » : le mobilier de rue d'OpenStreetMap que le reste de la maquette ne dessine pas (couches/ajouts/rue.json, écrit par app/scripts/ajouts/rue.py).
// Un modèle type, sobre, par genre : panneaux d'affichage, bornes d'incendie, horloges, horodateurs, armoires, panneaux d'information, portails, barrières…
// La place vient d'OpenStreetMap, l'altitude du LiDAR ; les formes et les tailles sont supposées, sauf ce que la fiche dit relevé. Ni lettrage, ni marque, ni affiche.
// Chaque objet : [x, y, altitude, cap en degrés, sens, …] ; les zéros de fin sont ôtés du fichier. Les champs de chaque genre sont décrits dans rue.py.
let TH = null, TXT = [];
// Des formes plus légères que les boîtes et cylindres de formes.js : la matière de la page se voit des deux côtés, une plaque est donc un seul rectangle, et un pied n'a pas de dessous.
function geo(P) { const g = new TH.BufferGeometry(), n = new Float32Array(P.length);
  for (let i = 0; i < P.length; i += 9) { const ax = P[i + 3] - P[i], ay = P[i + 4] - P[i + 1], az = P[i + 5] - P[i + 2], bx = P[i + 6] - P[i], by = P[i + 7] - P[i + 1], bz = P[i + 8] - P[i + 2]; let x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx; const l = Math.hypot(x, y, z) || 1; x /= l; y /= l; z /= l; for (let k = 0; k < 9; k += 3) { n[i + k] = x; n[i + k + 1] = y; n[i + k + 2] = z; } }
  g.setAttribute("position", new TH.BufferAttribute(new Float32Array(P), 3)); g.setAttribute("normal", new TH.BufferAttribute(n, 3)); return g; }
const q4 = (P, a, b, c, d) => P.push(...a, ...b, ...c, ...a, ...c, ...d);
/** Une plaque debout, face vers l'avant : large de w (de gauche à droite), haute de h. */
const pan = (w, h) => geo([0, -h / 2, w / 2, 0, -h / 2, -w / 2, 0, h / 2, -w / 2, 0, -h / 2, w / 2, 0, h / 2, -w / 2, 0, h / 2, w / 2]);
/** Une plaque à plat : longue de l (vers l'avant), large de p. */
const plat = (l, p) => geo([-l / 2, 0, -p / 2, -l / 2, 0, p / 2, l / 2, 0, p / 2, -l / 2, 0, -p / 2, l / 2, 0, p / 2, l / 2, 0, -p / 2]);
function boite(l, h, p, haut) { const x = l / 2, y = h / 2, z = p / 2, P = []; q4(P, [x, -y, z], [x, -y, -z], [x, y, -z], [x, y, z]); q4(P, [-x, -y, -z], [-x, -y, z], [-x, y, z], [-x, y, -z]); q4(P, [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]); q4(P, [x, -y, -z], [-x, -y, -z], [-x, y, -z], [x, y, -z]); if (haut) q4(P, [-x, y, z], [x, y, z], [x, y, -z], [-x, y, -z]); return geo(P); }
/** Une boîte sans dessous (l vers l'avant, h en hauteur, p en largeur), et la même sans dessus non plus. */
const caisse = (l, h, p) => boite(l, h, p, true), tube = (l, h, p) => boite(l, h, p, false);
/** Le chant d'un panneau épais de e, haut de h, large de w : ses quatre bords, sans les deux faces (qu'on pose à part, d'une autre teinte, sans rien superposer). */
function chant(e, h, w) { const x = e / 2, y = h / 2, z = w / 2, P = []; q4(P, [-x, y, z], [x, y, z], [x, y, -z], [-x, y, -z]); q4(P, [-x, -y, -z], [x, -y, -z], [x, -y, z], [-x, -y, z]); q4(P, [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]); q4(P, [x, -y, -z], [-x, -y, -z], [-x, y, -z], [x, y, -z]); return geo(P); }
/** Un fût à n pans, de rayon r en bas et r2 en haut (0 : une pointe), avec ou sans dessus, jamais de dessous. */
function fut(r, h, n, r2 = r, haut = true) { const P = [], b = [], t = []; for (let i = 0; i < n; i++) { const a = 2 * Math.PI * (i + .5) / n, c = Math.cos(a), s = Math.sin(a); b.push([r * c, -h / 2, r * s]); t.push([r2 * c, h / 2, r2 * s]); }
  for (let i = 0; i < n; i++) { const j = (i + 1) % n; if (r2 > 0) q4(P, b[j], b[i], t[i], t[j]); else P.push(...b[j], ...b[i], 0, h / 2, 0); } if (haut && r2 > 0) for (let i = 1; i < n - 1; i++) P.push(...t[0], ...t[i + 1], ...t[i]); return geo(P); }
/** Un disque debout à n pans, face vers l'avant. */
function disque(r, n) { const P = [], p = i => [0, r * Math.cos(2 * Math.PI * i / n), r * Math.sin(2 * Math.PI * i / n)]; for (let i = 1; i < n - 1; i++) P.push(...p(0), ...p(i), ...p(i + 1)); return geo(P); }

const CADRE = [.05, .055, .06], AFFICHE = [.52, .52, .49], ECRAN = [.015, .02, .03], ROUGE = [.42, .03, .02], FONTE = [.26, .27, .28], BLANC = [.72, .72, .69], ALU = [.45, .46, .47], GRIS = [.2, .21, .22], SOMBRE = [.09, .10, .11],
  VERT = [.04, .17, .07], SECOURS = [.02, .28, .09], ORANGE = [.62, .2, .02], BETON = [.42, .41, .38], CREME = [.55, .52, .42], PORTAIL = [.06, .08, .07], JAUNE = [.6, .47, .04],
  TEINTES = [null, [.14, .08, .04], [.05, .16, .07], [.7, .7, .68], [.05, .12, .32], [.3, .31, .32], [.3, .31, .32], [.03, .09, .04], [.5, .45, .33], [.04, .04, .04], [.42, .03, .02], [.6, .47, .04], [.5, .51, .52]],
  ARMOIRE = [[.35, 1.1, .8, [.36, .37, .35]], [.4, 1.5, 1.5, [.36, .38, .35]], [.35, 1.2, 1., [.44, .42, .34]], [.4, .75, .55, [.3, .31, .33]], [.3, 1.2, .7, [.3, .32, .3]], [.35, 1., .7, [.44, .42, .34]], [.4, 1.3, .8, [.3, .31, .32]], [.4, 1.2, .8, [.3, .33, .36]]];      // profondeur, hauteur, largeur, teinte, par usage

export function dessine(T, d, F) {
  TH = F.THREE; TXT = d.t || []; const {B, PIERRE, BOIS, ACIER, GRANIT, NOIR} = F, PI = Math.PI, P = (g, c, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => T.pose(g, c, x, y, z, rx, ry, rz);
  const D = {
    panneau(q) { const v = q[5] || 0, w = q[6] || 3.2, h = q[7] || 2.4, top = q[8] || h + 2.4, ty = v & 3, bas = top - h, yc = bas + h / 2, face = v & 4 ? ECRAN : AFFICHE;
      if (ty === 2) { P(chant(.1, h, w), CADRE, .05, yc); P(pan(w, h), face, .1, yc); return; }
      const e = ty === 1 ? .16 : .22; P(ty === 1 ? tube(.1, bas, Math.min(.45, w * .4)) : tube(.24, bas, .24), CADRE, 0, bas / 2);
      P(chant(e, h, w), CADRE, 0, yc); P(pan(w, h), face, e / 2, yc); P(pan(w, h), v & 8 ? face : CADRE, -e / 2, yc); },
    borne(q) { const ty = q[5] || 0, c = q[6] ? FONTE : ROUGE;
      if (ty === 3) { P(B(.14, .3, .3), c, .07, .6); return; } if (ty === 1) { P(fut(.05, .9, 5), c, 0, .45); return; }
      P(fut(.1, .72, 5, .08), c, 0, .36); P(pan(.38, .1), c, 0, .45); P(plat(.1, .38), c, 0, .45); },      // le fût, et ses deux prises en croix
    bouche() { P(plat(.45, .36), [.2, .05, .04], 0, .03); },
    horloge(q) { const v = q[5] || 0, d = q[6] || .6, hc = q[7] || 3.5, ty = v & 7, r = d / 2;
      const cadran = x => { P(disque(r, 8), BLANC, x, hc); const s = Math.sign(x) * .02; P(pan(.06 * d, .38 * d), NOIR, x + s, hc + .19 * d); P(pan(.07 * d, .26 * d), NOIR, x + s, hc + .13 * d * Math.cos(2), .13 * d * Math.sin(2), 2); };
      if (ty === 0) { P(fut(r, .1, 8, r, false), CADRE, .05, hc, 0, 0, 0, PI / 2); cadran(.1); }
      else if (ty === 1) { P(B(.04, d, d), CREME, .02, hc); P(fut(.012, .4 * d, 3, .012, false), NOIR, .04 + .156 * d, hc + .126 * d, 0, 0, 0, .9 - PI); }
      else if (ty === 2) { P(chant(.12, .32, .8), CADRE, .06, hc); P(pan(.8, .32), ECRAN, .12, hc); }
      else if (ty === 3) { P(tube(.1, hc - r, .1), CADRE, 0, (hc - r) / 2); P(fut(r, .16, 8, r, false), CADRE, 0, hc, 0, 0, 0, PI / 2); cadran(.08); if (v & 8) cadran(-.08); else P(disque(r, 8), CADRE, -.08, hc); }
      else { P(tube(.1, hc - .17, .1), CADRE, 0, (hc - .17) / 2); P(chant(.16, .34, .8), CADRE, 0, hc); P(pan(.8, .34), ECRAN, .08, hc); P(pan(.8, .34), v & 8 ? ECRAN : CADRE, -.08, hc); } },
    recharge() { P(caisse(.24, 1.45, .4), ALU, 0, .725); P(pan(.3, .26), ECRAN, .14, 1.15); P(pan(.3, .08), SECOURS, .14, .9); },
    appel() { P(caisse(.22, 1.6, .3), ORANGE, 0, .8); P(pan(.22, .3), GRIS, .13, 1.25); },
    horodateur() { P(caisse(.26, 1.5, .3), SOMBRE, 0, .75); P(pan(.2, .24), [.3, .33, .35], .15, 1.2); P(plat(.3, .3), [.02, .03, .08], 0, 1.56, 0, 0, 0, -.35); },      // le coffre, l'écran, le capteur solaire
    sacs() { P(fut(.03, 1., 3, .03, false), ACIER, 0, .5); P(caisse(.12, .4, .26), VERT, 0, 1.2); },
    billets() { P(caisse(.5, 1.85, .85), ALU, 0, .925); P(pan(.6, .5), ECRAN, .27, 1.3); P(plat(.3, .85), GRIS, .4, 1.86); },
    automate(q) { const k = q[5] || 0;
      if (k === 2) { P(B(.16, .55, .4), BLANC, .08, 1.3); return; }
      const [l, h, p] = k === 1 ? [1.4, 2.3, 2.2] : [.8, 1.85, .95]; P(caisse(l, h, p), GRIS, 0, h / 2); P(pan(p * .8, h * .6), ECRAN, l / 2 + .02, h * .58); },
    livres(q) { const k = q[5] || 0;
      if (k === 1) { P(caisse(.9, 2.25, .9), [.12, .16, .2], 0, 1.125); for (const a of [0, PI / 2, -PI / 2]) P(pan(.7, 1.5), ECRAN, .47 * Math.cos(a), 1.25, -.47 * Math.sin(a), 0, a); return; }
      const [l, h, p] = k === 2 ? [.4, .9, .8] : [.32, .75, .6]; P(tube(.1, .85, .1), BOIS, 0, .425); P(B(l, h, p), BOIS, 0, .85 + h / 2); if (k === 0) P(pan(p - .1, h - .12), [.1, .12, .13], l / 2 + .02, .85 + h / 2);
      for (const s of [-1, 1]) P(plat(l * .75, p + .12), [.2, .13, .07], s * l * .3, .9 + h + l * .13, 0, 0, 0, -s * .45); },      // le petit toit à deux pentes
    colis(q) { const w = q[5] || 2.4; P(caisse(.6, 1.95, w), ALU, 0, .975); P(plat(.9, w + .1), GRIS, .12, 2.); P(pan(w - .1, 1.75), [.33, .34, .35], .32, 1.); P(pan(.3, .3), ECRAN, .34, 1.25); },      // q[5] : largeur ramenée à l'écart avec la consigne voisine, pour que deux consignes côte à côte ne se chevauchent pas
    reparation(q) { const o = q[5] || 0; P(caisse(.14, 1.35, .2), [.05, .14, .3], 0, .675); for (const s of [-1, 1]) P(fut(.02, .4, 3, .02, false), ACIER, .25, 1.3, s * .07, 0, 0, PI / 2); if (o & 1) P(fut(.035, .6, 4), ACIER, 0, .3, .25); },
    motos(q) { const L = q[5] || 3, n = Math.max(1, Math.ceil(L / 3)); for (let i = 0; i <= n; i++) P(fut(.03, .72, 3, .03, false), ACIER, 0, .06, -L / 2 + i * L / n); P(tube(.06, L, .06), ACIER, 0, .42, 0, PI / 2); },      // un pied tous les 3 m au plus : une barre de 20 m ne tient pas sur deux pieds
    taxi() { P(tube(.08, 2.36, .08), CADRE, 0, 1.18); P(B(.14, .28, .6), [.7, .66, .4], 0, 2.5); },
    barbecue(q) { P(caisse(.6, .85, .9), q[5] === 3 ? ACIER : BETON, 0, .425); P(plat(.5, .8), NOIR, 0, .86); },
    transat(q) { const c = q[5] === 2 ? ALU : BOIS; P(caisse(1.1, .32, .62), c, .45, .16); P(B(.07, .75, .62), c, -.33, .6, 0, 0, 0, .65); },      // l'assise, et le dossier penché en arrière
    armoire(q) { const u = q[5] || 0, [l, h, p, c0] = ARMOIRE[u] || ARMOIRE[0], c = TEINTES[q[6] || 0] || c0, y0 = u === 3 ? .55 : 0;
      if (y0) P(tube(.12, y0, .12), c, 0, y0 / 2); P(caisse(l, h, p), c, 0, y0 + h / 2); P(plat(l + .06, p + .06), [c[0] * .6, c[1] * .6, c[2] * .6], 0, y0 + h + .004); if (p >= .8) P(pan(.03, h * .86), [c[0] * .45, c[1] * .45, c[2] * .45], l / 2 + .02, y0 + h / 2); },
    info(q) { const f = q[5] || 0, ty = f & 3, [pw, ph] = f & 4 ? [.6, .85] : [.9, .6];
      if (ty === 2) { P(B(.03, ph, pw), CREME, .015, 1.5); return; }
      if (ty === 1) { P(tube(.1, .88, .3), GRIS, 0, .44); P(B(ph, .04, pw), CREME, 0, .95, 0, 0, 0, -.6); return; }      // le pupitre : une table penchée vers le lecteur
      for (const s of [-1, 1]) P(fut(.03, 1.75, 3, .03, false), GRIS, 0, .875, s * (pw / 2 + .04)); P(B(.04, ph, pw), CREME, 0, 1.75 - ph / 2); },
    plan(q) { if ((q[5] || 0) & 2) { P(B(.04, 1., 1.2), CREME, .02, 1.5); return; }
      for (const s of [-1, 1]) P(fut(.04, 2.2, 3, .04, false), GRIS, 0, 1.1, s * .62); P(chant(.06, 1.5, 1.16), GRIS, 0, 1.4); for (const s of [-1, 1]) P(pan(1.16, 1.5), CREME, s * .03, 1.4); },
    fleche() { P(fut(.04, 2.5, 4), GRIS, 0, 1.25); P(pan(.55, .14), CREME, 0, 2.3, .3); P(pan(.55, .14), CREME, .3 * Math.sin(1.9), 2.1, .3 * Math.cos(1.9), 0, 1.9); },
    bornei(q) { if (q[5]) { P(caisse(.18, 1.25, .6), PIERRE, 0, .625); return; } P(caisse(.3, 1.5, .5), GRIS, 0, .75); P(pan(.4, .5), ECRAN, .17, 1.15); },
    defib(q) { if (q[5]) { P(caisse(.25, 1.75, .38), SECOURS, 0, .875); P(pan(.28, .3), BLANC, .145, 1.35); return; } P(B(.15, .42, .38), SECOURS, .075, 1.4); P(pan(.26, .28), BLANC, .17, 1.4); },
    toilettes(q) { const ty = q[5] || 0;
      if (ty === 3) { const a = q[6] || 3, b = q[7] || 2; P(caisse(a, 2.6, b), BETON, 0, 1.3); P(plat(a + .3, b + .3), GRIS, 0, 2.62); return; }
      if (ty === 2) { P(caisse(.9, 1.7, .9), FONTE, 0, .85); return; }
      const [l, h, p, c] = ty === 1 ? [1.4, 2.3, 1.4, BOIS] : [1.7, 2.4, 1.9, [.3, .32, .33]]; P(caisse(l, h, p), c, 0, h / 2); P(plat(l + .2, p + .2), SOMBRE, 0, h + .02); P(pan(.9, 2.), ty === 1 ? [.2, .13, .07] : ALU, l / 2 + .02, 1.); },
    // Une grille à barreaux, pas un panneau plein : on ne sait ni si le vantail est plein, ni s'il est ouvert, et un mur plein en travers d'une allée serait faux plus souvent qu'une grille.
    // Poteaux et barreaux descendent de 20 à 30 cm sous le sol : rien ne flotte sur un sol en pente.
    portail(q) { const w = q[5] || 3, h = q[8] || 1.5, n = Math.max(2, Math.min(w < 5 ? 8 : 20, Math.round(w / (w < 5 ? .3 : .6)))), H = h + .2;
      for (const s of [-1, 1]) P(fut(.07, h + .5, 3, .07, false), SOMBRE, 0, (h + .5) / 2 - .3, s * (w / 2 + .05));
      P(pan(w, .07), PORTAIL, 0, h - .04); P(pan(w, .07), PORTAIL, 0, .12); for (let i = 1; i < n; i++) P(pan(.045, H), PORTAIL, 0, H / 2 - .2, -w / 2 + i * w / n); },
    levante(q) { const L = q[5] || 3.5; P(caisse(.32, 1.35, .32), ORANGE, 0, .375, -L / 2 - .16); P(tube(.05, L, .09), BLANC, 0, .95, 0, PI / 2); P(fut(.035, 1.2, 3, .035, false), GRIS, 0, .3, L / 2 - .1); },
    pivotante(q) { const L = q[5] || 3.5; P(caisse(.12, 1.35, .12), ALU, 0, .375, -L / 2); P(tube(.06, L, .06), ALU, 0, .9, 0, PI / 2); P(fut(.035, 1.2, 3, .035, false), ALU, 0, .3, L / 2 - .1); },
    chicane(q) { const n = q[5] || 2; for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * 1.4, z = n === 1 ? 0 : (i % 2 ? .5 : -.5); for (const s of [-1, 1]) P(fut(.03, 1.3, 3, .03, false), ALU, x, .35, z + s * .65); P(tube(.06, 1.3, .06), ALU, x, 1., z, PI / 2); } },
    bloc(q) { if (q[5] === 2) P(caisse(.6, .55, 1.5), BETON, 0, .275); else P(caisse(.6, .45, .5), q[5] ? GRANIT : [.35, .35, .34], 0, .225); },
    chaine(q) { const L = q[5] || 3, a = Math.atan2(.2, L / 2), l = Math.hypot(.2, L / 2); for (const s of [-1, 1]) { P(fut(.05, 1.1, 4), GRIS, 0, .25, s * L / 2); P(pan(l, .05), CADRE, 0, .62, s * L / 4, -s * a); } },
    portique(q) { const w = q[5] || 4, h = q[7] || 2.2; for (const s of [-1, 1]) P(tube(.14, h + 1.25, .14), GRIS, 0, (h - .75) / 2, s * w / 2); P(B(.14, .2, w + .14), JAUNE, 0, h + .1); },
  };
  for (const g in d.g) { const f = D[g]; if (!f) continue; for (const q of d.g[g]) { T.debut({g, q}, q[0], q[2], -q[1], (q[3] || 0) * PI / 180); f(q); T.fin(); } }
}

const SENS = ["non connu : l'objet est posé sans être tourné", "d'après OpenStreetMap", "d'après le mur le plus proche sur la carte", "supposé, d'après la rue ou le chemin le plus proche (BD TOPO de l'IGN)", "d'après un mur ou une clôture d'OpenStreetMap", "d'après son tracé dans OpenStreetMap", "d'après le LiDAR HD de l'IGN, qui voit d'en haut la tranche du panneau (le côté de l'affiche reste supposé)"],
  LARGE = ["supposée", "d'après OpenStreetMap", "d'après la largeur de la chaussée (BD TOPO de l'IGN)", "d'après son tracé dans OpenStreetMap"],
  SANS_MUR = "D'après OpenStreetMap, cet objet est fixé à un mur ou à un abri qui n'est pas sur la carte : il est dessiné sur pied, à sa place.",
  NOTE = "Place : OpenStreetMap (© les contributeurs, ODbL). Altitude du sol : LiDAR HD de l'IGN. La forme et les dimensions sont un modèle type : elles sont supposées, sauf ce que la fiche dit relevé ou mesuré.",
  VEND = ["préservatifs", "confiseries", "café", "boissons", "nourriture", "pain", "pizzas", "protections périodiques", "seringues stériles", "boissons chaudes", "jouets", "cartes", "cosmétiques", "fleurs", "lait", "œufs", "glaces", "journaux", "cigarettes", "timbres", "chambres à air de vélo", "eau"],
  SUJETS = ["histoire", "nature", "avis au public", "plantes", "animaux", "art", "géologie", "transports", "sport", "astronomie", "plan"];
// Par genre : (q, m) => [titre, lignes, note propre au genre, faux si le sens ne veut rien dire pour cet objet]
const FICHES = {
  panneau: (q, m) => { const v = q[5] || 0, s = q[9] || 0, ty = v & 3; return [["Panneau d'affichage sur mât", "Panneau d'affichage sur pied", "Panneau d'affichage au mur"][ty] || "Panneau d'affichage",
    [["Panneau", `${m(q[6])} m sur ${m(q[7])} m, ${s & 1 ? "d'après OpenStreetMap" : "taille supposée"}`], ["Haut du panneau", `${m(q[8])} m, ${s & 2 ? "d'après OpenStreetMap" : s & 4 ? "mesuré au LiDAR" : "supposé"}`], ["Faces", ty === 2 ? null : v & 8 ? "deux" : "une"], ["Affichage", v & 4 ? "écran lumineux" : null]], "L'affiche n'est pas dessinée." + (v & 16 ? " " + SANS_MUR : "")]; },
  borne: q => { const ty = q[5] || 0; return [ty === 3 ? "Prise d'incendie au mur" : "Borne d'incendie", [["Type", ["poteau", "simple tuyau", "non précisé : dessinée en poteau", "prise fixée au mur"][ty]], ["Couleur", q[6] ? "grise, d'après OpenStreetMap" : "rouge, la couleur habituelle"]], "Les pompiers y branchent leurs tuyaux. Le sens des prises n'est pas connu.", ty === 3]; },
  bouche: () => ["Bouche d'incendie", [["Type", "enterrée : seule la plaque se voit au sol"]], "Les pompiers y branchent leurs tuyaux.", false],
  horloge: (q, m) => { const v = q[5] || 0, ty = v & 7; return [["Horloge", "Cadran solaire", "Horloge à chiffres", "Horloge sur mât", "Horloge à chiffres sur mât"][ty] || "Horloge",
    [["Nom", TXT[q[8] - 1] || null], ["Cadran", `${m(q[6])} m, supposé`], ["Hauteur", `${m(q[7])} m, supposée`], ["Faces", ty >= 3 ? (v & 8 ? "deux" : "une") : null], ["Compteur", v & 32 ? "ce totem compte aussi les vélos qui passent, d'après OpenStreetMap" : null]],
    (ty === 0 || ty === 3 ? "L'heure que montrent les aiguilles est imaginée : elles ne bougent pas. " : ty === 1 ? "Le style du cadran est une forme type. " : "L'écran est dessiné éteint, sans chiffres. ") + (v & 16 ? SANS_MUR : "")]; },
  recharge: q => ["Borne de recharge électrique", [["Places", q[6] ? String(q[6]) : null], ["Place", q[5] ? "au centre de la zone relevée" : null]], "On y recharge une voiture électrique."],
  appel: q => [q[5] ? "Téléphone public" : "Borne d'appel d'urgence", [], ""],
  horodateur: () => ["Horodateur", [], "On y paie le stationnement."],
  sacs: () => ["Distributeur de sacs pour chiens", [], "Des sacs pour ramasser les déjections des chiens.", false],
  billets: () => ["Distributeur de titres de transport", [], ""],
  automate: q => ["Distributeur automatique", [["Distribue", VEND[q[6] - 1] || null], ["Pose", q[5] === 2 ? "boîtier fixé au mur" : null]], ""],
  livres: q => [["Boîte à livres", "Boîte à livres dans une ancienne cabine", "Boîte à dons"][q[5] || 0], [["Nom", TXT[q[6] - 1] || null]], q[5] === 2 ? "Chacun peut y laisser ou y prendre un objet." : "Chacun peut y prendre ou y laisser un livre."],
  colis: (q, m) => ["Consigne à colis", [["Largeur", q[5] ? `${m(q[5])} m, soit l'écart avec la consigne voisine, relevée juste à côté` : null]], "Des casiers où l'on retire ou dépose un colis."],
  reparation: q => { const o = q[5] || 0; return ["Station de réparation de vélos", [["Pompe", o & 1 ? "oui" : null], ["Outils", o & 2 ? "oui" : null], ["Pied d'atelier", o & 4 ? "oui" : null]], "En libre-service."]; },
  motos: (q, m) => ["Stationnement des motos", [["Places", q[6] ? String(q[6]) : null], ["Longueur", `${m(q[5])} m, ${q[7] ? "d'après son tracé dans OpenStreetMap" : "supposée d'après le nombre de places"}`]], "La barre d'accroche est une forme type : sur place, ce peut être un simple marquage au sol."],
  taxi: q => ["Station de taxis", [["Nom", TXT[q[6] - 1] || null], ["Place", q[5] ? "au centre de la zone relevée" : null]], "La borne est une forme type, sans inscription.", false],
  barbecue: q => ["Barbecue", [["Combustible", [null, "charbon de bois", "bois", "électricité"][q[5] || 0]]], "", false],
  transat: q => ["Transat", [["Matière", [null, "bois", "métal"][q[5] || 0]]], ""],
  armoire: q => ["Armoire de rue", [["Usage", [null, "télécommunications", "électricité", "courrier (relais des facteurs)", "éclairage public", "gaz", "gestion de la circulation", "eau"][q[5] || 0]], ["Couleur", q[6] ? "d'après OpenStreetMap" : null]], "Elle abrite des branchements ou du matériel de réseau."],
  info: q => { const f = q[5] || 0; return [["Panneau d'information", "Pupitre d'information", "Panneau d'information au mur"][f & 3] || "Panneau d'information", [["Titre", TXT[q[7] - 1] || null], ["Sujet", SUJETS[q[6] - 1] || null]], "Le texte du panneau n'est pas dessiné." + (f & 8 ? " " + SANS_MUR : "")]; },
  plan: q => [(q[5] || 0) & 2 ? "Plan au mur" : "Plan", [["Nom", TXT[q[6] - 1] || null]], "Le plan lui-même n'est pas dessiné." + ((q[5] || 0) & 8 ? " " + SANS_MUR : "")],
  fleche: q => ["Poteau indicateur", [["Nom", TXT[q[5] - 1] || null]], "Le nombre et le sens des flèches ne sont pas connus.", false],
  bornei: q => [q[5] ? "Stèle" : "Borne interactive", [["Nom", TXT[q[6] - 1] || null]], ""],
  defib: q => ["Défibrillateur", [["Pose", q[5] ? "borne sur pied" : "boîtier au mur"]], "Un appareil de secours en libre accès, pour un arrêt du cœur."],
  toilettes: (q, m) => { const ty = q[5] || 0; return [["Toilettes publiques", "Toilettes sèches", "Urinoir", "Toilettes publiques"][ty], [["Nom", TXT[q[8] - 1] || null], ["Emprise", ty === 3 ? `${m(q[6])} m sur ${m(q[7])} m, d'après le tracé d'OpenStreetMap` : null]], "Les toilettes de Nantes Métropole sont dessinées à part."]; },
  portail: (q, m) => ["Portail", [["Largeur", `${m(q[5])} m, ${LARGE[q[6] || 0]}`], ["Hauteur", q[8] ? `${m(q[8])} m, d'après OpenStreetMap` : "1,5 m, supposée"], ["Accès", [null, "privé ou fermé", "ouvert au public", "réservé"][q[7] || 0]]], "Il est dessiné fermé, en grille à barreaux : c'est une forme type, le vrai portail peut être plein, ou rester ouvert."],
  levante: (q, m) => ["Barrière levante", [["Longueur", `${m(q[5])} m, ${LARGE[q[6] || 0]}`]], "Elle est dessinée baissée. Le côté du coffre est supposé."],
  pivotante: (q, m) => ["Barrière pivotante", [["Longueur", `${m(q[5])} m, ${LARGE[q[6] || 0]}`]], "Elle est dessinée fermée."],
  chicane: q => ["Chicane", [["Barres", q[5] ? String(q[5]) : "deux, nombre supposé"]], "Elle oblige les vélos à ralentir."],
  bloc: q => ["Bloc", [["Matière", [null, "granit ou pierre", "béton"][q[5] || 0]]], "Il empêche les voitures de passer.", q[5] === 2],
  chaine: (q, m) => ["Chaîne", [["Longueur", `${m(q[5])} m, ${LARGE[q[6] || 0]}`]], "Elle ferme un passage."],
  portique: (q, m) => ["Portique de hauteur", [["Hauteur libre", `${m(q[7])} m, ${q[8] ? "d'après OpenStreetMap" : "supposée"}`], ["Largeur", `${m(q[5])} m, ${LARGE[q[6] || 0]}`]], "Il arrête les véhicules trop hauts."],
};
export function fiche(o, F) {
  const f = o && FICHES[o.g]; if (!f) return null; const q = o.q, [titre, lignes, note, sens] = f(q, v => F.fmt(+v || 0, 1));
  return {titre, lignes: sens === false ? lignes : [...lignes, ["Sens", SENS[q[4] || 0]]], note: [note.trim(), NOTE].filter(Boolean).join(" ")};
}
