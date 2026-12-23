// Chantier modèle : les mâts de drapeau (couches/ajouts/drapeaux.json, écrit par app/scripts/ajouts/drapeaux.py).
// La place vient d'OpenStreetMap, la hauteur du LiDAR quand il a vu le mât ; le drapeau est un rectangle type, sans couleurs de pays.
export function dessine(T, d, F) {
  const {B, Y, S} = F, ALU = [.62, .63, .64], TOILE = [.72, .70, .64];
  for (const q of d.mats) { const [x, y, z, h] = q; T.debut(q, x, z, -y, 0);      // dans la scène, z est le sud : on donne -y
    T.pose(Y(.07, h, 6, .04), ALU, 0, h / 2); T.pose(S(.09, 6), ALU, 0, h + .05); T.pose(B(Math.min(1.8, h * .22), Math.min(1.2, h * .15), .03), TOILE, Math.min(1.8, h * .22) / 2 + .06, h - Math.min(1.2, h * .15) / 2 - .15); T.fin(); }
}
export function fiche(q, F) {
  return {titre: "Mât de drapeau", lignes: [["Hauteur", `${F.fmt(q[3], 1)} m, ${["supposée", "mesurée au LiDAR", "d'après OpenStreetMap"][q[4]]}`], ["Drapeau", {national: "national", regional: "régional", municipal: "de la ville", organisation: "d'un organisme", advertising: "publicitaire", religious: "religieux"}[q[5]] || null]],
    note: "Sa place vient d'OpenStreetMap (© les contributeurs, ODbL). Le drapeau est un rectangle type : ses couleurs ne sont pas dessinées."};
}
