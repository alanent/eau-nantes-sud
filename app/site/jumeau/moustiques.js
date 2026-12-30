// La couche « Moustique tigre » : l'année où l'ARS a classé chaque commune, de 2018 à 2026, et un jardin imaginaire où l'on vide les petites eaux. Chargée au premier appui par couches.js.
// Les données (simulation/moustiques.json) et le dessin (simulation/jardin.svg) viennent de app/scripts/jumeau_moustiques.py. Règles : une année de classement n'est pas une arrivée ; « pas encore classée » ne veut pas dire « sans moustique » ; les cas de maladie sont ceux du département, jamais d'une commune, et leur note les suit toujours ; pas de carte de lieux de ponte.
import {adr} from "./adresses.js";
import {$, clip, el, json, listeOuverte} from "./outils.js";
import {choisit, panneau} from "./couches.js";
import {CALME, carteCommunes} from "./communes_teintes.js";
import {datesDe} from "./sources.js";

const AVANT = "#5b9a94", CETTE = "#e9bd55", PAS_ENCORE = "#cfcbbd", PAS = 1900, AN0 = 2018, AN1 = 2026;      // classée une année d'avant, cette année-là, pas encore ; PAS : la durée d'une année en lecture (ms). Un vert plus vif deviendrait gris à midi : l'écran ne sait pas le rendre
const S = (n, a, ...e) => { const o = document.createElementNS("http://www.w3.org/2000/svg", n); for (const [k, v] of Object.entries(a)) o.setAttribute(k, v); o.append(...e); return o; };
/** Où poser le point qui invite à toucher, dans les mesures du dessin (720 × 560). */
const POINTS = {coupelle: [152, 497], gamelle: [296, 501], seau: [490, 453], arrosoir: [624, 433], recuperateur: [450, 243], gouttiere: [222, 91], siphon: [328, 421]};

export function moustiques(outils) {
  const {demande, fiche} = outils; let D = null, C = null, dessin = "", attente = null, couche = null, vue = "carte", an = AN1, code = null, joue = false, tJ = 0, geste = null; const O = {}, FAITS = new Set();
  const A = el("aside", {id: "moustiques", hidden: true, "aria-label": "Moustique tigre"}), rappel = el("p", {id: "moustiquesDit", "aria-hidden": "true"}); $("couches").after(A, rappel);
  const K = carteCommunes(outils, {nom: "moustique tigre", A, teintes: [AVANT, CETTE, PAS_ENCORE], teinteDe: c => { const a = D.communes[c.code]; return a == null || a > an ? PAS_ENCORE : a === an ? CETTE : AVANT; }, montre: k => montre(k), choisie: () => !!code,
    avance() { if (joue && performance.now() - tJ > PAS) { tJ = performance.now(); if (an >= AN1 - 1) joue = false; regle(an + 1); } return joue; }});
  const feuille = (id, f) => $(id) || new Promise(ok => { const l = el("link", {id, rel: "stylesheet", href: adr(f)}); l.onload = l.onerror = ok; document.head.append(l); });
  const pret = () => attente ||= Promise.all([json(adr("simulation/moustiques.json")), fetch(adr("simulation/jardin.svg")).then(r => { if (!r.ok) throw new Error("jardin.svg"); return r.text(); }), import(adr("./simulation/preuves.js")), K.pret(), feuille("moustiquesStyle", "moustiques.css"), feuille("etsiStyle", "simulation/panneau.css")]).then(([d, j, p, c]) => { D = d; dessin = j; O.preuves = p; C = c; monte(); }).catch(e => { attente = null; throw e; });

  // ---------------------------------------------------------------- le panneau : deux onglets
  function monte() {
    const T = D.phrases; rappel.textContent = T.sous_carte;
    O.vues = el("div", {class: "vues", role: "group", "aria-label": "Carte ou jardin"}, ...[["carte", "La carte"], ["jardin", "Le jardin"]].map(([k, t]) => el("button", {type: "button", "data-vue": k, onclick: () => passe(k)}, t)));
    O.joue = el("button", {type: "button", onclick: () => { joue = !joue; if (joue && an === AN1) regle(AN0); tJ = performance.now(); bouton(); demande(); }}); O.an = el("input", {type: "range", min: AN0, max: AN1, step: 1, "aria-label": "Année", oninput: e => { joue = false; regle(+e.target.value); }}); O.dit = el("output", {});
    O.phrase = el("div", {class: "phrase", "aria-live": "polite"}); O.cles = el("ul", {class: "cles"}); O.hausse = el("p", {class: "encart"}, T.hausse_2026);
    O.commune = el("select", {id: "moustiquesCo", onchange: e => { if (e.target.value) montre(e.target.value); }}, el("option", {value: ""}, "Touchez ou choisissez"), ...C.map(c => el("option", {value: c.code}, c.nom)));
    const p = O.preuves.preuves(D.preuves); p.setAttribute("aria-label", "Sur quoi reposent la carte et le jardin"); for (const s of p.querySelectorAll("summary")) if (s.textContent === "Ce que le modèle rate") s.textContent = "Ce que la carte ne dit pas";
    O.carte = el("div", {class: "carte"}, O.phrase, el("div", {class: "annee"}, O.joue, O.an, O.dit), O.cles, el("p", {class: "note"}, T.sous_carte), O.hausse, el("div", {class: "champ-ligne"}, el("label", {for: "moustiquesCo"}, "Commune"), O.commune),
      el("button", {type: "button", class: "aller", onclick: () => passe("jardin", true)}, "Au jardin : sept gestes simples"),
      el("details", {}, el("summary", {}, "Et les maladies ?"), el("p", {}, T.cas), el("p", {class: "note"}, T.cas_note), el("p", {}, T.transmission)), el("div", {class: "etsi"}, p));
    O.jardin = jardin(); O.titre = el("h2", {}, T.titre);
    A.replaceChildren(el("div", {class: "tete"}, el("button", {class: "fermer", type: "button", "aria-label": "Retirer la couche Moustique tigre", title: "Retirer cette couche", onclick: ferme_}, "×"), O.titre, O.vues), O.carte, O.jardin); bouton(); }
  const bouton = () => { O.joue.textContent = joue ? "Pause" : "Lire"; O.joue.setAttribute("aria-label", joue ? "Arrêter la lecture des années" : "Faire défiler les années"); };
  const cles = () => [[AVANT, `Classée avant ${an}`], [CETTE, `Classée en ${an}`], [PAS_ENCORE, "Pas encore classée. Cela ne veut pas dire « sans moustique »"]].map(([c, t]) => el("li", {}, el("i", {style: "background:" + c}), t));
  /** La phrase de l'année : son nombre en grand, puis les communes de l'année. */
  function dit() {
    const [, n, suite, reste = ""] = D.phrases.annees[an].match(/^(\S+) (.*?\.)(?: (.*))?$/); O.phrase.replaceChildren(el("p", {}, el("b", {class: "gros"}, n), " ", suite), reste && el("p", {class: "neuves"}, reste)); O.phrase.setAttribute("aria-live", joue ? "off" : "polite");
    O.an.value = an; O.an.setAttribute("aria-valuetext", String(an)); O.dit.textContent = an; O.cles.replaceChildren(...cles()); O.hausse.hidden = an !== AN1; if (O.menu?.isConnected) O.menu.replaceChildren(...menu()); lie(); if (code) remplit(); }
  function regle(a, net) { an = clip(a, AN0, AN1); dit(); K.peint(net); if (!joue) bouton(); }
  const lie = () => { couche.lien = `${couche.id}-${vue === "carte" ? "carte-" + an : "jardin"}`; };
  /** Passe d'un onglet à l'autre ; clavier : le bouton choisi disparaît, le focus suit. */
  function passe(v, clavier) {
    vue = v; joue = false; bouton(); A.classList.toggle("au-jardin", v === "jardin"); O.carte.hidden = v !== "carte"; O.jardin.hidden = v !== "jardin"; for (const b of O.vues.children) b.setAttribute("aria-pressed", String(b.dataset.vue === v)); A.scrollTop = 0; lie(); if (v === "jardin" && code) $("fiche").hidden = true;
    if (clavier) O.vues.querySelector("[aria-pressed=true]").focus(); if (K.ouvert && v === "carte") K.cadree ? K.recadre() : K.recule(); demande(); }

  // ---------------------------------------------------------------- le jardin : sept petites eaux, un geste pour chacune
  function jardin() {
    const T = D.phrases, cadre = el("div", {class: "jardin", html: dessin}), s = cadre.querySelector("svg"); s.setAttribute("role", "group"); s.setAttribute("aria-label", "Un jardin dessiné, avec sept petites eaux à toucher"); O.svg = s; O.objets = {}; O.boutons = {};
    for (const g of D.gestes) { const o = s.getElementById(g.id), [x, y] = POINTS[g.id]; o.classList.add("objet"); o.setAttribute("tabindex", "0"); o.setAttribute("role", "button"); o.setAttribute("aria-label", g.nom); o.setAttribute("aria-pressed", "false"); o.onclick = () => fait(g.id); o.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fait(g.id); } };
      const z = o.querySelector(".zone"); o.append(S("rect", {class: "contour", x: z.getAttribute("x"), y: z.getAttribute("y"), width: z.getAttribute("width"), height: z.getAttribute("height"), rx: 14}), S("g", {class: "invite", transform: `translate(${x} ${y})`}, S("circle", {class: "onde", r: 11}), S("circle", {class: "rond", r: 7})), S("g", {class: "coche", transform: `translate(${x} ${y})`}, S("circle", {r: 13}), S("path", {d: "M-6 .5L-1.6 5L6.4-4.6"}))); O.objets[g.id] = o;
      O.boutons[g.id] = el("button", {type: "button", "aria-pressed": "false", onclick: () => fait(g.id)}, g.nom); }
    const fleur = (x, y, c, i) => S("g", {transform: `translate(${x} ${y})`}, S("g", {class: "eclot", style: `--i:${i}`}, S("path", {d: "M0 2V20", stroke: "#6f9a63", "stroke-width": 2.6, "stroke-linecap": "round"}), ...[0, 72, 144, 216, 288].map(r => S("ellipse", {cx: 0, cy: -6, rx: 4.2, ry: 6, fill: c, transform: `rotate(${r})`})), S("circle", {r: 3.4, fill: "#f0c35c"}))), aile = (x, y) => S("path", {d: `M0 0Q${6 * x} ${-15 * y} ${15 * x} ${-9 * y}Q${15 * x} ${2 * y} 0 0`});
    s.append(S("g", {class: "fete", "aria-hidden": "true"}, ...[[524, 372, "#f3c3cf"], [560, 520, "#fdf6ea"], [598, 534, "#f6d78f"], [690, 512, "#f3c3cf"], [540, 348, "#fdf6ea"], [702, 372, "#f6d78f"]].map((f, i) => fleur(...f, i)), S("path", {class: "coeur", d: "M228 396q-9-6-6-11q3.500-3.500 6 1q2.500-4.500 6-1q3 5-6 11z", fill: "#e39aa6"}), S("g", {class: "vole"}, S("g", {class: "ailes", fill: "#f1b65c"}, aile(1, 1), aile(-1, 1), aile(.8, -.8), aile(-.8, -.8)), S("path", {d: "M0-6V7", stroke: "#5b4a3c", "stroke-width": 2.4, "stroke-linecap": "round"}))));
    O.carteG = el("div", {class: "geste", "aria-live": "polite"}); O.compte = el("p", {class: "compte"}); O.jauge = el("div", {class: "gouttes", "aria-hidden": "true"}, ...D.gestes.map(() => el("i"))); O.refaire = el("button", {type: "button", class: "refaire", onclick: () => { FAITS.clear(); geste = null; montreJardin(); O.boutons[D.gestes[0].id].focus({preventScroll: true}); }}, "Recommencer");
    return el("div", {class: "scene", hidden: true}, el("div", {class: "image"}, cadre, el("p", {class: "note imaginaire"}, T.jardin_note)), el("div", {class: "texte"}, el("div", {class: "rang-jauge"}, O.jauge, O.compte, O.refaire), O.carteG, el("div", {class: "boutons", role: "group", "aria-label": "Les sept petites eaux"}, ...Object.values(O.boutons)), el("p", {class: "note"}, T.limite_gestes), el("details", {}, el("summary", {}, "Pourquoi ces gestes ?"), el("p", {}, T.pourquoi)))); }
  /** Un geste fait : l'eau disparaît du dessin, la carte dit quoi faire et qui le dit. Toucher de nouveau redonne le geste, sans remettre l'eau. Si le geste est hors de l'écran, le panneau y va. */
  function fait(id) { const neuf = !FAITS.has(id); FAITS.add(id); geste = id; montreJardin(neuf); const a = A.getBoundingClientRect(), r = O.carteG.getBoundingClientRect(); if (neuf && (innerWidth <= 760 || r.bottom > a.bottom)) O.carteG.scrollIntoView({block: "nearest", behavior: CALME ? "auto" : "smooth"}); }
  function montreJardin(neuf) {
    const n = FAITS.size, g = D.gestes.find(q => q.id === geste), tout = n === D.gestes.length, T = D.phrases; for (const q of D.gestes) { const o = O.objets[q.id], f = FAITS.has(q.id); o.classList.toggle("fait", f); o.classList.toggle("la", q.id === geste); o.setAttribute("aria-pressed", String(f)); O.boutons[q.id].setAttribute("aria-pressed", String(f)); O.boutons[q.id].classList.toggle("la", q.id === geste); }
    if (neuf && g && !CALME) { const o = O.objets[geste]; o.classList.remove("saute"); o.getBoundingClientRect(); o.classList.add("saute"); } O.svg.classList.toggle("tout", tout); [...O.jauge.children].forEach((i, k) => i.classList.toggle("bue", k < n)); O.compte.textContent = `${n} sur ${D.gestes.length}`; O.refaire.hidden = !n;
    O.carteG.classList.toggle("gagne", tout); O.carteG.replaceChildren(...(g ? [el("h3", {}, g.nom), el("p", {class: "quoi"}, g.geste), el("p", {}, g.plus), el("p", {class: "note"}, g.dit_par.length > 1 ? "Sources : " : "Source : ", ...g.dit_par.flatMap(([u, t], i) => [i ? " · " : "", O.preuves.lien(u, t)])), ...(tout ? [el("p", {class: "bravo"}, T.tout_fait)] : [])] : [el("h3", {}, "Un petit tour du jardin"), el("p", {class: "quoi"}, T.jardin)])); }

  // ---------------------------------------------------------------- la fiche d'une commune : son année de classement, rien d'autre
  function remplit() {
    if (!O.bloc?.isConnected || $("fiche").hidden) return oublie(); const a = D.communes[code], T = D.phrases; O.commune.value = code;
    O.bloc.replaceChildren(el("p", {class: "gros"}, el("i", {style: "background:" + (a == null || a > an ? PAS_ENCORE : a === an ? CETTE : AVANT)}), a == null ? "Pas encore classée" : T.classee.replace("{annee}", a).replace(/\.$/, "")), el("p", {}, a == null ? T.non_classee : T.sous_carte), a > an ? el("p", {class: "note"}, `La carte montre ${an} : cette commune n'était pas encore classée.`) : "", el("button", {type: "button", class: "action", onclick: () => passe("jardin", true)}, "Voir les gestes au jardin")); }
  function montre(k) { const c = C.find(q => q.code === k); if (!c) return; code = k; if (vue === "jardin") passe("carte"); code = k; O.bloc = el("div", {class: "moustiques-fiche"}); fiche(c.nom, [], null, null, O.bloc); remplit(); K.recadre(); }
  /** La fiche est fermée, ou une autre a pris sa place : la liste des communes revient à « Touchez ou choisissez », et la carte reprend la place libérée. */
  function oublie() { if (code && (!O.bloc?.isConnected || $("fiche").hidden)) { code = null; O.commune.value = ""; } if (vue === "carte") K.libere(); }
  new MutationObserver(oublie).observe($("fiche"), {attributes: true, attributeFilter: ["hidden"], childList: true});

  // ---------------------------------------------------------------- ouvrir, fermer
  function ouvre(c) {
    couche = c; K.prepare(); const [v, a] = c.choix || [], lien = !!c.choix; if (v === "carte" || v === "jardin") vue = v; if (/^20\d\d$/.test(a || "")) an = clip(+a, AN0, AN1); c.choix = null;
    regle(an, true); montreJardin(); passe(vue); K.ouvre(!lien && vue === "carte"); }
  const ferme = autre => K.ferme(autre, () => { joue = false; if (code && O.bloc?.isConnected) $("fiche").hidden = true; code = null; O.commune.value = ""; couche.lien = null; bouton(); });
  const ferme_ = () => { if (K.ouvert) choisit(couche.id); };
  A.addEventListener("keydown", e => { if (e.key === "Escape" && !listeOuverte(e.target)) { e.stopPropagation(); ferme_(); } });
  const menu = () => [el("p", {class: "note"}, D.phrases.annees[an]), el("ul", {class: "puces"}, ...cles()), el("p", {class: "note"}, D.phrases.sous_carte)], va = () => { panneau(false); O.vues.querySelector("[aria-pressed=true]").focus(); };
  return {pret, ouvre, ferme, garde: K.garde, montre: va,
    /** Dans le menu des couches : la phrase de l'année, les teintes, et le retour au panneau. */
    legende: () => [(O.menu = el("div", {class: "vive"}, ...menu())), el("button", {type: "button", class: "reglages", onclick: va}, "Les années et le jardin"), el("p", {class: "note"}, datesDe(couche.id))]};
}
