// La recherche : une adresse, une rue ou un lieu, et la maquette s'y rend. Tout se cherche dans le navigateur : rien de ce qui est écrit ici ne part ailleurs.
// Les adresses (couches/recherche.bin) viennent de app/scripts/jumeau_recherche.py, les lieux de couches/lieux.json, les 24 communes de couches/communes.json ; chargés quand on entre dans le champ.
import {$, el, json} from "./outils.js";
import {gz} from "./couches.js";
import {MONUMENTS} from "./fiches.js";
import {allerA, donnees as communes} from "./metropole_communes.js";

const VER = new URL(import.meta.url).search; let D = null, attente = null;
const ABR = {av: "avenue", ave: "avenue", bd: "boulevard", bld: "boulevard", blvd: "boulevard", boul: "boulevard", pl: "place", r: "rue", all: "allee", imp: "impasse", ch: "chemin", chem: "chemin", rte: "route", sq: "square", crs: "cours", q: "quai", st: "saint", ste: "sainte", gal: "general", gen: "general", mal: "marechal", dr: "docteur", pdt: "president", pres: "president", prof: "professeur", cdt: "commandant", cne: "capitaine", res: "residence", pass: "passage"};
const VIDES = new Set(["de", "du", "des", "la", "le", "les", "l", "d", "a", "au", "aux", "en", "et", "sur"]), GENRE = new Set(["rue", "avenue", "boulevard", "place", "allee", "impasse", "chemin", "route", "square", "cours", "quai", "passage", "residence"]);
const propre = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/œ/g, "oe").replace(/[^a-z0-9]+/g, " ").trim(), mots = t => propre(t).split(" ").filter(Boolean).map(m => ABR[m] || m);
const NATURES = {"Eglise": "Église", "Divers public ou administratif": "Service public", "Station de vélo en libre service": "Vélos en libre service"};

async function lit() {
  const [b, L, C] = await Promise.all([gz("recherche.bin"), json("couches/lieux.json" + VER), communes().catch(() => null)]), t = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, t))), n = h.voies.reduce((s, v) => s + v[2], 0), o = 4 + t;
  const R = {num: new Uint16Array(b, o, n), x: new Int16Array(b, o + 2 * n, n), y: new Int16Array(b, o + 4 * n, n), rep: new Uint8Array(b, o + 6 * n, n), noms: h.rep, l: []}; let a = 0;
  for (const [nom, c, k] of h.voies) { let x = 0, y = 0; for (let i = a; i < a + k; i++) { x += R.x[i]; y += R.y[i]; } x /= k; y /= k; let m = a, d = 1e9; for (let i = a; i < a + k; i++) { const e = Math.hypot(R.x[i] - x, R.y[i] - y); if (e < d) { d = e; m = i; } }      // le milieu d'une rue : son adresse la plus centrale, pas une moyenne qui tomberait à côté
    R.l.push({genre: "rue", nom, sous: h.communes[c], x: R.x[m] / 2, z: -R.y[m] / 2, a, k, m: mots(nom), s: mots(h.communes[c])}); a += k; }
  for (const [, x, z, , nom] of MONUMENTS) R.l.push({genre: "lieu", nom, sous: "Monument", x, z, m: mots(nom), s: ["monument"], bonus: 2}); const connus = new Set(R.l.filter(e => e.bonus).map(e => propre(e.nom)));
  for (const c of C?.communes || []) R.l.push({genre: "commune", nom: c.nom, sous: "Commune", x: c.x, z: -c.y, code: c.code, m: mots(c.nom), s: ["commune", ...(c.nom.includes("Grandlieu") ? ["grand", "lieu"] : [])], bonus: 4});
  const vus = new Set(); for (const [nom, nat, p] of L.lieux) { if (!nom || nat === "Place" || connus.has(propre(nom))) continue; const q = p[0]; let x = 0, y = 0; for (let i = 0; i < q.length; i += 2) { x += q[i]; y += q[i + 1]; } x /= q.length / 2; y /= q.length / 2; const cle = nom + Math.round(x / 80) + "," + Math.round(y / 80); if (vus.has(cle) || x < -2400 || x > 5000 || y < -2900 || y > 2700) continue; vus.add(cle); R.l.push({genre: "lieu", nom, sous: NATURES[nat] || nat, x, z: -y, m: mots(nom), s: mots(nat), bonus: /^(Station|Parking|Arrêt|Aire)/.test(nat) ? -1.5 : /^(Gare|Mairie|Musée|Cathédrale|Hôpital|Universit)/.test(nat) ? 1 : 0}); }
  for (const [nom, x, y] of L.quartiers) if (x > -2400 && x < 5000 && y > -2900 && y < 4500) R.l.push({genre: "lieu", nom: nom[0].toUpperCase() + nom.slice(1), sous: "Quartier", x, z: -y, m: mots(nom), s: []}); return R; }
/** Les données, lues une seule fois ; après un échec, la tentative suivante recommence. */
export const prepare = () => attente ||= lit().then(r => D = r).catch(e => { attente = null; throw e; });

/** Les meilleures réponses à un texte : [{titre, sous, x, z, genre, note}…]. À n'appeler qu'une fois `prepare` terminé. */
export function cherche(texte, max = 7) {
  const essais = [[texte, null, ""]], net = propre(texte); let m = net.match(/^(\d{1,4})(?: ?(bis|ter|quater|[a-z]))?(?: (.+))$/); if (m) { essais.unshift([m[3], +m[1], m[2] || ""]); if (m[2]) essais.push([`${m[2]} ${m[3]}`, +m[1], ""]); } else if ((m = net.match(/^(.+?) (\d{1,4})(?: ?(bis|ter|quater|[a-z]))?$/))) essais.unshift([m[1], +m[2], m[3] || ""]);      // « 12 bis rue X » ou « rue X 12 bis »
  const out = []; for (const [t, num, rep] of essais) { const M = mots(t).filter((q, i, l) => !/^44\d{3}$/.test(q) && !(q.length === 5 && /^\d+$/.test(q)) && (!VIDES.has(q) || i === l.length - 1 && l.length === 1)); if (!M.length) continue;
    for (const e of D.l) { if (num !== null && e.genre !== "rue") continue; let s = 0, pos = 0, ok = true; for (const [i, q] of M.entries()) { const fin = i === M.length - 1; let j = e.m.indexOf(q); if (j >= 0) s += GENRE.has(q) ? 1 : 4; else if (fin && (j = e.m.findIndex(w => w.startsWith(q))) >= 0) s += 2.5; else if (e.s.includes(q)) { s += 1.5; continue; } else if (!fin && q.length > 3 && (j = e.m.findIndex(w => w.startsWith(q))) >= 0) s += 2; else if (fin && q.length > 2 && e.s.some(w => w.startsWith(q))) { s += 1; continue; } else { ok = false; break; } pos += j; }
      if (!ok) continue; const reste = e.m.filter(w => !VIDES.has(w) && !GENRE.has(w)).length; s += (e.bonus || 0) - .35 * reste - .05 * pos; if (e.sous === "Nantes") s += .3; if (num !== null) s += 3; out.push({e, s, num, rep}); } if (num !== null && out.length >= max) break; }
  out.sort((a, b) => b.s - a.s || b.e.k - a.e.k || a.e.nom.localeCompare(b.e.nom)); const vus = new Set(), r = []; for (const {e, num, rep} of out) { if (r.length >= max) break; if (vus.has(e)) continue; vus.add(e); if (num === null) { r.push({titre: e.nom, sous: e.sous, x: e.x, z: e.z, genre: e.genre, code: e.code, note: null}); continue; }
    let b = -1, d = 1e9; for (let i = e.a; i < e.a + e.k; i++) { const q = 10 * Math.abs(D.num[i] - num) + ((D.num[i] - num) % 2 ? 5 : 0) + (D.noms[D.rep[i]].toLowerCase() === rep ? 0 : D.rep[i] ? 2 : 1); if (q < d) { d = q; b = i; } }      // sinon le numéro le plus proche, du même côté de la rue de préférence
    const n = `${D.num[b]}${D.rep[b] ? " " + D.noms[D.rep[b]] : ""}`, juste = D.num[b] === num && (!rep || D.noms[D.rep[b]].toLowerCase() === rep); r.push({titre: `${n} ${e.nom}`, sous: e.sous, x: D.x[b] / 2, z: -D.y[b] / 2, genre: "adresse", note: juste ? null : `Le ${num}${rep ? " " + rep : ""} n'est pas dans la Base Adresse Nationale : voici le numéro le plus proche.`}); }
  return r; }

/** Le champ de la page. `va(réponse)` déplace la maquette ; `aide(texte)` parle au visiteur. */
export function recherche({va, aide}) {
  const c = $("cherche"), l = $("reponses"), x = $("effacer"); let R = [], act = -1, tour = 0;
  const ferme = () => { l.hidden = true; c.setAttribute("aria-expanded", "false"); c.removeAttribute("aria-activedescendant"); act = -1; };
  const marque = i => { act = i; [...l.children].forEach((e, j) => e.setAttribute("aria-selected", j === i)); if (i >= 0) { c.setAttribute("aria-activedescendant", "rep" + i); l.children[i].scrollIntoView({block: "nearest"}); } else c.removeAttribute("aria-activedescendant"); };
  const prend = i => { const r = R[i]; if (!r) return; c.value = r.titre; x.hidden = false; ferme(); c.blur(); if (r.genre === "commune") { va(null); if (allerA(r.code)) return; } va(r); };      // une commune a sa vue et sa fiche, sans épingle
  const montre = async () => { const moi = ++tour, t = c.value.trim(); x.hidden = !c.value; if (t.length < 2) { R = []; ferme(); return; }
    try { if (!D) { l.replaceChildren(el("li", {class: "vide"}, "Chargement des adresses…")); l.hidden = false; await prepare(); } } catch { if (moi === tour) { R = []; l.replaceChildren(el("li", {class: "vide"}, "Les adresses n'ont pas pu se charger. Réessayez dans un instant.")); l.hidden = false; } return; } if (moi !== tour) return;
    R = cherche(t); l.replaceChildren(...(R.length ? R.map((r, i) => el("li", {id: "rep" + i, role: "option", "aria-selected": "false", onpointerdown: e => e.preventDefault(), onclick: () => prend(i)}, el("b", {}, r.titre), el("span", {}, r.sous))) : [el("li", {class: "vide"}, "Rien trouvé. Les adresses couvrent le cœur de Nantes et ses abords ; les 24 communes de la métropole se cherchent par leur nom.")])); l.hidden = false; l.scrollTop = 0; c.setAttribute("aria-expanded", "true"); act = -1; c.removeAttribute("aria-activedescendant"); };
  c.addEventListener("focus", () => { prepare().catch(() => {}); if (c.value.trim().length > 1) { c.select(); montre(); } }); c.addEventListener("input", montre); c.addEventListener("blur", ferme);
  c.addEventListener("keydown", e => { e.stopPropagation(); if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (l.hidden) montre(); else if (R.length) marque((act + (e.key === "ArrowDown" ? 1 : act < 0 ? 0 : -1) + R.length) % R.length); } else if (e.key === "Escape") { if (l.hidden) c.blur(); else ferme(); } });
  $("recherche").addEventListener("submit", async e => { e.preventDefault(); if (act >= 0) return prend(act); await montre(); if (R.length) prend(0); else if (c.value.trim().length < 2) aide("Écrivez une adresse, une rue ou un lieu."); });
  x.onclick = () => { c.value = ""; x.hidden = true; R = []; ferme(); va(null); c.focus(); }; }
