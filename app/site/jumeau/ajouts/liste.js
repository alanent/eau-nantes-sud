// Les chantiers d'ajouts branchés dans la page, dans l'ordre de chargement. Chaque nom a son dessin (ajouts/<nom>.js), ses données (couches/ajouts/<nom>.json)
// et son script (app/scripts/ajouts/<nom>.py). Voir app/scripts/ajouts/LISEZMOI.md. En rendu économe, seuls ceux de TOUJOURS sont chargés ; en rendu normal, tous sauf ceux de DETAILLE.
export const AJOUTS = ["drapeaux", "massifs", "parkings", "grues", "marquage", "velos", "aires", "voirie", "quais", "balises", "sport", "signaux", "gens", "rail", "rue", "cimetieres"];
// Les chantiers les plus denses (figurants, véhicules garés, mobilier de rue : 220 000 triangles à eux trois) ne se chargent qu'en rendu détaillé.
export const DETAILLE = ["gens", "parkings", "rue"];
// Toujours affichés, même en rendu économe (demande du 24 décembre 2026) : les grues de chantier et les dalles des cimetières.
export const TOUJOURS = ["grues", "cimetieres"];
