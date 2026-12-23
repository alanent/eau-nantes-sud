// Le rendu choisi : « léger », celui de l'ouverture, ou « détaillé » pour la visite en cours. ?rendu=detaille ouvre directement en détaillé.
const voulu = new URLSearchParams(location.search).get("rendu");
/** À lire à chaque usage, jamais à copier : le visiteur peut changer de rendu en cours de route. */
export const RENDU = {leger: voulu !== "detaille"};
export function garde(leger) { RENDU.leger = leger; }
