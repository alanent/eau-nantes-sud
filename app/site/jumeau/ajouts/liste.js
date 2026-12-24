// Les chantiers d'ajouts branchés dans la page, dans l'ordre de chargement. Chaque nom a son dessin (ajouts/<nom>.js), ses données (couches/ajouts/<nom>.json)
// et son script (app/scripts/ajouts/<nom>.py). Voir app/scripts/ajouts/LISEZMOI.md. En rendu économe, aucun n'est chargé ; en rendu normal, tous sauf ceux de DETAILLE.
export const AJOUTS = ["drapeaux", "massifs", "parkings", "grues", "marquage", "velos", "aires", "voirie", "quais", "balises", "sport", "signaux", "gens", "rail", "rue", "cimetieres"];
// Les chantiers les plus denses (figurants, véhicules garés, mobilier de rue, dalles des cimetières : 280 000 triangles à eux quatre) ne se chargent qu'en rendu détaillé.
export const DETAILLE = ["gens", "parkings", "rue", "cimetieres"];
