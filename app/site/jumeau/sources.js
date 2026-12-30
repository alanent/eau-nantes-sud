// La fenêtre « Sources » : ce qui est mesuré, ce qui est dessiné, et de quand date chaque donnée (couches/dates.json, écrit par app/scripts/jumeau_maj.py).
import {adr} from "./adresses.js";
import {$, el, fmt, json} from "./outils.js";

const LU = new Map(), jour = d => { if (!d) return ""; const [a, m, j] = d.split("-").map(Number), D = new Date(a, (m || 1) - 1, j || 1); return D.toLocaleDateString("fr-FR", j ? {day: "numeric", month: "long", year: "numeric"} : m ? {month: "long", year: "numeric"} : {year: "numeric"}).replace(/^1 /, "1er "); };
let attente = null;
export const dates = () => attente ||= json(adr("couches/dates.json")).then(d => { for (const s of d.sources) for (const c of s.couches || []) (LU.get(c) || LU.set(c, []).get(c)).push(s); return d; }).catch(e => { attente = null; throw e; });
/** Les dates des données d'une couche, en une phrase ; vide tant que le fichier n'est pas lu. */
export const datesDe = id => (LU.get(id) || []).map(s => `${s.nom} : ${s.dates}.`).join(" ");

const ligne = (s, vu) => el("li", {}, el("b", {}, s.nom), el("span", {class: "quand"}, s.dates),
  el("small", {}, [s.usage, s.releve && `Récupérées le ${jour(s.releve)}.`, s.rythme && `Mise à jour par le producteur : ${s.rythme}.`, s.neuf && `Une version plus récente existe${s.enligne ? ` (${s.enligne})` : ""}, vue le ${jour(vu)}.`, s.reserve, `${s.producteur}, ${s.licence}.`].filter(Boolean).join(" ")));

function monte(d) {
  return [el("p", {}, `Les données n'ont pas toutes le même âge. Jumeau assemblé le ${jour(d.assemble)}${d.controle ? `, sources contrôlées le ${jour(d.controle)}` : ""}.`),
    ...d.groupes.map(([t, note, ids], i) => el("details", {class: "dates", open: i < 2}, el("summary", {}, t), note && el("p", {class: "note"}, note), el("ul", {}, ...ids.map(k => ligne(d.sources.find(s => s.id === k), d.controle)))))];
}

/** Ouvre la fenêtre. r : part des façades qui porte une vraie photo. */
export function ouvreSources(r) {
  const d = $("sources"), ici = el("div", {}, el("p", {}, "Chargement des dates…"));
  d.replaceChildren(el("button", {class: "fermer", "aria-label": "Fermer", onclick: () => d.close()}, "×"), el("h2", {}, "Sources et dates"), ici,
    el("h2", {class: "suite"}, "Ce qui est réel, ce qui est dessiné"), el("p", {}, "Nantes, Rezé et Saint-Sébastien-sur-Loire sont en version détaillée. Les 21 autres communes de Nantes Métropole sont en version légère, faite pour être vue du ciel. Ce qui suit distingue les deux."),
    el("h3", {}, "Mesuré"), el("p", {}, "Dans la version détaillée, le relief, les toits et la place des arbres viennent du LiDAR HD de l'IGN. Les emprises viennent de la BD TOPO, le sol et les toits portent la photo aérienne de l'IGN. Dans les communes autour, sont mesurés : le relief (IGN, un point tous les 2 m, simplifié), l'emprise des bâtiments (BD TOPO), les rives, la photo du sol, ainsi que le tracé et presque toutes les altitudes des grands ponts. Un bâtiment construit ou démoli depuis peut donc manquer, ou être encore là."),
    el("h3", {}, "Supposé ou imaginé dans les communes autour"), el("p", {}, "La hauteur des bâtiments est celle de la BD TOPO ; pour un peu plus de la moitié d'entre eux, l'IGN l'a déduite et non relevée, et la fiche du bâtiment le dit. Quand elle manque (3 % des bâtiments), elle est supposée. Sont supposés aussi la forme des toits, les murs, les fenêtres, le fond des cours d'eau, les piles et l'épaisseur de la plupart des ponts. La place, la taille et la teinte de chaque arbre sont imaginées, à l'intérieur des zones boisées repérées par l'IGN (CoSIA)."),
    el("h3", {}, "Photographié"), el("p", {}, r ? `${fmt(r * 100, 1)} % de la surface des façades visibles de la version détaillée porte une vraie photo de rue (Panoramax, licence Etalab 2.0).` : "Les photos de rue ne sont pas encore posées."),
    el("h3", {}, "Dessiné"), el("p", {}, "Les autres façades reprennent la photo d'un mur semblable, ou sont dessinées : elles sont plausibles, pas exactes. Les monuments, la grue, l'Éléphant, le Carrousel, les bateaux et le feuillage sont modelés dans Blender. Ailleurs, la ville est simplifiée. Les couleurs des maisons de Trentemoult et des loggias de la Maison Radieuse sont en partie supposées. Les fenêtres éclairées la nuit sont une illustration."),
    el("h3", {}, "Votre navigateur et vos données"), el("p", {}, "La page ne dépose pas de cookie ; les adresses cherchées restent dans votre navigateur. Si vous envoyez une « demande d'amélioration », votre texte, l'endroit et la vue montrée partent chez Google (Firebase), sans nom. La page n'enregistre rien d'autre sur vous. Pour le direct, il interroge lui-même Nantes Métropole, Naolib (par Okina), Air Pays de la Loire, Hub'Eau, Open-Meteo, Météo-France (par data.gouv.fr), VigiEau et GitHub, et Google pour la police des textes : ces services voient votre adresse IP, comme tout site visité."),
    el("p", {class: "note"}, "Affichage : three.js."));
  d.showModal(); d.scrollTop = 0; d.onclick = e => { if (e.target !== d) return; const r = d.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close(); }; dates().then(q => ici.replaceChildren(...monte(q).filter(Boolean)), () => ici.replaceChildren(el("p", {}, "Les dates n'ont pas pu se charger. Fermez cette fenêtre et rouvrez-la.")));
}
