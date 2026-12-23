// Le rendu choisi : « détaillé », celui de l'ouverture sur un ordinateur, ou « léger », celui de l'ouverture au téléphone et sur une petite machine
// (quatre cœurs ou moins, ou 4 Go de mémoire ou moins, quand le navigateur le dit). Le choix du visiteur est gardé
// dans son navigateur pour la fois suivante ; ?rendu=detaille ou ?rendu=leger l'emporte.
const voulu = new URLSearchParams(location.search).get("rendu"), TEL = Math.min(innerWidth, innerHeight) < 600, PETIT = TEL || (navigator.hardwareConcurrency || 8) <= 4 || (navigator.deviceMemory || 8) <= 4; let su = null; try { su = localStorage.getItem("jumeau-rendu"); } catch { /* navigation privée : on ne garde rien */ }
/** À lire à chaque usage, jamais à copier : le visiteur peut changer de rendu en cours de route. */
export const RENDU = {leger: voulu ? voulu !== "detaille" : su ? su !== "detaille" : PETIT};
export function garde(leger) { RENDU.leger = leger; try { localStorage.setItem("jumeau-rendu", leger ? "leger" : "detaille"); } catch { /* rien */ } }
