// Entrer dans les bâtiments : l'invitation devant la porte, la visite, la sortie. Ce qui est lourd (interieurs/) n'est chargé qu'à la première visite.
// Branchement : interieurs({etat, entre, demande, aide, fiche, lignes, U}) ; peutEntrer(carre, rang) ou peutEntrer("nom d'un lieu") ; visite(…) avec les mêmes arguments.
import {VILLE} from "./carres.js";
import {el} from "./outils.js";
import {LIEUX} from "./interieurs/liste.js";
import {HOTES} from "./interieurs/hotes.js";

const VER = new URL(import.meta.url).search, ICI = new URL("interieurs/", import.meta.url).href, donnees = new Map(); let ctx = null, cours = null, moteur = null, bt = null, carte = null, cible = null, tour = 0;
const MOTS = {ancien: "Immeuble ancien", maison: "Maison", moderne: "Logements", bureaux: "Bureaux", commerce: "Commerce", eglise: "Lieu de culte", hangar: "Entrepôt ou atelier", atelier: "Ancien bâtiment d'activité", sport: "Équipement sportif", ecole: "École", public: "Équipement public", garage: "Annexe, garage"}, PRECIS = {creche: "Crèche", college: "Collège", lycee: "Lycée", culture: "Lieu culturel", mairie: "Mairie", hopital: "Hôpital", sante: "Lieu de soins", agees: "Résidence pour personnes âgées", secours: "Centre de secours"};
const NOTE = {"imaginé": "Intérieur imaginé d'après l'usage et l'époque du bâtiment.", "modelé": "Intérieur recréé, simplifié."};

/** Ce qu'on sait des bâtiments d'un carré, chargé une fois : emprise, étages, porte. */
function lit(nom) { if (!donnees.has(nom)) { const p = fetch(ICI + "carres/" + nom + ".bin" + VER).then(r => { if (!r.ok) throw new Error(nom); return new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).json(); }).then(d => (p.pret = d)).catch(() => (p.pret = {b: []})); donnees.set(nom, p); } return donnees.get(nom); }
const charge = () => moteur ||= Promise.all([import("./interieurs/fabrique.js"), import("./interieurs/monde.js"), import("./interieurs/lieux.js")]).then(([f, m, l]) => ({...f, ...m, ...l})).catch(e => { moteur = null; throw e; });
const nomDe = c => typeof c === "string" ? c : c?.nom, joli = s => s ? s[0].toLowerCase() + s.slice(1) : "";
/** Le lieu marquant qui remplace un bâtiment ou qui porte ce nom. */
const HOMONYMES = /persagoti|chantenay-bellevue/i;      // ils portent le nom d'un lieu modelé, mais n'en sont pas ; un nom qui commence par « = » doit être le nom entier
const lieuDe = (c, i) => typeof c === "string" && i == null && !HOMONYMES.test(c) ? LIEUX.find(l => l.cle === c) || LIEUX.find(l => l.titre.toLowerCase() === c.toLowerCase() || l.noms?.some(n => n[0] === "=" ? c.toLowerCase() === n.slice(1) : c.toLowerCase().includes(n))) : null;
/** Le lieu que désigne le nom d'un point de la carte, s'il est bien là : une « école Chateaubriand » ne mène pas au château. */
export const lieuxDits = (t, p) => { const l = p && !/école|collège|lycée|parking|^station/i.test(t) && lieuDe(t); return l && l.portes.some(q => Math.hypot(q[0] - p[0], q[2] - p[1]) < 150) ? [l] : []; };
/** Les lieux modelés qu'abrite un bâtiment (son identifiant BD TOPO), et le bouton qui y mène. */
export const lieuxDans = id => (HOTES[id] || []).map(k => LIEUX.find(l => l.cle === k)).filter(Boolean);
export const boutonLieu = l => el("button", {class: "action", type: "button", onclick: () => visite(l.cle)}, "Entrer : " + l.titre);
/** Les lieux qui portent exactement ce nom (un arrêt de tram, par exemple). */
export const lieuxNommes = t => LIEUX.filter(l => l.noms.includes("=" + t.toLowerCase()));
/** Les lieux dont une porte est à moins de 15 m d'un point du sol : certains bâtiments, trop récents pour le LiDAR, manquent dehors. */
export const lieuxPres = (x, z) => LIEUX.filter(l => l.portes.some(p => Math.hypot(p[0] - x, p[2] - z) < 15));
/** Les lieux dont une porte donne dans le volume que reconnaît `dedans(x, z)` : pour les quartiers en version légère, sans identifiant. */
export const lieuxSelon = dedans => LIEUX.filter(l => l.portes.some((p, k) => { const s = l.entrees[k].sortie; return [1.2, 3, 6].some(t => dedans(p[0] + (p[0] - s[0]) * t / 2.4, p[2] + (p[2] - s[2]) * t / 2.4)); }));
function titre(d, b, f) { const r = joli(d.rues[b.r]); return (PRECIS[b.q] && f !== "eglise" ? PRECIS[b.q] : MOTS[f]) + (r ? ", " + r : ""); }

/** Peut-on entrer ? Rend {titre, nature: "modelé" | "imaginé"} ou null. Attend les données du carré si besoin (promesse). */
export async function peutEntrer(c, i) {
  const l = lieuDe(c, i); if (l) return {titre: l.titre, nature: "modelé", cle: l.cle}; const n = nomDe(c); if (!n || i === undefined) return null; const d = await lit(n), b = d.b[i]; if (!b) return null; const {plan, famille} = await charge(); const P = plan(b, d.o, d.genres); if (P && d.portes?.[i]) { const [X, Z] = P.monde(P.xp, 0); Object.assign(d.portes[i], [X, b.e[1], Z]); } return P ? {titre: titre(d, b, famille(b, d.genres)), nature: "imaginé"} : null;
}
/** Entre (« porte » : le rang de la porte d'un lieu marquant ; « adresse » : celle de la fiche d'où l'on vient). Rend vrai si la visite a commencé. */
export async function visite(c, i, porte = 0, adresse = "") {
  if (!ctx || cours?.attend) return false; const l = lieuDe(c, i), moi = cours = {attend: true}; bt.hidden = true; ctx.aide(l ? "Ouverture : " + l.titre + "…" : "On entre…");
  try {
    const m = await charge(); let F, t, o, q; if (l) { F = await m.lieu({...l, entree: porte}, ctx); t = l.titre; o = l.entrees[porte]; q = {}; } else { const n = nomDe(c), d = await lit(n), b = d.b[i], P = b && m.plan(b, d.o, d.genres); if (!P) { cours = null; return false; } F = m.interieur(P); t = titre(d, b, P.fam); if (/^\d/.test(adresse)) t = t.split(", ")[0] + ", " + adresse.replace(/^(\S+(?: bis| ter)?) (\p{Lu})/u, (_, n, l) => n + " " + l.toLowerCase()); q = {carre: n, num: i + 1}; const [X, Z] = P.monde(P.xp, -1.6), I = P.I; o = {sortie: [X, b.e[1] + .5, Z, Math.atan2(-I[0], -I[1])]}; if (!F.regard) F.regard = () => [0, 1]; }
    if (cours !== moi) return false; const s = F.depart(); if (!s) { cours = null; ctx.aide("On ne peut pas entrer ici."); return false; } const W = m.monde(ctx, F, q), [X, Z] = F.P.monde(s[0], s[2]), g = F.regard(s), a = F.P.monde(0, 0), b = F.P.monde(g[0], g[1]);
    W.titre = t; W.nature = F.nature; W.sortie = o.sortie; W.lieu = l; W.parti = () => { if (cours?.W === W) { cours = null; ferme(); } }; W.clic = h => { if (!h) return; const v = h.vrai || h.point, k = F.P.local(v.x, v.z), r = F.quoi?.(k[0], v.y - F.P.base, k[1], h.object); if (r) ctx.fiche(r[0], [], r[1], [v.x, v.z]); else document.getElementById("fiche").hidden = true; }; cours = {W}; document.getElementById("fiche").hidden = true; ctx.entre(W, X, Z, Math.atan2(b[0] - a[0], -(b[1] - a[1])), s[1] + F.P.base + .05); montreCarte(t, F.nature, l); return true;
  } catch (e) { console.error(e); if (cours === moi) cours = null; ctx.aide("L'intérieur n'a pas pu se charger. Vérifiez la connexion."); return false; }
}
/** Sort, devant la porte ; d'un lieu qui en a plusieurs, par la plus proche. */
export function sort() { const W = cours?.W; if (!W) return false; if (W.lieu?.entrees.length > 1) { const p = ctx.etat.cam.position, [x, v] = W.F.P.local(p.x, p.z), d = e => Math.hypot(e.dedans[0] - x, e.dedans[1] - v); W.sortie = W.lieu.entrees.reduce((m, e) => d(e) < d(m) ? e : m).sortie; } const [x, y, z, a] = W.sortie; ctx.entre(null, x, z, a, y); return true; }

// ------------------------------------------------------------------ l'habillage : une étiquette devant la porte, un bandeau dedans
function pare() {
  document.head.append(el("style", {}, `#entrer { position: fixed; left: 0; top: 0; z-index: 3; display: flex; align-items: center; gap: 8px; border: 0; border-radius: 12px; padding: 8px 14px; min-height: 44px; max-width: min(340px, 80vw); background: var(--papier); color: var(--encre); font: inherit; cursor: pointer; box-shadow: 0 4px 18px rgba(15, 30, 40, .28); text-align: left; line-height: 1.2 } #entrer[hidden], #dedans[hidden] { display: none } #entrer:hover { background: #fff } #entrer b { font-weight: 600 } #entrer small { color: var(--gris); font-size: 14px }
#entrer kbd, #dedans kbd { font: 500 13px/20px Jost, sans-serif; min-width: 22px; text-align: center; border: 1px solid var(--trait); border-radius: 6px; padding: 0 5px; color: var(--gris) } #dedans { position: fixed; z-index: 3; top: max(18px, env(safe-area-inset-top)); left: 50%; transform: translateX(-50%); display: flex; align-items: center; gap: 16px; background: var(--papier); border-radius: 14px; padding: 10px 10px 10px 18px; box-shadow: 0 6px 28px rgba(15, 30, 40, .22); max-width: calc(100vw - 24px) } #dedans h2 { font-size: 18px; font-weight: 600; line-height: 1.25 } #dedans p { font-size: 14px; color: var(--gris); line-height: 1.3 }
#dedans button { flex: none; display: flex; align-items: center; gap: 8px; border: 0; border-radius: 10px; background: var(--loire); color: #fff; padding: 8px 14px; min-height: 44px; cursor: pointer } #dedans button:hover { background: #185a72 } #dedans .avis { background: none; color: var(--loire); padding: 0 12px; margin-right: -8px } #dedans .avis:hover { background: #eeece3 } #dedans button kbd { color: #fff; border-color: rgba(255, 255, 255, .5) } body.dedans :is(#titre, #etiquettes, #recherche, #actives, #cle) { display: none } @media (hover: none) { #entrer kbd, #dedans kbd { display: none } } @media (max-width: 760px) { #dedans { left: 12px; transform: none; width: calc(100vw - 84px); justify-content: space-between } body.dedans #fiche { bottom: auto; top: 96px } }`));
  bt = el("button", {id: "entrer", type: "button", hidden: true, onclick: () => cible && visite(...cible.args)}); carte = el("section", {id: "dedans", hidden: true, "aria-label": "Visite d'un intérieur"}); document.body.append(bt, carte);
  addEventListener("keydown", e => { if (e.key.toLowerCase() !== "e" || e.metaKey || e.ctrlKey || e.altKey || e.repeat || e.target.closest?.("input, select, textarea, dialog")) return; if (cours?.W) { e.preventDefault(); sort(); } else if (!bt.hidden && cible) { e.preventDefault(); visite(...cible.args); } });
}
const CRAYON = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="M4 20l1-4.5L16.5 4 20 7.5 8.500 19zM14 6.500l3.500 3.500"/></svg>';
function montreCarte(t, nature) { document.body.classList.add("dedans"); carte.replaceChildren(el("div", {}, el("h2", {}, t), el("p", {}, NOTE[nature] || nature)), el("button", {type: "button", class: "avis", "aria-label": "Demander une amélioration de cet intérieur", title: "Demander une amélioration", onclick: () => { const c = ctx.etat.cam.position; ctx.fiche("Améliorer cet intérieur", [], "Dites ce qui manque ou ne ressemble pas au vrai lieu.", [c.x, c.z]); document.querySelector("#fiche .autour > button").click(); }, html: CRAYON}), el("button", {type: "button", onclick: sort, "aria-keyshortcuts": "E"}, "Sortir", el("kbd", {"aria-hidden": "true"}, "E"))); carte.hidden = false; bt.hidden = true; }
function ferme() { document.body.classList.remove("dedans"); carte.hidden = true; cible = null; garde = null; }

/** La porte visitable la plus proche du marcheur, à moins de 6 m et plutôt devant lui. */
function porteProche(cam) {
  const x = cam.position.x, z = cam.position.z, s = Math.sin(-cam.rotation.y), c = -Math.cos(cam.rotation.y); let m = null; const voit = (px, pz, y, args, t) => { const dx = px - x, dz = pz - z, d = Math.hypot(dx, dz); if (d > 6.2 || Math.abs(y - cam.position.y + 1.7) > 3.5) return; const f = (dx * s + dz * c) / (d || 1), n = d * (1.6 - f * .6) + (f < -.2 ? 4 : 0); if (!m || n < m.n) m = {n, x: px, y: y + 1.5, z: pz, args, t}; };
  for (const l of LIEUX) l.portes.forEach((p, k) => voit(p[0], p[2], p[1], [l.cle, null, k], l.titre));
  for (const q of VILLE.carres.values()) { if (q.etat !== 2 || Math.abs(q.x - x) > 258 || Math.abs(q.z - z) > 258) continue; const d = lit(q.nom).pret; if (!d) continue; d.portes ||= d.b.map((b, i) => { if (!b || lieuxDans(q.info?.batiments[i]?.id).length) return null; const f = b.f[0], l = Math.hypot(f[2] - f[0], f[3] - f[1]), k = Math.min(Math.max(b.e[0], .7), l - .7) / l; return [d.o[0] + f[0] + (f[2] - f[0]) * k, b.e[1], -(d.o[1] + f[1] + (f[3] - f[1]) * k), i]; }); for (const p of d.portes) if (p && Math.abs(p[0] - x) < 6.3 && Math.abs(p[2] - z) < 6.3) voit(p[0], p[2], p[1], [q.nom, p[3]], null); }
  return m;
}
/** L'étiquette « Entrer » laisse libres les panneaux des couches, la frise, « Avancer » et le message du bas : elle passe à côté, ou au-dessus. Rend [x, y], ou null s'il n'y a pas de place. */
const PANNEAUX = ["ilots", "air", "bouchon", "moustiques", "delinq", "bouchonFrise", "marche", "aide"]; const cadresPris = () => PANNEAUX.flatMap(k => { const q = document.getElementById(k), r = q?.getBoundingClientRect(); return r?.width && q.style.opacity !== "0" && getComputedStyle(q).visibility !== "hidden" ? [r] : []; });
function ecarte(x, y, l, h, haut) { const cadres = cadresPris(); for (const r of cadres) if (x < r.right + 8 && x + l > r.left - 8 && y < r.bottom + 8 && y + h > r.top - 8) { if (r.left < innerWidth / 3 && r.right + l + 24 < innerWidth) x = r.right + 12; else y = r.top - h - 12; } return y < haut || cadres.some(r => x < r.right && x + l > r.left && y < r.bottom && y + h > r.top) ? null : [x, y]; }
let garde = null;
export function interieurs(c) {
  if (ctx) return; ctx = c; pare(); const {etat} = c, cv = etat.R.domElement; const v = {x: 0, y: 0, z: 0};
  const anime = dt => {
    if (cours?.W) return cours.W.anime(dt); if (etat.monde || cours?.attend || !cv.classList.contains("sol")) { bt.hidden = true; cible = null; return false; }
    if (++tour % 6 === 0 || !cible) { const m = porteProche(etat.cam), k = m && m.args.join(); if (!m) { cible = null; bt.hidden = true; } else if (!cible || garde !== k) { garde = k; if (m.t) { cible = m; remplit(m.t); } else { cible = null; peutEntrer(...m.args).then(p => { if (garde !== k) return; const d = lit(m.args[0]).pret; if (!p) { d.portes[m.args[1]] = null; garde = null; bt.hidden = true; return; } const q = d.portes[m.args[1]]; if (Math.hypot(q[0] - m.x, q[2] - m.z) > .5) { garde = null; return; } cible = m; remplit(p.titre); c.demande(); }); } } }
    if (cible) { etat.cam.updateMatrixWorld(); const p = etat.cam.position.clone().set(cible.x, cible.y, cible.z).project(etat.cam), l = bt.offsetWidth || 180, vu = p.z < 1, X = vu ? Math.min(Math.max(p.x * .5 + .5, 0), 1) * innerWidth : innerWidth / 2, Y = vu ? (.5 - p.y * .5) * innerHeight : innerHeight; v.x = Math.min(Math.max(X - l / 2, 12), innerWidth - l - 12); v.y = Math.min(Math.max(Y - 22, innerWidth < 760 ? 112 : 90), innerHeight - (innerWidth < 760 ? 170 : 230)); const o = ecarte(v.x, v.y, l, bt.offsetHeight || 46, innerWidth < 760 ? 112 : 74); bt.style.visibility = o ? "" : "hidden"; if (o) [v.x, v.y] = o; bt.style.transform = `translate(${v.x.toFixed(1)}px, ${v.y.toFixed(1)}px)`; }
    return false;
  };
  const remplit = t => { if (cours) return; bt.replaceChildren(el("span", {}, el("b", {}, "Entrer"), el("br"), el("small", {}, t)), el("kbd", {"aria-hidden": "true"}, "E")); bt.setAttribute("aria-label", "Entrer : " + t); bt.setAttribute("aria-keyshortcuts", "E"); bt.hidden = false; };
  etat.ajouts.push({anime}); return {peutEntrer, visite, sort};
}
export const enVisite = () => cours?.W || null;
