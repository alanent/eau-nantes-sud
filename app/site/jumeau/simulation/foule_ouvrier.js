// Le calcul du cortège hors de la page, pour qu'elle reste fluide. Reçoit les réglages et les barrages, renvoie cinq fois par seconde la place de chacun et le bilan.
const q = self.location.search, K = await import("./foule_calcul.js" + q); let T = null, S = null, allure = 0, base = 0, t0 = 0, minuterie = 0, serie = 0;
const departs = {}; const PIED = 1.4, RENFORT = 120;      // pas d'une unité à pied (m/s) et délai d'un renfort demandé en cours de route (s) : supposés
let lance = false; const milieu = b => [(b.a[0] + b.b[0]) / 2, (b.a[1] + b.b[1]) / 2], L = new Map();
/** Où est une unité en marche, maintenant. */
const enRoute = a => { let s = Math.max(0, (S.t - a.de) * PIED); for (let i = 1; i < a.points.length; i++) { const [p, q] = [a.points[i - 1], a.points[i]], l = Math.hypot(q[0] - p[0], q[1] - p[1]); if (s <= l) return [p[0] + (q[0] - p[0]) * s / (l || 1), p[1] + (q[1] - p[1]) * s / (l || 1)]; s -= l; } return milieu(a); };
function image() {
  const n = S.n, p = new Float32Array(2 * n), c = new Uint8Array(n), vus = S.sol.occupees(), cases = []; for (let i = 0; i < n; i++) { p[2 * i] = S.x[i]; p[2 * i + 1] = S.y[i]; c[i] = S.etat[i] | S.fuit[i] << 4; }
  const vu = new Set(); for (const k of vus) if (!vu.has(k)) { vu.add(k); const r = S.sol.dens(k); if (r >= 2) cases.push(k, r); } const f = Float32Array.from(cases);
  self.postMessage({type: "image", serie, t: S.t, p, c, cases: f, S: {...S.S, trams: [...S.S.trams]}, barrages: [...L.values()].map(b => ({id: b.id, reste: Math.max(0, b.pret - S.t), vu: !!S.B.get(b.id)?.vu}))}, [p.buffer, c.buffer, f.buffer]);
}
function tourne() { clearTimeout(minuterie); if (!allure || !S) return; const but = base + (performance.now() - t0) / 1000 * allure, fin = performance.now() + 150; while (S.t < but && performance.now() < fin && S.S.marche) S.un(); if (S.t < but) { base = S.t; t0 = performance.now(); } image(); if (fini()) { allure = 0; self.postMessage({type: "fini", serie}); return; } minuterie = setTimeout(tourne, Math.max(10, fin + 50 - performance.now())); }
/** Terminé quand presque tout le monde est arrivé ou installé, et que le tableau ne bouge plus. */
let calme = 0, avant = -1; function fini() { const r = S.S.marche - S.S.teteCentre; if (S.S.arrives !== avant) { avant = S.S.arrives; calme = S.t; } return S.S.marche === 0 || r < S.n * .01 && S.t - calme > 240 || S.t > 4 * 3600 || S.t - calme > 1500 && S.t > 5400; }
async function traite(d) { try {
  if (d.type === "debut") { clearTimeout(minuterie); T ||= await K.ouvre(d.url); serie = d.serie; allure = 0; const r = d.reglages; S = K.foule(T, {...r, reprise: r.reprise ? departs[r.reprise] ||= await K.litDepart(r.reprise) : null}); L.clear(); for (const b of d.barrages) L.set(b.id, {...b, pret: 0}); S.barrages([...L.values()]); S.un(); S.un(); calme = 0; avant = -1; lance = false; image(); }
  else if (d.type === "barrages" && S) { const v = new Set(d.barrages.map(b => b.id)); for (const k of L.keys()) if (!v.has(k)) L.delete(k); const trajets = [];
    for (const b of d.barrages) { const a = L.get(b.id); if (a && a.cle === b.cle) continue; let pret = S.t, route = null; if (lance) { if (a) { const [part, d0] = a.pret <= S.t ? [S.t, milieu(a)] : !a.points ? [a.pret, milieu(a)] : a.de > S.t ? [a.de, a.points[0]] : [S.t, enRoute(a)], c = S.chemin(d0, milieu(b)), t = c ? c.d / PIED : RENFORT;      // une unité rappelée en route repart de là où elle est ; un renfort pas encore arrivé arrive d'abord
        pret = part + t; route = {de: part, duree: t, points: c ? c.points : [d0, milieu(b)]}; trajets.push({id: b.id, ...route}); } else pret = S.t + RENFORT; } L.set(b.id, {...b, pret, ...route}); } S.barrages([...L.values()]); calme = S.t; if (!allure) { S.un(); S.un(); } self.postMessage({type: "trajets", trajets, serie}); image(); }
  else if (d.type === "image" && S) image();
  else if (d.type === "panique" && S) { S.panique(d); calme = S.t; if (!allure) S.un(); image(); }
  else if (d.type === "refus" && S) S.refuse(d.refus);
  else if (d.type === "allure" && S) { base = S.t; t0 = performance.now(); allure = d.allure; if (allure) { lance = true; calme = Math.max(calme, S.t - 1200); } tourne(); }
} catch (e) { self.postMessage({type: "erreur", serie, texte: e.message}); } }
// un message à la fois : le départ attend la lecture des rues, ce qui suit attend le départ
let file = Promise.resolve(); self.onmessage = e => { file = file.then(() => traite(e.data)); };
self.postMessage({type: "pret"});
