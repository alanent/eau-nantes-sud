// Le calcul de la foule : aucun affichage ici. Le même code tourne dans la page (foule_ouvrier.js) et sur le Mac (tests/simulation/foule.mjs).
// Principe (Hughes 2002, avec des personnes à la place d'un fluide) : chacun descend la pente d'un « champ » qui donne le temps restant jusqu'à son but, à la vitesse que permet la densité devant lui.
// Mètres, x vers l'est, y vers le nord ; secondes. Terrain au mètre (foule.bin), champs et densités par cases de 2 m.
export const VERSION = 1;
export const C = 2, RHO_MAX = 5.4, LIBRE = 1.34;
/** Le mouvement de panique : fuite (m/s, voie libre), rayon de départ (m), part des voisins qui suffit, marge au-delà de la portée (m), endroit évité (m), allure de dispersion (m/s). Supposés. */
/** Très grande foule : personnes par seconde qui quittent le rassemblement, dans l'ordre. Supposé. */
export const DEBIT = 12;
export const PEUR = {vite: 2.5, depart: 30, part: .25, marge: 50, evite: 60, part_a_pied: 1};
/** Vitesse à une densité donnée (Weidmann 1993), en m/s. */
export const weidmann = r => r <= 0 ? LIBRE : r >= RHO_MAX ? 0 : LIBRE * (1 - Math.exp(-1.913 * (1 / r - 1 / RHO_MAX)));
export const hasard = g => { let a = g | 0; return () => { a = a + 0x6d2b79f5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };

export async function ouvre(url) {
  const r = await fetch(url); if (!r.ok) throw new Error("foule.bin : " + r.status); const u = new Uint8Array(await r.arrayBuffer());
  return lit(u[0] === 31 && u[1] === 139 ? await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer() : u.buffer);
}
export function lit(buf) {
  const n = new DataView(buf).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))); if (h.version !== 1) throw new Error("foule.bin : version inconnue");
  const g = new Uint8Array(buf, 4 + n, h.w * h.h), o = 4 + n + h.w * h.h; return {...h, g, nom: new Uint16Array(buf.slice(o, o + 2 * (h.w >> 2) * (h.h >> 2)))};
}
/** Un terrain d'essai : f(x, y) dit si le mètre carré est praticable. */
export function essai(w, h, f, plus = {}) { const g = new Uint8Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) g[y * w + x] = f(x + .5, y + .5) ? 1 : 0; return {w, h, x0: 0, y0: 0, g, noms: [""], nom: new Uint16Array((w >> 2) * (h >> 2)), essai: true, centre: {}, buts: {}, ...plus}; }
export const nomRue = (T, x, y) => T.noms[T.nom[Math.floor((y - T.y0) / 4) * (T.w >> 2) + Math.floor((x - T.x0) / 4)]] || "";
export const praticable = (T, x, y) => { const i = Math.floor(x - T.x0), j = Math.floor(y - T.y0); return i >= 0 && j >= 0 && i < T.w && j < T.h && !!(T.g[j * T.w + i] & 1); };

/** Le barrage le plus court qui ferme la rue à cet endroit, d'une façade à l'autre : {a, b, L}. null : pas une rue, ou plus large que max. */
export function ligne(T, x, y, max = 90) {
  if (!praticable(T, x, y)) { let m = 9, q = null; for (let i = -8; i <= 8; i++) for (let j = -8; j <= 8; j++) { const d = Math.hypot(i, j); if (d < m && praticable(T, x + i, y + j)) { m = d; q = [x + i, y + j]; } } if (!q) return null; [x, y] = q; }
  const loin = (ux, uy) => { let s = 0; while (s < max && praticable(T, x + ux * s, y + uy * s)) s += .5; return s; }, loin2 = (X, Y, ux, uy) => { for (let s = 0; s < 5; s += .5) if (!praticable(T, X + ux * s, Y + uy * s)) return false; return true; }; let r = null;      // un recoin n'est pas une rue : il faut 5 m libres devant et derrière
 
  for (let k = 0; k < 60; k++) { const a = k * Math.PI / 60, ux = Math.cos(a), uy = Math.sin(a), p = loin(ux, uy), q = loin(-ux, -uy), L = p + q, m = (p - q) / 2, X = x + ux * m, Y = y + uy * m; if (p < max && q < max && (!r || L < r.L) && loin2(X, Y, -uy, ux) && loin2(X, Y, uy, -ux)) r = {a: [x + ux * p, y + uy * p], b: [x - ux * q, y - uy * q], L}; }
  return r && r.L <= max ? r : null;
}

/** Une simulation. o : {n (personnes), tete (celles de tête qui quittent le parcours), depart: mètres du parcours où la tête part vers le centre, allure (m/s), graine, dt}. */
export function foule(T, o) {
  const {w, h} = T, cw = w / C, ch = h / C, nc = cw * ch, dt = o.dt || .5, al = hasard(o.graine || 1), INF = Infinity, mur = new Uint8Array(w * h), sus = new Uint8Array(w * h), aire = new Float32Array(nc), connu = new Float32Array(nc), base = new Float32Array(nc); let refus = o.refus || "cherche";
  const I = (x, y) => Math.floor((y - T.y0) / C) * cw + Math.floor((x - T.x0) / C), M = (x, y) => Math.floor(y - T.y0) * w + Math.floor(x - T.x0), dedans = (x, y) => x > T.x0 + 2 && y > T.y0 + 2 && x < T.x0 + w - 2 && y < T.y0 + h - 2;
  const surfaces = (A, m) => { A.fill(0); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (T.g[y * w + x] & 1 && !m[y * w + x]) A[(y >> 1) * cw + (x >> 1)]++; }; surfaces(aire, mur); surfaces(connu, sus); surfaces(base, mur);
  // ------------------------------------------------------------------ le parcours : ce qui s'en éloigne coûte plus cher
  const P = T.parcours, cumul = [0]; for (let i = 1; i < P.length; i++) cumul.push(cumul[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const LONG = cumul[cumul.length - 1], ECART = 38, PRIX = 8;
  const auParcours = (x, y) => { let m = 1e9, s = 0; for (let i = 1; i < P.length; i++) { const [ax, ay] = P[i - 1], ux = P[i][0] - ax, uy = P[i][1] - ay, t = Math.max(0, Math.min(1, ((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy))), d = Math.hypot(ax + t * ux - x, ay + t * uy - y); if (d < m) { m = d; s = cumul[i - 1] + t * (cumul[i] - cumul[i - 1]); } } return [m, s]; };
  const hors = new Uint8Array(nc), avance = new Float32Array(nc); for (let c = 0; c < nc; c++) if (aire[c]) { const [d, s] = auParcours(T.x0 + (c % cw + .5) * C, T.y0 + (Math.floor(c / cw) + .5) * C); hors[c] = d > ECART ? 1 : 0; avance[c] = s; }
  // ------------------------------------------------------------------ les champs : le temps jusqu'au but, par la méthode du front (fast marching)
  const tas = new Int32Array(nc * 4), val = new Float64Array(nc * 4), fait = new Uint8Array(nc);
  function champ(F, sources, A, prix) {
    const t = F.t; t.fill(INF); fait.fill(0); let n = 0; const pousse = (v, x) => { let i = n++; while (i) { const p = i - 1 >> 1; if (val[p] <= v) break; val[i] = val[p]; tas[i] = tas[p]; i = p; } val[i] = v; tas[i] = x; };
    const tire = () => { const v = val[--n], x = tas[n]; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && val[c + 1] < val[c]) c++; if (val[c] >= v) break; val[i] = val[c]; tas[i] = tas[c]; i = c; } val[i] = v; tas[i] = x; };
    for (const s of sources) if (A[s] >= 2) { t[s] = 0; pousse(0, s); }
    while (n) { const c = tas[0]; tire(); if (fait[c]) continue; fait[c] = 1; const x = c % cw, y = c / cw | 0;
      for (let k = 0; k < 4; k++) { if (k === 0 && x === 0 || k === 1 && x === cw - 1 || k === 2 && y === 0 || k === 3 && y === ch - 1) continue; const d = c + (k === 0 ? -1 : k === 1 ? 1 : k === 2 ? -cw : cw); if (fait[d] || A[d] < 2) continue;
        const dx = d % cw, l = dx ? t[d - 1] : INF, r = dx < cw - 1 ? t[d + 1] : INF, b = d >= cw ? t[d - cw] : INF, u = d < nc - cw ? t[d + cw] : INF, p = Math.min(l, r), q = Math.min(b, u), f = prix(d) * C, m = Math.min(p, q), g = Math.max(p, q), v = g - m >= f ? m + f : (m + g + Math.sqrt(2 * f * f - (g - m) * (g - m))) / 2; if (v < t[d]) { t[d] = v; pousse(v, d); } } }
    const X = F.x, Y = F.y; for (let c = 0; c < nc; c++) { X[c] = Y[c] = 0; if (t[c] === INF) continue; const x = c % cw, l = x ? t[c - 1] : INF, r = x < cw - 1 ? t[c + 1] : INF, b = c >= cw ? t[c - cw] : INF, u = c < nc - cw ? t[c + cw] : INF, a = Math.min(l, r), e = Math.min(b, u), gx = a < t[c] ? (l < r ? -1 : 1) * (t[c] - a) : 0, gy = e < t[c] ? (b < u ? -1 : 1) * (t[c] - e) : 0, n_ = Math.hypot(gx, gy); if (n_) { X[c] = gx / n_; Y[c] = gy / n_; } } return F;
  }
  const neuf = () => ({t: new Float32Array(nc), x: new Float32Array(nc), y: new Float32Array(nc)}), F = {parcours: neuf(), centre: neuf(), bords: neuf(), issue: neuf(), rejoint: null, fuite: null, sortie: null}, disque = (x, y, r) => { const l = []; for (let j = -r; j <= r; j += C) for (let i = -r; i <= r; i += C) if (i * i + j * j <= r * r && dedans(x + i, y + j)) l.push(I(x + i, y + j)); return l; };
  const fin = disque(...P[P.length - 1], 14), buts = Object.values(T.buts).flatMap(b => disque(...b, 6)), bords = []; for (let c = 0; c < nc; c++) { const x = c % cw, y = c / cw | 0; if (aire[c] >= 2 && (x < 2 || y < 2 || x > cw - 3 || y > ch - 3)) bords.push(c); }
  // ------------------------------------------------------------------ la densité, calculée à la demande sur 6 m × 6 m
  const nb = new Uint16Array(nc), dens = new Float32Array(nc), vuA = new Int32Array(nc).fill(-1); let pas = 0, occupees = [];
  const rho = c => { if (vuA[c] === pas) return dens[c]; vuA[c] = pas; let k = 0, a = 0; const x = c % cw, y = c / cw | 0; for (let j = y ? -1 : 0; j <= (y < ch - 1 ? 1 : 0); j++) for (let i = x ? -1 : 0; i <= (x < cw - 1 ? 1 : 0); i++) { const d = c + j * cw + i; k += nb[d]; a += aire[d]; } return dens[c] = a ? k / a : 0; };
  // la gêne de la foule entre dans le temps de parcours : on contourne ce qui bouche, si on peut
  const gene = new Float32Array(nc).fill(1), prixP = c => gene[c] * (hors[c] ? PRIX : 1) * (P0 && zone[c] & 1 ? 8 : 1), prixC = c => gene[c], prix1 = () => 1;
  // la panique : P0, l'endroit, le moment, la portée ; zone : 1 l'endroit évité, 2 en deçà de la portée et de sa marge
  let P0 = null, reste_ = o.n > 20000; const zone = new Uint8Array(nc), fuit = new Uint8Array(o.n), nbf = new Uint16Array(nc), vuF = new Int32Array(nc).fill(-1), partF = new Float32Array(nc), al2 = hasard((o.graine || 1) * 7907), rues = new Map(); let loinDe = [];
  const prixF = c => gene[c] * (zone[c] & 1 ? 6 : 1), prixS = c => gene[c] * (zone[c] & 2 ? 8 : 1), part = c => { if (vuF[c] === pas) return partF[c]; vuF[c] = pas; let k = 0, a = 0; const x = c % cw, y = c / cw | 0; for (let j = y ? -1 : 0; j <= (y < ch - 1 ? 1 : 0); j++) for (let i = x ? -1 : 0; i <= (x < cw - 1 ? 1 : 0); i++) { const d = c + j * cw + i; k += nbf[d]; a += nb[d]; } return partF[c] = a ? k / a : 0; };
  /** Un mouvement de panique part de (x, y), maintenant. portee : jusqu'où il se propage (m) ; dispersion : au bout de combien de secondes tout le monde est prévenu et s'en va (null : jamais). */
  function panique({x: X, y: Y, portee, dispersion}) { F.fuite ||= neuf(); F.sortie ||= neuf(); P0 = {x: X, y: Y, portee, dispersion, t: t}; loinDe = []; for (let c = 0; c < nc; c++) { const d = Math.hypot(T.x0 + (c % cw + .5) * C - X, T.y0 + ((c / cw | 0) + .5) * C - Y); zone[c] = (d < PEUR.evite ? 1 : 0) | (d < portee + PEUR.marge ? 2 : 0); if (d >= portee + PEUR.marge && d < portee + PEUR.marge + 6 && base[c] >= 2) loinDe.push(c); } Object.assign(S, {panique: t, touches: 0, fuient: 0, dangerMax: 0, serresMax: 0, t90: 0, disperse: false, vide: 0}); rues.clear(); change = true; }
  function recalcule() { gene.fill(1); for (const c of occupees) gene[c] = Math.min(8, LIBRE / Math.max(.1, weidmann(rho(c)))); champ(F.parcours, fin, connu, prixP); if (reste_) { F.rejoint ||= neuf(); champ(F.rejoint, disque(...P[0], 12), connu, prixC); } if (o.tete) champ(F.centre, buts, refus === "attend" ? base : connu, prixC); if (P0) { champ(F.fuite, loinDe, connu, prixF); champ(F.sortie, bords, connu, prixS); } }
  // ------------------------------------------------------------------ les personnes
  const n = o.n, x = new Float32Array(n), y = new Float32Array(n), va = new Float32Array(n), etat = new Uint8Array(n), tete = new Uint8Array(n), cote = new Float32Array(n), attend = new Uint8Array(n);      // attend : d'abord rejoindre le départ. Sans cela, dans une très grande foule, des milliers coupaient droit vers l'arrivée
       // etat : 0 marche, 1 arrivé (parti), 2 dans le centre au but, 3 sans issue
  champ(F.parcours, fin, connu, prixP); champ(F.bords, bords, connu, prix1); champ(F.issue, bords, aire, prix1);
  { // le rassemblement : les cases les plus proches du départ, à 1,5 personne par m², la tête devant
    const d = neuf(), t0 = F.parcours.t[I(...P[0])]; champ(d, [I(...P[0])], connu, prix1); const l = []; for (let c = 0; c < nc; c++) if (d.t[c] < INF && F.parcours.t[c] >= t0 && aire[c] === 4) l.push(c); l.sort((a, b) => d.t[a] - d.t[b]); const par = n > 20000 ? 10 : 6;      // très grande foule : 2,5 personnes par m² au lieu de 1,5
    if (l.length * par < n && !T.essai) throw new Error("rassemblement trop petit"); const pris = l.slice(0, Math.ceil(n / par)); if (par === 6) pris.sort((a, b) => F.parcours.t[a] - F.parcours.t[b]);
    for (let i = 0; i < n; i++) { const c = pris[(i / par | 0) % pris.length]; x[i] = T.x0 + (c % cw + al()) * C; y[i] = T.y0 + ((c / cw | 0) + al()) * C; const g = Math.sqrt(-2 * Math.log(1 - al())) * Math.cos(2 * Math.PI * al()); va[i] = o.allure * Math.max(.7, Math.min(1.3, 1 + .1 * g)); cote[i] = al() - .5; tete[i] = i < (o.tete || 0) ? 1 : 0; if (n > 20000) attend[i] = 1; }
  }
  if (o.reprise) for (let i = 0; i < n; i++) { x[i] = o.reprise.x[i]; y[i] = o.reprise.y[i]; if (o.reprise.parti[i]) etat[i] = 1; attend[i] = n > 20000 && i / DEBIT > o.reprise.t - 400 && F.parcours.t[I(x[i], y[i])] >= F.parcours.t[I(...P[0])] ? 1 : 0; }      // une marche déjà commencée (foule_depart.bin)
  const dansC = new Uint8Array(n); let passage = null, teteArrivee = 0, faceA = false;      // qui de la tête est dans le centre, et le dernier endroit où quelqu'un y est entré
  let t = o.reprise ? o.reprise.t : 0, partie = false, renonce = false, dernier = -1e9, change = true; const B = new Map(), S = {t: 0, marche: n, arrives: 0, partis: 0, centre: 0, coinces: 0, serres: 0, danger: 0, max: 0, maxTout: 0, ou: null, trams: [0, 0, 0], coupes: [false, false, false], tete: "parcours", premier: null, entree: null, essais: 0, panique: null}; if (o.reprise) { let k = 0; for (let i = 0; i < n; i++) if (etat[i] === 1) k++; S.t = t; S.arrives = k; S.marche = n - k; }
  /** Les murs : ceux qui existent (mur), et ceux que la foule connaît (sus). */
  function pose() { mur.fill(0); sus.fill(0); for (const b of B.values()) { if (b.pret > t) continue; const L = Math.hypot(b.b[0] - b.a[0], b.b[1] - b.a[1]), ux = (b.b[0] - b.a[0]) / L, uy = (b.b[1] - b.a[1]) / L; for (let s = -1; s <= L + 1; s += .4) for (let e = -1.2; e <= 1.2; e += .4) { const X = b.a[0] + ux * s - uy * e, Y = b.a[1] + uy * s + ux * e; if (X < T.x0 || Y < T.y0 || X >= T.x0 + w || Y >= T.y0 + h) continue; const m = M(X, Y); mur[m] = 1; if (b.vu) sus[m] = 1; } }
    surfaces(aire, mur); surfaces(connu, sus); champ(F.issue, bords, aire, prix1); champ(F.bords, bords, connu, prix1); change = true;
    for (let i = 0; i < n; i++) if (etat[i] !== 1 && mur[M(x[i], y[i])]) { let m = 1e9, q = null; for (let j = -5; j <= 5; j++) for (let k = -5; k <= 5; k++) { const X = x[i] + k, Y = y[i] + j, d = k * k + j * j; if (d < m && praticable(T, X, Y) && !mur[M(X, Y)]) { m = d; q = [X, Y]; } } if (q) [x[i], y[i]] = q; } }      // personne ne reste pris dans la ligne
  function barrages(L) { const vus = new Set(L.map(b => b.id)); for (const id of B.keys()) if (!vus.has(id)) B.delete(id); for (const b of L) { const a = B.get(b.id); if (a && a.cle === b.cle) { a.pret = b.pret ?? a.pret; continue; } B.set(b.id, {...b, pret: b.pret ?? t, vu: false, contact: -1}); } pose(); }
  function un() {
    pas++; t += dt; let refaire = false; for (const b of B.values()) if (b.pret <= t && b.pret > t - dt && b.pret > 0) refaire = true; if (refaire) pose();
    for (const c of occupees) nb[c] = 0; occupees = []; for (let i = 0; i < n; i++) if (etat[i] !== 1) { const c = I(x[i], y[i]); if (!nb[c]++) occupees.push(c); }
    if (P0) { for (const c of occupees) nbf[c] = 0; for (let i = 0; i < n; i++) if (fuit[i] === 1 && etat[i] !== 1) nbf[I(x[i], y[i])]++; if (!S.disperse && P0.dispersion != null && t - P0.t >= P0.dispersion) { S.disperse = true; change = true; } }
    if (change || t - dernier > 15) { recalcule(); dernier = t; change = false; }
    // la tête quitte le parcours quand sa moitié a dépassé l'endroit choisi
    if (o.tete && !partie) { let k = 0; for (let i = 0; i < o.tete; i++) if (avance[I(x[i], y[i])] >= o.depart) k++; if (k >= o.tete / 2) { partie = true; S.tete = "cherche"; } }
    const voisin = new Map(); let nCentre = 0, nCoince = 0, nTeteCentre = 0, nTeteBloque = 0; const sens = pas & 1; let rj = 0;
    for (let k = 0; k < n; k++) { const i = sens ? k : n - 1 - k; if (etat[i] === 1) continue; let X = x[i], Y = y[i]; const c = I(X, Y); let f = F.parcours, peur = false;
      if (P0) { const d = Math.hypot(X - P0.x, Y - P0.y); if (!fuit[i] && d < P0.portee && (d < PEUR.depart && t - P0.t < 1.1 || part(c) >= PEUR.part && al2() < .5)) { fuit[i] = 1; S.touches++; } if (fuit[i] === 1 && d >= P0.portee + PEUR.marge) fuit[i] = 2; peur = fuit[i] === 1; }
      const part_ = P0 && (fuit[i] === 2 || S.disperse && !peur); const versC = tete[i] && partie && !renonce && !peur && !part_; if (versC && F.centre.t[c] < INF) f = F.centre; else if (versC) nTeteBloque++; if (attend[i]) { if (t < i / DEBIT) { rj++; if (!P0 || !fuit[i] && !S.disperse) { etat[i] = 0; continue; } } if (Math.hypot(X - P[0][0], Y - P[0][1]) < 30 || F.rejoint?.t[c] < 15) attend[i] = 0; else if (F.rejoint) { f = F.rejoint; rj++; } } if (peur || part_) attend[i] = 0; if (peur) f = F.fuite; else if (part_) f = F.sortie; if (f.t[c] === INF) f = F.bords; const issue = F.issue.t[c] < INF; etat[i] = issue ? etat[i] === 2 ? 2 : 0 : 3; if (!issue) nCoince++;
      if (T.g[M(X, Y)] & 2) { nCentre++; if (tete[i]) { nTeteCentre++; if (!dansC[i]) { dansC[i] = 1; passage = [X, Y]; } } } else if (tete[i]) dansC[i] = 0;
      if (f === F.parcours && f.t[c] < 3 || (f === F.bords || f === F.sortie) && f.t[c] < 3) { etat[i] = 1; nb[c]--; S.arrives++; if (f !== F.parcours) S.partis++; if (tete[i]) teteArrivee++; continue; }
      if (f === F.centre && f.t[c] < 4 + Math.sqrt(o.tete / 5)) { etat[i] = 2; continue; }      // au but : on s'arrête sur la place
      let ux = 0, uy = 0; if (f.t[c] < INF) { const gx = (X - T.x0) / C - .5, gy = (Y - T.y0) / C - .5, i0 = Math.floor(gx), j0 = Math.floor(gy), fx = gx - i0, fy = gy - j0; for (let q = 0; q < 4; q++) { const cx = i0 + (q & 1), cy = j0 + (q >> 1); if (cx < 0 || cy < 0 || cx >= cw || cy >= ch) continue; const d = cy * cw + cx, p = (q & 1 ? fx : 1 - fx) * (q >> 1 ? fy : 1 - fy); ux += p * f.x[d]; uy += p * f.y[d]; } }
      const r0 = rho(c); { const l = c - 1, r = c + 1, b = c - cw, u = c + cw, a = q => aire[q] >= 2 ? rho(q) : r0 + 1, g = .22 / Math.max(.5, r0); ux -= g * Math.max(-3, Math.min(3, a(r) - a(l))); uy -= g * Math.max(-3, Math.min(3, a(u) - a(b))); }      // on glisse vers ce qui est moins dense
      let m = Math.hypot(ux, uy); if (m < 1e-3) continue; ux /= m; uy /= m; const e = .12 * cote[i]; [ux, uy] = [ux - uy * e, uy + ux * e];
      const ax = X + ux * 1.6, ay = Y + uy * 1.6, d = dedans(ax, ay) && praticable(T, ax, ay) ? I(ax, ay) : c, bx = X + ux * 4, by = Y + uy * 4, d2 = dedans(bx, by) && praticable(T, bx, by) ? I(bx, by) : d, ra = Math.max(0, peur ? .35 * (rho(d) + rho(d2)) + .3 * r0 - .028 : .45 * rho(d) + .45 * rho(d2) + .1 * r0 - .028), v = peur ? weidmann(ra) * PEUR.vite / LIBRE : Math.min(part_ ? va[i] * PEUR.part_a_pied / o.allure : va[i], weidmann(ra)), s = v * dt;
      const sol1 = (a, b) => { if (!dedans(a, b)) return false; const q = M(a, b); return !!(T.g[q] & 1) && !mur[q]; }, libre = (a, b) => { if (!sol1(a, b)) return false; const z = I(a, b); return z === c || nb[z] < RHO_MAX * aire[z]; }; let A = X + ux * s, Z = Y + uy * s; if (!libre(A, Z)) { if (libre(A, Y) && Math.abs(A - X) > .1 * s) Z = Y; else if (libre(X, Z) && Math.abs(Z - Y) > .1 * s) A = X; else { const g = cote[i] > 0 ? 1 : -1, e = !sol1(A, Z) && al() < .3 ? al() * 6.28 : 0;      // coincé dans un angle de mur : un petit pas au hasard ; bloqué par la foule : on attend
        A = X + (e ? Math.cos(e) * .3 : -uy * g * s); Z = Y + (e ? Math.sin(e) * .3 : ux * g * s); if (!libre(A, Z)) continue; } }
      const z = I(A, Z); if (z !== c) { nb[c]--; if (!nb[z]++) occupees.push(z); } x[i] = A; y[i] = Z;
    }
    if (reste_ && pas > 4) reste_ = rj > 0;
    // un barrage est connu quand cinq personnes de front l'ont vu à moins de 25 m pendant vingt secondes
    for (const b of B.values()) { if (b.vu || b.pret > t) continue; const k = devant(b, n); if (k >= 5) { if (b.contact < 0) b.contact = t; if (t - b.contact >= 20) { b.vu = true; S.essais++; pose(); } } else b.contact = -1; }
    if (partie && refus !== "cherche" && !renonce) { faceA = false; for (const b of B.values()) if (b.vu && devant(b, o.tete) >= 5) faceA = true; if (faceA && refus === "renonce") renonce = true; }
    if (pas % 2 === 0) mesure(nCentre, nTeteCentre, nCoince, nTeteBloque);
  }
  /** Combien de personnes (cinq au plus), parmi les m premières, voient ce barrage à moins de 25 m, sans mur entre elles et lui. */
  function devant(b, m) { let k = 0; const ux = (b.b[0] - b.a[0]) / b.L, uy = (b.b[1] - b.a[1]) / b.L; for (let i = 0; i < m && k < 5; i++) { if (etat[i] === 1) continue; const s = Math.max(.5, Math.min(b.L - .5, (x[i] - b.a[0]) * ux + (y[i] - b.a[1]) * uy)), qx = b.a[0] + ux * s - x[i], qy = b.a[1] + uy * s - y[i], d = Math.hypot(qx, qy); if (d > 25) continue; let vu = true; for (let r = 1; r < d - 1 && vu; r++) vu = praticable(T, x[i] + qx * r / d, y[i] + qy * r / d); if (vu) k++; } return k; }
  const TR = [4, 8, 16];
  function mesure(nCentre, nTeteCentre, nCoince, bloque) {
    let m = 0, ou = null, serres = 0, danger = 0, reste = 0; const tr = [0, 0, 0]; for (let i = 0; i < n; i++) if (etat[i] !== 1) { reste++; const c = I(x[i], y[i]), r = rho(c); if (r >= 3.5) serres++; if (r >= 5) danger++; if (r > m) { m = r; ou = [x[i], y[i]]; } const g = T.g[M(x[i], y[i])]; if (g & 28) for (let k = 0; k < 3; k++) if (g & TR[k]) tr[k]++; }
    if (P0) { let k = 0, f = 0, loin = 0, v = 1e9; for (let i = 0; i < n; i++) { if (etat[i] !== 1) { const d = Math.hypot(x[i] - P0.x, y[i] - P0.y); if (d < v) v = d; if (fuit[i]) { k++; if (fuit[i] === 1) f++; if (d >= P0.portee) loin++; } if (rho(I(x[i], y[i])) >= 5) { const q = nomRue(T, x[i], y[i]) || "sans nom"; rues.set(q, (rues.get(q) || 0) + 2 * dt); } } else if (fuit[i]) { k++; loin++; } } S.fuient = f; S.loin = loin; S.vide = v; if (danger > S.dangerMax) S.dangerMax = danger; if (serres > S.serresMax) S.serresMax = serres; if (loin < .9 * k) S.t90 = t - P0.t; }
    Object.assign(S, {t, marche: reste, centre: nCentre, teteCentre: nTeteCentre, coinces: nCoince, serres, danger, max: m, ou, coupes: tr.map(v => v >= 3)}); if (m > S.maxTout) S.maxTout = m; tr.forEach((v, k) => { if (v >= 3) S.trams[k] += 2 * dt; }); if (o.tete && partie) { if (nTeteCentre >= 10 && S.premier == null) { S.premier = t; S.entree = passage; } S.tete = nTeteCentre > o.tete / 2 ? "entree" : teteArrivee > o.tete / 2 ? "arrivee" : renonce ? "renonce" : refus === "attend" && faceA ? "attend" : bloque > o.tete / 2 ? "bloquee" : "cherche"; }
  }
  /** Le chemin à pied d'une unité, d'un barrage à l'autre, par les rues : {d (mètres), points}. */
  function chemin(de, vers) { const f = neuf(), pres = q => { let m = 1e9, c = -1; for (const k of disque(q[0], q[1], 8)) if (base[k] >= 2) { const d = Math.hypot(T.x0 + (k % cw + .5) * C - q[0], T.y0 + ((k / cw | 0) + .5) * C - q[1]); if (d < m) { m = d; c = k; } } return c; }, a = pres(de), b = pres(vers); if (a < 0 || b < 0) return null; champ(f, [b], base, prix1); if (f.t[a] === INF) return null; const P = [de]; let c = a, n = 0; while (c !== b && n++ < 4000) { let m = f.t[c], q = c; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const e = c + j * cw + i; if (f.t[e] < m) { m = f.t[e]; q = e; } } if (q === c) break; c = q; if (n % 3 === 0) P.push([T.x0 + (c % cw + .5) * C, T.y0 + ((c / cw | 0) + .5) * C]); } P.push(vers); return {d: f.t[a], points: P}; }
  return {T, S, x, y, va, fuit, panique, rues: () => [...rues].sort((a, b) => b[1] - a[1]), chemin, refuse: v => { refus = v; if (v !== "renonce") renonce = false; faceA = false; change = true; }, etat, tete, n, LONG, F, av: i => avance[I(x[i], y[i])], metres: q => auParcours(...q)[1], rho: i => rho(I(x[i], y[i])), barrages, B, un, avance: s => { const f = t + s - 1e-6; while (t < f && S.marche) un(); return S; }, get t() { return t; }, champ: k => F[k], case: I, sol: {cw, ch, aire, dens: rho, occupees: () => occupees}};
}

/** Une marche déjà commencée, calculée d'avance par tests/simulation/manifestation.mjs : la place de chacun, sur 16 bits. */
export async function litDepart(url) { const r = await fetch(url); if (!r.ok) throw new Error("départ : " + r.status); const u = new Uint8Array(await r.arrayBuffer()); return depart(u[0] === 31 && u[1] === 139 ? await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer() : u.buffer); }
export function depart(buf) { const [n, t] = new Uint32Array(buf, 0, 2), q = new Uint16Array(buf, 8, 2 * n), x = new Float32Array(n), y = new Float32Array(n), parti = new Uint8Array(n); for (let i = 0; i < n; i++) { parti[i] = q[2 * i] === 65535 ? 1 : 0; x[i] = parti[i] ? 730 : 250 + q[2 * i] / 40; y[i] = parti[i] ? 765 : 650 + q[2 * i + 1] / 40; } return {n, t, x, y, parti}; }
