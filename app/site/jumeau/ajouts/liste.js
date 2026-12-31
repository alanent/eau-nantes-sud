// Les chantiers d'ajouts branchés dans la page, dans l'ordre de chargement. Chaque nom a son dessin (ajouts/<nom>.js), ses données (couches/ajouts/<nom>.json)
// et son script (app/scripts/ajouts/<nom>.py). Voir app/scripts/ajouts/LISEZMOI.md. En rendu économe, seuls ceux de TOUJOURS sont chargés ; en rendu normal, tous sauf ceux de DETAILLE.
export const AJOUTS = ["drapeaux", "massifs", "parkings", "grues", "marquage", "velos", "aires", "voirie", "quais", "balises", "sport", "signaux", "gens", "rail", "rue", "cimetieres"];
// Les chantiers les plus denses (figurants, véhicules garés, mobilier de rue : 220 000 triangles à eux trois) ne se chargent qu'en rendu détaillé.
export const DETAILLE = ["gens", "parkings", "rue"];
// Toujours affichés, même en rendu économe (demande du 24 décembre 2026) : les grues de chantier et les dalles des cimetières.
export const TOUJOURS = ["grues", "cimetieres"];
// Chargés seulement quand la caméra arrive à moins de `rayon` mètres du lieu, dans tous les rendus : ni la première visite ni le reste de la ville ne les paient. [x vers l'est, y vers le nord, rayon].
export const PRES = {
  places_ouest: [[694, 960, 500], [390, 820, 450], [310, 700, 450], [732, 805, 500], [634, 770, 450]],
  places_est: [[1084, 962, 450], [1258, 1340, 400], [1360, 1465, 450], [848, 1145, 450], [376, 1286, 450]]
};
