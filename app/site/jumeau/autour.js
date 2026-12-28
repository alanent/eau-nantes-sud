// Le bas de la fiche : voir le même endroit sur une carte ou en photo de rue, et demander une amélioration de la maquette.
// Les liens n'envoient rien tant qu'on ne les ouvre pas. Une demande part dans Firestore (« demandes », formule gratuite) : écriture seule,
// personne ne peut la relire depuis le web. On la lit avec app/scripts/demandes_lire.py. Les tailles sont aussi vérifiées par firestore.rules.
import {el, wgs} from "./outils.js";

const URL_ = "https://firestore.googleapis.com/v1/projects/rezeau/databases/(default)/documents/demandes", MIN = 5, MAX = 600, PAUSE = 20e3;
const GENRES = [["batiment", "Ce bâtiment"], ["sol", "La rue, le sol ou la place"], ["interieur", "L'intérieur"], ["manque", "Il manque quelque chose"], ["autre", "Autre chose"]];
let dernier = -PAUSE;

/** Ajoute des boutons à la fiche, au-dessus de ce bas de page s'il est là. */
export function ajoute(...e) { const f = document.getElementById("fiche"), bas = f.querySelector(".autour"); bas ? bas.before(...e) : f.append(...e); }

/** Les adresses du même point (x vers l'est, z vers le sud) ailleurs sur le web. */
export function ailleurs(x, z) {
  const [lon, lat] = wgs(354500 + x, 6688350 - z).map(v => v.toFixed(6));
  return [["OpenStreetMap", `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=19/${lat}/${lon}`, "La carte libre du même endroit"],
    ["Photos de rue", `https://api.panoramax.xyz/#focus=map&map=18/${lat}/${lon}`, "Panoramax, les photos de rue libres"],
    ["Street View", `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${lat}%2C${lon}`, "Google Street View"]];
}

const texte = v => ({stringValue: v}), entier = v => ({integerValue: String(Math.round(v))});
async function envoie(d) {
  const r = await fetch(URL_, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({fields: {genre: texte(d.genre), texte: texte(d.texte), lieu: texte(d.lieu.slice(0, 120)), ref: texte((d.ref || "").slice(0, 80)), vue: texte(d.vue.slice(0, 200)), x: entier(d.x), z: entier(d.z), version: texte(d.version.slice(0, 12))}})});
  if (!r.ok) throw new Error("demande refusée : " + r.status);
}

/** Le bas de la fiche. `o` : {x, z, lieu, ref, dedans, version}. */
export function bas(o) {
  const bt = el("button", {class: "lien", type: "button", "aria-expanded": "false", onclick: () => { f.hidden = !f.hidden; bt.setAttribute("aria-expanded", String(!f.hidden)); if (!f.hidden) { zone.focus({preventScroll: true}); f.scrollIntoView({block: "nearest"}); } }}, "Demander une amélioration");
  const genre = el("select", {"aria-label": "Que faut-il améliorer ?"}, ...GENRES.map(([v, t]) => el("option", {value: v}, t))), zone = el("textarea", {rows: 3, maxlength: MAX, "aria-label": "Votre demande", placeholder: "Que faut-il corriger ou ajouter ici ?"});
  genre.value = o.dedans ? "interieur" : o.ref || /^(Bâtiment|Annexe)/.test(o.lieu) ? "batiment" : "sol"; const dit = el("p", {class: "retour", role: "status"}), part = el("button", {class: "action", type: "submit"}, "Envoyer");
  const f = el("form", {hidden: true, onsubmit: async e => { e.preventDefault(); const t = zone.value.trim();
    if (t.length < MIN) { dit.textContent = "Décrivez en quelques mots ce qu'il faut améliorer."; zone.focus(); return; } if (performance.now() - dernier < PAUSE) { dit.textContent = "Une demande vient de partir. Attendez quelques secondes avant la suivante."; return; }
    part.disabled = true; dit.textContent = "Envoi…";
    try { await envoie({...o, genre: genre.value, texte: t, vue: location.hash}); dernier = performance.now(); f.replaceChildren(el("p", {class: "retour", role: "status"}, "Merci, votre demande est envoyée avec l'endroit exact.")); }
    catch (x) { console.info(x.message); part.disabled = false; dit.textContent = "La demande n'a pas pu partir. Votre texte est gardé : réessayez dans un instant."; } }},
    genre, zone, el("p", {class: "note"}, "Demande anonyme : n'écrivez ni nom ni coordonnées. L'endroit et la vue sont joints."), part, dit);
  return el("div", {class: "autour"}, el("p", {class: "liens"}, "Voir aussi : ", ...ailleurs(o.x, o.z).flatMap(([n, u, t], i) => [i ? ", " : "", el("a", {href: u, target: "_blank", rel: "noopener noreferrer", title: t}, n)])), bt, f);
}
