// Le curseur « avant / après » : une ligne verticale qu'on glisse entre deux cartes, à la souris, au doigt ou aux flèches. Chargé au premier usage (ilots.js).
// Il ne dessine que la ligne, sa poignée et les deux étiquettes. Les deux cartes sont dans une seule image, l'une au-dessus de l'autre ; la ville n'est rendue qu'une fois, et U.uCoupe (matieres.js) dit au nuanceur où passer de l'une à l'autre.
import {adr} from "./adresses.js";
import {clip, el} from "./outils.js";

/** ligne, poignee : les éléments de la page devant lesquels on les range, pour que le titre passe devant la ligne et que la poignée reste devant les noms des communes ; libre() : la place que laissent les panneaux [gauche, droite, haut, bas] ; bouge() : la ligne a changé de place ; quitte() : Échap sur la poignée. */
export function coupe({ligne, poignee, libre, bouge, quitte}) {
  let part = .5, zone = [0, innerWidth, 0, innerHeight], noms = [[], []], tient = null, larges = [];
  const cote = c => el("p", {class: c}, el("b", {}), el("small", {})), G = cote("g"), D = cote("d"), trait = el("i", {}), B = el("button", {type: "button", role: "slider", "aria-orientation": "horizontal", "aria-valuemin": 0, "aria-valuemax": 100});
  B.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 7l-5 5 5 5M15 7l5 5-5 5"/></svg>'; const F = el("div", {id: "coupeLigne", hidden: true}, trait), P = el("div", {id: "coupe", hidden: true}, G, D, B); ligne.before(F); poignee.before(P);
  const x = () => zone[0] + part * (zone[1] - zone[0]);
  function pose() { P.style.transform = F.style.transform = `translateX(${x()}px)`; const p = Math.round(part * 100), marge = innerWidth <= 760 ? 28 : 14; [G, D].forEach((n, i) => { const l = (i ? zone[1] - x() : x() - zone[0]) - marge, [tout, nom, bref] = larges[i] || [0, 0, 0]; n.className = `${i ? "d" : "g"}${l < bref ? " rien" : l < tout ? " court" : ""}`; const t = noms[i][l < nom ? 2 : 0]; if (n.firstChild.textContent !== t) n.firstChild.textContent = t; });      // une étiquette qui ne tient plus de son côté perd sa date, raccourcit son nom, puis s'efface : jamais coupée, jamais sur l'autre carte
    B.setAttribute("aria-valuenow", p); B.setAttribute("aria-valuetext", `${noms[0][0]} à gauche, sur ${p} % de la largeur ; ${noms[1][0]} à droite, sur ${100 - p} %`); }
  const va = p => { part = clip(p, 0, 1); pose(); bouge(); };
  for (const o of [B, trait]) {
    o.addEventListener("pointerdown", e => { if (e.button) return; e.preventDefault(); e.stopPropagation(); tient = e.clientX - x(); o.setPointerCapture(e.pointerId); B.focus({preventScroll: true}); P.classList.add("tenue"); });
    o.addEventListener("pointermove", e => { if (tient != null) va((e.clientX - tient - zone[0]) / (zone[1] - zone[0])); });
    for (const n of ["pointerup", "pointercancel", "lostpointercapture"]) o.addEventListener(n, () => { tient = null; P.classList.remove("tenue"); });
  }
  B.addEventListener("keydown", e => { if (e.key === "Escape") { e.stopPropagation(); quitte(); return; } if (e.metaKey || e.ctrlKey || e.altKey) return; const q = {ArrowLeft: part - .02, ArrowDown: part - .02, ArrowRight: part + .02, ArrowUp: part + .02, PageDown: part - .1, PageUp: part + .1, Home: 0, End: 1}[e.key]; if (q == null) return; e.preventDefault(); e.stopPropagation(); va(q); });
  const O = {
    /** L'abscisse de la ligne, en part de la largeur de l'écran. */
    get x() { return x() / innerWidth; },
    /** cotes : [[nom, précision, nom court], …], à gauche puis à droite. */
    nomme(cotes) { noms = cotes.map(c => [c[0], c[1], c[2] || c[0]]); [G, D].forEach((n, i) => { n.children[0].textContent = cotes[i][0]; n.children[1].textContent = cotes[i][1]; }); larges = []; B.setAttribute("aria-label", `Limite entre « ${noms[0][0]} » et « ${noms[1][0]} »`); O.place(); },
    /** À refaire quand la fenêtre ou un panneau change de taille. */
    place() { const [g, d, h, b] = libre(); zone = [g, Math.max(d, g + 1), h, b]; P.style.setProperty("--h", h + "px"); P.style.setProperty("--m", h + (b - h) * (innerWidth <= 760 ? .5 : .72) + "px");      // plus bas que le milieu, où se trouve souvent le nom d'une ville
      P.style.setProperty("--b", b + "px"); if (!larges.length && !P.hidden) larges = [G, D].map((n, i) => { const c = i ? "d" : "g"; n.className = c; n.firstChild.textContent = noms[i][0]; const l = n.offsetWidth; n.className = c + " court"; const m = n.offsetWidth; n.firstChild.textContent = noms[i][2]; const o = n.offsetWidth; n.firstChild.textContent = noms[i][0]; return [l, m, o]; }); pose(); },
    montre(v) { if (P.hidden === !v) return; const f = P.contains(document.activeElement); P.hidden = F.hidden = !v; if (v) O.place(); else { tient = null; if (f) document.getElementById("vue").focus({preventScroll: true}); } },
    centre() { part = .5; },
    foyer() { B.focus({preventScroll: true}); }};
  return O;
}
/** La feuille de style, une seule fois. */
export const style = () => document.getElementById("coupeStyle") || new Promise(ok => { const l = el("link", {id: "coupeStyle", rel: "stylesheet", href: adr("coupe.css")}); l.onload = l.onerror = ok; document.head.append(l); });
