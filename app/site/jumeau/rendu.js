// Le rendu choisi : « détaillé », celui de l'ouverture sur un ordinateur, ou « léger », celui de l'ouverture au téléphone. Le choix du visiteur est gardé
// dans son navigateur pour la fois suivante ; ?rendu=detaille ou ?rendu=leger l'emporte.
const voulu = new URLSearchParams(location.search).get("rendu"), TEL = Math.min(innerWidth, innerHeight) < 600; let su = null; try { su = localStorage.getItem("jumeau-rendu"); } catch { /* navigation privée : on ne garde rien */ }
/** À lire à chaque usage, jamais à copier : le visiteur peut changer de rendu en cours de route. */
export const RENDU = {leger: voulu ? voulu !== "detaille" : su ? su !== "detaille" : TEL};
export function garde(leger) { RENDU.leger = leger; try { localStorage.setItem("jumeau-rendu", leger ? "leger" : "detaille"); } catch { /* rien */ } }
