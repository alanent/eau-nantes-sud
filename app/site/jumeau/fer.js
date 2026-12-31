// Les trains : chaque train de l'horaire de la SNCF qui dessert Nantes, sur la voie qu'il suit, avec ses retards en direct.
// Le fichier circulation/trains.bin vient de app/scripts/jumeau_trains.py. Ce module est appelé par circulation.js, qui lui prête ses tracés, son heure et ses modèles.
import {clip, fmt} from "./outils.js";

const RETARDS = "https://proxy.transport.data.gouv.fr/resource/sncf-gtfs-rt-trip-updates", NANTES = 87481002, BORD = 255;
/** Les cases ajoutées à la planche des pastilles, dans l'ordre des genres du fichier, puis celle des gares. */
export const CASES = [["TGV", "#7d1f52"], ["OUIGO", "#0f7f93"], ["IC", "#3d4f73"], ["OUIGO", "#b0305c"], ["TER", "#1f5fa8"], ["T-T", "#3b7d3a"], ["Gare", "#22314f"]];
/** Une rame : les caisses de l'avant à l'arrière [modèle, longueur, retournée, échelle en hauteur] et la couleur de sa peinture. Compositions types : l'horaire ne dit pas quelle rame circule. */
const suite = (n, c) => Array.from({length: n}, () => c), RAMES = [
  {c: [["tgv", 22.1, 0, 1], ...suite(8, ["voit", 18.5, 0, 1]), ["tgv", 22.1, 1, 1]], t: "#c3c8d0"}, {c: [["tgv", 22.1, 0, 1], ...suite(8, ["voit", 18.5, 0, 1]), ["tgv", 22.1, 1, 1]], t: "#2b9fb3"},
  {c: [["nez", 19.2, 0, 1], ...suite(4, ["plat", 17.6, 0, 1]), ["nez", 19.2, 1, 1]], t: "#aeb6c2"}, {c: [["nez", 19, 0, 1.02], ...suite(8, ["plat", 26.1, 0, .97])], t: "#c2456b"},
  {c: [["nez", 27, 0, 1.07], ["voit", 26.4, 0, 1], ["nez", 27, 1, 1.07]], t: "#3f86c8"}, {c: [["nez", 11.6, 0, .9], ["plat", 9, 0, .9], ["plat", 9, 0, .9], ["nez", 11.6, 1, .9]], t: "#d5dade"}];

export function fer({THREE, colonnes, deplie, debuts, Trace, P, H, LOT, visible, ombreDe, lueur, phare, hm, prof, cam, sol, fiche, lignes, CALME}) {
  const F = {pret: false, veh: new Map(), tous: new Map(), jour: "", scan: -1e9, saut: -1, direct: null, vif: null, quand: 0, essai: -1e9, gares: [], its: []}; for (const r of RAMES) r.k = new THREE.Color(r.t);
  async function charge() {
    const {h, C} = await colonnes("trains.bin"), D = deplie(C, h.troncons); Object.assign(F, {h, C, D, id: debuts(C.in), sd: debuts(C.na), nb: Math.ceil(h.jours / 8), nums: new Set(C.num)});
    h.noms = h.noms.map(n => n.replace(/ Hall .*$/, "")); F.gares = h.gares.map(([nom, code, x, y], i) => ({i, nom, code, x, z: -y, y: 0})); F.nantes = h.gares.findIndex(g => g[1] === NANTES); F.pret = true;
  }
  /** Un itinéraire : ses tronçons mis bout à bout, dans le sens du train ; S : abscisse de chaque point, v : vitesse limite de chaque pas (m/s). */
  const itin = k => F.its[k] ||= (() => {
    const X = [], Z = [], A = [], v = [], {C, D} = F; for (let j = F.id[k]; j < F.id[k + 1]; j++) { const s = C.it[j], t = Math.abs(s) - 1, a = D.deb[t], b = D.deb[t + 1], n = b - a; for (let q = X.length ? 1 : 0; q < n; q++) { const i = s > 0 ? a + q : b - 1 - q; if (q) v.push(C.v[s > 0 ? i - 1 : i] / 3.6); X.push(D.X[i]); Z.push(D.Z[i]); A.push(C.z[i]); } }
    const S = new Float64Array(X.length); for (let i = 1; i < S.length; i++) S[i] = S[i - 1] + Math.hypot(X[i] - X[i - 1], Z[i] - Z[i - 1]); return {T: new Trace(X, Z, A, 8), S, v};
  })();
  /** Le trajet de s0 à s1 au plus vite : vitesses limites, accélération et freinage à 0,45 m/s² ; b0, b1 : ce bout est le bord de la carte, on le passe sans s'arrêter. */
  const ACC = .45; function trajet(I, s0, s1, vm, b0, b1) {
    const s = [s0], lim = []; let i = 0; while (i < I.v.length - 1 && I.S[i + 1] <= s0 + .01) i++; for (; i < I.v.length; i++) { lim.push(Math.min(I.v[i], vm) || 8); if (I.S[i + 1] >= s1 - .01 || i === I.v.length - 1) { s.push(s1); break; } s.push(I.S[i + 1]); }
    const m = lim.length, n = new Float64Array(m + 1), h = new Float64Array(m), t = new Float64Array(m + 1); for (let k = 1; k < m; k++) n[k] = Math.min(lim[k - 1], lim[k]); n[0] = b0 ? lim[0] : 0; n[m] = b1 ? lim[m - 1] : 0;
    for (let k = 1; k <= m; k++) n[k] = Math.min(n[k], Math.sqrt(n[k - 1] ** 2 + 2 * ACC * (s[k] - s[k - 1]))); for (let k = m - 1; k >= 0; k--) n[k] = Math.min(n[k], Math.sqrt(n[k + 1] ** 2 + 2 * ACC * (s[k + 1] - s[k])));
    for (let k = 0; k < m; k++) { const l = s[k + 1] - s[k]; h[k] = Math.max(.1, Math.min(lim[k], Math.sqrt((n[k] ** 2 + n[k + 1] ** 2) / 2 + ACC * l))); t[k + 1] = t[k] + (2 * h[k] - n[k] - n[k + 1]) / ACC + Math.max(0, l - (2 * h[k] ** 2 - n[k] ** 2 - n[k + 1] ** 2) / 2 / ACC) / h[k]; } return {s, n, h, t, T: t[m]};
  }
  /** Où l'on en est après « u » secondes de ce trajet, et à quelle vitesse. */
  const R = {s: 0, v: 0}; function ou(J, u) {
    let a = 0, z = J.h.length - 1; while (a < z) { const c = a + z + 1 >> 1; if (J.t[c] <= u) a = c; else z = c - 1; } const n0 = J.n[a], n1 = J.n[a + 1], h = J.h[a], l = J.s[a + 1] - J.s[a], d = clip(u - J.t[a], 0, J.t[a + 1] - J.t[a]), ta = (h - n0) / ACC, tb = (h - n1) / ACC, tc = J.t[a + 1] - J.t[a] - ta - tb;
    if (d < ta) { R.s = J.s[a] + n0 * d + ACC * d * d / 2; R.v = n0 + ACC * d; } else if (d < ta + tc) { R.s = J.s[a] + (h * h - n0 * n0) / 2 / ACC + h * (d - ta); R.v = h; } else { const q = ta + tb + tc - d; R.s = J.s[a] + l - n1 * q - ACC * q * q / 2; R.v = n1 + ACC * q; } return R;
  }
  function voyage(i, b) { // b : zéro heure du jour de service, en secondes, par rapport à la journée affichée
    const C = F.C, d = F.sd[i], n = C.na[i], l = a => Array.from(a.subarray(d, d + n)), g = F.h.genres[C.ge[i]], o = {i, num: C.num[i], ge: C.ge[i], I: itin(C.vi[i]), s: l(C.ap).map(v => v / 10), g: l(C.ag), pa: l(C.aa).map(v => v + b), pd: l(C.ad).map(v => v + b), dec: C.dec[i] / 10, p0: C.t0[i] + b, p1: C.t1[i] + b, L: g[2], b, pts: []};
    o.J = o.s.slice(1).map((s, k) => trajet(o.I, o.s[k], s, g[3] / 3.6, o.g[k] === BORD, o.g[k + 1] === BORD)); o.bord0 = o.g[0] === BORD; o.bord1 = o.g[n - 1] === BORD; applique(o, null); return o;
  }
  /** Décale les heures d'un train selon ce que la SNCF annonce : un arrêt sans annonce suit le précédent, ou le suivant au début. */
  function applique(o, d) {
    if (o.direct === d && o.A) return; const n = o.s.length, entre = o.bord0 && d && o.direct && o.p != null && H.t >= o.t0 ? o.D[0] : null;      // déjà sur la carte : un retard qui grandit le ralentit, il ne repart pas du bord
    o.direct = d; o.ra = new Array(n).fill(null); o.rd = new Array(n).fill(null); if (d) for (let k = 0; k < n; k++) { const q = o.g[k] !== BORD && d.a.get(F.gares[o.g[k]].code); if (q) { o.ra[k] = q.ra ?? q.rd; o.rd[k] = q.rd ?? q.ra; } }
    let r = o.ra.find(v => v != null) ?? 0; for (let k = 0; k < n; k++) { o.ra[k] ??= r; r = o.ra[k]; o.rd[k] ??= r; r = o.rd[k]; } o.A = o.pa.map((t, k) => t + o.ra[k]); o.D = o.pd.map((t, k) => t + o.rd[k]); if (entre != null) o.A[0] = o.D[0] = Math.min(entre, o.D[0]); let fin = n - 1; while (fin > 0 && o.g[fin] !== BORD && d?.sautes.has(F.gares[o.g[fin]].code)) fin--; if (fin < n - 1) o.D[fin] = Infinity;      // fin de parcours supprimée : le train reste à sa dernière gare desservie
    for (let k = 0; k < n; k++) { if (k) o.A[k] = Math.max(o.A[k], o.D[k - 1] + (d ? .8 * Math.min(o.J[k - 1].T, o.pa[k] - o.pd[k - 1]) : 1)); o.D[k] = Math.max(o.D[k], o.A[k]); }
    const mi = k => (o.A[k] + o.D[k]) / 2, demi = k => o.pd[k] > o.pa[k]; o.t0 = o.bord0 ? o.D[0] : demi(0) ? mi(0) : o.p0 + Math.min(0, o.rd[0]); o.t1 = o.bord1 ? o.A[n - 1] : demi(n - 1) ? mi(n - 1) : o.p1 + o.ra[n - 1]; if (fin < n - 1) o.t1 = o.A[fin] + 360;      // un train qui repart dans l'autre sens change de voyage au milieu de son arrêt
  }
  function place(o, t) { const n = o.s.length; let k = 0; while (k < n - 1 && t >= o.A[k + 1]) k++; o.k = k; if (k >= n - 1 || t <= o.D[k]) { o.v = 0; o.arret = o.g[k] !== BORD; return o.s[k]; } const J = o.J[k], e = J.T / Math.max(1, o.A[k + 1] - o.D[k]); ou(J, (t - o.D[k]) * e); o.v = R.v * e; o.arret = false; return R.s; }

  /** Les retards (GTFS-RT, décodé à la main) : numéro du train et jour → gare → secondes d'écart à l'arrivée et au départ. */
  async function retards() {
    const r = await fetch(RETARDS, {cache: "no-store"}); if (!r.ok) throw new Error("retards " + r.status); const b = new Uint8Array(await r.arrayBuffer()), txt = new TextDecoder(); let i = 0;
    const nb = () => { let v = 0, m = 1, c; do { c = b[i++]; v += (c & 127) * m; m *= 128; } while (c > 127); return v; }, signe = () => { let lo = 0, d = 0, c; do { c = b[i++]; if (d < 28) lo |= (c & 127) << d; else if (d === 28) lo |= (c & 15) << 28; d += 7; } while (c > 127); return lo | 0; };
    const lit = (fin, f) => { while (i < fin) { const k = nb(), n = Math.floor(k / 8), t = k & 7; if (t === 2) { const l = nb(), e = i + l; f(n, e); i = e; } else if (t === 0) { const o = i; if (!f(n, 0)) { i = o; nb(); } } else i += t === 1 ? 8 : 4; } }, mot = e => txt.decode(b.subarray(i, e));
    const M = new Map(); let quand = 0; const ecart = e => { let r = null; lit(e, (g, x) => { if (g === 1 && !x) { r = signe(); return true; } }); return r; };
    lit(b.length, (n, e) => { if (n === 1 && e) lit(e, (m, z) => { if (m === 3 && !z) { quand = nb(); return true; } }); if (n !== 2 || !e) return; lit(e, (m, z) => { if (m !== 3 || !z) return; const v = {num: 0, jour: "", annule: false, a: new Map(), sautes: new Set()}; let inutile = false;
      lit(z, (q, y) => { if (inutile) return; if (q === 1 && y) { lit(y, (g, x) => { if (g === 1 && x) v.num = +(/^OCE[A-Z]+(\d+)/.exec(mot(x))?.[1] || 0); else if (g === 3 && x) v.jour = mot(x); else if (g === 4 && !x) { v.annule = nb() === 3; return true; } }); inutile = !F.nums.has(v.num); return; }
        if (q === 2 && y) { const s = {ra: null, rd: null}; let code = 0, saute = false; lit(y, (g, x) => { if (g === 2 && x) s.ra = ecart(x); else if (g === 3 && x) s.rd = ecart(x); else if (g === 4 && x) code = +mot(x).slice(-8); else if (g === 5 && !x) { saute = nb() === 1; return true; } }); if (saute) { v.sautes.add(code); if (code === NANTES) v.sansNantes = true; } else if (code) v.a.set(code, s); } });
      if (!inutile && v.num && v.jour) M.set(v.num + "_" + v.jour, v); }); });
    return {M, quand};
  }
  function demande(m) { if (!H.direct || document.hidden || F.demande || m - F.essai < prof().bus * 2) return; F.essai = m; F.demande = true; retards().then(d => { F.direct = d; F.quand = performance.now(); F.scan = -1e9; }).catch(e => { console.info("trains en direct indisponibles :", e.message); F.essai = performance.now() - prof().bus; }).finally(() => { F.demande = false; }); }

  /** Les voyages du jour ; hors de la période du fichier, ceux d'un jour type du même jour de la semaine. */
  function duJour(jour) { const j = Math.round((Date.parse(jour) - Date.parse(F.h.debut)) / 864e5), hors = j < 0 || j >= F.h.jours, w = (new Date(jour + "T00:00Z").getUTCDay() + 6) % 7, J = hors ? F.h.types[w] : j, l = []; for (let i = 0; i < F.C.num.length; i++) if (F.C.g[F.C.vg[i] * F.nb + (J >> 3)] >> (J & 7) & 1) l.push(i); return {l, hors, jour: jour.replaceAll("-", "")}; }
  function prend(i, b, q) { const id = i + (b ? 1e6 : 0); let o = F.tous.get(id); if (!o) F.tous.set(id, o = voyage(i, b)); applique(o, F.vif?.M.get(o.num + "_" + q.jour) || null); return o; }
  function avance(m, dt) {
    if (!F.pret) return; if (H.jour !== F.jour) { F.jour = H.jour; F.auj = duJour(H.jour); F.hier = duJour(new Date(Date.parse(H.jour) - 864e5).toISOString().slice(0, 10)); F.tous.clear(); F.veh.clear(); F.scan = -1e9; } demande(m); if (F.saut !== H.saut) { F.saut = H.saut; F.veh.clear(); F.scan = -1e9; } F.vif = H.direct && F.direct && m - F.quand < 9e5 ? F.direct : null;
    if (m - F.scan > 1500) { F.scan = m; const T = H.t, vus = new Set(), C = F.C, marge = F.vif ? 10800 : 60; for (const [q, b] of [[F.auj, 0], [F.hier, -86400]]) for (const i of q.l) { if (C.t0[i] + b > T + 120 || C.t1[i] + b < T - marge) continue; const o = prend(i, b, q); if (o.direct?.annule || o.direct?.sansNantes || o.t0 > T || o.t1 < T) continue; const id = i + (b ? 1e6 : 0); vus.add(id); if (!F.veh.has(id)) { o.p = null; F.veh.set(id, o); } } for (const k of F.veh.keys()) if (!vus.has(k)) F.veh.delete(k); }
    for (const o of F.veh.values()) { const d = place(o, H.t); if (o.p == null || Math.abs(d - o.p) > 500 || CALME) o.p = d; else if (d > o.p) o.p = Math.min(d, o.p + (o.v + 8) * Math.max(dt, .001)); o.I.T.a(o.p + o.dec, o.i0 || 0); o.i0 = P.i; o.x = P.x; o.y = P.y; o.z = P.z; o.loin = Math.hypot(P.x - cam.position.x, P.y - cam.position.y, P.z - cam.position.z); }
  }
  function dessine(nuit, pastille, base) {
    if (!F.pret) return; for (const g of F.gares) { g.loin = Math.hypot(g.x - cam.position.x, g.z - cam.position.z); g.vu = g.loin < 9000 && g.loin > 150 && visible(g.x, g.y, g.z, 40); if (g.vu) { if (g.lu !== Math.floor(performance.now() / 4e3)) { g.lu = Math.floor(performance.now() / 4e3); g.y = sol(g.x, g.z) + 9; } pastille({x: g.x, y: g.y, z: g.z, loin: g.loin, ligne: base + CASES.length - 1}, false); } }
    for (const o of F.veh.values()) { o.vu = o.loin < 12000 && visible(o.x, o.y, o.z, o.L / 2 + 20); if (!o.vu) continue; const r = RAMES[o.ge], T = o.I.T, tot = r.c.reduce((a, c) => a + c[1] + .5, -.5); pastille({x: o.x, y: o.y, z: o.z, loin: o.loin, ligne: base + o.ge}, true); let s = o.p + o.dec + tot / 2, i = o.i0, j = 0;
      for (const [nom, l, inv, ht] of r.c) { T.a(s - 1.6, i); i = P.i; const ax = P.x, ay = P.y, az = P.z; T.a(s - l + 1.6, i); i = P.i; const bx = P.x, by = P.y, bz = P.z, x = (ax + bx) / 2, y = (ay + by) / 2 + .12, z = (az + bz) / 2, q = Math.hypot(ax - bx, ay - by, az - bz) || 1, e = inv ? -1 : 1, dx = e * (ax - bx) / q, dy = e * (ay - by) / q, dz = e * (az - bz) / q, pres = Math.hypot(x - cam.position.x, y - cam.position.y, z - cam.position.z) < 320 * cam.zoom, av = j === 0, ar = j === r.c.length - 1;
        LOT[nom + (pres ? 1 : 0)].met(x, y, z, dx, dy, dz, l / LONG[nom], ht, 1, r.k, ar && inv ? -1 : 1, F.C.el[F.C.vi[o.i]] && (nom === "tgv" && ar || nom !== "tgv" && j === (r.c.length > 3 ? r.c.length - 2 : 1)) ? 1 : 0); if (o.loin < 2200) ombreDe(x, y, z, dx, dy, dz, l, 4 * ht, 2.8);
        const p = o.pts[j] ||= [0, 0, 0, 0]; p[0] = x; p[1] = y; p[2] = z; p[3] = l / 2; if (nuit > .05) { const u = l / 2 - .4; if (av) { phare(x + dx * u, y, z + dz * u, dx, dz, o.loin); if (o.loin > 100) lueur(x + dx * u, y + 1.2, z + dz * u, 1, .94, .8, 2.4); } if (ar && o.loin > 100) lueur(x + (inv ? dx : -dx) * u, y + 1.2, z + (inv ? dz : -dz) * u, 1, .06, .03, 1.5); if (o.loin > 400 && !av && !ar) lueur(x, y + 2.4, z, 1, .82, .55, 1.6); }
        s -= l + .5; j++; } o.pts.length = j; }
  }
  const vises = voit => { if (!F.pret) return; for (const o of F.veh.values()) if (o.vu) { if (o.loin >= 90) voit(o.x, o.y + 9, o.z, 0, "train", o); for (const p of o.pts) voit(p[0], p[1] + 2, p[2], p[3] * .8, "train", o); } for (const g of F.gares) if (g.vu) voit(g.x, g.y + 9, g.z, 0, "gare", g); };
  const ponctuel = r => { r = Math.round(r / 60); return r > 0 ? `${r} min de retard` : r < 0 ? `${-r} min d'avance` : "À l'heure"; }, rejoue = () => H.passe, note = () => rejoue() ? "Position calculée d'après les horaires actuels, pas ceux du jour montré." : F.auj?.hors ? "Le fichier d'horaires ne couvre pas cette date : c'est un jour ordinaire." : H.date ? "Position calculée d'après l'horaire de ce jour-là, sans les retards." : "Position calculée d'après l'horaire du jour, sans les retards.";
  function dit(quoi, o) {
    if (quoi === "gare") { const l = departs(o, 6); fiche("Gare de " + o.nom, l.length ? l.flatMap(p => lignes(p.nom + " · " + p.dest, hm(p.t) + (p.r == null ? "" : p.r >= 60 ? ` (+${Math.round(p.r / 60)} min)` : " (à l'heure)"))) : lignes("Prochain départ", "Aucun dans les trois heures"), l.some(p => p.r != null) ? "Départs prévus ; entre parenthèses, l'écart annoncé en direct par la SNCF. Seuls les trains qui passent à Nantes sont connus de la maquette." : (rejoue() ? "D'après les horaires actuels de la SNCF, pas ceux du jour montré." : "D'après les horaires de la SNCF.") + " Seuls les trains qui passent à Nantes sont connus de la maquette."); document.getElementById("fiche").querySelector("dl")?.classList.add("rangs"); return; }
    const C = F.C, h = F.h, vif = !!o.direct && !!F.vif; let k = o.k; if (!o.arret) k = Math.min(k + 1, o.s.length - 1); while (k < o.g.length - 1 && o.g[k] === BORD) k++; const ici = o.g[k] !== BORD, depart = o.arret && k < o.g.length - 1 && isFinite(o.D[k]), t = depart ? (vif ? o.D : o.pd)[k] : (vif ? o.A : o.pa)[k], r = depart ? o.rd[k] : o.ra[k], g = h.genres[o.ge];
    fiche(`${g[1]} n° ${o.num}`, [...lignes("De", h.noms[C.de[o.i]]), ...lignes("À", h.noms[C.ve[o.i]]), ...(ici ? [...lignes(o.arret ? "En gare" : "Prochain arrêt", F.gares[o.g[k]].nom), ...lignes(`${depart ? "Départ" : "Arrivée"} ${vif ? "annoncé" + (depart ? "" : "e") : "prévu" + (depart ? "" : "e")}`, hm(t)), ...lignes("Voie", o.g[k] === F.nantes ? `${C.voie[o.i]}, supposée` : null)] : []), ...(vif ? lignes("Ponctualité", ponctuel(r)) : []), ...lignes("Vitesse", o.v > 1 ? `${fmt(Math.round(o.v * 3.6 / 5) * 5)} km/h, calculée` : null), ...lignes("Statut", vif ? "En direct" : "D'après les horaires")],
      `${vif ? "La SNCF annonce ses retards en direct ; la position entre deux gares est calculée, ce n'est pas un GPS." : note()} La voie suivie, la longueur et la couleur de la rame sont celles d'un train courant : l'horaire ne les donne pas.`);
  }
  /** Les prochains départs d'une gare. */
  function departs(g, nb) { const l = [], T = H.t; for (const [q, b] of [[F.auj, 0], [F.hier, -86400]]) for (const i of q.l) { if (F.C.t1[i] + b < T - 7200 || F.C.t0[i] + b > T + 10800) continue; const o = prend(i, b, q); if (o.direct?.annule || o.direct?.sansNantes || o.direct?.sautes.has(g.code)) continue; for (let k = 0; k < o.g.length - 1; k++) if (o.g[k] === g.i && isFinite(o.D[k]) && o.D[k] > T - 20 && o.pd[k] < T + 10800) l.push({t: o.pd[k], r: o.direct ? o.rd[k] : null, nom: CASES[o.ge][0] === "T-T" ? "Tram-train" : F.h.genres[o.ge][1], dest: F.h.noms[F.C.ve[i]]}); } return l.sort((a, b) => a.t - b.t).slice(0, nb); }
  return {F, charge, avance, dessine, vises, dit, departs, itin, place, prend, vide() { F.veh.clear(); F.scan = -1e9; },
    get legende() { const v = !!F.vif, n = new Set([...F.veh.values()].map(o => o.num)).size, d = new Set([...F.veh.values()].filter(o => o.direct).map(o => o.num)).size; return ["Trains", v ? "en direct" : "d'après les horaires", !F.pret ? "Les trains ne sont pas chargés." : [n ? `${n} train${n > 1 ? "s" : ""} sur la carte${v ? `, dont ${d} avec ${d > 1 ? "leurs" : "ses"} retards annoncés par la SNCF` : ""}.` : "Aucun train sur la carte à cette heure.", v ? "" : note(), "Seuls les trains qui desservent Nantes y sont, sans le fret. La voie à quai à Nantes et la composition des rames sont supposées. Touchez la pastille d'une gare pour ses prochains départs."].filter(Boolean).join(" ")]; }};
}
/** Longueur des modèles, en mètres : chaque caisse est étirée à la sienne. */
export const LONG = {tgv: 22, voit: 18.5, plat: 18, nez: 20};
