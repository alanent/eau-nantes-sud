// Le tableau « En direct » : ce que la ville mesure en ce moment (météo, Loire, trafic, parkings, air, pollens), chaque valeur avec son heure et sa source.
// Les parkings et les parcs-relais ont aussi leur panneau sur la maquette, avec le nombre de places libres. Une source qui ne répond pas est dite, jamais remplacée.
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

async function charge() {
  E.fait = Date.now(); await Promise.all(Object.entries(SRC).map(([k, u]) => json(u).then(d => { E[k] = d.results || d; E.lu[k] = Date.now(); E.rate.delete(k); }).catch(e => { console.info("en direct,", k, ":", e.message); E.rate.add(k); })));
}
/** Les parkings des deux listes, posés dans la maquette : [{nom, relais, x, z, libres, places, etat, t}]. */
function parkings() {
  const l = []; for (const [k, relais] of [["parkings", false], ["relais", true]]) for (const r of E[k] || []) { if (!r.location) continue; const [X, Y] = l93(r.location.lon, r.location.lat), x = X - O[0], z = -(Y - O[1]); if (x < -3300 || x > 5700 || z < -5650 || z > 3350) continue;
    l.push({nom: nomP(r.nom_complet || r.grp_nom), relais, x, z, libres: r.grp_disponible, places: r.grp_exploitation, plein: r.grp_complet, etat: +r.grp_statut, t: Date.parse(r.grp_horodatage), adresse: r.adresse}); } return l;
}
/** Le total d'une liste : places libres et places en tout des parkings ouverts, et l'heure du relevé le plus récent. */
function total(k) { const R = (E[k] || []).filter(r => +r.grp_statut === 5 && r.grp_exploitation > 0); return R.length ? {n: R.length, libres: R.reduce((s, r) => s + Math.max(r.grp_disponible, 0), 0), places: R.reduce((s, r) => s + r.grp_exploitation, 0), t: Math.max(...R.map(r => Date.parse(r.grp_horodatage) || 0))} : null; }

export function tableau({etat, demande, fiche, alt}) {
  const {sc, cam} = etat, G = new THREE.Group(); G.name = "parkings"; G.visible = false; sc.add(G); let voir = false, minuteur = null, dl = null;
  const pan = new Map();      // un panneau par parking : la place libre en chiffres, une barre pour la part libre, jamais la couleur seule
  function dessine(p) {
    const c = document.createElement("canvas"); c.width = 320; c.height = 112; const g = c.getContext("2d"), ouvert = p.etat === 5, part = ouvert && p.places ? Math.min(Math.max(p.libres / p.places, 0), 1) : 0, complet = ouvert && p.libres <= Math.max(p.plein || 0, 0), teinte = !ouvert ? "#6b7480" : complet || part < .08 ? "#b3261e" : part < .25 ? "#a65a00" : "#1e7a3c";
    g.fillStyle = "#fbfaf6"; g.beginPath(); g.roundRect(2, 2, 316, 108, 18); g.fill(); g.lineWidth = 4; g.strokeStyle = "rgba(20, 35, 45, .35)"; g.stroke(); g.fillStyle = "#1f5fa8"; g.beginPath(); g.roundRect(14, 14, p.relais ? 104 : 70, 70, 10); g.fill(); g.fillStyle = "#fff"; g.font = `700 ${p.relais ? 40 : 58}px system-ui, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(p.relais ? "P+R" : "P", p.relais ? 66 : 49, 51);
    g.fillStyle = teinte; g.font = `700 ${ouvert && !complet ? 56 : 34}px system-ui, sans-serif`; g.textAlign = "left"; g.fillText(!ouvert ? (p.etat === 2 ? "abonnés" : p.etat === 1 ? "fermé" : "?") : complet ? "complet" : fmt(p.libres), p.relais ? 130 : 98, 51);
    g.fillStyle = "rgba(20, 35, 45, .16)"; g.fillRect(14, 92, 292, 8); g.fillStyle = teinte; g.fillRect(14, 92, 292 * part, 8); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  }
  function pose() {
    const vus = new Set(); for (const p of parkings()) { const k = (p.relais ? "r" : "p") + p.nom; vus.add(k); let s = pan.get(k);
      if (!s) { s = new THREE.Sprite(new THREE.SpriteMaterial({sizeAttenuation: false, depthTest: false, transparent: true, fog: false, toneMapped: false})); s.scale.set(.1, .035, 1); s.center.set(.5, 0); s.renderOrder = 30; const m = new THREE.Mesh(new THREE.CylinderGeometry(.35, .35, 1, 6), new THREE.MeshBasicMaterial({color: 0x1f5fa8, fog: false})); m.name = "mat"; G.add(s, m); s.userData.mat = m; pan.set(k, s); }
      const y = Math.max(alt(p.x, p.z), 0), cle = `${p.libres}|${p.etat}`; if (s.userData.cle !== cle) { s.material.map?.dispose(); s.material.map = dessine(p); s.material.needsUpdate = true; s.userData.cle = cle; }
      s.userData.p = p; s.position.set(p.x, y + 34, p.z); s.userData.mat.position.set(p.x, y + 17, p.z); s.userData.mat.scale.set(1, 34, 1); }
    for (const [k, s] of pan) if (!vus.has(k)) { G.remove(s, s.userData.mat); s.material.map?.dispose(); pan.delete(k); } demande();
  }
  // ------------------------------------------------------------------ le tableau
  const sous = (...t) => el("small", {}, t.filter(Boolean).join(" · ")), ligne = (t, v, ...s) => [el("dt", {}, t), el("dd", {}, v, sous(...s))], muet = (t, k, src) => ligne(t, E.lu[k] ? "ne répond plus" : E.fait && E.rate.has(k) ? "ne répond pas" : "chargement…", src);
  function lignes() {
    const n = Date.now(), L = [], me = FIL.meteo(n), lo = FIL.loire(n), d = FIL.D.obs.at(-1);
    L.push(...(me ? ligne("Météo", me.texte, "prévision de l'heure", "Open-Meteo") : ligne("Météo", "ne répond pas", "Open-Meteo")));
    L.push(...(lo ? ligne("Loire à Nantes", `${fmt(lo.h, 2)} m à l'échelle, ${lo.genre}`, d ? `dernière mesure ${FIL.quand(d[0], true)}` : null, lo.genre === "mesurée" ? "Hub'Eau" : "Vigicrues") : ligne("Loire à Nantes", "pas de donnée", "Hub'Eau")));
    if (E.trafic && !E.rate.has("trafic")) { const T = Object.fromEntries(E.trafic.map(r => [r.etat_trafic, r.n])), f = T["Fluide"] || 0, de = T["Dense"] || 0, sa = (T["Saturé"] || 0) + (T["Bloqué"] || 0), m = f + de + sa, h = Math.max(...E.trafic.map(r => Date.parse(r.h) || 0));
      L.push(...ligne("Trafic routier", m ? `${fmt(f)} axes fluides, ${fmt(de)} denses, ${fmt(sa)} saturés ou bloqués` : "aucun axe mesuré en ce moment", m ? `${fmt(T["Indéterminé"] || 0)} axes sans mesure` : null, h ? FIL.quand(h, true) : null, "Nantes Métropole")); } else L.push(...muet("Trafic routier", "trafic", "Nantes Métropole"));
    for (const [k, t] of [["parkings", "Parkings du centre"], ["relais", "Parcs-relais"]]) { const q = !E.rate.has(k) && total(k); L.push(...(q ? ligne(t, `${fmt(q.libres)} places libres sur ${fmt(q.places)}`, `${q.n} ouverts`, FIL.quand(q.t, true), "Nantes Métropole") : muet(t, k, "Nantes Métropole"))); }
    if (E.air && !E.rate.has("air")) { const auj = new Date(n).toLocaleDateString("sv-SE", {timeZone: "Europe/Paris"}), a = E.air.find(r => r.date_ech === auj) || E.air.find(r => r.date_ech < auj);
      L.push(...(a ? ligne("Qualité de l'air", `${a.lib_qual} (${a.code_qual} sur 6)`, a.date_ech === auj ? (a.etat_indice === "Prévisionnelle" ? "prévision du jour" : "indice du jour") : `indice du ${jour(a.date_ech)}`, "Air Pays de la Loire") : ligne("Qualité de l'air", "pas d'indice publié", "Air Pays de la Loire"))); } else L.push(...muet("Qualité de l'air", "air", "Air Pays de la Loire"));
    if (E.pollens && !E.rate.has("pollens")) { const p = E.pollens.filter(r => r.state > 0).map(r => r.name.toLowerCase()), q = E.pollensDate?.metas?.default?.data_processed;
      L.push(...ligne("Pollens", p.length ? `en émission : ${p.join(", ")}` : "aucune émission", `${E.pollens.length} espèces suivies`, q ? `relevé du ${jour(q)}` : null, "Pollinarium de Nantes")); } else L.push(...muet("Pollens", "pollens", "Pollinarium de Nantes"));
    return L;
  }
  const NOTE = "Les valeurs sont celles de maintenant, même si la maquette montre une autre heure. Trafic, parkings, air et pollens : données ouvertes de Nantes Métropole, lues par votre navigateur. Trams et bus : dans Couches, « La ville en mouvement ».";
  async function rafraichit() { await charge(); if (voir) pose(); if (dl?.isConnected && !$("fiche").hidden) dl.replaceChildren(...lignes()); else dl = null; if (!voir && !dl) { clearInterval(minuteur); minuteur = null; } }
  const suis = () => { if (!minuteur) minuteur = setInterval(() => { if (!document.hidden) rafraichit(); }, 2 * MIN); if (Date.now() - E.fait > 2 * MIN) return rafraichit(); return Promise.resolve(); };
  function ouvre() { fiche("En direct", lignes(), NOTE, {texte: voir ? "Retirer les parkings de la maquette" : "Montrer les parkings sur la maquette", fait: () => { api.montre(!voir); ouvre(); etat.couchesMaj?.(); }}); dl = $("fiche").querySelector("dl"); dl.classList.add("direct"); suis(); }
  // ------------------------------------------------------------------ les panneaux
  const rayon = new THREE.Raycaster(), pt = new THREE.Vector2();
  const api = {
    get visible() { return voir; }, ouvre,
    async montre(v) { voir = v; G.visible = v; if (v) { await suis(); pose(); } demande(); },
    legende() { const p = total("parkings"), r = total("relais"); return [el("p", {class: "note"}, p || r ? `Places libres en ce moment : ${p ? fmt(p.libres) + " dans les parkings du centre" : ""}${p && r ? ", " : ""}${r ? fmt(r.libres) + " dans les parcs-relais" : ""}. Le chiffre du panneau est le nombre de places libres ; la barre, la part libre. Source : Nantes Métropole.` : E.rate.has("parkings") ? "Les parkings ne répondent pas pour le moment." : "Chargement…")]; },
    anime() { return false; },
    clic(px, py) { if (!voir || etat.monde) return false; pt.set(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2); rayon.setFromCamera(pt, cam); const h = rayon.intersectObjects([...pan.values()], false)[0]; if (!h) return false; const p = h.object.userData.p, o = p.etat === 5;
      fiche(p.relais ? p.nom : "Parking " + p.nom, [["Places libres", o ? fmt(p.libres) : null], ["Places en tout", p.places ? fmt(p.places) : null], ["État", ETAT[p.etat] || "inconnu"], ["Adresse", p.adresse], ["Relevé", p.t ? FIL.quand(p.t, true) : null]].flatMap(([a, b]) => b ? [el("dt", {}, a), el("dd", {}, b)] : []), "Mesuré : comptage des entrées et sorties, publié par Nantes Métropole et relu toutes les deux minutes. Le panneau est posé à l'adresse du parking, pas sur son entrée."); return true; }};
  return api;
}
