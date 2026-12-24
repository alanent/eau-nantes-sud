// Chantier « balises » : ce qui flotte sur la Loire et monte avec la marée (couches/ajouts/balises.json, écrit par app/scripts/ajouts/balises.py).
// Les hauteurs se comptent depuis la surface de l'eau. Bouées de navigation : place (approchée), couleur, forme, voyant et feu d'après OpenStreetMap ; la taille est celle d'un modèle type, le LiDAR ne voit pas les bouées.
// Bouées de sauvetage et totems d'embarcadère des pontons flottants : posés sur le dessus de ce que la page dessine à cet endroit (ponton, ou flotteur du LiDAR dessiné comme un bateau). Ce qui tient à la rive ou à un pont est dans quais.js.
export const NAPPE = 0;
const OSM = "© les contributeurs d'OpenStreetMap, ODbL", PI = Math.PI;
const ORANGE = [.75, .13, .02], BLANC = [.78, .78, .76], ROUGE = [.55, .03, .03], VERT = [.02, .25, .08], JAUNE = [.78, .52, .02], GRIS = [.30, .31, .32], LUEUR = [[.05, .75, .2], [.85, .05, .04], [.9, .7, .05], [.85, .85, .8]];
const COULEUR = ["verte", "rouge", "jaune", ""], FORME = ["conique", "cylindrique", "à mât sur un flotteur", "sphérique", "en perche"], VOYANT = [null, "un cône, pointe en haut", "une croix", "un cylindre"], FEU = ["vert", "rouge", "jaune", "blanc"];

/** Une bouée couronne dans son support, sur un poteau ; elle regarde vers l'avant. */
function couronne(T, F, y0) {
  const {B, Y, THREE} = F; T.pose(Y(.04, 1.05, 6), GRIS, 0, y0 + .52); T.pose(B(.1, .84, .84), ROUGE, 0, y0 + 1.42);
  for (let k = 0; k < 8; k++) T.pose(new THREE.TorusGeometry(.3, .07, 5, 2, PI / 4), k % 2 ? BLANC : ORANGE, .1, y0 + 1.42, 0, 0, PI / 2, k * PI / 4);
}
/** Un totem d'arrêt de navette fluviale : une lame sombre à tête claire. */
function totem(T, F, y0) { const {B} = F; T.pose(B(.3, .06, .7), GRIS, 0, y0 + .03); T.pose(B(.12, 2.2, .5), [.03, .09, .13], 0, y0 + 1.16); T.pose(B(.13, .4, .51), BLANC, 0, y0 + 2.46); T.pose(B(.14, .08, .52), [.02, .30, .32], 0, y0 + 2.2); }
/** Une bouée de navigation, posée sur l'eau (y = 0 à la surface). g : [type, couleur, forme, voyant] ; feu : -1 aucun, sinon l'indice de sa lueur. */
function bouee(T, F, g, feu) {
  const {Y, S, B} = F, c = [VERT, ROUGE, JAUNE, GRIS][g[1]]; let h = 0;
  if (g[2] === 3) { T.pose(S(.4, 8), c, 0, .1); return; }
  if (g[2] === 4) { T.pose(Y(.09, 3.6, 6), c, 0, 1.2); h = 3; }
  else { T.pose(Y(.75, .9, 10), c, 0, -.05);
    if (g[2] === 0) { T.pose(Y(.62, 1.5, 10, .12), c, 0, 1.15); h = 1.9; } else if (g[2] === 1) { T.pose(Y(.5, 1.3, 10), c, 0, 1.05); h = 1.7; } else { T.pose(Y(.2, 2.4, 8), c, 0, 1.6); h = 2.8; } }
  if (feu >= 0) { T.pose(Y(.1, .2, 6), LUEUR[feu], 0, h + .1); h += .2; }
  if (g[3]) { T.pose(Y(.025, .5, 5), c, 0, h + .25); h += .5;
    if (g[3] === 1) T.pose(Y(.24, .42, 8, 0), c, 0, h + .21);
    else if (g[3] === 2) { for (const a of [PI / 4, -PI / 4]) { T.pose(B(.06, .7, .1), c, 0, h + .25, 0, a); T.pose(B(.1, .7, .06), c, 0, h + .25, 0, 0, 0, a); } }      // la croix, visible de tous les côtés
    else T.pose(Y(.2, .36, 8), c, 0, h + .18); }
}
/** Hauteur dessinée au-dessus de l'eau : le corps, le feu, la tige et le voyant. */
const HAUT = (g, feu) => g[2] === 3 ? .5 : (g[2] === 4 ? 3 : [1.9, 1.7, 2.8][g[2]]) + (feu ? .2 : 0) + (g[3] ? [0, .92, 1.03, .86][g[3]] : 0);
/** L'indice de la lueur d'une bouée : la couleur écrite du feu, sinon celle de la bouée ; -1 sans feu. */
const lueur = q => !q[7] ? -1 : q[9] >= 0 ? q[9] : q[3];
const liste = l => l.length > 1 ? l.slice(0, -1).join(", ") + " et " + l.at(-1) : l[0];

export function dessine(T, d, F) {
  for (const q of d.b || []) { T.debut({g: "b", q}, q[0], 0, -q[1], 0); bouee(T, F, q.slice(2, 6), lueur(q)); T.fin(); }
  for (const q of d.s || []) { T.debut({g: "s", q}, q[0], 0, -q[1], q[3]); couronne(T, F, q[2]); T.fin(); }
  for (const q of d.e || []) { T.debut({g: "e", q}, q[0], 0, -q[1], q[3]); totem(T, F, q[2]); T.fin(); }
}

export function fiche(o, F) {
  const {fmt} = F, q = o.q;
  if (o.g === "s") return {titre: "Bouée de sauvetage", lignes: [["Posée", q[4] ? "sur un ponton flottant, que la maquette dessine comme un bateau" : "sur un ponton flottant"], ["Hauteur du pied", `${fmt(q[2], 2)} m au-dessus de l'eau : le dessus du ${q[4] ? "flotteur" : "ponton"} dessiné`], ["Déplacée", q[5] ? `de ${fmt(q[5], 1)} m vers l'intérieur du ponton, pour ne pas dépasser au-dessus de l'eau` : null]],
    note: `Sa place vient d'OpenStreetMap (${OSM}). Elle monte et descend avec le ponton, à la marée. Sa forme est imaginée : un modèle type de taille supposée, une bouée couronne orange et blanche dans son support, sur un poteau de 1 m ; son sens est supposé.${q[4] ? " Ce ponton a été relevé au LiDAR HD de l'IGN : la maquette le dessine avec la forme d'un bateau, et la bouée est posée sur son pont." : ""}`};
  if (o.g === "e") return {titre: "Embarcadère" + (q[4] ? " " + q[4] : ""), lignes: [["Réseau", q[5] ? `${q[5]}, d'après OpenStreetMap` : null], ["Posé", `sur un ponton flottant, à ${fmt(q[2], 2)} m au-dessus de l'eau`],
      ["Déplacé", q[7] === 2 ? `de ${fmt(q[6], 1)} m, jusqu'au bout de la passerelle dessinée` : q[7] === 1 ? `de ${fmt(q[6], 1)} m vers l'intérieur du ponton, pour ne pas dépasser au-dessus de l'eau` : null]],
    note: `La place${q[4] ? " et le nom" : ""} de l'arrêt viennent d'OpenStreetMap (${OSM}). Le totem est imaginé : un modèle type de 2,7 m, sans nom ni logo, dont le sens n'est pas connu. Il monte et descend avec le ponton, à la marée.${q[7] === 2 ? " OpenStreetMap place cet arrêt sur un ponton d'embarquement que la maquette ne dessine pas : le totem est ramené sur la passerelle voisine, la seule dessinée." : ""}`};
  const g = q.slice(2, 6), lat = g[0] === 0, coul = COULEUR[g[1]] ? " " + COULEUR[g[1]] : "", vient = ["sa couleur"]; if (!COULEUR[g[1]]) vient.pop(); if (q[6]) vient.push("sa forme"); if (g[3]) vient.push("son voyant"); if (q[7]) vient.push("son feu");
  return {titre: lat ? `Bouée${coul} de chenal` : g[0] === 1 ? `Bouée${coul}, marque spéciale` : `Bouée${coul}`,
    lignes: [["Nom", q[8] || null], ["Rôle", lat ? (g[1] === 0 ? "bord du chenal : à laisser à droite en remontant le fleuve" : g[1] === 1 ? "bord du chenal : à laisser à gauche en remontant le fleuve" : null) : g[0] === 1 ? "signale une zone particulière, pas le chenal" : null],
      ["Couleur", COULEUR[g[1]] ? null : "dessinée en gris : la vraie n'est pas reprise"], ["Forme", `${FORME[g[2]]}, ${q[6] ? "d'après OpenStreetMap" : "supposée"}`], ["Voyant", VOYANT[g[3]]], ["Feu", q[7] ? `${q[9] >= 0 ? FEU[q[9]] + ", " : ""}${q[7]}` : null], ["Hauteur dessinée", `${fmt(HAUT(g, !!q[7]), 1)} m au-dessus de l'eau, supposée`]],
    note: `${vient.length ? liste(vient).replace(/^s/, "S") + ` vien${vient.length > 1 ? "nen" : ""}t d'OpenStreetMap (${OSM}). Sa place aussi` : `Sa place vient d'OpenStreetMap (${OSM})`}, à quelques dizaines de mètres près : une bouée tourne autour de son ancre, et la photo aérienne de l'IGN montre les bouées de la maquette entre 2 et 60 m du point relevé.${q[6] ? "" : " Sa forme est supposée."} Sa taille est celle d'un modèle type : le LiDAR ne voit pas les bouées. ${q[10] ? `Le LiDAR HD de l'IGN a vu ici l'eau à ${fmt(q[10], 1)} m d'altitude, plus haut que la Loire : un bief tenu par une écluse, qui ne suit pas la marée. La maquette y dessine pourtant la Loire, et la bouée suit l'eau dessinée` : "Elle monte et descend avec la marée"}${q[7] ? " ; son feu ne clignote pas dans la maquette" : ""}.`};
}
