// La fiche des bâtiments hors des 9 km du centre, dans les 24 communes. Rien n'est demandé avant un clic : alors, un seul fichier, celui du pavé de 2 250 m (couches/fiches/, écrits par app/scripts/jumeau_foncier_communes.py, qui dit d'où vient chaque chose).
// Mêmes sources et mêmes mots qu'au centre : ficheBatiment (fiches.js) met en page. En plus, là où peu de monde habite, les ventes ne sont pas dans le fichier et la fiche le dit, qu'il y en ait une ou non, quel que soit l'usage. Une donnée absente ou non reçue est dite aussi.
import {gz} from "./couches.js";
import {ficheBatiment, nomsEn} from "./fiches.js";

const LUS = new Map(), T = 2250, X0 = -3300, Y0 = -3350, nomDu = (x, y) => `${Math.floor((x - X0) / T)}_${Math.floor((y - Y0) / T)}`;
const ZONES = [null, "Loire, zone naturelle : plus de 1 m d'eau", "Loire, zone naturelle : moins de 1 m", "Loire, zone bâtie : plus de 1 m d'eau", "Loire, zone bâtie : moins de 1 m", "Sèvre : champ d'expansion des crues", "Sèvre : zone bâtie inondable"];
const MASQUE = "non montrées : trop peu de logements ou de ventes autour, elles pourraient désigner quelqu'un", RIEN = "aucune trouvée sur la parcelle, ce qui ne veut pas dire « jamais vendu »", ABSENT = "pas de donnée trouvée pour ce bâtiment";

function lit(b) {
  const [m, n, n0, n1, g, v, l, t] = new Uint32Array(b, 0, 8); if (m !== 0x3143464A) throw new Error("format inconnu"); let o = 32; const c = (A, k) => { const a = new A(b.slice(o, o + k * A.BYTES_PER_ELEMENT)); o += a.byteLength; return a; }, P = {n, n0, n1, ...JSON.parse(new TextDecoder().decode(c(Uint8Array, t))), id: c(Uint32Array, n), gr: c(Uint16Array, n), log: c(Uint16Array, n), hab: c(Uint16Array, n)};
  for (const k of ["quartier", "usage", "an", "dpe", "chauf", "zone"]) P[k] = c(Uint8Array, n); P.rnb = new TextDecoder().decode(c(Uint8Array, 12 * n)); const F = P.F = {}; for (const k of ["prix", "lots", "log", "social", "kwh"]) F[k] = c(Uint16Array, g); for (const k of ["npm", "mur", "toit", "an", "ges", "argile", "masque"]) F[k] = c(Uint8Array, g);
  P.V = {deb: c(Uint32Array, g + 1), lien: c(Uint32Array, l), prix: c(Uint32Array, v), surf: c(Uint16Array, v), mois: c(Uint8Array, v), genre: c(Uint8Array, v), n: c(Uint8Array, v)}; return P; }
/** Le fichier d'un pavé ; après un échec, le clic suivant redemande. */
function pave(n) { if (!LUS.has(n)) LUS.set(n, gz(`fiches/${n}.bin`).then(lit).catch(e => { LUS.delete(n); throw e; })); return LUS.get(n); }

/** Le bâtiment k d'un pavé, sous la même forme que « donnees » et « fonciere » de couches.js. */
function sait(P, k) {
  const [quartier, pm, pa] = P.iris[P.quartier[k] - 1] || [], u = P.usage[k], hab = P.hab[k] / 10, g = P.gr[k] - 1, z = P.zone[k], F = {rnb: P.rnb.substr(12 * k, 12).trim() || null, ventes: null};
  if (g >= 0) { const {V} = P; for (const c in P.F) F[c] = P.F[c][g]; F.quartier = u === 1 ? pm : u === 2 ? pa : null; F.logement = F.masque > 0 || (u > 0 && u < 4); F.muet = F.masque ? MASQUE : RIEN; F.ventes = Array.from(V.lien.subarray(V.deb[g], V.deb[g + 1]), i => ({prix: V.prix[i], surf: V.surf[i], mois: V.mois[i], genre: V.genre[i] & 127, autres: V.genre[i] > 127, n: V.n[i]})); }
  const an = P.an[k] > 1 ? 1770 + P.an[k] : null, chauf = P.chauf[k] ? P.chauffages[P.chauf[k]] : null, log = Math.round(P.log[k] / 10) || null, et = (...l) => l.filter(Boolean).join(", ");
  return {an, dpe: P.dpe[k] ? "ABCDEFG"[P.dpe[k] - 1] : null, chauf, log, hab: hab >= 1 ? Math.round(hab) : null, quartier, usage: u ? P.usages[u] : null, F, suite: g < 0 ? ABSENT : null,
    origine: g < 0 ? [] : [["Déclaré aux impôts", et(an && "année", F.mur && "murs", F.toit && "toit")], ["Registres nationaux", et(F.lots > 1 && "copropriété", F.social && "logements sociaux")], ["Selon le diagnostic", et(P.dpe[k] && "énergie", chauf && "chauffage")], ["Calculé", et(u !== 1 && log && "logements", u !== 1 && hab >= 1 && "habitants")], ["Usage", u > 4 ? "d'après l'IGN" : u ? "déduit par la BDNB, à défaut d'après l'IGN" : ""], ["Sources", et("BDNB (CSTB)", "BD TOPO (IGN)", u !== 1 && hab >= 1 && "INSEE")]],
    zone: {v: z ? ZONES[z & 127] + (z > 127 ? ", en partie" : "") : "non renseigné ici, voir georisques.gouv.fr"}}; }

/** Un bâtiment d'un carré détaillé, par son numéro de la BD TOPO : dans le pavé du point, sinon chez les voisins à moins de 300 m. */
export async function parNumero(id, x, z) {
  const v = +String(id).slice(8), L = [...new Set([[0, 0], [-300, 0], [300, 0], [0, -300], [0, 300], [-300, -300], [300, -300], [-300, 300], [300, 300]].map(([a, b]) => nomDu(x + a, b - z)))]; let rate = false; if (!v) return {suite: ABSENT};
  for (const n of L) { const P = await pave(n).catch(e => { rate ||= n === L[0] || e instanceof TypeError; return null; }), k = P ? P.id.indexOf(v) : -1; if (k >= 0) return sait(P, k); }      // qu'un pavé voisin n'existe pas est normal (centre, bord de la métropole) ; que celui du point manque, ou que la connexion soit coupée, ne l'est pas
  if (rate) throw new Error("pavé " + L[0] + " non reçu"); return {suite: ABSENT}; }
/** La fiche d'un bâtiment léger : pavé n, fichier k (0 : les grands, 1 : les autres), rang i parmi nb. Null si les deux fichiers ne sont plus d'accord. */
export async function legere({n, k, i, nb, x, z, ...d}) {
  const P = await pave(n); if (nb !== (k ? P.n1 : P.n0)) { console.info("fiches :", n, "n'a plus les mêmes bâtiments"); return null; }
  const {F, ...s} = sait(P, i + (k ? P.n0 : 0)); return ficheBatiment(null, {...s, F, ...d}, x, z, false, null, -1, await nomsEn(x, -z)); }
