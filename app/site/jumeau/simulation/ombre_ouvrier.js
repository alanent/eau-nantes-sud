// Le calcul des ombres et des heures de soleil, hors de la page pour qu'elle reste fluide. Lit le relevé LiDAR découpé (couches/dessus/) autour de l'immeuble ; répond au numéro de la demande.
const q = self.location.search, pret = Promise.all([import("./ombre.js" + q), import("../outils.js" + q)]), N = 1024; let R = null, prep = null; const tuiles = new Map(), memo = new Map();
async function lire(i, j) { const r = await fetch(new URL(`../couches/dessus/${i}_${j}.bin${q}`, import.meta.url)); if (!r.ok) throw new Error(`relevé ${i}_${j} : ${r.status}`); return new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(); }
/** Une tuile est gardée tant que l'immeuble reste dans le quartier ; un échec n'est pas gardé. */
const tuile = (i, j) => { const k = i + "_" + j; let p = tuiles.get(k); if (!p) { if (tuiles.size > 24) tuiles.delete(tuiles.keys().next().value); tuiles.set(k, p = lire(i, j)); p.catch(() => tuiles.delete(k)); } return p; };
async function traite(d) {
  const [{bilan, dedans, dessus, eclaire, heures, pied, pose, position, positions}, {soleil}] = await pret; if (!R || R.x0 !== d.x0 || R.z0 !== d.z0) { const r = await dessus(tuile, d.x0, d.z0, N); R = {...r, x0: d.x0, z0: d.z0}; memo.clear(); }
  const {H, S} = R, V = d.V; let deja = 0; for (let r = Math.max(0, Math.floor(V.z - 60)); r < Math.min(N, V.z + 60); r++) for (let c = Math.max(0, Math.floor(V.x - 60)); c < Math.min(N, V.x + 60); c++) if (H[r * N + c] > S[r * N + c] + 2.5 && dedans(V, c + .5, r + .5)) deja++;
  if (d.emprise) return [{deja}, []]; const H1 = pose(H, N, N, 1, V, pied(S, N, N, 1, V));
  if (d.moment) { const p = position(soleil(new Date(d.moment))), m = new Uint8Array(N * N); let n = 0; if (p) { const a = eclaire(H, N, N, 1, p), b = eclaire(H1, N, N, 1, p); for (let i = 0; i < m.length; i++) if (a[i] && !b[i] && Math.hypot(i % N + .5 - V.x, (i / N | 0) + .5 - V.z) <= 350 && !dedans(V, i % N + .5, (i / N | 0) + .5, 1)) { m[i] = 1; n++; } } return [{ombre: m, surface: n, deja, leve: !!p}, [m.buffer]]; }
  const P = positions(soleil, d.jour); if (!memo.has(d.jour)) memo.set(d.jour, heures(H, N, N, 1, P)); const avant = memo.get(d.jour).slice(), apres = heures(H1, N, N, 1, P), b = bilan(avant, apres, N, N, 1, V); return [{avant, apres, deja, ...b}, [avant.buffer, apres.buffer, b.perte.buffer]];
}
// une demande à la fois, et seulement la dernière : pendant qu'on tire une réglette, les demandes dépassées ne sont pas calculées
let suivante = null; self.onmessage = ({data}) => { if (suivante) self.postMessage({id: suivante.id, passee: true}); suivante = data; prep ||= boucle(); };
async function boucle() { while (suivante) { const d = suivante; suivante = null; try { const [r, l] = await traite(d); self.postMessage({id: d.id, ...r}, l); } catch (e) { self.postMessage({id: d.id, erreur: e.message}); } await new Promise(r => setTimeout(r, 0)); } prep = null; }
