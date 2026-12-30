// La couche « Délinquance enregistrée » : les 24 communes teintées selon le taux d'un seul indicateur, de 2016 à 2025. Chargée au premier appui par couches.js.
// Les données (couches/delinquance.json) viennent de app/scripts/jumeau_delinquance.py. Règles : jamais de total ni de classement, « non publié » veut dire qu'on ne sait pas, rien sous la commune, et la phrase d'avertissement reste toujours visible.
import {adr} from "./adresses.js";
import {$, clip, el, fmt, json, listeOuverte} from "./outils.js";
import {choisit, panneau} from "./couches.js";
import {carteCommunes} from "./communes_teintes.js";
import {datesDe} from "./sources.js";

const TEINTES = ["#e3d8f4", "#c0a8e4", "#9875cd", "#6d47ab", "#3f2175"], GRIS = "#a9aaa6", PAS = 1700;      // une seule teinte, du clair au foncé ; PAS : la durée d'une année en lecture (ms). Le coloriage lui-même est dans communes_teintes.js
const maj = t => t[0].toUpperCase() + t.slice(1), S = (n, a, ...e) => { const o = document.createElementNS("http://www.w3.org/2000/svg", n); for (const [k, v] of Object.entries(a)) o.setAttribute(k, v); o.append(...e); return o; };

export function delinquance(outils) {
  const {demande, fiche} = outils; let D = null, C = null, attente = null, couche = null, ind = null, an = 0, code = null, joue = false, tJ = 0;
  const A = el("aside", {id: "delinq", hidden: true, "aria-label": "Délinquance enregistrée"}), rappel = el("p", {id: "delinqDit", "aria-hidden": "true"}); const O = {}; $("couches").after(A, rappel);
  const K = carteCommunes(outils, {nom: "délinquance", A, teintes: [...TEINTES, GRIS], teinteDe: c => { const {t} = valeur(c.code); return t == null ? GRIS : TEINTES[classe(t)]; }, montre: k => montre(k), choisie: () => !!code,
    avance() { if (joue && performance.now() - tJ > PAS) { tJ = performance.now(); if (an >= D.annees.length - 2) joue = false; regle(ind, an + 1); } return joue; }});
  const pret = () => attente ||= Promise.all([json(adr("couches/delinquance.json")), K.pret(), $("delinqStyle") || new Promise(ok => { const l = el("link", {id: "delinqStyle", rel: "stylesheet", href: adr("delinquance.css")}); l.onload = l.onerror = ok; document.head.append(l); })]).then(([d, c]) => { D = d; for (const o of [D.textes, ...D.indicateurs]) for (const k in o) if (typeof o[k] === "string") o[k] = o[k].replace(/(\d) (\d{3}|%|h\b)/g, "$1\u00a0$2"); C = c; ind ||= D.indicateurs[0]; an = D.annees.length - 1; monte(); }).catch(e => { attente = null; throw e; });

  // ---------------------------------------------------------------- les valeurs
  const valeur = (c, k = an) => { const v = D.valeurs[ind.id][c]; return {n: v[0][k], t: v[1][k]}; }, classe = t => ind.bornes.filter(b => t >= b).length;
  /** Le taux écrit : un chiffre de plus quand l'arrondi le ferait changer de classe (3,98 et non 4,0), pour que la fiche, la teinte et la légende disent la même chose. */
  const taux = t => { const a = fmt(t, ind.dec); return classe(+a.replace(",", ".")) === classe(t) ? a : fmt(t, 2); };

  // ---------------------------------------------------------------- le panneau
  const pour = () => `pour 1\u00a0000 ${ind.pour}`, dates = d => { const [a, m, j] = d.split("-").map(Number); return new Date(a, m - 1, j).toLocaleDateString("fr-FR", {day: "numeric", month: "long", year: "numeric"}); };
  const bornes = () => { const f = v => fmt(v, v % 1 ? String(v).split(".")[1].length : 0), b = ind.bornes; return [`moins de ${f(b[0])}`, ...b.slice(1).map((v, i) => `${f(b[i])} à ${f(v)}`), `${f(b.at(-1))} et plus`]; };
  function monte() {
    const T = D.textes, groupes = [...new Set(D.indicateurs.map(i => i.groupe))]; rappel.textContent = T.toujours;
    O.ind = el("select", {id: "delinqInd", onchange: e => regle(D.indicateurs.find(i => i.id === e.target.value), an)}, ...groupes.map(g => el("optgroup", {label: g}, ...D.indicateurs.filter(i => i.groupe === g).map(i => el("option", {value: i.id}, i.nom)))));
    O.joue = el("button", {type: "button", onclick: () => { joue = !joue; if (joue && an === D.annees.length - 1) regle(ind, 0); tJ = performance.now(); bouton(); demande(); }});
    O.an = el("input", {type: "range", min: 0, max: D.annees.length - 1, step: 1, "aria-label": "Année", oninput: e => { joue = false; regle(ind, +e.target.value); }}); O.dit = el("output", {}); O.legende = el("div", {class: "echelle"}); O.publie = el("p", {class: "note"}); O.note = el("p", {}); O.date = el("p", {}); O.exact = el("p", {}); O.centre = el("p", {}, T.ville_centre);
    O.commune = el("select", {id: "delinqCo", onchange: e => { if (e.target.value) montre(e.target.value); }}, el("option", {value: ""}, "Touchez ou choisissez"), ...C.map(c => el("option", {value: c.code}, c.nom)));
    const s = D.source; A.replaceChildren(el("div", {class: "tete"}, el("button", {class: "fermer", type: "button", "aria-label": "Retirer la couche Délinquance enregistrée", title: "Retirer cette couche", onclick: ferme_}, "×"), el("h2", {}, T.titre), el("p", {class: "avert"}, T.toujours)),
      el("label", {class: "champ", for: "delinqInd"}, "Indicateur"), O.ind, el("div", {class: "annee"}, O.joue, O.an, O.dit), O.legende, O.publie, el("div", {class: "champ-ligne"}, el("label", {for: "delinqCo"}, "Commune"), O.commune),
      el("div", {class: "lire-avant"}, O.note, el("p", {}, T.echelle), O.centre), el("details", {}, el("summary", {}, "Comprendre ces chiffres"), O.exact, el("p", {}, T.separes), el("p", {}, T.non_publie_regle), O.date, el("p", {}, T.plaintes), el("p", {}, T.base)),
      el("p", {class: "note"}, `Source : ministère de l'Intérieur (SSMSI), chiffres produits le ${dates(s.produit)}, publiés le ${dates(s.publie)}. ${s.licence}. `, el("a", {href: s.page, target: "_blank", rel: "noopener"}, "Voir la source"))); bouton(); }
  const bouton = () => { O.joue.textContent = joue ? "Pause" : "Lire"; O.joue.setAttribute("aria-label", joue ? "Arrêter la lecture des années" : "Faire défiler les années"); };
  /** Combien de communes ont un chiffre, et combien de taux reposent sur peu de faits : la carte seule ne le montre pas. */
  function publie() { const L = C.map(c => valeur(c.code)), v = L.filter(q => q.t == null).length, p = L.filter(q => q.n > 0 && q.n < D.peu).length; return (v ? `Publié pour ${24 - v} communes sur 24.` : "Publié pour les 24 communes.") + (p ? ` Dans ${p} commune${p > 1 ? "s" : ""}, le taux repose sur 1 à ${D.peu - 1} faits : il varie beaucoup d'une année à l'autre.` : ""); }
  /** La légende du menu des couches suit elle aussi l'année qui défile. */
  const vive = () => O.menu.replaceChildren(el("p", {class: "note"}, `${ind.nom}, ${D.annees[an]}, ${pour()}`), el("ul", {class: "puces"}, ...[...bornes().map((t, i) => [maj(t), TEINTES[i]]), [D.textes.non_publie, GRIS]].map(([t, c]) => el("li", {}, el("i", {style: "background:" + c}), t))), el("p", {class: "note"}, publie()));
  /** Remplit ce qui dépend de l'indicateur et de l'année. */
  function dit() {
    const T = D.textes, b = bornes(); O.ind.value = ind.id; O.an.value = an; O.an.setAttribute("aria-valuetext", String(D.annees[an])); O.dit.textContent = D.annees[an]; O.note.textContent = ind.note; O.centre.hidden = !ind.visiteurs; O.date.textContent = T[ind.date]; O.exact.textContent = `Nom exact dans la base du ministère : « ${ind.officiel} ».`;
    O.legende.replaceChildren(el("p", {}, "Taux ", el("b", {}, pour()), `, en ${D.annees[an]}`), el("div", {class: "bande", role: "img", "aria-label": `Cinq teintes, de la plus claire à la plus foncée : ${b.join(", ")}`}, ...TEINTES.map((c, i) => el("i", {style: "background:" + c}, i < 4 ? el("span", {}, fmt(ind.bornes[i], ind.bornes[i] % 1 ? String(ind.bornes[i]).split(".")[1].length : 0)) : null))), el("p", {class: "vide"}, el("i", {style: "background:" + GRIS}), T.non_publie));
    O.publie.textContent = publie(); if (O.menu?.isConnected) vive(); couche.lien = `${couche.id}-${ind.id}-${D.annees[an]}`; if (code) remplit(); }
  function regle(i, k, net) { ind = i || ind; an = clip(k, 0, D.annees.length - 1); dit(); K.peint(net); if (!joue) bouton(); }

  // ---------------------------------------------------------------- la fiche d'une commune
  /** Les dix ans : un trait coupé là où rien n'est publié, jamais ramené à zéro. Glisser dessus change l'année. */
  function courbe(c) {
    const v = D.annees.map((_, k) => valeur(c.code, k).t), L = 268, h = 100, g = 30, d = 6, bas = 80, haut = 10, mx = Math.max(...v.filter(t => t != null), 0) || 1, X = k => g + 6 + k / (v.length - 1) * (L - g - d - 12), Y = t => bas - t / mx * (bas - haut), pas = X(1) - X(0); let p = "", w = false;
    const s = S("svg", {viewBox: `0 0 ${L} ${h}`, class: "courbe dix", role: "img", "aria-label": `${ind.nom}, ${pour()}. ` + D.annees.map((a, k) => `${a} : ${v[k] == null ? "non publié" : taux(v[k])}`).join(" ; ")});
    v.forEach((t, k) => { if (t == null) s.append(S("rect", {x: Math.max(X(k) - pas / 2, g), y: haut, width: Math.min(X(k) + pas / 2, L - d) - Math.max(X(k) - pas / 2, g), height: bas - haut, class: "trou"})); p += t == null ? "" : (w ? "L" : "M") + X(k).toFixed(1) + " " + Y(t).toFixed(1); w = t != null; }); s.append(S("line", {x1: g, x2: L - d, y1: haut, y2: haut, class: "grille"}), S("line", {x1: g, x2: L - d, y1: bas, y2: bas, class: "grille"}));
    if (p) s.append(S("text", {x: g - 6, y: haut + 4, "text-anchor": "end"}, taux(mx)), S("text", {x: g - 6, y: bas + 4, "text-anchor": "end"}, "0")); s.append(S("line", {x1: X(an), x2: X(an), y1: haut, y2: bas, class: "ici"}), S("path", {d: p}));
    v.forEach((t, k) => { if (t != null) s.append(S("circle", {cx: X(k), cy: Y(t), r: k === an ? 5 : 2.4, class: k === an ? "la" : "an"})); }); for (const k of new Set([0, v.length - 1, an])) if (k === an || Math.abs(k - an) > 1) s.append(S("text", {x: X(k), y: h - 5, "text-anchor": k === 0 ? "start" : k === v.length - 1 ? "end" : "middle", dx: k === 0 ? -6 : k === v.length - 1 ? 8 : 0, class: k === an ? "choisie" : ""}, D.annees[k]));
    const va = e => { const r = s.getBoundingClientRect(), k = clip(Math.round(((e.clientX - r.left) / r.width * L - X(0)) / pas), 0, v.length - 1); if (k !== an) { joue = false; regle(ind, k); } }; s.onpointerdown = e => { O.bloc.setPointerCapture?.(e.pointerId); O.glisse = true; va(e); }; O.va = va; return s; }
  function remplit() {
    const c = C.find(q => q.code === code), T = D.textes, {n, t} = valeur(code), a = D.annees[an], u = (k, l = ind.unite) => `${fmt(k)} ${l[k > 1 ? 1 : 0]}`, am = ind.dont && a >= ind.dont.depuis && n ? ind.dont.nombre[code][an] : undefined, trous = D.annees.some((_, k) => valeur(code, k).t == null);
    if (!O.bloc?.isConnected || $("fiche").hidden) return oublie(); O.commune.value = code; O.bloc.setAttribute("aria-live", joue ? "off" : "polite");
    O.bloc.replaceChildren(el("p", {class: "quoi"}, `${ind.nom}, ${a}`), ...(t == null ? [el("p", {class: "gros vide"}, "Non publié"), el("p", {}, `${maj(T.non_publie.replace(/^Non publié : /, ""))}.`), el("p", {class: "petit"}, T.non_publie_regle)] : [el("p", {class: "gros"}, taux(t), el("small", {}, " " + pour())), el("p", {}, `${u(n)} en ${a}${am === undefined ? "" : am === null ? ". Part des amendes forfaitaires : non publiée." : `, dont ${am ? fmt(am) : "aucune"} par amende forfaitaire`}`), n === 0 ? el("p", {class: "petit"}, T.zero) : n < D.peu ? el("p", {class: "peu"}, T.peu) : null].filter(Boolean)),
      courbe(c), trous ? el("p", {class: "petit trous"}, el("i", {}), T.trous) : "", el("p", {class: "petit tel"}, ind.note), ind.visiteurs && t != null ? el("p", {class: "petit"}, T.ville_centre) : "", el("p", {class: "avert"}, T.toujours)); }
  function montre(k) { const c = C.find(q => q.code === k); if (!c) return; code = k; O.bloc = el("div", {class: "delinq-fiche"}); O.bloc.onpointermove = e => { if (O.glisse) O.va?.(e); }; O.bloc.onpointerup = O.bloc.onpointercancel = () => { O.glisse = false; }; fiche(c.nom, [], null, null, O.bloc); remplit(); K.recadre(); }
  /** La fiche est fermée, ou une autre a pris sa place : la liste des communes revient à « Touchez ou choisissez », et la carte reprend la place libérée. */
  function oublie() { if (code && (!O.bloc?.isConnected || $("fiche").hidden)) { code = null; O.commune.value = ""; } K.libere(); }
  new MutationObserver(oublie).observe($("fiche"), {attributes: true, attributeFilter: ["hidden"], childList: true});

  // ---------------------------------------------------------------- ouvrir, fermer
  function ouvre(c) {
    couche = c; K.prepare(); const [i, a] = c.choix || [], q = D.indicateurs.find(x => x.id === i); if (q) { ind = q; an = Math.max(0, D.annees.indexOf(+a)); if (!D.annees.includes(+a)) an = D.annees.length - 1; }
    regle(ind, an, true); K.ouvre(!c.choix); c.choix = null; }
  const ferme = autre => K.ferme(autre, () => { joue = false; if (code && O.bloc?.isConnected) $("fiche").hidden = true; code = null; O.commune.value = ""; couche.lien = null; bouton(); });
  const ferme_ = () => { if (K.ouvert) choisit(couche.id); };
  A.addEventListener("keydown", e => { if (e.key === "Escape" && !listeOuverte(e.target)) { e.stopPropagation(); ferme_(); } });
  return {pret, ouvre, ferme,
    garde: K.garde,
    montre() { panneau(false); O.ind.focus(); },
    /** Dans le menu des couches : la phrase, les teintes, et le retour aux réglages. */
    legende: () => [el("p", {class: "note"}, D.textes.toujours), (O.menu = el("div", {class: "vive"}), vive(), O.menu), el("button", {type: "button", class: "reglages", onclick: () => { panneau(false); O.ind.focus(); }}, "Choisir l'indicateur et l'année"), el("p", {class: "note"}, D.textes.echelle), el("p", {class: "note"}, datesDe(couche.id))]};
}
