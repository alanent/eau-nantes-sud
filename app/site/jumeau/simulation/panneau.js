// Le panneau « Et si… ? », partagé par la maquette et par la carte légère (et-si/). Il choisit le scénario, calcule, et donne à la carte les couleurs et les trajets ; il ne dessine pas la carte lui-même.
const {accroche, depuis, fermetures, HYPOTHESES, ouvre, trajet, VERSION} = await import("./calcul.js" + new URL(import.meta.url).search);      // le même numéro de version que ce fichier

export const PONT = "Cheviré", ICI = new URL("./", import.meta.url).href;
export const VUES = {
  difference: {nom: "Différence", titre: "Minutes de plus depuis le départ", bornes: [1, 3, 6, 10, 15], teintes: ["#a9adaa", "#f0b48c", "#e58455", "#cf5233", "#a32a2e", "#6b1030"], dits: ["moins de 1", "1 à 3", "3 à 6", "6 à 10", "10 à 15", "plus de 15"]},
  ouvert: {nom: "Pont ouvert", titre: "Minutes depuis le départ", bornes: [5, 10, 15, 20, 30], teintes: ["#a8d5de", "#74b6c9", "#4592ae", "#2a6d8d", "#1c4c69", "#132c42"], dits: ["moins de 5", "5 à 10", "10 à 15", "15 à 20", "20 à 30", "plus de 30"]}};
VUES.ferme = {...VUES.ouvert, nom: "Pont fermé"};
export const SENS = {deux: "Les deux sens", nord: "Vers le nord", sud: "Vers le sud"}, FERME = 255;      // FERME : une rue où l'on ne passe plus
const AUTRES = [["Bouguenais, mairie", "Atlantis, Saint-Herblain"], ["Hôpital Laennec", "Aéroport"], ["Rezé, mairie", "Saint-Herblain, mairie"], ["Vertou, mairie", "Atlantis, Saint-Herblain"]];

function el(nom, at = {}, ...enf) { const e = document.createElement(nom); for (const [k, v] of Object.entries(at)) if (v == null || v === false) continue; else if (k.startsWith("on")) e[k] = v; else e.setAttribute(k, v === true ? "" : v); e.append(...enf.flat().filter(x => x != null && x !== false)); return e; }
const lien = (u, t) => el("a", {href: u, target: "_blank", rel: "noopener noreferrer"}, t, el("span", {class: "lecteur-seul"}, " (nouvel onglet)"));
/** Deux temps (secondes) → « 24 à 29 min ». */
export function plage(a, b) { const x = Math.round(Math.min(a, b) / 60), y = Math.round(Math.max(a, b) / 60); return y < 1 ? "moins de 1 min" : x === y ? `environ ${x} min` : `${x} à ${y} min`; }
const km = l => l < 9500 ? (l / 1000).toLocaleString("fr-FR", {maximumFractionDigits: 1}) : String(Math.round(l / 1000));
const liste = l => l.length < 2 ? l.join("") : l.slice(0, -1).join(", ") + " et " + l.at(-1);
const passe = p => p.length ? "par " + liste(p.map(n => n.startsWith("Bac") ? "le " + n.replace("Bac ", "bac ") : "le pont " + ({Cheviré: "de Cheviré", Bellevue: "de Bellevue", Pirmil: "de Pirmil", Thouaré: "de Thouaré", Mauves: "de Mauves", "Trois-Continents": "des Trois-Continents"}[n] || n))) : "sans passer la Loire";

/** hote : l'élément à remplir. dessine(vue) : la carte. outils : boutons de la page. Rend {pret, point(x, y), ecrit(), lit(texte), etat}. */
export function panneau({hote, dessine, ferme, outils = [], attrape = null, version = ""}) {
  const S = {sens: "deux", vue: "difference", de: "Bouguenais, mairie", vers: "Atlantis, Saint-Herblain", anne: true}, P = {}; let N = null, L = null, libre = null, prise = false, resultat = null;
  const chiffre = el("p", {class: "gros"}), phrase = el("p", {class: "phrase"}), legende = el("div", {class: "legende"}), autres = el("div", {class: "autres"}), dit = el("div", {role: "status"}, chiffre, phrase);
  const groupe = (nom, k, choix) => { const b = Object.entries(choix).map(([c, n]) => el("button", {type: "button", "data-c": c, onclick: () => { S[k] = c; calcule(); }}, n)); P[k] = b; return el("div", {class: "segments", role: "group", "aria-label": nom}, ...b); };
  const choix = (k, nom) => { const s = el("select", {id: "si-" + k, onchange: () => { S[k] = s.value; calcule(); }}); P["s" + k] = s; return el("label", {class: "lieu"}, el("span", {}, nom), s); };
  const viser = attrape && el("button", {type: "button", class: "lienb", "aria-pressed": "false", onclick: () => vise(!prise)}, "Choisir le départ sur la vue");
  const caseAnne = el("input", {type: "checkbox", checked: true, onchange: () => { S.anne = caseAnne.checked; calcule(); }});
  hote.replaceChildren(
    ferme && el("button", {type: "button", class: "fermer", "aria-label": "Quitter la simulation", onclick: ferme}, "×") || "",
    el("h2", {}, "Et si le pont de Cheviré était fermé ?"),
    el("p", {class: "bandeau"}, el("b", {}, "Simulation, pas une alerte officielle. "), "Pour la route du jour : ", lien("https://www.bison-fute.gouv.fr/", "Bison Futé"), ", ", lien("https://www.loire-atlantique.gouv.fr/", "préfecture"), "."),
    groupe("Sens fermé", "sens", SENS),
    el("div", {class: "voyage"}, choix("de", "Départ"), el("button", {type: "button", class: "echange", "aria-label": "Échanger le départ et l'arrivée", title: "Échanger", onclick: () => { [S.de, S.vers] = [S.vers, S.de]; calcule(); }}, "⇅"), choix("vers", "Arrivée")), viser || "",
    dit, groupe("Ce que montre la carte", "vue", Object.fromEntries(Object.entries(VUES).map(([k, v]) => [k, v.nom]))), legende,
    el("h3", {}, "D'autres trajets"), autres,
    el("details", {}, el("summary", {}, "Ce que le modèle rate"), el("ul", {}, ...["Les bouchons. Les autres ponts se chargeraient : en vrai, ce serait plus long. C'est l'étape suivante.", "Les camions, qui n'ont pas le droit de passer partout.", "Les interdictions de tourner et la durée des feux.", "L'attente aux bacs quand beaucoup de voitures s'y présentent, et leurs heures d'ouverture.", "Aucune comparaison n'a encore été faite avec la fermeture réelle de l'été 2025."].map(t => el("li", {}, t)))),
    el("details", {}, el("summary", {}, "D'où viennent ces chiffres"), el("p", {}, el("b", {}, "Calculé : "), "le chemin le plus rapide sur 6 100 km de rues, avec et sans le pont, à toute heure."), el("p", {}, el("b", {}, "Supposé : "), "chaque temps est donné entre deux hypothèses, sans attente aux carrefours puis avec 2 à 8 secondes à chacun. Le trajet dessiné est celui de la seconde. Un bac part toutes les 15 ou 20 minutes, on l'attend la moitié de ce temps."),
      el("label", {class: "coche"}, caseAnne, " Pont Anne-de-Bretagne ouvert de l'île vers le centre"), el("p", {class: "note"}, "Cette réouverture était annoncée pour fin novembre 2026 ; nous n'avons pas pu la confirmer. Décochez pour le fermer aux voitures."), el("p", {class: "note"}, `Rues et vitesses moyennes : BD TOPO de l'IGN (Licence Ouverte 2.0), réseau du 28 décembre 2026. Modèle version ${VERSION}.`)),
    el("div", {class: "outils"}, ...outils));
  function vise(v) { prise = v; if (viser) { viser.setAttribute("aria-pressed", String(v)); viser.textContent = v ? "Touchez une rue…" : "Choisir le départ sur la vue"; } attrape?.(v); }
  const ici = k => k === "libre" ? libre : L.get(k);
  /** Les quatre calculs d'un départ : deux hypothèses, avec et sans le pont. Gardés tant que le départ et le scénario ne changent pas. */
  const memo = new Map(); function quatre(de) { const base = S.anne ? [] : [{pont: "Anne-de-Bretagne", sens: "deux"}], cle = `${de === "libre" ? libre.e + ":" + libre.f : de}|${S.sens}|${S.anne}`; let r = memo.get(cle); if (r) return r; const F0 = fermetures(N, base), F1 = fermetures(N, [...base, {pont: PONT, sens: S.sens}]), a = ici(de); r = {F: F1, l: HYPOTHESES.map(h => [depuis(N, a, N.cout[h], F0), depuis(N, a, N.cout[h], F1)])}; if (memo.size > 8) memo.delete(memo.keys().next().value); memo.set(cle, r); return r; }
  function compare(de, vers) { const R = quatre(de), z = ici(vers), l = R.l.map(([s, c]) => [trajet(N, s, z), trajet(N, c, z)]); return l.every(([a, b]) => a && b) ? {l, sans: l.map(q => q[0].t), avec: l.map(q => q[1].t), plus: l.map(q => q[1].t - q[0].t)} : null; }
  function calcule() {
    if (!N) return; const R = quatre(S.de), c = S.de === S.vers ? null : compare(S.de, S.vers), V = VUES[S.vue], rang = new Uint8Array(N.n), [[s0, a0], [s1, a1]] = R.l;
    for (let e = 0; e < N.n; e++) { const seul = N.genre[e] & 8; if (S.vue !== "ouvert" && R.F[2 * e] && (seul || R.F[2 * e + 1])) { rang[e] = FERME; continue; } const f = n => { const s = s0.t[n] + s1.t[n], a = a0.t[n] + a1.t[n]; return (S.vue === "difference" ? a - s : S.vue === "ferme" ? a : s) / 120; }, v = Math.max(f(N.a[e]), f(N.b[e])); if (!isFinite(v) || Number.isNaN(v)) { rang[e] = FERME; continue; } let k = 0; while (k < V.bornes.length && v >= V.bornes[k]) k++; rang[e] = k; }
    for (const k of ["sens", "vue"]) for (const b of P[k]) b.setAttribute("aria-pressed", String(b.dataset.c === S[k])); for (const k of ["de", "vers"]) { const s = P["s" + k], o = s.querySelector("[value=libre]"); if (libre && !o) s.prepend(el("option", {value: "libre"}, "Point choisi sur la carte")); s.value = S[k]; }
    if (!c) { chiffre.textContent = "–"; phrase.textContent = S.de === S.vers ? "Choisissez deux lieux différents." : "Pas de trajet possible entre ces deux lieux."; }
    else { const [s, a] = c.l[1], change = Math.max(...c.plus) >= 30; chiffre.textContent = change ? (Math.max(...c.plus) < 60 ? "Moins de 1 min de plus" : plage(...c.plus).replace(" min", " min de plus").replace(/^./, x => x.toUpperCase())) : "Rien ne change"; phrase.textContent = change ? `${plage(...c.sans)} pont ouvert, ${passe(s.ponts)} (${km(s.l)} km). ${plage(...c.avec).replace(/^./, x => x.toUpperCase())} pont fermé, ${passe(a.ponts)} (${km(a.l)} km). Au mieux : sans aucun bouchon.` : a.ponts.includes(PONT) ? `Ce trajet prend le pont dans le sens resté ouvert : ${plage(...c.sans)} (${km(s.l)} km), sans bouchon.` : `Le trajet le plus rapide ne prend pas le pont de Cheviré : ${plage(...c.sans)}, ${passe(s.ponts)} (${km(s.l)} km), sans bouchon.`; }
    legende.replaceChildren(el("b", {}, V.titre), el("ul", {}, ...V.teintes.map((t, i) => el("li", {}, el("i", {style: `background:${t}`}), V.dits[i])), S.vue !== "ouvert" && el("li", {}, el("i", {style: "background:#111"}), "fermé")), el("p", {class: "traits"}, el("i", {class: "sans"}), "trajet pont ouvert ", el("i", {class: "avec"}), "trajet pont fermé"));
    autres.replaceChildren(...AUTRES.filter(([a, b]) => a !== S.de || b !== S.vers).slice(0, 3).map(([a, b]) => { const q = compare(a, b); return el("button", {type: "button", onclick: () => { S.de = a; S.vers = b; calcule(); }}, el("span", {}, `${a} → ${b}`), el("b", {}, !q ? "–" : Math.max(...q.plus) < 30 ? "rien ne change" : "+ " + plage(...q.plus).replace("environ ", ""))); }));
    resultat = {N, S: {...S}, V, rang, F: R.F, sans: c?.l[1][0] || null, avec: c?.l[1][1] || null, de: lieu(S.de), vers: lieu(S.vers), chiffre: chiffre.textContent, phrase: phrase.textContent}; dessine(resultat);
  }
  const lieu = k => { const a = ici(k), i = N.deb[a.e], n = N.deb[a.e + 1]; let l = 0; for (let j = i; j < n - 1; j++) l += Math.hypot(N.X[j + 1] - N.X[j], N.Y[j + 1] - N.Y[j]); let q = l * a.f; for (let j = i; j < n - 1; j++) { const d = Math.hypot(N.X[j + 1] - N.X[j], N.Y[j + 1] - N.Y[j]); if (q <= d || j === n - 2) { const t = d ? Math.min(q / d, 1) : 0; return {nom: k === "libre" ? a.nom || "Point choisi" : k, x: N.X[j] + (N.X[j + 1] - N.X[j]) * t, y: N.Y[j] + (N.Y[j + 1] - N.Y[j]) * t}; } q -= d; } };
  const pret = Promise.all([ouvre(ICI + "rues.bin" + version), fetch(ICI + "lieux.json" + version).then(r => { if (!r.ok) throw new Error("lieux.json : " + r.status); return r.json(); })]).then(([n, l]) => { N = n; L = new Map(l.lieux.map(([nom, x, y]) => [nom, accroche(N, x, y)])); for (const k of ["de", "vers"]) { P["s" + k].append(...[...L.keys()].sort((a, b) => a.localeCompare(b, "fr")).map(nom => el("option", {value: nom}, nom))); if (S[k] !== "libre" && !L.has(S[k])) S[k] = k === "de" ? "Bouguenais, mairie" : "Atlantis, Saint-Herblain"; } calcule(); return N; });
  phrase.textContent = "Chargement des rues…"; pret.catch(e => { console.error(e); phrase.textContent = "Les rues n'ont pas pu se charger. Vérifiez la connexion, puis réessayez."; });
  return {pret, get prise() { return prise; }, get resultat() { return resultat; }, calcule,
    /** Le visiteur touche la carte : le départ se pose sur la rue la plus proche. Faux si elle est trop loin. */
    point(x, y) { if (!N) return false; const a = accroche(N, x, y); if (a.d > 400) return false; libre = a; S.de = "libre"; vise(false); calcule(); return true; },
    /** Le scénario en quelques lettres, pour un lien. Un point choisi à la main n'y est pas : il pourrait être une adresse personnelle. */
    ecrit() { const l = [...L?.keys() || []], i = k => l.indexOf(S[k]); return ["chevire", S.sens, S.vue, i("de"), i("vers"), S.anne ? 1 : 0].join("."); },
    async lit(t) { const [q, sens, vue, d, v, an] = String(t).split("."); if (q !== "chevire") return; await pret; const l = [...L.keys()]; if (SENS[sens]) S.sens = sens; if (Object.hasOwn(VUES, vue)) S.vue = vue; if (l[d]) S.de = l[d]; if (l[v]) S.vers = l[v]; S.anne = an !== "0"; caseAnne.checked = S.anne; calcule(); }};
}
