// Les radios nantaises, en direct : une petite icône, une liste, un volume. Rien n'est demandé aux radios tant qu'on n'a pas choisi une station.
// Le son vient directement du diffuseur de chaque radio, par l'adresse que le répertoire public radio-browser.info lui connaît. Rien n'est enregistré ni rediffusé ici.
import {$, el} from "./outils.js";

const LAFRAP = "https://diffusion.lafrap.fr/";
const RADIOS = [
  ["AlterNantes", "98.1, associative", LAFRAP + "alternantes.mp3", "https://www.alternantesfm.net/"],
  ["Prun'", "92.0, la radio des étudiants", "https://www.prun.net/stream/", "https://www.prun.net/"],
  ["Jet FM", "91.2, associative, Saint-Herblain", LAFRAP + "jetfm.mp3", "https://www.jetfm.fr/"],
  ["SUN", "93.0, le son unique", LAFRAP + "sunhd.mp3", "https://lesonunique.com/"],
  ["euradio", "101.3, l'Europe depuis Nantes", "https://euradio.fr/stream/", "https://euradio.fr/"],
  ["Radio Fidélité", "103.8, chrétienne", LAFRAP + "fidelite.mp3", "https://radio-fidelite.fr/"],
  ["ici Loire Océan", "101.8, service public", "https://icecast.radiofrance.fr/fbloireocean-midfi.mp3", "https://www.francebleu.fr/loire-ocean"],
  ["Hit West", "musicale, Bretagne et Pays de la Loire", "https://stream.rcs.revma.com/5n0e0dhnfm3vv", "https://www.hitwest.com/"]];

/** Branche le bouton et la liste. Un seul lecteur : changer de station coupe la précédente. */
export function radio() {
  const B = $("btRadio"), P = $("radio"); let a = null, cours = -1, muette = -1, etat = "", volume = .7, garde = 0; try { const v = parseFloat(localStorage.getItem("jumeau-radio-volume")); if (v >= 0 && v <= 1) volume = v; } catch { /* navigation privée */ }
  const dit = el("p", {class: "note", role: "status"});
  const lignes = RADIOS.map(([nom, quoi], i) => el("button", {type: "button", "aria-pressed": "false", onclick: () => i === cours ? coupe() : joue(i)}, el("b", {}, nom), el("span", {}, quoi)));
  const veille = v => { clearTimeout(garde); garde = setTimeout(() => { if (v === a && etat !== "joue") coupe("rate"); }, 20000); };
  const son = el("input", {type: "range", min: "0", max: "1", step: ".05", value: String(volume), "aria-label": "Volume", oninput: e => { volume = +e.target.value; if (a) a.volume = volume; try { localStorage.setItem("jumeau-radio-volume", volume); } catch { /* rien */ } }});
  function montre() { lignes.forEach((b, i) => b.setAttribute("aria-pressed", String(i === cours))); B.classList.toggle("joue", etat === "joue"); B.title = cours < 0 ? "Radios nantaises en direct" : `Radio : ${RADIOS[cours][0]}`; B.setAttribute("aria-label", B.title);
    dit.replaceChildren(...(cours < 0 ? etat === "rate" ? [`${RADIOS[muette][0]} ne répond pas. Certains réseaux d’entreprise ou d’école bloquent les radios : essayez en 4G ou 5G, ou `, el("a", {href: RADIOS[muette][3], target: "_blank", rel: "noopener noreferrer"}, "sur son site", el("span", {class: "lecteur-seul"}, " (nouvel onglet)")), "."] : ["Choisissez une radio. Le son vient directement de son diffuseur."] : [etat === "attend" ? "Connexion…" : `En direct : ${RADIOS[cours][0]}. `, etat === "joue" ? el("a", {href: RADIOS[cours][3], target: "_blank", rel: "noopener noreferrer"}, "Son site", el("span", {class: "lecteur-seul"}, " (nouvel onglet)")) : ""])); }
  function ferme() { clearTimeout(garde); if (a) { const v = a; a = null; v.pause(); v.removeAttribute("src"); v.load(); } }
  function coupe(raison = "") { ferme(); muette = cours; cours = -1; etat = raison; montre(); }
  function joue(i) { ferme(); cours = i; etat = "attend"; const v = a = new Audio(); v.volume = volume; v.preload = "none"; v.onplaying = () => { if (v === a) { clearTimeout(garde); etat = "joue"; montre(); } }; v.onwaiting = () => { if (v === a) { etat = "attend"; montre(); veille(v); } }; v.onpause = () => { if (v === a && !v.ended) coupe(); }; v.onerror = v.onended = () => { if (v === a) coupe("rate"); }; v.src = RADIOS[i][2]; v.play().catch(() => { if (v === a) coupe("rate"); }); veille(v); montre(); }
  const ouvre = v => { P.hidden = !v; B.setAttribute("aria-expanded", String(v)); if (v) (lignes[Math.max(cours, 0)]).focus({preventScroll: true}); };
  P.replaceChildren(el("h2", {}, "Radios nantaises"), el("div", {class: "stations"}, ...lignes), el("label", {class: "volume"}, "Volume", son), dit); montre();
  B.onclick = () => ouvre(P.hidden); addEventListener("keydown", e => { if (e.key === "Escape" && !P.hidden && (P.contains(e.target) || B.contains(e.target) || e.target === document.body)) { e.stopImmediatePropagation(); ouvre(false); B.focus({preventScroll: true}); } }, true);
  const t = new Audio(); t.volume = .5; setTimeout(() => { if (Math.abs(t.volume - .5) > .01) son.parentNode.hidden = true; }, 300);      // iPhone et iPad ne laissent pas la page régler le volume
  addEventListener("pointerdown", e => { if (!P.hidden && !P.contains(e.target) && !B.contains(e.target)) ouvre(false); }, true);
}
