// Le rendu choisi, parmi trois : « détaillé », celui de l'ouverture sur un ordinateur ; « léger » (dit « Normal » dans la page), celui d'une petite machine
// (quatre cœurs ou moins, ou 4 Go de mémoire ou moins, quand le navigateur le dit) ; « économe », celui de l'ouverture au téléphone :
// pas d'ombres, pas de halo, moins loin, moins d'objets, et seuls les trams et les bus allumés au départ.
// Le choix du visiteur est gardé dans son navigateur pour la fois suivante ; ?rendu=detaille, ?rendu=leger ou ?rendu=econome l'emporte.
export const NIVEAUX = ["econome", "leger", "detaille"];
const voulu = new URLSearchParams(location.search).get("rendu"), TEL = Math.min(innerWidth, innerHeight) < 600, PETIT = (navigator.hardwareConcurrency || 8) <= 4 || (navigator.deviceMemory || 8) <= 4; let su = null; try { su = localStorage.getItem("jumeau-rendu"); } catch { /* navigation privée : on ne garde rien */ }
/** À lire à chaque usage, jamais à copier : le visiteur peut changer de rendu en cours de route. `leger` est vrai aussi en rendu économe. */
export const RENDU = {niveau: NIVEAUX.includes(voulu) ? voulu : NIVEAUX.includes(su) ? su : TEL ? "econome" : PETIT ? "leger" : "detaille", get leger() { return this.niveau !== "detaille"; }, get econome() { return this.niveau === "econome"; }};
export function garde(niveau) { RENDU.niveau = NIVEAUX.includes(niveau) ? niveau : "leger"; try { localStorage.setItem("jumeau-rendu", RENDU.niveau); } catch { /* rien */ } }
