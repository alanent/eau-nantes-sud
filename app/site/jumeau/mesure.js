// Mesurer : un clic donne l'altitude d'un point et sa hauteur au-dessus du sol ; deux clics, la distance, le dénivelé et la coupe du relief entre les deux.
import * as THREE from "three";
import {$, clip, el, fmt} from "./outils.js";

const NS = "http://www.w3.org/2000/svg", svg = (n, a = {}, ...e) => { const o = document.createElementNS(NS, n); for (const [k, v] of Object.entries(a)) o.setAttribute(k, v); o.append(...e); return o; };

/** touche : le point du modèle détaillé sous le doigt ; sol : celui du relief, partout, même là où la ville n'est dessinée qu'en léger. */
export function mesure({etat, demande, fiche, aide, alt, touche, sol}) {
  const {sc, cam} = etat, G = new THREE.Group(); G.name = "mesure"; G.visible = false; sc.add(G); const o = {color: 0xd8432e, depthTest: false, transparent: true, fog: false, toneMapped: false};
  const trait = new THREE.Line(new THREE.BufferGeometry().setAttribute("position", new THREE.BufferAttribute(new Float32Array(6), 3)), new THREE.LineBasicMaterial(o)), bouts = [0, 1].map(() => new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), new THREE.MeshBasicMaterial(o))); trait.renderOrder = 25; trait.frustumCulled = false; for (const b of bouts) b.renderOrder = 26; G.add(trait, ...bouts);
  let actif = false, P = [];
  /** La coupe du sol entre a et b : un point par mètre, 240 au plus. Le trait droit relie les deux points touchés. */
  function coupe(a, b) {
    const d = Math.hypot(b.x - a.x, b.z - a.z), n = clip(Math.ceil(d), 12, 240), Z = []; for (let i = 0; i <= n; i++) Z.push(alt(a.x + (b.x - a.x) * i / n, a.z + (b.z - a.z) * i / n)); const bas = Math.min(...Z, a.y, b.y), haut = Math.max(...Z, a.y, b.y), e = Math.max(haut - bas, 1), l = 264, h = 96, X = i => 4 + (l - 8) * i / n, Y = z => h - 16 - (h - 30) * (z - bas) / e;
    return {min: Math.min(...Z), max: Math.max(...Z), dessin: svg("svg", {viewBox: `0 0 ${l} ${h}`, width: "100%", role: "img", "aria-label": `Coupe du relief : le sol va de ${fmt(Math.min(...Z), 1)} à ${fmt(Math.max(...Z), 1)} mètres d'altitude sur ${fmt(d)} mètres.`, style: "display: block; margin-top: 10px"},
      svg("path", {d: `M${X(0)} ${h - 12} ` + Z.map((z, i) => `L${X(i).toFixed(1)} ${Y(z).toFixed(1)}`).join(" ") + ` L${X(n)} ${h - 12} Z`, fill: "rgba(120, 100, 70, .28)", stroke: "#6b5a3c", "stroke-width": 1.5, "stroke-linejoin": "round"}),
      svg("line", {x1: X(0), y1: Y(a.y), x2: X(n), y2: Y(b.y), stroke: "#d8432e", "stroke-width": 1.5, "stroke-dasharray": "5 4"}), svg("circle", {cx: X(0), cy: Y(a.y), r: 3.5, fill: "#d8432e"}), svg("circle", {cx: X(n), cy: Y(b.y), r: 3.5, fill: "#d8432e"}),
      svg("text", {x: 4, y: h - 1, "font-size": 11, fill: "currentColor"}, "départ"), svg("text", {x: l - 4, y: h - 1, "font-size": 11, fill: "currentColor", "text-anchor": "end"}, `${fmt(d)} m`), svg("text", {x: 4, y: 10, "font-size": 11, fill: "currentColor"}, `sol de ${fmt(Math.min(...Z), 1)} à ${fmt(Math.max(...Z), 1)} m d'altitude`))};
  }
  const dl = l => l.flatMap(([t, v]) => v ? [el("dt", {}, t), el("dd", {}, v)] : []), FIN = {texte: "Finir la mesure", fait: () => api.active(false)};
  /* Dans la fiche, pas dans le message du bas : au téléphone, elle le couvre. */
  const LOIN = "De si loin, la mesure se fait sur le sol. Approchez-vous pour un toit ou un pont. ";
  function dit() {
    const [a, b] = P; if (!a) return; const sa = alt(a.x, a.z), ha = a.y - sa;
    if (!b) return fiche("Mesure", dl([["Altitude du point", `${fmt(a.y, 1)} m`], ["Sol à cet endroit", `${fmt(sa, 1)} m`], ["Hauteur au-dessus du sol", ha > .5 ? `${fmt(ha, 1)} m` : null]]), (a.loin ? LOIN : "") + "Cliquez un second point pour mesurer la distance et voir la coupe du relief. Altitudes : LiDAR de l'IGN, niveau de la mer pour zéro.", FIN);
    const d = Math.hypot(b.x - a.x, b.z - a.z), dz = b.y - a.y, c = coupe(a, b);
    fiche("Mesure", dl([["Distance à plat", d < 1000 ? `${fmt(d, 1)} m` : `${fmt(d / 1000, 2)} km`], ["En ligne droite", Math.abs(dz) > 1 ? `${fmt(Math.hypot(d, dz), 1)} m` : null], ["Dénivelé", Math.abs(dz) < .05 ? "aucun" : `${dz > 0 ? "monte" : "descend"} de ${fmt(Math.abs(dz), 1)} m`], ["Pente moyenne", d > 2 && Math.abs(dz) > .05 ? `${fmt(Math.abs(dz) / d * 100, 1)} %` : null], ["Altitude du départ", `${fmt(a.y, 1)} m`], ["Altitude de l'arrivée", `${fmt(b.y, 1)} m`]]),
      (a.loin || b.loin ? LOIN : "Les deux points sont ceux que vous avez touchés : un toit, un pont ou le sol. ") + "La coupe suit le sol relevé au LiDAR de l'IGN, sans les bâtiments ; le trait en pointillé relie vos deux points. Cliquez de nouveau pour recommencer.", FIN); $("fiche").querySelector("dl").after(c.dessin);
  }
  function trace() { const [a, b] = P; G.visible = actif && !!a; if (!a) return demande(); const q = b || a, p = trait.geometry.attributes.position; p.setXYZ(0, a.x, a.y + .15, a.z); p.setXYZ(1, q.x, q.y + .15, q.z); p.needsUpdate = true; bouts[0].position.set(a.x, a.y, a.z); bouts[1].position.set(q.x, q.y, q.z); bouts[1].visible = !!b; demande(); }
  const api = {
    get actif() { return actif; },
    active(v) { actif = v; P = []; trace(); $("mesurer").setAttribute("aria-pressed", v); if (v) aide("Cliquez un point de la maquette, puis un second"); else { $("fiche").hidden = true; aide(""); } },
    anime() { if (G.visible) for (const b of bouts) b.scale.setScalar(clip(cam.position.distanceTo(b.position) * .006, .12, 30) / cam.zoom); return false; },
    clic(px, py) { if (!actif || etat.monde) return false; const t = touche(px, py), h = t || sol(px, py); if (!h) { aide("Pas de sol à mesurer ici. Touchez un point plus près, ou approchez-vous."); return true; } if (P.length >= 2) P = []; P.push({x: h.x, y: h.y, z: h.z, loin: !t}); trace(); dit(); return true; }};
  return api;
}
