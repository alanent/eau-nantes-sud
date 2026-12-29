// La couche « Délinquance enregistrée » : les 24 communes teintées selon le taux d'un seul indicateur, de 2016 à 2025. Chargée au premier appui par couches.js.
// Les données (couches/delinquance.json) viennent de app/scripts/jumeau_delinquance.py. Règles : jamais de total ni de classement, « non publié » veut dire qu'on ne sait pas, rien sous la commune, et la phrase d'avertissement reste toujours visible.
import * as THREE from "three";
import {$, VER, clip, dansPoly, el, fmt, json, listeOuverte} from "./outils.js";
import {U} from "./matieres.js";
import {bascule, choisit, etatCouches, panneau} from "./couches.js";
import {donnees} from "./metropole_communes.js";
import {datesDe} from "./sources.js";

const TEINTES = ["#e3d8f4", "#c0a8e4", "#9875cd", "#6d47ab", "#3f2175"], GRIS = "#a9aaa6", CALME = matchMedia("(prefers-reduced-motion: reduce)").matches, PAS = 1700, FONDU = .5, CLARTE = 1.2;      // une seule teinte, du clair au foncé ; PAS : la durée d'une année en lecture (ms) ; FONDU : le passage d'une année à l'autre (s)
/** Les couleurs de la légende, telles qu'elles doivent sortir à l'écran : on remonte l'étalonnage de scene.js et la courbe ACES de three.js, pour qu'à midi comme à minuit une commune ait la teinte de sa case. */
const M1 = [[.59719, .35458, .04823], [.076, .90834, .01566], [.0284, .13383, .83777]], M2 = [[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]], par = (M, v) => M.map(l => l[0] * v[0] + l[1] * v[1] + l[2] * v[2]);
function sortie(x, e, k) { const g = e.uGain.value, c = [x[0] * g.x, x[1] * g.y, x[2] * g.z], l = .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; return par(M2, par(M1, c.map(v => .18 * (Math.max(l + (v - l) * e.uSat.value, 0) / .18) ** e.uCon.value * k / .6)).map(v => (v * (v + .0245786) - .000090537) / (v * (.983729 * v + .432951) + .238081))).map(v => clip(v, 1e-4, 1)); }
function avant(but, e, k) { let x = [...but]; for (let i = 0; i < 60; i++) { const s = sortie(x, e, k); x = x.map((v, j) => clip(v * (but[j] / s[j]) ** .7, 1e-5, 20)); } return x; }
const maj = t => t[0].toUpperCase() + t.slice(1), S = (n, a, ...e) => { const o = document.createElementNS("http://www.w3.org/2000/svg", n); for (const [k, v] of Object.entries(a)) o.setAttribute(k, v); o.append(...e); return o; };

/** Les contours fermés de chaque commune, bout à bout depuis les limites partagées de communes.json : [[contour, trous…]…], en mètres de la scène (x, z). */
function contours(d) {
  const L = d.arcs.map(([a, b, q]) => { const p = []; let x = 0, y = 0; for (let i = 0; i < q.length; i += 3) { x += q[i]; y += q[i + 1]; p.push([x, -y]); } return {a, b, p}; }), cle = p => p[0] + "," + p[1];
  return d.communes.map((_, i) => { const reste = L.filter(l => l.a === i || l.b === i).map(l => l.p), R = []; while (reste.length) { let r = [...reste.pop()]; for (let k; cle(r[0]) !== cle(r.at(-1)) && (k = reste.findIndex(p => cle(p[0]) === cle(r.at(-1)) || cle(p.at(-1)) === cle(r.at(-1)))) >= 0;) { const p = reste.splice(k, 1)[0]; r = r.concat((cle(p[0]) === cle(r.at(-1)) ? p : [...p].reverse()).slice(1)); } r.pop(); if (r.length > 2) R.push(r); }
    const pere = r => R.find(q => q !== r && dansPoly(r[0][0] + .01, r[0][1] + .01, q)); return R.filter(r => !pere(r)).map(r => [r, ...R.filter(q => pere(q) === r)]); }); }

export function delinquance({etat, demande, V, LIM, dmax, auCiel, auSol, fiche, sous, aide, enMesure}) {
  const {R, cam} = etat; let D = null, C = null, P = null, attente = null, sud = LIM[3], couche = null, ouvert = false, G = null, rt = null, scene = null, mat = null, cadre = null, ind = null, an = 0, code = null, joue = false, tJ = 0, fondu = 1, tenue = null, retour = null, garde = null, vue = null, serre = false, caches = [];
  const A = el("aside", {id: "delinq", hidden: true, "aria-label": "Délinquance enregistrée"}), rappel = el("p", {id: "delinqDit", "aria-hidden": "true"}), oeil = new THREE.Camera(), de = new Float32Array(72), vers = new Float32Array(72); const O = {}; $("couches").after(A, rappel);
  const pret = () => attente ||= Promise.all([json("couches/delinquance.json" + VER), donnees(), $("delinqStyle") || new Promise(ok => { const l = el("link", {id: "delinqStyle", rel: "stylesheet", href: "delinquance.css" + VER}); l.onload = l.onerror = ok; document.head.append(l); })]).then(([d, c]) => { D = d; for (const o of [D.textes, ...D.indicateurs]) for (const k in o) if (typeof o[k] === "string") o[k] = o[k].replace(/(\d) (\d{3}|%|h\b)/g, "$1\u00a0$2"); C = c.communes; P = contours(c); ind ||= D.indicateurs[0]; an = D.annees.length - 1; monte(); }).catch(e => { attente = null; throw e; });

  // ---------------------------------------------------------------- les teintes : les 24 communes dessinées dans une image, que la ville lit comme les autres couches
  const valeur = (c, k = an) => { const v = D.valeurs[ind.id][c]; return {n: v[0][k], t: v[1][k]}; }, classe = t => ind.bornes.filter(b => t >= b).length;
  /** Le taux écrit : un chiffre de plus quand l'arrondi le ferait changer de classe (3,98 et non 4,0), pour que la fiche, la teinte et la légende disent la même chose. */
  const taux = t => { const a = fmt(t, ind.dec); return classe(+a.replace(",", ".")) === classe(t) ? a : fmt(t, 2); };
  function prepare() {
    const T = [], K = []; let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (const L of P) for (const [r] of L) for (const [x, z] of r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); } cadre = {x0: x0 - 200, z0: z0 - 200, l: x1 - x0 + 400, h: z1 - z0 + 400};
    P.forEach((L, i) => { for (const [r, ...t] of L) { const v = [r, ...t].map(q => q.map(p => new THREE.Vector2(...p))), tout = v.flat(); for (const f of THREE.ShapeUtils.triangulateShape(v[0], v.slice(1))) for (const k of f) { T.push((tout[k].x - cadre.x0) / cadre.l * 2 - 1, (tout[k].y - cadre.z0) / cadre.h * 2 - 1, 0); K.push(i); } } });
    G = new THREE.BufferGeometry(); G.setAttribute("position", new THREE.Float32BufferAttribute(T, 3)); G.setAttribute("rang", new THREE.Float32BufferAttribute(K, 1));
    mat = new THREE.ShaderMaterial({uniforms: {uC: {value: Array.from({length: 24}, () => new THREE.Color())}}, side: THREE.DoubleSide, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: "attribute float rang; uniform vec3 uC[24]; varying vec3 vC; void main() { vC = uC[int(rang + .5)]; gl_Position = vec4(position, 1.); }", fragmentShader: "varying vec3 vC; void main() { gl_FragColor = vec4(vC, 1.); }"});
    const o = new THREE.Mesh(G, mat); o.frustumCulled = false; scene = new THREE.Scene(); scene.add(o); const l = etat.rendu.econome || Math.min(innerWidth, innerHeight) < 600 ? 2048 : 4096;
    rt = new THREE.WebGLRenderTarget(l, Math.round(l * cadre.h / cadre.l), {depthBuffer: false, type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, anisotropy: 4}); }
  function dessine() { const u = fondu * fondu * (3 - 2 * fondu), L = mat.uniforms.uC.value; for (let i = 0; i < C.length; i++) L[i].setRGB(...[0, 1, 2].map(k => de[3 * i + k] + (vers[3 * i + k] - de[3 * i + k]) * u));
    const av = R.getRenderTarget(), fond = R.getClearColor(new THREE.Color()), al = R.getClearAlpha(), auto = R.autoClear; R.autoClear = true; R.setRenderTarget(rt); R.setClearColor(0x808080, 0); R.clear(); R.render(scene, oeil); R.setRenderTarget(av); R.setClearColor(fond, al); R.autoClear = auto; }
  const teinte = new THREE.Color(), JUSTES = new Map(); let lumiere = "";
  /** Les teintes suivent l'heure et le temps qu'il fait ; vrai si elles ont changé. */
  function etalonne() { const e = etat.etal, k = R.toneMappingExposure, l = [k, e.uSat.value, ...e.uGain.value].map(v => v.toFixed(3)).join(); if (l === lumiere) return false; lumiere = l; for (const h of [...TEINTES, GRIS]) { teinte.set(h); JUSTES.set(h, avant([teinte.r, teinte.g, teinte.b], e, k)); } return true; }
  function peint(net) { const u = fondu * fondu * (3 - 2 * fondu); for (let i = 0; i < 72; i++) de[i] += (vers[i] - de[i]) * u; C.forEach((c, i) => { const {t} = valeur(c.code); vers.set(JUSTES.get(t == null ? GRIS : TEINTES[classe(t)]), 3 * i); }); if (net || CALME) de.set(vers); fondu = net || CALME ? 1 : 0; dessine(); demande(); }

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
  function regle(i, k, net) { ind = i || ind; an = clip(k, 0, D.annees.length - 1); dit(); peint(net); if (!joue) bouton(); }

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
  function montre(k) { const c = C.find(q => q.code === k); if (!c) return; code = k; O.bloc = el("div", {class: "delinq-fiche"}); O.bloc.onpointermove = e => { if (O.glisse) O.va?.(e); }; O.bloc.onpointerup = O.bloc.onpointercancel = () => { O.glisse = false; }; fiche(c.nom, [], null, null, O.bloc); remplit(); if (!bouge()) cadrage(); }
  /** La fiche est fermée, ou une autre a pris sa place : la liste des communes revient à « Touchez ou choisissez », et la carte reprend la place libérée. */
  function oublie() { if (code && (!O.bloc?.isConnected || $("fiche").hidden)) { code = null; O.commune.value = ""; } if (ouvert && serre && $("fiche").hidden && !bouge()) cadrage(); }
  new MutationObserver(oublie).observe($("fiche"), {attributes: true, attributeFilter: ["hidden"], childList: true});
  /** De très haut, le regard dépasse la portée de « sous » : le sol y est pris à plat, à 20 m d'altitude. */
  const auPlan = (px, py) => { const o = cam.position, d = new THREE.Vector3(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2, .5).unproject(cam).sub(o), t = (20 - o.y) / d.y; return t > 0 ? d.multiplyScalar(t).add(o) : null; };
  const branchee = {nom: "délinquance",
    /** De haut, un clic donne la commune touchée ; un nom posé par-dessus ne l'emporte que si la commune touchée montre aussi le sien : sinon les petites ne s'ouvriraient jamais. De près, le clic revient aux bâtiments et aux rues, sauf sur le nom d'une commune. « Mesurer » passe avant ; de très haut il ne trouve pas le sol, avec ou sans la couche, et on le dit. */
    clic(px, py) { if (!ouvert || etat.monde || etat.simu || V.mode !== "ciel") return false; if (enMesure()) { if (V.d >= 2500) aide("D'aussi haut, « Mesurer » ne trouve pas le sol. Approchez-vous."); return false; } const M = etat.metropole?.communes, p = V.d < 2500 ? null : sous(px, py) || auPlan(px, py), i = p ? P.findIndex(L => L.some(([r, ...t]) => dansPoly(p.x, p.z, r) && !t.some(q => dansPoly(p.x, p.z, q)))) : -1; const n = i < 0 ? M?.nomSous(px, py) : M?.nomme(C[i].code) && M.nomSous(px, py, 0) || C[i]; if (!n) return false; montre(n.code); return true; },
    anime(dt) { if (!ouvert) return false; U.uFixe.value.set(.92 - .22 * clip((9000 - V.d) / 7000, 0, 1) * (1 - clip(U.uNuit.value, 0, 1)), CLARTE); if (etalonne()) peint(true); const l = etat.metropole?.communes; if (l && l !== tenue) { tenue = l; l.tient?.(true); } if (fondu < 1) { fondu = Math.min(1, fondu + dt / FONDU); dessine(); }
      if (joue && performance.now() - tJ > PAS) { tJ = performance.now(); if (an >= D.annees.length - 2) joue = false; regle(ind, an + 1); } return joue || fondu < 1; }};

  // ---------------------------------------------------------------- ouvrir, fermer
  /** Vrai si le visiteur a quitté la vue que la couche avait choisie. */
  const bouge = () => !vue || V.mode !== "ciel" || Math.hypot(V.x - vue.x, V.z - vue.z) >= 1 || Math.abs(V.d - vue.d) >= 1 || Math.abs(Math.sin((V.yaw - vue.yaw) / 2)) > .01 || Math.abs(V.pitch - vue.pitch) > .01;
  /** Ouvre la couche : retient d'où l'on vient (ou d'où l'on venait avant « Et si… ? »), puis recule. */
  function recule() { retour = garde || {...V}; garde = null; cadrage(); }
  /** Montre les 24 communes dans la place que laissent le panneau et, sur un écran assez large, la fiche d'une commune. */
  function cadrage() {
    const tel = innerWidth <= 760, a = A.getBoundingClientRect(), g = tel ? 8 : a.right + 16, f = !tel && code ? $("fiche").getBoundingClientRect().left - 16 : 0; serre = f - g > 300;
    const d = tel ? innerWidth - 8 : serre ? f : innerWidth - 84, h = tel ? 104 : Math.max(74, $("actives").getBoundingClientRect().bottom + 10), b = tel ? a.top - 10 : innerHeight - ($("barre").offsetHeight + 34), pitch = 1.3, s = Math.max(cadre.l / (d - g), cadre.h * Math.sin(pitch) / Math.max(b - h, 120)), rap = 2 * Math.tan(cam.fov * Math.PI / 360) / innerHeight, D_ = Math.min(s / rap, Math.max(dmax(), 9e4)), e = D_ * rap;
    const o = {x: cadre.x0 + cadre.l / 2 - ((g + d) / 2 - innerWidth / 2) * e, z: cadre.z0 + cadre.h / 2 - ((h + b) / 2 - innerHeight / 2) * e / Math.sin(pitch), d: D_, yaw: 0, pitch}; LIM[4] = D_; auCiel(o); vue = o; }
  function ouvre(c) {
    couche = c; const nouveau = !ouvert; ouvert = true; LIM[3] = 2e4;      // au téléphone, le panneau tient le bas de l'écran : on vise plus au sud pour que les communes restent au-dessus
    const [i, a] = c.choix || [], q = D.indicateurs.find(x => x.id === i); if (q) { ind = q; an = Math.max(0, D.annees.indexOf(+a)); if (!D.annees.includes(+a)) an = D.annees.length - 1; } if (!rt) prepare(); etalonne();
    regle(ind, an, true); U.uCarte.value = rt.texture; U.uCadre.value.set(cadre.x0, cadre.z0, cadre.l, cadre.h); U.uMode.value = 4;      // mode 4 : hors des 24 communes, le paysage garde ses couleurs
    if (nouveau) { etat.ajouts.unshift(branchee); for (const id of ["transport", "points"]) if (etatCouches.ajout[id]?.visible) { caches.push([id, etatCouches.parClic.delete(id)]); bascule(id, false, false); } }      // les lignes et les points brouilleraient les teintes : ils reviennent à la fermeture
    $("fiche").hidden = true; panneau(false); A.hidden = false; A.scrollTop = 0; if (!c.choix) recule(); c.choix = null; demande(); }
  function ferme(autre) {
    const si = document.body.classList.contains("simule"); if (!ouvert) { if (autre && !si) garde = null; return; } const v = retour, reste = bouge(); garde = si ? reste ? {...V} : v : null; ouvert = joue = serre = false; LIM[3] = sud; LIM[4] = 0; const f = A.contains(document.activeElement); A.hidden = true; if (code && O.bloc?.isConnected) $("fiche").hidden = true; code = null; O.commune.value = ""; couche.lien = null; bouton(); if (f) $("vue").focus({preventScroll: true}); tenue?.tient?.(false); tenue = null; const k = etat.ajouts.indexOf(branchee); if (k >= 0) etat.ajouts.splice(k, 1);
    for (const [id, clic] of caches) if (!etatCouches.parClic.has(id)) { bascule(id, true, false); if (clic) etatCouches.parClic.add(id); } caches = []; U.uFixe.value.set(0, 0); rt.dispose(); G.dispose(); mat.dispose(); rt = null; fondu = 1;
    if (v && !reste && !etat.simu && !si) { if (v.mode === "sol") auSol(v.px, v.pz, v.ry, v.rp); else { const {x, z, d, yaw, pitch} = v; auCiel({x, z, d, yaw, pitch}); } } else if (V.d > dmax()) V.d = dmax(); retour = vue = null; demande(); }      // la vue d'avant revient, sauf si le visiteur a bougé entre-temps
  const ferme_ = () => { if (ouvert) choisit(couche.id); };
  A.addEventListener("keydown", e => { if (e.key === "Escape" && !listeOuverte(e.target)) { e.stopPropagation(); ferme_(); } });
  return {pret, ouvre, ferme,
    /** La page s'ouvre sur un lien vers cette couche : les lignes et les points de l'ouverture attendent sa fermeture. */
    garde(id) { if (!ouvert || id === "trafic") return false; caches.push([id, false]); return true; },
    montre() { panneau(false); O.ind.focus(); },
    /** Dans le menu des couches : la phrase, les teintes, et le retour aux réglages. */
    legende: () => [el("p", {class: "note"}, D.textes.toujours), (O.menu = el("div", {class: "vive"}), vive(), O.menu), el("button", {type: "button", class: "reglages", onclick: () => { panneau(false); O.ind.focus(); }}, "Choisir l'indicateur et l'année"), el("p", {class: "note"}, D.textes.echelle), el("p", {class: "note"}, datesDe(couche.id))]};
}
