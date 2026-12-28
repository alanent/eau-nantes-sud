// « Sur quoi ça repose » : le même bloc sous chaque scénario de « Et si… ? ». Un contrôle raté s'y lit comme un contrôle réussi ; un scénario jamais comparé au réel le dit ; « réussi » ne s'écrit que si le seuil était fixé avant le calcul.
function el(nom, at = {}, ...enf) { const e = document.createElement(nom); for (const [k, v] of Object.entries(at)) if (v == null || v === false) continue; else if (k.startsWith("on")) e[k] = v; else e.setAttribute(k, v === true ? "" : v); e.append(...enf.flat().filter(x => x != null && x !== false)); return e; }
export const lien = (u, t) => el("a", {href: u, target: "_blank", rel: "noopener noreferrer"}, t, el("span", {class: "lecteur-seul"}, " (nouvel onglet)"));
const AVIS = {ok: ["✓", "Réussi"], rate: ["✗", "Raté"], sans: ["–", "Pas fait"], compare: ["≈", "Comparé, sans seuil fixé d'avance"]};
/** p : {resume, controles: [[ok|rate|sans|compare, question, résultat]…], mesure, calcule, suppose, choisi, limites: […], sources: [[adresse ou null, texte]…], version}. */
export function preuves(p) {
  const ligne = (t, v) => v && el("div", {class: "origine"}, el("dt", {}, t), el("dd", {}, v));
  return el("section", {class: "preuves", "aria-label": "Sur quoi repose cette simulation"}, el("h3", {}, "Sur quoi ça repose"), el("p", {}, p.resume),
    el("details", {}, el("summary", {}, "Les contrôles"), el("ul", {class: "controles"}, ...p.controles.map(([a, q, r]) => el("li", {class: a}, el("i", {"aria-hidden": "true"}, AVIS[a][0]), el("div", {}, el("b", {}, q), el("span", {class: "avis"}, " ", AVIS[a][1]), el("p", {}, r)))))),
    el("details", {}, el("summary", {}, "Mesuré, calculé ou supposé"), el("dl", {}, ligne("Mesuré", p.mesure), ligne("Calculé", p.calcule), ligne("Supposé", p.suppose), ligne("Choisi par vous", p.choisi))),
    el("details", {}, el("summary", {}, "Ce que le modèle rate"), el("ul", {}, ...p.limites.map(t => el("li", {}, t)))),
    el("details", {}, el("summary", {}, "Sources"), el("ul", {}, ...p.sources.map(([u, t]) => el("li", {}, u ? lien(u, t) : t))), p.version && el("p", {class: "note"}, p.version)));
}
