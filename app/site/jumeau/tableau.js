// Le tableau « En direct » : ce que la ville mesure en ce moment (météo, Loire, trafic, parkings, air, pollens), chaque valeur avec son heure et sa source.
// Les parkings et les parcs-relais ont aussi leur panneau sur la maquette, avec le nombre de places libres. Une source qui ne répond pas est dite, jamais remplacée.
// Quand la maquette montre un moment passé, le tableau, les panneaux et le trafic prennent le relevé gardé le plus proche (branche « memoire », écrite par app/scripts/jumeau_memoire.py).
import * as THREE from "three";
import {$, el, fmt, json, l93} from "./outils.js";
import * as FIL from "./direct.js";

const B = "https://data.nantesmetropole.fr/api/explore/v2.1/catalog/datasets/", O = [354500, 6688350], MIN = 6e4;
const SRC = {
  trafic: B + "244400404_fluidite-axes-routiers-nantes-metropole/records?select=etat_trafic,count(*)%20as%20n,max(mf1_hd)%20as%20h&group_by=etat_trafic&limit=20",
  parkings: B + "244400404_parkings-publics-nantes-disponibilites/records?limit=100",
  relais: B + "244400404_parcs-relais-nantes-metropole-disponibilites/records?limit=100",
  air: B + "323266205_indice-atmo-nantes-metropole/records?where=code_zone%3D%2244109%22&order_by=date_ech%20desc&limit=6&select=date_ech,date_dif,code_qual,lib_qual,etat_indice",
  pollens: B + "323266205_alerte-pollens-nantes/records?limit=40",
  pollensDate: B + "323266205_alerte-pollens-nantes"};
/** État d'un parking, d'après le code publié par Nantes Métropole : 5 ouvert, 2 réservé aux abonnés, 1 fermé, 0 comptage en panne. */
const ETAT = {5: "ouvert", 2: "réservé aux abonnés", 1: "fermé", 0: "comptage en panne"};
const E = {lu: {}, rate: new Set(), fait: 0}, jour = t => new Date(t).toLocaleDateString("fr-FR", {day: "numeric", month: "long", timeZone: "Europe/Paris"});
const nomP = s => s.toLowerCase().replace(/(^|[\s\-'+])([a-zà-ÿ])/g, (m, a, b) => a + b.toUpperCase()).replace(/^P\+r/, "P+R");

// ------------------------------------------------------------------ la mémoire : les relevés gardés par le robot, lus à la demande
const MEM = "https://raw.githubusercontent.com/alanent/eau-nantes-sud/memoire/", ECART = 2 * 36e5, LETTRES = {F: "Fluide", D: "Dense", S: "Saturé", B: "Bloqué"};
const P = {noms: [], t: [], lu: 0, vu: false, cache: new Map()}, tDe = n => Date.UTC(+n.slice(0, 4), n.slice(5, 7) - 1, +n.slice(8, 10), +n.slice(11, 13), +n.slice(13, 15));
async function index() { if (Date.now() - P.lu < 10 * MIN) return; P.lu = Date.now(); try { const d = await json(MEM + "index.json", {cache: "no-cache"}); P.noms = d.releves; P.t = d.releves.map(tDe); } catch (e) { console.info("mémoire du direct :", e.message); } P.vu = true; }
/** Un relevé gardé, remis dans la forme des réponses en direct. `brut` garde le trafic axe par axe, pour la circulation. */
function etatDe(R) {
  const S = {lu: {}, rate: new Set(R.pannes), fait: 1, t: Date.parse(R.t), brut: R};
  if (R.trafic) { const n = {}; for (const c of R.trafic.e) { const k = LETTRES[c] || "Indéterminé"; n[k] = (n[k] || 0) + 1; } S.trafic = Object.entries(n).map(([k, v]) => ({etat_trafic: k, n: v, h: R.trafic.h})); }
  for (const k of ["parkings", "relais"]) if (R[k]) S[k] = R[k].map(p => ({nom_complet: p[0], location: {lon: p[2], lat: p[3]}, grp_disponible: p[4], grp_exploitation: p[5], grp_complet: p[6], grp_statut: p[7], grp_horodatage: p[8]}));
  if (R.air) S.air = R.air; if (R.pollens) { S.pollens = [...R.pollens.emission.map(n => ({name: n, state: 1})), ...Array(Math.max(R.pollens.n - R.pollens.emission.length, 0)).fill({name: "", state: 0})]; S.pollensDate = {metas: {default: {data_processed: R.pollens.date}}}; }
  for (const k of ["trafic", "parkings", "relais", "air", "pollens"]) if (S[k]) S.lu[k] = S.t; return S;
}
/** Le relevé gardé le plus proche de l'instant t, à moins de deux heures ; null s'il n'y en a pas, ou pas encore (« pret » est alors appelé à son arrivée). */
function passe(t, pret) {
  if (Date.now() - P.lu > 10 * MIN) index().then(pret); let b = -1, d = ECART; for (let i = 0; i < P.t.length; i++) { const e = Math.abs(P.t[i] - t); if (e < d) { d = e; b = i; } } if (b < 0) return null;
  const n = P.noms[b], c = P.cache.get(n); if (c?.S) return c.S; if (c && (c.cours || Date.now() - c.rate < MIN)) return null; const q = {cours: true}; P.cache.set(n, q);
  json(MEM + n + ".json").then(R => { q.S = etatDe(R); }).catch(e => { q.rate = Date.now(); console.info("mémoire du direct,", n, ":", e.message); }).finally(() => { q.cours = false; pret?.(); }); return null;
}

// ------------------------------------------------------------------ l'air heure par heure, aux stations d'Air Pays de la Loire : la même lecture sert au tableau et à la couche « Qualité de l'air » (air.js)
const H = 36e5, QUART = 15 * MIN, MESURES = "https://data.airpl.org/api/v1/mesure/horaire/", QA = "code_configuration_de_mesure__code_point_de_prelevement__", POLLUANT = {NO2: "03", O3: "08", PM10: "24", "PM2,5": "39"};
/** Les six stations de la métropole encore en service le 30 décembre 2026. Une nouvelle station s'ajoute ici et dans app/scripts/jumeau_air.py. */
const POSTES = ["FR23157", "FR23188", "FR23238", "FR23239", "FR23251", "FR23259"], AIR = new Map();
/** Les bornes de l'indice européen de la qualité de l'air pour une valeur d'UNE heure, en µg/m³ arrondis : dernière valeur des niveaux 1 à 5. Source : Agence européenne pour l'environnement, exposé d'Ian Marnane au séminaire annuel de l'ECMWF, 2025, planche 12 (« reference time 1h »), lu le 30 décembre 2026. Les noms français sont notre traduction. */
export const ECHELLE = {NO2: [10, 25, 60, 100, 150], O3: [60, 100, 120, 160, 180], PM10: [15, 45, 120, 195, 270], "PM2,5": [5, 15, 50, 90, 140]}, NIVEAUX = ["bon", "correct", "modéré", "mauvais", "très mauvais", "extrêmement mauvais"], ECHELLE_LUE = "https://events.ecmwf.int/event/418/contributions/5131/attachments/2964/5053/AS2025_Marnane.pdf";
/** Le niveau, de 1 à 6, d'une valeur d'une heure pour ce polluant seul. */
export const niveau = (p, v) => 1 + ECHELLE[p].filter(b => Math.round(v) > b).length;
/** Les lignes de la source rangées par station : Map(code → [{t, v, etat}]), dans l'ordre des heures. t est la FIN de l'heure mesurée (contrôlé sur 2020, voir jumeau_air.py). etat : « verifiee », « brute » (pas encore vérifiée) ou « ecartee » (refusée par le producteur, vide ou négative ; v vaut alors null). */
export function range(l, p, n = Date.now()) {
  const S = new Map(); for (const r of l) { const t = Date.parse(r.date_heure_tu); if (r.code_polluant !== POLLUANT[p] || !POSTES.includes(r.code_station) || !isFinite(t) || t > n + 5 * MIN) continue;
    const ok = r.validite === true, x = ok ? r.valeur ?? r.valeur_originale : r.valeur_originale, bon = r.validite !== false && typeof x === "number" && isFinite(x) && x >= 0, q = {t, v: bon ? x : null, etat: bon ? ok ? "verifiee" : "brute" : "ecartee"}, M = S.get(r.code_station) || S.set(r.code_station, new Map()).get(r.code_station); if (bon || !M.has(t)) M.set(t, q); }      // deux appareils au même endroit : celui qui a une mesure
  for (const [c, M] of S) S.set(c, [...M.values()].sort((a, b) => a.t - b.t)); return S;
}
/** Ce que la page sait d'un polluant : {S, lu, essai, rate, cours}. S reste celui de la dernière bonne réponse. */
export const etatAir = p => AIR.get(p) || AIR.set(p, {S: null, lu: 0, essai: 0, rate: false, cours: null}).get(p);
/** Relit les 48 dernières heures d'un polluant : une requête (50 à 120 Ko), au plus une par quart d'heure, sauf si le visiteur appuie sur « Réessayer ». */
export function airDirect(p, force) {
  const q = etatAir(p), n = Date.now(); if (q.cours) return q.cours; if (n - q.essai < (force ? 1e4 : QUART)) return Promise.resolve(q); q.essai = n; const h = t => new Date(t).toISOString().slice(0, 13).replace("T", " ") + ":00";
  return q.cours = json(MESURES + "?" + new URLSearchParams({[QA + "code_station__in"]: POSTES.join() + ",", [QA + "code_polluant"]: POLLUANT[p], date_heure_tu__range: h(n - 48 * H) + "," + h(n + H), limit: 1000}), {cache: "no-store", signal: AbortSignal.timeout(2e4)})
    .then(d => { const S = range(d.results, p); if (!S.size) throw new Error("réponse sans mesure"); q.S = S; q.lu = Date.now(); q.rate = false; }).catch(e => { q.rate = true; console.info("air en direct,", p, ":", e.message); }).then(() => { q.cours = null; return q; });
}
/** Le bouton « Réessayer » d'une source muette. Une source n'est pas relue deux fois en dix secondes : un appui trop tôt est gardé, et le bouton dit qu'il attend. essai : l'heure du dernier essai ; relit : ce qui relit la source. */
export const reessaie = (essai, relit) => el("button", {type: "button", class: "reessaie", "data-code": "reessaie", onclick: e => { const b = e.currentTarget, reste = essai + 1e4 - Date.now(); if (b.getAttribute("aria-disabled")) return; b.setAttribute("aria-disabled", "true"); b.textContent = reste > 0 ? "Nouvel essai dans quelques secondes…" : "Nouvel essai…"; setTimeout(relit, Math.max(reste, 0) + 50); }}, "Réessayer");
/** La dernière mesure utilisable d'une station : {t, v, etat, vieux, suite}. vieux : plus de trois heures. suite : des heures plus récentes ont été écartées. null : aucune. */
export function derniere(q, c, n = Date.now()) { const l = q.S?.get(c) || [], d = l.findLast(r => r.v != null); return d ? {...d, vieux: n - d.t > 3 * H, suite: l.at(-1).t > d.t} : null; }
/** « de 13 h à 14 h », « de 23 h à 0 h, hier » : l'heure mesurée, à l'heure de Nantes, même la nuit où elle change. */
export function plage(t) { const a = FIL.local(t - H), b = FIL.local(t), j = Math.round((FIL.local(Date.now()).jour - a.jour) / 864e5); return `de ${FIL.hm(t - H)} à ${FIL.hm(t)}${a.dec === b.dec ? "" : b.dec < a.dec ? " (passage à l'heure d'hiver)" : " (passage à l'heure d'été)"}${j === 0 ? "" : j === 1 ? ", hier" : ", le " + jour(t - H)}`; }
/** Une dose arrondie à l'unité : la mesure n'est pas plus fine que cela. */
export const arrondi = v => v > 0 && v < .5 ? "moins de 1" : fmt(Math.round(v));
/** L'indice ATMO de Nantes du jour de l'instant n : {texte, quand}, ou null si rien n'est publié. */
function indice(E, n) { const auj = new Date(n).toLocaleDateString("sv-SE", {timeZone: "Europe/Paris"}), a = E.air?.find(r => r.date_ech === auj) || E.air?.find(r => r.date_ech < auj); return a ? {texte: `${a.lib_qual} (${a.code_qual} sur 6)`, quand: a.date_ech === auj ? (a.etat_indice === "Prévisionnelle" ? "prévision du jour" : "indice du jour") : `indice du ${jour(a.date_ech)}`} : null; }
let atmoVu = 0;
/** Le même indice pour la couche de l'air, relu au plus tous les quarts d'heure ; null s'il ne répond pas ou n'est pas publié. */
export async function atmo() { if (Date.now() - Math.max(E.lu.air || 0, atmoVu) > QUART) { atmoVu = Date.now(); try { E.air = (await json(SRC.air, {signal: AbortSignal.timeout(2e4)})).results; E.lu.air = Date.now(); E.rate.delete("air"); } catch (e) { console.info("en direct, air :", e.message); E.rate.add("air"); } } return E.rate.has("air") ? null : indice(E, Date.now()); }

async function charge() {
  E.fait = Date.now(); await Promise.all(Object.entries(SRC).map(([k, u]) => json(u).then(d => { E[k] = d.results || d; E.lu[k] = Date.now(); E.rate.delete(k); }).catch(e => { console.info("en direct,", k, ":", e.message); E.rate.add(k); })));
}
/** Les parkings des deux listes, posés dans la maquette : [{nom, relais, x, z, libres, places, etat, t}]. */
function parkings(E) {
  const l = []; for (const [k, relais] of [["parkings", false], ["relais", true]]) for (const r of E[k] || []) { if (!r.location) continue; const [X, Y] = l93(r.location.lon, r.location.lat), x = X - O[0], z = -(Y - O[1]); if (x < -3300 || x > 5700 || z < -5650 || z > 3350) continue;
    l.push({nom: nomP(r.nom_complet || r.grp_nom), relais, x, z, libres: r.grp_disponible, places: r.grp_exploitation, plein: r.grp_complet, etat: +r.grp_statut, t: Date.parse(r.grp_horodatage), adresse: r.adresse}); } return l;
}
/** Le total d'une liste : places libres et places en tout des parkings ouverts, et l'heure du relevé le plus récent. */
function total(E, k) { const R = (E[k] || []).filter(r => +r.grp_statut === 5 && r.grp_exploitation > 0); return R.length ? {n: R.length, libres: R.reduce((s, r) => s + Math.max(r.grp_disponible, 0), 0), places: R.reduce((s, r) => s + r.grp_exploitation, 0), t: Math.max(...R.map(r => Date.parse(r.grp_horodatage) || 0))} : null; }

export function tableau({etat, demande, fiche, alt}) {
  const {sc, cam} = etat, G = new THREE.Group(); G.name = "parkings"; G.visible = false; sc.add(G); let voir = false, minuteur = null, dl = null, du = 0;
  /** L'instant passé que montre la maquette, ou null : maintenant (ou une prévision, pour laquelle rien n'est mesuré). */
  const moment = () => { const f = etat.fil; return f?.oui && !f.ici && f.t < Date.now() ? f.t : null; };
  const maj = () => { if (du) return; du = requestAnimationFrame(() => { du = 0; if (voir) pose(); if (dl?.isConnected && !$("fiche").hidden) ecrit(); demande(); }); };
  /** Les mesures à montrer : celles de maintenant, ou le relevé gardé le plus proche du moment montré (null s'il n'y en a pas). */
  const source = () => { const t = moment(); return t == null ? E : passe(t, maj); };
  etat.filMaj = maj; etat.memoire = t => passe(t, maj);
  const pan = new Map();      // un panneau par parking : la place libre en chiffres, une barre pour la part libre, jamais la couleur seule
  function dessine(p) {
    const c = document.createElement("canvas"); c.width = 320; c.height = 112; const g = c.getContext("2d"), ouvert = p.etat === 5, part = ouvert && p.places ? Math.min(Math.max(p.libres / p.places, 0), 1) : 0, complet = ouvert && p.libres <= Math.max(p.plein || 0, 0), teinte = !ouvert ? "#6b7480" : complet || part < .08 ? "#b3261e" : part < .25 ? "#a65a00" : "#1e7a3c";
    g.fillStyle = "#fbfaf6"; g.beginPath(); g.roundRect(2, 2, 316, 108, 18); g.fill(); g.lineWidth = 4; g.strokeStyle = "rgba(20, 35, 45, .35)"; g.stroke(); g.fillStyle = "#1f5fa8"; g.beginPath(); g.roundRect(14, 14, p.relais ? 104 : 70, 70, 10); g.fill(); g.fillStyle = "#fff"; g.font = `700 ${p.relais ? 40 : 58}px system-ui, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(p.relais ? "P+R" : "P", p.relais ? 66 : 49, 51);
    g.fillStyle = teinte; g.font = `700 ${ouvert && !complet ? 56 : 34}px system-ui, sans-serif`; g.textAlign = "left"; g.fillText(!ouvert ? (p.etat === 2 ? "abonnés" : p.etat === 1 ? "fermé" : "?") : complet ? "complet" : fmt(p.libres), p.relais ? 130 : 98, 51);
    g.fillStyle = "rgba(20, 35, 45, .16)"; g.fillRect(14, 92, 292, 8); g.fillStyle = teinte; g.fillRect(14, 92, 292 * part, 8); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  }
  function pose() {
    const vus = new Set(); for (const p of parkings(source() || {})) { const k = (p.relais ? "r" : "p") + p.nom; vus.add(k); let s = pan.get(k);
      if (!s) { s = new THREE.Sprite(new THREE.SpriteMaterial({sizeAttenuation: false, depthTest: false, transparent: true, fog: false, toneMapped: false})); s.scale.set(.1, .035, 1); s.center.set(.5, 0); s.renderOrder = 30; const m = new THREE.Mesh(new THREE.CylinderGeometry(.35, .35, 1, 6), new THREE.MeshBasicMaterial({color: 0x1f5fa8, fog: false})); m.name = "mat"; G.add(s, m); s.userData.mat = m; pan.set(k, s); }
      const y = Math.max(alt(p.x, p.z), 0), cle = `${p.libres}|${p.etat}`; if (s.userData.cle !== cle) { s.material.map?.dispose(); s.material.map = dessine(p); s.material.needsUpdate = true; s.userData.cle = cle; }
      s.userData.p = p; s.position.set(p.x, y + 34, p.z); s.userData.mat.position.set(p.x, y + 17, p.z); s.userData.mat.scale.set(1, 34, 1); }
    for (const [k, s] of pan) if (!vus.has(k)) { G.remove(s, s.userData.mat); s.material.map?.dispose(); pan.delete(k); } demande();
  }
  // ------------------------------------------------------------------ le tableau
  const sous = (...t) => el("small", {}, t.filter(Boolean).join(" · ")), ligne = (t, v, ...s) => [el("dt", {}, t), el("dd", {}, v, sous(...s))], muet = (E, t, k, src) => ligne(t, E.brut ? "ne répondait pas à ce moment" : E.lu[k] ? "ne répond plus" : E.fait && E.rate.has(k) ? "ne répond pas" : "chargement…", src);
  /** Le dioxyde d'azote mesuré au bord d'un boulevard et loin des grands axes. Pour un moment passé : l'heure qui le contient, tirée des mêmes 48 heures. */
  function stations(tp) {
    const T = "Air mesuré", q = etatAir("NO2"), src = "Air Pays de la Loire", l = [["FR23251", "boulevard des Frères-Goncourt"], ["FR23188", "à la Bouteillerie, loin des grands axes"]].map(([c, nom]) => ({nom, d: tp == null ? derniere(q, c) : q.S?.get(c)?.find(r => r.v != null && r.t - H < tp && r.t >= tp)})), bons = l.filter(x => x.d && !x.d.vieux), der = l.map(x => x.d?.t || 0).reduce((a, b) => Math.max(a, b));
    if (!q.S) return ligne(T, q.rate ? "ne répond pas" : "chargement…", src); if (!bons.length) return ligne(T, tp == null ? "pas de mesure depuis plus de trois heures" : "pas de mesure pour ce moment", tp == null && der ? `la dernière : ${plage(der)}` : null, src);
    const uneHeure = bons.every(x => x.d.t === bons[0].d.t); return ligne(T, `Dioxyde d'azote : ${bons.map((x, i) => `${arrondi(x.d.v)}${i ? "" : "\u00a0µg/m³"} ${x.nom}${uneHeure ? "" : ` (${plage(x.d.t)})`}`).join(", ")}`, uneHeure ? `moyenne ${plage(bons[0].d.t)}` : null, bons.some(x => x.d.etat === "brute") ? "mesure brute, pas encore vérifiée" : "mesure vérifiée", q.rate && tp == null ? "la source ne répond plus" : null, src);
  }
  function lignes() {
    const tp = moment(), n = tp ?? Date.now(), E = source(), L = [], me = FIL.meteo(n), lo = FIL.loire(n);
    L.push(...(me ? ligne("Météo", me.texte, tp ? "heure recalculée par le modèle" : "prévision de l'heure", "Open-Meteo") : ligne("Météo", tp ? "pas de donnée pour ce moment" : "ne répond pas", "Open-Meteo")));
    const O = FIL.ordinaire(), dit = FIL.phrase(n).long; L.push(...(lo ? ligne("Loire à Nantes", dit[0].toUpperCase() + dit.slice(1), (!tp && FIL.derniere()) || FIL.hauteurDite(n), O ? `marée haute ordinaire : ${FIL.alti(O.haute)}` : null, ...FIL.sources()) : ligne("Loire à Nantes", "pas de donnée", "Hub'Eau")));
    if (!E) { L.push(...ligne("Trafic, parkings, air et pollens", P.vu && !P.cache.get(P.noms.find((x, i) => Math.abs(P.t[i] - n) < ECART))?.cours ? "pas de relevé gardé autour de ce moment" : "chargement…", P.vu && P.t.length ? P.t.length > 1 ? `${P.t.length} relevés gardés, du ${FIL.quand(P.t[0])} au ${FIL.quand(P.t.at(-1))}` : `un seul relevé gardé, ${FIL.quand(P.t[0])}` : null, "mémoire du projet"), ...stations(tp)); return L; }
    if (E.trafic && !E.rate.has("trafic")) { const T = Object.fromEntries(E.trafic.map(r => [r.etat_trafic, r.n])), f = T["Fluide"] || 0, de = T["Dense"] || 0, sa = (T["Saturé"] || 0) + (T["Bloqué"] || 0), m = f + de + sa, h = Math.max(...E.trafic.map(r => Date.parse(r.h) || 0));
      L.push(...ligne("Trafic routier", m ? `${fmt(f)} axes fluides, ${fmt(de)} denses, ${fmt(sa)} saturés ou bloqués` : "aucun axe mesuré en ce moment", m ? `${fmt(T["Indéterminé"] || 0)} axes sans mesure` : null, h ? FIL.quand(h, true) : null, "Nantes Métropole")); } else L.push(...muet(E, "Trafic routier", "trafic", "Nantes Métropole"));
    for (const [k, t] of [["parkings", "Parkings du centre"], ["relais", "Parcs-relais"]]) { const q = !E.rate.has(k) && total(E, k); L.push(...(q ? ligne(t, `${fmt(q.libres)} places libres sur ${fmt(q.places)}`, `${q.n} ouverts`, FIL.quand(q.t, true), "Nantes Métropole") : muet(E, t, k, "Nantes Métropole"))); }
    if (E.air && !E.rate.has("air")) { const a = indice(E, n); L.push(...(a ? ligne("Qualité de l'air", a.texte, a.quand, "Air Pays de la Loire") : ligne("Qualité de l'air", "pas d'indice publié", "Air Pays de la Loire"))); } else L.push(...muet(E, "Qualité de l'air", "air", "Air Pays de la Loire"));
    L.push(...stations(tp));
    if (E.pollens && !E.rate.has("pollens")) { const p = E.pollens.filter(r => r.state > 0).map(r => r.name.toLowerCase()), q = E.pollensDate?.metas?.default?.data_processed;      // E.pollensDate : null si la date n'a pas pu être lue
      L.push(...ligne("Pollens", p.length ? `en émission : ${p.join(", ")}` : "aucune émission", `${E.pollens.length} espèces suivies`, q ? `relevé du ${jour(q)}` : null, "Pollinarium de Nantes")); } else L.push(...muet(E, "Pollens", "pollens", "Pollinarium de Nantes"));
    return L;
  }
  const NOTE = "Trafic, parkings, indice de l'air et pollens : données ouvertes de Nantes Métropole, lues par votre navigateur. Air mesuré : stations d'Air Pays de la Loire ; leurs courbes sont dans Couches, « Qualité de l'air ». Pour revoir les 48 dernières heures, glissez l'heure vers la gauche, dans la barre du bas. Trams et bus : dans Couches, « Vie en ville ».", AVENIR = "La maquette montre une prévision : météo et Loire sont celles du moment montré, mais trafic, parkings, air et pollens restent ceux de maintenant. ";
  /** Le titre et la note du tableau disent toujours de quand sont les valeurs. */
  function entete() { const t = moment(), S = t == null ? null : source(), f = etat.fil;
    return t == null ? ["En direct", (f?.oui && !f.ici ? AVENIR : "") + NOTE] : [S ? `Mesures gardées : ${FIL.quand(S.t)}` : `Moment passé : ${FIL.quand(t)}`, S ? `La maquette montre un moment passé (${FIL.quand(t)}). Trafic, parkings, indice de l'air et pollens sont ceux du relevé gardé le plus proche, noté ${FIL.quand(S.t)} par le robot du projet : ce ne sont pas les valeurs de maintenant. Le robot passe quand GitHub le lance, en général toutes les 30 minutes à quelques heures ; entre deux relevés, rien n'est inventé. « Air mesuré » ne vient pas du robot : Air Pays de la Loire garde lui-même chaque heure. Pour revenir à maintenant : « Revenir à maintenant », près de l'heure.` : "La maquette montre un moment passé. Le robot du projet garde trois jours de relevés, notés quand GitHub le lance ; il n'en a pas à moins de deux heures de ce moment."]; }
  function ecrit() { const [t, n] = entete(), f = $("fiche"); dl.replaceChildren(...lignes()); const h = f.querySelector("h2"), p = f.querySelector("p.note"); if (h && h.textContent !== t) h.textContent = t; if (p && p.textContent !== n) p.textContent = n; }
  /** Les stations de l'air ne sont lues que si le tableau est ouvert. */
  const lisAir = () => { if (dl?.isConnected && !$("fiche").hidden) airDirect("NO2").then(() => { if (dl?.isConnected && !$("fiche").hidden) ecrit(); }); };
  async function rafraichit() { lisAir(); await charge(); if (voir) pose(); if (dl?.isConnected && !$("fiche").hidden) ecrit(); else dl = null; if (!voir && !dl) { clearInterval(minuteur); minuteur = null; } }
  const suis = () => { if (!minuteur) minuteur = setInterval(() => { if (!document.hidden) rafraichit(); }, 2 * MIN); if (Date.now() - E.fait > 2 * MIN) return rafraichit(); return Promise.resolve(); };
  function ouvre() { fiche(...entete().slice(0, 1), lignes(), entete()[1], {texte: voir ? "Retirer les parkings de la maquette" : "Montrer les parkings sur la maquette", fait: () => { api.montre(!voir); ouvre(); etat.couchesMaj?.(); }}); dl = $("fiche").querySelector("dl"); dl.classList.add("direct"); lisAir(); suis(); }
  // ------------------------------------------------------------------ les panneaux
  const rayon = new THREE.Raycaster(), pt = new THREE.Vector2();
  const api = {
    get visible() { return voir; }, ouvre,
    /** Les places libres du moment montré, pour la visite des équipements : {centre, relais}, chacun {n, libres, places, t} ou null. */
    places() { const S = source(); return {centre: S && total(S, "parkings"), relais: S && total(S, "relais")}; },
    async montre(v) { voir = v; G.visible = v; if (v) { await suis(); pose(); } demande(); },
    legende() { const S = source(), t = moment(); if (!S) return [el("p", {class: "note"}, "Pas de relevé gardé autour du moment montré : les panneaux sont retirés.")]; const p = total(S, "parkings"), r = total(S, "relais"); return [el("p", {class: "note"}, p || r ? `Places libres ${t == null ? "en ce moment" : "au relevé gardé (" + FIL.quand(S.t, true) + ")"} : ${p ? fmt(p.libres) + " dans les parkings du centre" : ""}${p && r ? ", " : ""}${r ? fmt(r.libres) + " dans les parcs-relais" : ""}. Le chiffre du panneau est le nombre de places libres ; la barre, la part libre. Source : Nantes Métropole.` : E.rate.has("parkings") ? "Les parkings ne répondent pas pour le moment." : "Chargement…")]; },
    anime() { return false; },
    clic(px, py) { if (!voir || etat.monde) return false; pt.set(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2); rayon.setFromCamera(pt, cam); const h = rayon.intersectObjects([...pan.values()], false)[0]; if (!h) return false; const p = h.object.userData.p, o = p.etat === 5;
      fiche(p.relais ? p.nom : "Parking " + p.nom, [["Places libres", o ? fmt(p.libres) : null], ["Places en tout", p.places ? fmt(p.places) : null], ["État", ETAT[p.etat] || "inconnu"], ["Adresse", p.adresse], ["Relevé", p.t ? FIL.quand(p.t, true) : null]].flatMap(([a, b]) => b ? [el("dt", {}, a), el("dd", {}, b)] : []), moment() == null ? "Mesuré : comptage des entrées et sorties, publié par Nantes Métropole et relu toutes les deux minutes. Le panneau est posé à l'adresse du parking, pas sur son entrée." : "Mesuré, puis gardé par le robot du projet : c'est le comptage publié par Nantes Métropole à l'heure du relevé, pas celui de maintenant."); return true; }};
  return api;
}
