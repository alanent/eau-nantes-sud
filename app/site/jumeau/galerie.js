// La galerie des intérieurs : une icône photo, un aperçu de chaque lieu, un clic pour y entrer.
// Les aperçus sont pris dans la maquette (cartes/jumeau/apercus.mjs) : aucune photo des vrais lieux n'est publiée. Ils ne sont chargés qu'à l'ouverture, au fil du défilement.
import {adr} from "./adresses.js";
import {$, el} from "./outils.js";
import {LIEUX} from "./interieurs/liste.js";
import {visite} from "./interieurs.js";

const GENRES = [
  ["Monuments et musées", "pommeraye chateau nefs memorial maille_breze musee dobree museum palais hotel_de_ville tour_lu maison_radieuse oratoire imprimerie planetarium hommes_techniques imaginarium cap44 chateau_pe gaudiniere portereau villeneuve fremoire palace_icilundi grand_bain"],
  ["Églises et chapelles", "cathedrale saint_nicolas sainte_croix saint_donatien bon_port immaculee toutes_joies bongarant sainte_therese saint_similien saint_clement toutes_aides montfort lourdes saint_pasquier saint_etienne_chapelle hermeland_herblain hermeland_indre saint_leger saint_martin_vertou saint_pierre_carquefou"],
  ["Spectacles et expositions", "graslin lieu_unique cinematographe cite_des_congres zenith stereolux mixt bonne_garde cafe_theatre cent_noms ferrailleur petite_gare laps auditorium_reze fleuriaye odyssee theatre_beaulieu portevent cyclope hab_galerie"],
  ["Restaurants, bars et hôtels", "cigale nid magmaa radisson lulurouget tapage freia atlantide maison_maubreuil chateau_maubreuil little_atlantique mdm_hotel hotel_de_france sozo balthazar oldegar voltaire_opera le_reflet le_romarin chants_avril belle_de_jour debotte"],
  ["Sport et loisirs", "beaujoire palais_sports trocardiere patinoire leo_lagrange piscine_petit_port piscine_dervallieres mangin tennis_laporte bowlcenter trampoline co2_club battlekart city_kart"],
  ["Jardins, écoles et bibliothèques", "serre_tropicale serre_canaries serre_aride serres_blottereau agronaute manufacture locomotive iea_msh ecole_architecture beaux_arts_ecole mairie_doulon seraphine"],
  ["Transports, boutiques et ateliers", "gare_nantes aeroport tram_tfs tram_incentro ebusway pole_sud grand_val mysterieuse marche_arts halles_alstom halle6_est solilab"]];

/** Branche l'icône et le panneau. */
export function galerie() {
  const B = $("btGalerie"), P = $("galerie"), de = new Map(LIEUX.map(l => [l.cle, l])), rangs = GENRES.map(([nom, k]) => [nom, k.split(" ").map(c => de.get(c)).filter(Boolean)]), mis = new Set(rangs.flatMap(([, l]) => l)), reste = LIEUX.filter(l => !mis.has(l)); if (reste.length) rangs.push(["Autres lieux", reste]);
  let pret = false, choix = -1, invite = null; const vu = () => { invite?.remove(); invite = null; try { localStorage.setItem("jumeau-galerie", "vue"); } catch { /* navigation privée */ } };
  const ouvre = v => { if (v) { prepare(); vu(); } P.hidden = !v; B.setAttribute("aria-expanded", String(v)); if (v) P.querySelector("button").focus({preventScroll: true}); };
  const entre = l => { ouvre(false); $("vue").focus({preventScroll: true}); visite(l.cle); };
  function prepare() {
    if (pret) return; pret = true; const puces = [], parts = [];
    const filtre = i => { choix = choix === i ? -1 : i; parts.forEach((s, k) => { s.hidden = choix >= 0 && k !== choix; }); puces.forEach((b, k) => b.setAttribute("aria-pressed", String(k === choix))); P.scrollTop = 0; };
    for (const [i, [nom, L]] of rangs.entries()) {
      puces.push(el("button", {type: "button", "aria-pressed": "false", onclick: () => filtre(i)}, nom));
      parts.push(el("section", {}, el("h3", {}, nom), el("div", {class: "vues"}, ...L.map(l => el("button", {type: "button", onclick: () => entre(l)}, el("img", {src: adr(`./interieurs/apercus/${l.cle}.webp`), alt: "", width: "480", height: "320", loading: "lazy", decoding: "async", onerror: e => { e.target.style.visibility = "hidden"; }}), el("span", {}, el("span", {class: "lecteur-seul"}, "Entrer : "), l.titre))))));
    }
    P.replaceChildren(el("div", {class: "tete"}, el("h2", {}, `${LIEUX.length} lieux à visiter`), el("button", {type: "button", class: "hasard", onclick: () => entre(LIEUX[Math.floor(Math.random() * LIEUX.length)])}, "Au hasard"), el("button", {type: "button", class: "fermer", "aria-label": "Fermer", onclick: () => { ouvre(false); B.focus({preventScroll: true}); }}, "×")), el("div", {class: "puces", role: "group", "aria-label": "Trier par genre"}, ...puces), ...parts, el("p", {class: "note"}, "Aperçus pris dans la maquette. Une fois dedans, la note du haut dit ce qui est relevé et ce qui est supposé."));
  }
  B.onclick = () => ouvre(P.hidden);
  addEventListener("keydown", e => { if (e.key === "Escape" && !P.hidden && (P.contains(e.target) || B.contains(e.target) || e.target === document.body)) { e.stopImmediatePropagation(); ouvre(false); B.focus({preventScroll: true}); } }, true);
  addEventListener("pointerdown", e => { if (!P.hidden && !P.contains(e.target) && !B.contains(e.target)) ouvre(false); }, true);
  // À la première venue seulement : une bulle qui dit à quoi sert l'icône, et s'en va seule
  let deja = true; try { deja = !!localStorage.getItem("jumeau-galerie"); } catch { /* navigation privée : pas de bulle à chaque page */ }
  if (!deja) setTimeout(() => { if (pret || document.body.classList.contains("dedans")) return; invite = el("button", {type: "button", id: "invite", onclick: () => ouvre(true)}, `${LIEUX.length} lieux à visiter de l'intérieur`); document.body.append(invite); setTimeout(vu, 14000); }, 5000);
}
