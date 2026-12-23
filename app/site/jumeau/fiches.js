// La fiche au clic : chaque bâtiment, monument, pont, rue, lieu, arbre ou cours d'eau dit ce qu'on sait de lui.
// Les noms (couches/lieux.json) et les adresses (couches/adresses.bin) viennent de app/scripts/jumeau_lieux.py ; ils ne sont chargés qu'au premier clic.
import * as THREE from "three";
import {clip, fmt, json} from "./outils.js";
import {EMBLEMES, PONTS, VILLE, altitude, arbresPres, batis, sols} from "./carres.js";
import {quand, loire as loireA, pente as penteA} from "./direct.js";
import {arbreVille, dit, gz, ici, loin, services} from "./couches.js";

const VER = new URL(import.meta.url).search; let N = null, A = null;
const maj = t => t ? t[0].toUpperCase() + t.slice(1) : t;

// ------------------------------------------------------------------ les monuments modelés un à un : [nom dans les fichiers, x, z, rayon, titre, lignes, phrase]. Dates vérifiées sur Wikipédia et la base Mérimée
export const MONUMENTS = [
  ["tour_bretagne", 721, -1305, 45, "Tour Bretagne", {"Inaugurée en": "1976", "Hauteur": "144 m"}, "Un immeuble de bureaux dessiné par l'architecte Claude Devorsine, au-dessus de la place du Cirque."],
  ["theatre_graslin", 394, -849, 40, "Théâtre Graslin", {"Construit": "fin du 18e siècle"}, "L'opéra de Nantes, derrière ses colonnes de la place Graslin."],
  ["musee_arts", 1571, -1448, 60, "Musée d'Arts de Nantes", {"Collections": "du 13e siècle à nos jours"}, "Un grand palais éclairé par des verrières, autour d'un patio."],
  ["passage_pommeraye", 590, -855, 45, "Passage Pommeraye", {"Ouvert en": "1843"}, "Une galerie marchande sur trois niveaux, reliés par un escalier central. Classée monument historique en 1976."],
  ["chateau", 1385, -1110, 105, "Château des ducs de Bretagne", {"Construit": "surtout au 15e siècle"}, "Ancienne forteresse des ducs, aujourd'hui musée d'histoire de Nantes."],
  ["tour_lu", 1617, -1014, 22, "Tour LU", {}, "Le vestige le plus visible de la biscuiterie LU. Ses anciens locaux abritent le Lieu unique depuis 2000."],
  ["cathedrale", 1337, -1356, 60, "Cathédrale Saint-Pierre-et-Saint-Paul", {"Construite": "de 1434 à 1891"}, "Une cathédrale gothique bâtie en plus de quatre siècles, touchée par des incendies en 1972 et en 2020."],
  ["saint_nicolas", 744, -1072, 45, "Basilique Saint-Nicolas", {"Style": "néogothique"}, "L'une des deux basiliques de Nantes."],
  ["sainte_croix", 1023, -1038, 32, "Église Sainte-Croix", {"Construite": "au 17e siècle, modifiée au 19e"}, "L'église du quartier du Bouffay, couronnée par un beffroi."],
  ["grue_titan_grise", -580, 665, 45, "Grue Titan grise", {}, "Elle déchargeait les navires du port. Elle est désaffectée et protégée."],
  ["grue_titan_jaune", -226, 31, 45, "Grue Titan jaune", {}, "Elle servait aux chantiers navals Dubigeon. Elle est désaffectée et protégée."],
  ["anneaux_buren", -482, 334, 190, "Les Anneaux", {"Créés en": "2007"}, "Une œuvre de Daniel Buren et Patrick Bouchain sur le quai des Antilles."],
  ["palais_de_justice", 412, -220, 85, "Palais de justice", {"Construit en": "2000"}, "Dessiné par l'architecte Jean Nouvel."],
  ["maille_breze", -357, -158, 75, "Maillé-Brézé", {"Navire musée depuis": "1988"}, "Un escorteur d'escadre de la Marine nationale, amarré quai de la Fosse."],
  ["elephant", -40, -47, 16, "Le Grand Éléphant", {"Hauteur": "12 m"}, "L'une des Machines de l'île, qui promène ses visiteurs. Il est posé ici à un endroit de son parcours."],
  ["carrousel", -74, -49, 14, "Carrousel des Mondes Marins", {}, "Un manège de créatures marines sur trois niveaux, au bord de la Loire."],
  ["nefs", 60, -60, 110, "Les Nefs", {"Galerie ouverte en": "2007"}, "D'anciennes halles de chantiers navals, devenues la maison des Machines de l'île."],
  ["maison_radieuse", -221, 1862, 60, "Maison Radieuse", {"Construite": "de 1949 à 1955"}, "Une unité d'habitation de Le Corbusier, en béton brut aux loggias peintes. Ici, la répartition des couleurs et la façade est sont supposées.", " Modelée d'après le LiDAR et la photo aérienne de l'IGN."],
  ["mairie_reze", -283, 1645, 60, "Hôtel de ville de Rezé", {"Inauguré en": "1989"}, "Dessiné par l'architecte Alessandro Anselmi, avec son long mur courbe. Ici, les fenêtres et les portes sont supposées.", " Modelé d'après le LiDAR et la photo aérienne de l'IGN."],
  ["saint_pierre_reze", -346, 1599, 30, "Église Saint-Pierre de Rezé", {}, "Son volume, son clocher et sa flèche viennent du relief laser. Une partie des fenêtres est supposée."],
  ["saint_paul_reze", 1368, 2385, 30, "Église Saint-Paul de Rezé", {}, "Son volume, son clocher et sa flèche viennent du relief laser. Une partie des fenêtres est supposée."]];
const NATURES = {"Civil": "Cimetière", "Eglise": "Église", "Ecole primaire": "École primaire", "Ecole maternelle": "École maternelle", "Ecole élémentaire": "École élémentaire", "Autre service déconcentré de l'Etat": "Service de l'État", "Divers public ou administratif": "Service public", "Station de vélo en libre service": "Vélos en libre service", "Construction": "Ouvrage"};
const PONT = {"Passerelle Victor Schœlcher": "Une passerelle pour les piétons, au-dessus du bras de la Madeleine.", "Pont Éric Tabarly": "Ouvert en juin 2011, il relie l'île de Nantes au quartier Malakoff.", "Pont Haudaudine": "Avec le pont de Pirmil, il marque la limite entre la Loire maritime et la Loire fluviale.", "Pont de Pirmil": "Il relie l'île au sud de Nantes. Avec le pont Haudaudine, il marque la limite entre la Loire maritime et la Loire fluviale.", "Pont Anne de Bretagne": "Il enjambe le bras de la Madeleine, entre le centre et l'île."};

async function noms() { if (N) return N; const [n, b] = await Promise.all([json("couches/lieux.json" + VER), gz("adresses.bin")]); const k = new Uint32Array(b, 0, 1)[0]; A = {r: new Uint16Array(b, 4, k), n: new Uint16Array(b, 4 + 2 * k, k), p: new Uint8Array(b, 4 + 4 * k, k), m: new Uint8Array(b, 4 + 5 * k, k)}; for (const l of n.lieux) l.b = l[2].map(boite); for (const v of n.voies) v.b = v.slice(2).map(boite); return N = n; }
const boite = p => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let i = 0; i < p.length; i += 2) { a = Math.min(a, p[i]); c = Math.max(c, p[i]); b = Math.min(b, p[i + 1]); d = Math.max(d, p[i + 1]); } return [a, b, c, d]; };
const dedans = (p, x, y) => { let r = false; for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) if ((p[i + 1] > y) !== (p[j + 1] > y) && x < (p[j] - p[i]) * (y - p[i + 1]) / (p[j + 1] - p[i + 1]) + p[i]) r = !r; return r; };
function ecart(p, x, y) { let m = 1e9; for (let i = 0; i + 3 < p.length; i += 2) { const dx = p[i + 2] - p[i], dy = p[i + 3] - p[i + 1], t = clip(((x - p[i]) * dx + (y - p[i + 1]) * dy) / (dx * dx + dy * dy || 1), 0, 1); m = Math.min(m, Math.hypot(p[i] + dx * t - x, p[i + 1] + dy * t - y)); } return m; }
/** Le lieu nommé qui contient un point : le plus petit d'abord. */
const lieuEn = (x, y) => N.lieux.find(l => l.b.some((b, i) => x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3] && dedans(l[2][i], x, y)));
function rueEn(x, y, marge = 5) { let m = 1e9, r = null; for (const v of N.voies) v.b.forEach((b, i) => { const k = v[1] / 2 + marge; if (x < b[0] - k || x > b[2] + k || y < b[1] - k || y > b[3] + k) return; const d = ecart(v[i + 2], x, y) - v[1] / 2; if (d < Math.min(m, marge)) { m = d; r = v; } }); return r ? N.rues[r[0] - 1] : null; }
/** Le point de rue le plus proche, [x, z, sens de la rue en x, en z] : au milieu de la chaussée, à trois mètres au moins du point cherché. */
export async function rueProche(x, z) { await noms(); const y = -z; let m = 160, r = null; for (const v of N.voies) v.b.forEach((b, i) => { if (x < b[0] - m || x > b[2] + m || y < b[1] - m || y > b[3] + m) return; const p = v[i + 2]; for (let k = 0; k + 3 < p.length; k += 2) { const dx = p[k + 2] - p[k], dy = p[k + 3] - p[k + 1], t = clip(((x - p[k]) * dx + (y - p[k + 1]) * dy) / (dx * dx + dy * dy || 1), 0, 1), a = p[k] + dx * t, c = p[k + 1] + dy * t, d = Math.hypot(a - x, c - y); if (d < m && d > 3) { m = d; const l = Math.hypot(dx, dy) || 1; r = [a, -c, dx / l, -dy / l]; } } }); return r; }
const adresse = k => k == null || !A.r[k] ? null : `${A.n[k]}${A.p[k] ? " " + N.rep[A.p[k]] : ""} ${N.rues[A.r[k] - 1]}`;
const eau = (x, y) => { let m = 1e9, r = null; for (const e of N.eaux) for (const p of e.slice(1)) { const d = ecart(p, x, y); if (d < m) { m = d; r = e[0]; } } return m < 400 ? /loire/i.test(r) ? "La Loire" : maj(r.replace(/^(Rivière|Fleuve|Ruisseau) (?=l'|la |le )/i, "")) : "Plan d'eau"; };
/** Dernière hauteur de la Sèvre à Vertou, ou null. */
const sevre = () => json("https://hubeau.eaufrance.fr/api/v2/hydrometrie/observations_tr?code_entite=M750242010&grandeur_hydro=H&size=1&sort=desc&fields=date_obs,resultat_obs", {signal: AbortSignal.timeout(6000)}).then(d => d.data[0] || null).catch(() => null);

/** Le monument auquel appartient un maillage : le modèle porte son nom. */
const AUTRES = {bateau: ["Bateau", "Un bateau à quai, posé ici comme illustration."], barge: ["Barge", "Une barge à quai, posée ici comme illustration."], cales: ["Les anciennes cales de lancement", "Les navires des chantiers Dubigeon y étaient construits, puis glissaient vers la Loire."], pylones: ["Pylône", null], lampadaires: ["Lampadaire", null]};
const nomDe = o => { for (; o; o = o.parent) if (o.name && o.name !== "Scene") return o.name + "|" + (o.parent?.name || ""); return ""; };
function monumentDe(o) { const n = nomDe(o), m = MONUMENTS.find(q => n.startsWith(q[0]) || n.includes("|" + q[0])); if (m) return ficheMonument(m); const k = Object.keys(AUTRES).find(k => n.startsWith(k)); return k ? {titre: AUTRES[k][0], lignes: [], note: AUTRES[k][1]} : null; }

const R = new THREE.Raycaster(), S = new THREE.Vector2();
/** Tout ce qu'on sait de ce qui est sous le doigt : {titre, lignes: [[libellé, valeur]…], note, cible} ou null. `eaux` : les nappes de la scène ; `maj_` est appelé avec une version complétée. */
export async function sait(px, py, cam, eaux, provisoire) {
  S.set(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2); R.setFromCamera(S, cam); const far = [...VILLE.loin.values()].flat().filter(m => m.isMesh && !m.isInstancedMesh && m.visible);
  const h = R.intersectObjects([...batis(), ...sols(), ...far, ...EMBLEMES, ...PONTS, ...(eaux || [])], false).find(q => q.object.visible); const arbre = arbresPres(R.ray, h ? h.distance : 1500); if (arbre) return ficheArbre(arbre);
  if (!h) return null; const {x, y, z} = h.point, o = h.object, n = h.face.normal, mur = Math.abs(n.y) < .5;
  if (o.userData.fiche) return o.userData.fiche;
  if (EMBLEMES.includes(o)) { const m = monumentDe(o); if (m) return m; }
  if (eaux?.includes(o) && o.userData.retenue != null) { const q = await sevre().catch(() => null), y = o.position.y, haute = y > o.userData.retenue + .02; return {titre: "La Sèvre nantaise", lignes: [["Niveau dans la maquette", `${fmt(y, 1)} m d'altitude, ${haute ? "comme la Loire" : "retenue par le barrage"}`], ...(q ? [["Hauteur à Vertou, plus en amont", `${fmt(q.resultat_obs / 1000, 2)} m, ${quand(Date.parse(q.date_obs), true)}`]] : [])], note: `Le barrage de Pont-Rousseau retient la Sèvre à marée basse et s'ouvre autour de la pleine mer. Sa cote n'est pas publiée : les ${fmt(o.userData.retenue, 1)} m de la maquette sont une estimation, et le barrage est figuré par un simple mur. Mesure de Vertou : Hub'Eau.`}; }
  if (eaux?.includes(o)) { await noms(); const nom = eau(x, -z); if (nom === "La Loire") return {loire: true}; const q = /Sèvre/i.test(nom) ? await sevre() : null; return {titre: nom, lignes: q ? [["Hauteur à Vertou, plus en amont", `${fmt(q.resultat_obs / 1000, 2)} m, ${quand(Date.parse(q.date_obs), true)}`]] : [], note: q ? "Mesure de la station de Vertou, source Hub'Eau. Ici, la maquette montre un niveau fixe." : "La maquette montre un niveau fixe : pas de mesure en direct trouvée ici."}; }
  if (PONTS.includes(o)) { await noms(); let m = 1e9, p = null; for (const q of N.ponts) { const d = ecart(q[3], x, -z); if (d < m) { m = d; p = q; } } if (p && m < 45) return {titre: p[0], lignes: [["Longueur", fmt(p[1]) + " m"], ["Largeur", fmt(p[2]) + " m"]], note: PONT[p[0]] || "Tablier placé à son altitude réelle, d'après le LiDAR de l'IGN."}; }
  const c = o.userData.carre, i = c && o === c.bati ? c.bati.geometry.userData.num[c.bati.geometry.index.array[h.faceIndex * 3]] - 1 : -1, b = i >= 0 ? c.info.batiments[i] : null;
  if (b) provisoire?.({titre: titreB(b, null), lignes: [["Hauteur", b.h ? fmt(b.h, 1) + " m" : null]]});
  const xx = x - (mur ? n.x * 1.6 : 0), zz = z - (mur ? n.z * 1.6 : 0); await noms();
  const d = b ? await dit(c, i) : y > altitude(x, z) + 2 || (c && o === c.bati) ? await loin(xx, zz) : null;
  if (b || d) return ficheBatiment(b, d, xx, zz, c && o === c.bati, c, i);
  const l = lieuEn(x, -z), r = rueEn(x, -z), q = await ici(x, z).catch(() => null), L = []; if (l && r) L.push(["Rue", r]); if (l) L.unshift(["Type", l[0] ? NATURES[l[1]] || l[1] : null]); const iq = await quartier(x, z); if (iq) L.push(["Quartier", iq]); if (q && q.t !== "Ici") L.push([q.t, q.v]); else if (q) L.push([q.titre, q.v]);
  const T = l ? l[0] || NATURES[l[1]] || l[1] : r; return T || L.length ? {titre: maj(T) || iq || "Ici", lignes: L.filter(v => v[1] && v[1] !== T), note: null} : null; }
const quartier = async (x, z) => (await ici(x, z, "iris").catch(() => null))?.titre || null;
const titreB = (b, l) => l?.[0] || (!b?.usage || b.usage === "Indifférencié" ? "Bâtiment" : b.usage);
export const ficheMonument = m => ({titre: m[4], lignes: Object.entries(m[5]), note: m[6] + (m[7] || " Modelé d'après le LiDAR de l'IGN et des photos."), cible: {monument: m[0]}});
async function ficheArbre(a) { const v = await arbreVille(a.x, a.z).catch(() => null); return {titre: v?.famille || (a.h < 2.5 ? "Buisson" : "Arbre"), lignes: [["Essence", v?.espece], ["Hauteur", fmt(a.h) + " m"], ["Planté en", v?.an ? String(v.an) : null]], note: v ? "Hauteur mesurée au LiDAR. Essence : inventaire des arbres de Nantes Métropole." : "Hauteur mesurée au LiDAR. Il n'est pas dans l'inventaire de la ville : son essence n'est pas connue."}; }
/** Le sol à cet endroit et son écart à la Loire de maintenant (mesurée ou prévue, avec sa pente). Une comparaison de niveaux, pas un risque : les quais et les digues ne sont pas comptés. */
function surLoire(x, z, connu) { const sol = altitude(x, z), n = Date.now(), lo = loireA(n); if (!(sol > -5 && sol < 120)) return []; const l = connu != null ? [] : [["Sol, ici", fmt(sol, 1) + " m d'altitude"]]; if (lo) { const e = sol - (lo.z + penteA(n) * x / 1000); l.push(["Par rapport à la Loire", `${fmt(Math.abs(e), 1)} m plus ${e >= 0 ? "haut" : "bas"}, en ce moment`]); } return l; }
async function ficheBatiment(b, d, x, z, pres, c, i) {
  const k = d ? d.k : null, l = lieuEn(x, -z), mh = k != null && A.m[k] ? N.monuments[A.m[k] - 1] : null, S = k != null ? await services(k).catch(() => []) : [], maison = d?.usage === "logement individuel", usage = maj(d?.usage && d.usage !== "inconnu" ? d.usage : titreB(b, null));
  const nomLieu = l && !/^(Parking|Place|Quartier|Zone|Station|Square|Parc$|Esplanade)/.test(l[1]) ? l[0] : null, titre = (mh && !/^(immeuble|maison|hôtel)s?$/i.test(mh[0]) ? mh[0] : null) || nomLieu || S[0]?.nom || adresse(k) || usage;
  const L = [["Adresse", titre === adresse(k) ? null : adresse(k)], ["Usage", titre === usage ? null : usage], ["Ici", S.map(s => s.nom).filter(n => n !== titre).slice(0, 3).join(", ")], [b?.suppose ? "Hauteur supposée" : "Hauteur", (b?.h || d?.h) ? fmt(b?.h || d.h, 1) + " m" : null], ["Étages", b?.etages ? String(b.etages) : null], ["Construit en", b?.date?.slice(0, 4) || (d?.an ? String(d.an) : null)], ["Monument historique", mh ? [mh[1], mh[2]].filter(Boolean).join(", ") : null], ["Étiquette énergie", d?.dpe], ["Chauffage", d?.chauf], ["Logements", d?.log && !maison ? fmt(d.log) : null], ["Habitants, estimés", d?.hab && !maison ? "≈ " + fmt(d.hab) : null], ["Quartier", d?.quartier], ["Sol au pied", d?.eau?.sol != null ? fmt(d.eau.sol, 1) + " m d'altitude" : null], ...surLoire(x, z, d?.eau?.sol), ["Eau au pied, à cette heure de la crue", d?.eau ? d.eau.h < 5 ? "au sec" : d.eau.h < 100 ? fmt(d.eau.h) + " cm" : fmt(d.eau.h / 100, 1) + " m" : null]];
  const note = b ? b.suppose ? "Plus récent que le LiDAR de 2024 : sa hauteur est reprise des bâtiments voisins." : b.etat === "neuf" ? "Plus récent que le LiDAR de 2024 : volume simple, à la hauteur de la BD TOPO." : b.ecart == null || b.mode !== "standard" ? "Toit simplifié : le bâtiment est mal vu dans le LiDAR de 2024." : b.ecart > 1 ? "Toit approximatif : il s'écarte de plus d'un mètre du LiDAR." : `Toit reconstruit d'après le LiDAR de l'IGN, à ${fmt(b.ecart * 100)} cm près.` : pres ? null : "Volume simplifié : ce quartier n'est pas encore reconstruit en détail.";
  return {titre, lignes: L, note, cible: b ? {carre: c.nom, rang: i, titre} : null}; }
