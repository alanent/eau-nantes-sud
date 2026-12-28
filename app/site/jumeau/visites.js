// Les visites guidées : une suite de vues, chacune avec sa couche et quelques phrases. Les chiffres viennent des fichiers de la maquette, jamais du texte.
import {$, el, env, fmt} from "./outils.js";
import {MONUMENTS} from "./fiches.js";

const ILE = {x: 1650, z: -60, d: 3300, yaw: 0, pitch: .62}, monument = (id, d, yaw = .4) => { const m = MONUMENTS.find(q => q[0] === id); return m && {titre: m[4], vue: {x: m[1], z: m[2], d, yaw, pitch: .42}, texte: () => [m[6], ...Object.entries(m[5]).map(([a, b]) => `${a} : ${b}.`)].join(" ")}; };
/** Chaque étape : {titre, vue, texte(S) → phrases, crue: "debut" | "pic" (l'instant de la crue à montrer)}. S : la situation de crue chargée, ou null. */
export const VISITES = [
  {id: "crue1910", nom: "La crue de 1910 en six vues", couche: "crue", situation: "1910", etapes: [
    {titre: "Avant la crue", vue: ILE, crue: "debut", texte: S => `Ce scénario rejoue la plus haute Loire connue à Nantes, avec de fortes pluies, sur la ville d'aujourd'hui. C'est un calcul, pas une reconstitution de 1910.${S ? ` Au départ, la Loire est à ${fmt(S.loire[0], 1)} m d'altitude.` : ""}`},
    {titre: "Au plus fort", vue: ILE, crue: "pic", texte: S => S ? `La Loire atteint ${fmt(Math.max(...S.loire), 1)} m. ${fmt(Math.max(...S.ha))} hectares de quartiers sont touchés. ${fmt(Math.max(...S.bat))} bâtiments ont plus de 20 cm d'eau au pied ; environ ${env(Math.max(...S.hab))} personnes y habitent, d'après une estimation.` : "L'eau, en bleu, est celle du calcul au plus fort de la crue."},
    {titre: "Malakoff et la gare", vue: {x: 2850, z: -950, d: 900, yaw: .3, pitch: .5}, crue: "pic", texte: () => "L'eau montrée est celle du calcul, au plus fort. Touchez un bâtiment : sa fiche donne la hauteur d'eau à son pied. Les quais et les digues sont dans le relief, mais ni les murets ni les batardeaux."},
    {titre: "Pirmil et la Sèvre", vue: {x: 1250, z: 1300, d: 950, yaw: .35, pitch: .5}, crue: "pic", texte: () => "La Sèvre rejoint la Loire ici. Quand la Loire est haute, elle remonte dans la Sèvre : les deux rivières montent ensemble."},
    {titre: "Trentemoult", vue: {x: -1190, z: 1070, d: 520, yaw: .25, pitch: .45}, crue: "pic", texte: () => "Sur la rive sud, le village de Trentemoult borde la Loire. Dans Couches, « Repères de crue » montre les niveaux nivelés des crues passées, à comparer au calcul."},
    {titre: "L'Erdre et les ruisseaux", vue: {x: 1050, z: -2230, d: 900, yaw: -.3, pitch: .5}, crue: "pic", texte: () => "Loin de la Loire, l'eau vient aussi de la pluie, de l'Erdre et des ruisseaux : le scénario touche 2 700 bâtiments hors des zones du plan de prévention de la Loire. Face aux six repères de crue de 1910, le calcul tombe à moins de 44 cm pour la moitié, à 60 cm au pire."}]},
  {id: "lieux", nom: "Six lieux de Nantes", etapes: [monument("chateau", 330, .35), monument("cathedrale", 260, .9), monument("theatre_graslin", 150, -.6), monument("passage_pommeraye", 170, .2), monument("tour_lu", 220, .6), monument("tour_bretagne", 420, .3)].filter(Boolean)}];

/** Le lecteur : il déplace la vue, règle la couche, et écrit l'étape dans la fiche avec « Précédent » et « Suivant ». */
export function visites({fiche, auCiel, couche, crue}) {
  let V = null, k = 0, tour = 0;
  async function va(i) {
    k = i; const moi = ++tour, e = V.etapes[k], dernier = k === V.etapes.length - 1; auCiel(e.vue); let S = null;
    try { if (V.couche) S = await couche(V.couche, V.situation); if (moi !== tour) return; if (e.crue) crue(e.crue); } catch (err) { console.info("visite :", err.message); }
    fiche(e.titre, [], e.texte(S)); const f = $("fiche"); f.querySelector("h2 ~ .note")?.classList.add("tout");      // le récit de l'étape se lit en entier
    f.querySelector("h2").before(el("p", {class: "note", style: "margin: 0 28px 2px 0"}, `${V.nom} · ${k + 1} sur ${V.etapes.length}`));
    f.append(el("div", {style: "display: flex; gap: 8px; margin-top: 12px"}, el("button", {class: "action", type: "button", style: "margin-top: 0; flex: 1", disabled: k === 0, onclick: () => va(k - 1)}, "Précédent"), el("button", {class: "action", type: "button", style: "margin-top: 0; flex: 1", onclick: () => dernier ? f.querySelector(".fermer").click() : va(k + 1)}, dernier ? "Terminer" : "Suivant"))); f.querySelector("div .action:last-child").focus({preventScroll: true});
  }
  return {liste: VISITES.map(v => [v.id, v.nom]), lance(id) { V = VISITES.find(v => v.id === id); if (V) va(0); }};
}
