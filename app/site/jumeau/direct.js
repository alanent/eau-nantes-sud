// Le fil du temps : la Loire et la météo des dernières 48 heures jusqu'à la fin des prévisions.
// Loire mesurée : Hub'Eau. Loire prévue : Vigicrues, relevée toutes les heures par app/scripts/previsions_vigicrues.py. Météo passée et prévue : Open-Meteo.
// Après la prévision et jusqu'à 7 jours : la marée calculée par le modèle de /nantes (loire.json), d'après le débit de la Loire à Montjean.
import {clip, fmt, json} from "./outils.js";

/** Altitude IGN69 du zéro de l'échelle de Nantes. Contrôle : le 21 mars 2024 à 16 h 23 UTC, le LiDAR voit l'eau à 2,24 m et la station lit 5,53 m, soit un zéro à -3,29 m, à 8 cm de cette valeur. */
export const ZERO = -3.21, PASSE = 48;
const H = 36e5, STATION = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/observations_tr", PREVISIONS = "https://raw.githubusercontent.com/alanent/eau-nantes-sud/previsions/previsions.json";
const METEO = "https://api.open-meteo.com/v1/forecast?latitude=47.206&longitude=-1.564&hourly=temperature_2m,rain,showers,snowfall,cloud_cover,wind_speed_10m,wind_direction_10m,visibility,weather_code&past_days=2&forecast_days=8&timeformat=unixtime&timezone=UTC";
export const D = {obs: [], prev: [], prod: null, meteo: null, fait: 0, LO: null, q: [], qObs: null, qPrev: []}, LOIN = 7 * 24;      // LO : le modèle de la Loire ; q : le débit à Montjean, mesuré puis prévu ; LOIN : heures calculées après maintenant
const vite = (u, s = 12) => json(u, {signal: AbortSignal.timeout(s * 1000)});

// ------------------------------------------------------------------ heure de Nantes
const F = new Intl.DateTimeFormat("fr-CA", {timeZone: "Europe/Paris", hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit"}), JOUR = new Intl.DateTimeFormat("fr-FR", {timeZone: "Europe/Paris", weekday: "short", day: "numeric"});
/** Un instant à l'heure de Nantes : minuit du jour (compté comme en temps universel), heure décimale et décalage avec l'heure universelle. */
export function local(t) { const p = Object.fromEntries(F.formatToParts(t).map(q => [q.type, +q.value])), jour = Date.UTC(p.year, p.month - 1, p.day), h = p.hour + p.minute / 60; return {jour, h, dec: Math.round((jour + h * H - t) / H * 4) / 4}; }
export const hm = t => { const {h} = local(t), m = Math.round(h % 1 * 60); return `${Math.floor(h)} h` + (m ? " " + String(m).padStart(2, "0") : ""); };
/** « hier 14 h 20 », « demain 9 h », « lun. 21, 14 h ». */
export function quand(t, court) { const j = Math.round((local(t).jour - local(Date.now()).jour) / 864e5), q = {"-1": "hier", 0: "", 1: "demain"}[j]; return q == null ? JOUR.format(t) + ", " + hm(t) : (q || court ? q : "aujourd'hui") + (q || !court ? " " : "") + hm(t); }

// ------------------------------------------------------------------ mesures et prévisions
/** Recharge tout ; une source en panne garde ses dernières valeurs. Rend la liste de celles qui n'ont pas répondu. */
export async function charge() {
  const depuis = new Date(Date.now() - (PASSE + 2) * H).toISOString().slice(0, 19) + "Z", r = await Promise.allSettled([
    vite(`${STATION}?code_entite=M800001010&grandeur_hydro=H&size=2000&sort=desc&fields=date_obs,resultat_obs&date_debut_obs=${depuis}`).then(d => { const l = d.data.filter(o => o.resultat_obs != null).map(o => [Date.parse(o.date_obs), o.resultat_obs / 1000]).sort((a, b) => a[0] - b[0]); if (l.length) D.obs = l; }),
    vite(PREVISIONS).then(d => { const s = d.stations?.M800001010?.H; if (s?.pts.length) { D.prev = s.pts.filter(p => p[2] != null).map(p => [p[0] * 6e4, p[2], p[1], p[3]]); D.prod = Date.parse(s.prod); } const q = d.stations?.M530001010?.Q; D.qPrev = q?.pts.length ? q.pts.filter(p => p[2] > 0).map(p => [p[0] * 6e4, p[2]]) : []; }),
    vite(METEO).then(d => { D.meteo = d.hourly; }),
    vite(`${STATION}?code_entite=M530001010&grandeur_hydro=Q&size=1&sort=desc&fields=date_obs,resultat_obs`).then(d => { const o = d.data[0]; if (o?.resultat_obs > 0) D.qObs = [Date.parse(o.date_obs), o.resultat_obs / 1000]; }),
    D.LO ? null : vite("../loire.json").then(d => { D.LO = d; })]);
  { const o = D.qObs; D.q = [...(o ? [o] : []), ...D.qPrev.filter(p => !o || p[0] > o[0])]; }
  D.fait = Date.now(); return ["les mesures de la Loire", "les prévisions de la Loire", "la météo"].filter((_, i) => r[i].status === "rejected"); }
function entre(L, t, trou) { let a = 0, b = L.length - 1; if (b < 1 || t < L[0][0] || t > L[b][0]) return null; while (b - a > 1) { const m = (a + b) >> 1; if (L[m][0] <= t) a = m; else b = m; } const p = L[a], q = L[b]; if (q[0] - p[0] > trou) return null; const k = (t - p[0]) / (q[0] - p[0] || 1); return p.map((v, i) => i && v != null && q[i] != null ? v + (q[i] - v) * k : v); }
/** La Loire à Nantes à un instant : {h à l'échelle, z altitude, genre "mesurée" ou "prévue", bas, haut}, ou null quand personne ne la publie. */
export function loire(t) { const d = D.obs.at(-1), m = entre(D.obs, t, 4 * H) || (d && t > d[0] && t - d[0] < 9e5 ? d : null); if (m) return {h: m[1], z: m[1] + ZERO, genre: "mesurée"}; const p = entre(D.prev, t, 3 * H); if (p && (!d || t > d[0])) return {h: p[1], z: p[1] + ZERO, bas: p[2], haut: p[3], genre: "prévue"}; if (d && t > d[0] && t - d[0] < 3 * H) return {h: d[1], z: d[1] + ZERO, genre: "mesurée", age: t - d[0]}; const c = t > Date.now() ? calcul(t) : null; return c == null ? null : {h: c, z: c + ZERO, genre: "calculée"}; }
// ------------------------------------------------------------------ après les prévisions : la marée calculée
// Modèle de /nantes (simulation/nantes/loire_modele.py) : hauteur = Zm(débit à Montjean) + K(débit) × marée astronomique de l'instant (9 ondes). Ni vent ni pression.
// Du 11 au 23 décembre 2026, face aux mesures : pleines mers à 14 cm près une fois sur deux, basses mers à 34 cm, 65 cm au pire ; heures à 10 minutes près.
const RAD = Math.PI / 180;
function astro(ms) { const L = D.LO, d = (ms - 946728000000) / 864e5, hu = (ms % 864e5) / 36e5, s = 218.3165 + 13.17639648 * d, h = 280.4661 + .98564736 * d, p = 83.3535 + .11140353 * d, N = (125.0445 - .05295377 * d) * RAD, cN = Math.cos(N), sN = Math.sin(N), fm = 1 - .037 * cN, um = -2.1 * RAD * sN; let m = 0;
  for (const n in L.ondes) { const [[a, b, c, e], k] = L.arg[n], [amp, ph] = L.ondes[n]; let v = (a * 15 * hu + b * s + c * h + e * p + k) * RAD, f = 1;
    if (n === "M2" || n === "N2" || n === "MS4") { f = fm; v += um; } else if (n === "M4" || n === "MN4") { f = fm * fm; v += 2 * um; } else if (n === "K2") { f = 1.024 + .286 * cN; v -= 17.7 * RAD * sN; } else if (n === "K1") { f = 1.006 + .115 * cN; v -= 8.9 * RAD * sN; } else if (n === "O1") { f = 1.009 + .187 * cN; v += 10.8 * RAD * sN; }
    m += f * amp * Math.cos(v - ph); } return m; }
const brut = t => { const L = D.LO, Q = D.q, q = (entre(Q, t, 1e12)?.[1] ?? (t < Q[0][0] ? Q[0][1] : Q.at(-1)[1])), k = q / 1000, p = L.p; return p[0] + p[1] * k + p[2] * k * k + p[3] * Math.sqrt(k) + astro(t) / (1 + (k / p[4]) ** p[5]) - L.zero; };      // le débit garde sa dernière valeur connue
/** La hauteur calculée à l'échelle, ou null. Elle part de la dernière valeur publiée : l'écart constaté là s'efface en 12 heures. */
/** La pente de la Loire dans Nantes, en mètres par kilomètre vers l'amont, d'après le niveau moyen que donne le débit (sans la marée).
 *  Tirée de 27 ans de pleines mers aux stations de Nantes et de Bellevue (docs/JUMEAU.md) : presque nulle aux débits ordinaires, 9 à 20 cm par km en crue. À marée basse, aucune mesure ouverte ne la donne. */
const PENTE = {c: [.8, 1.5, 2.2, 2.75, 3.9], s: [0, .027, .086, .126, .2]};
export function pente(t) { if (!D.LO || !D.q.length) return 0; const Q = D.q, q = entre(Q, t, 1e12)?.[1] ?? (t < Q[0][0] ? Q[0][1] : Q.at(-1)[1]), k = q / 1000, p = D.LO.p, c = p[0] + p[1] * k + p[2] * k * k + p[3] * Math.sqrt(k), C = PENTE.c, S = PENTE.s; if (c <= C[0]) return 0; for (let i = 1; i < C.length; i++) if (c <= C[i]) return S[i - 1] + (S[i] - S[i - 1]) * (c - C[i - 1]) / (C[i] - C[i - 1]); return S.at(-1); }
function calcul(t) { if (!D.LO || !D.q.length || t > Date.now() + LOIN * H) return null; const a = D.prev.at(-1), b = D.obs.at(-1), r = a && (!b || a[0] > b[0]) ? a : b; return brut(t) + (r && t >= r[0] ? (r[1] - brut(r[0])) * Math.exp(-(t - r[0]) / (12 * H)) : 0); }
/** La suite calculée, un point toutes les 20 minutes, de la fin des valeurs publiées à la fin du fil. */
export function suite() { const n = Date.now(), t0 = Math.max(n, D.prev.at(-1)?.[0] ?? 0, D.obs.at(-1)?.[0] ?? 0), l = []; for (let t = t0; t <= n + LOIN * H; t += 12e5) { const v = calcul(t); if (v == null) return []; l.push([t, v]); } return l; }
/** Dernier instant du fil : 7 jours de marée calculée ; sans le modèle, la fin des prévisions de la Loire ; sans elles, 24 heures de météo prévue. */
export const fin = () => { const n = Date.now(), p = D.prev.at(-1)?.[0]; return D.LO && D.q.length ? n + LOIN * H : p > n + H ? p : D.meteo ? n + 24 * H : n; };
const CIEL = c => c === 0 ? "ciel clair" : c <= 2 ? "quelques nuages" : c === 3 ? "ciel couvert" : c <= 48 ? "brouillard" : c <= 57 ? "bruine" : c <= 67 ? "pluie" : c <= 77 ? "neige" : c <= 82 ? "averses" : c <= 86 ? "averses de neige" : "orage";
/** Le temps qu'il a fait, qu'il fait ou qu'il fera, dans la forme attendue par regleMeteo ; null si la météo n'a pas répondu. */
export function meteo(t) { const M = D.meteo; if (!M) return null; const x = clip((t / 1000 - M.time[0]) / 3600, 0, M.time.length - 1.001), i = Math.floor(x), k = x - i, v = c => { const a = M[c][i] ?? 0, b = M[c][i + 1] ?? a; return a + (b - a) * k; }, code = M.weather_code[k < .5 ? i : i + 1], s = c => M[c][Math.min(i + 1, M.time.length - 1)] || 0, a = M.wind_direction_10m[i] * Math.PI / 180, b = M.wind_direction_10m[i + 1] * Math.PI / 180, vis = v("visibility");      // cumuls : ceux de l'heure qui finit à i + 1
  return {nom: "En direct", nuages: v("cloud_cover") / 100, pluie: Math.max(s("rain") + s("showers"), code >= 51 && code <= 67 || code >= 80 && code <= 82 || code >= 95 ? .4 : 0), neige: Math.max(s("snowfall") * 10, code >= 71 && code <= 77 || code === 85 || code === 86 ? .5 : 0), vent: v("wind_speed_10m"), dir: Math.atan2(Math.sin(a) * (1 - k) + Math.sin(b) * k, Math.cos(a) * (1 - k) + Math.cos(b) * k) * 180 / Math.PI, vis: clip(code === 45 || code === 48 ? Math.min(vis || 600, 900) : vis || 20000, 150, 40000), texte: `${fmt(v("temperature_2m"))} °C, ${CIEL(code)}, vent ${ROSE[Math.round(M.wind_direction_10m[k < .5 ? i : i + 1] / 45) % 8]}, ${fmt(v("wind_speed_10m"))} km/h`}; }
const ROSE = ["de nord", "de nord-est", "d'est", "de sud-est", "de sud", "de sud-ouest", "d'ouest", "de nord-ouest"];      // d'où vient le vent

// ------------------------------------------------------------------ la fiche de la Loire : une courbe qu'on peut parcourir
const S = (n, a, ...e) => { const o = document.createElementNS("http://www.w3.org/2000/svg", n); for (const [k, v] of Object.entries(a)) o.setAttribute(k, v); o.append(...e); return o; };
export function courbe(t, va) {
  const n = Date.now(), t0 = n - PASSE * H, t1 = Math.max(fin(), n + H), O = D.obs.filter(p => p[0] >= t0), fo = D.obs.at(-1)?.[0] ?? 0, P = D.prev.filter(p => p[0] >= fo && p[0] <= t1), C = suite().filter(p => p[0] <= t1); if (O.length + P.length + C.length < 2) return null;
  const L = 268, h = 132, g = 26, b = 18, tout = [...O.map(p => p[1]), ...P.flatMap(p => [p[2] ?? p[1], p[3] ?? p[1]]), ...C.map(p => p[1])], y0 = Math.floor(Math.min(...tout)), y1 = Math.ceil(Math.max(...tout)), X = u => g + (u - t0) / (t1 - t0) * (L - g - 4), Y = v => 14 + (y1 - v) / (y1 - y0 || 1) * (h - b - 14), pt = (p, i = 1) => X(p[0]).toFixed(1) + " " + Y(p[i] ?? p[1]).toFixed(1), trait = l => { let d = ""; l.forEach((p, i) => { d += (i && p[0] - l[i - 1][0] < 4 * H ? "L" : "M") + pt(p); }); return d; };
  const s = S("svg", {viewBox: `0 0 ${L} ${h}`, class: "courbe", role: "img", "aria-label": "Hauteur de la Loire à Nantes : mesurée, prévue, puis calculée. Le curseur de temps en bas de la page parcourt la même période."}), pas = Math.max(1, Math.ceil((y1 - y0) / 4));
  for (let v = y0; v <= y1; v += pas) s.append(S("line", {x1: g, x2: L - 4, y1: Y(v), y2: Y(v), class: "grille"}), S("text", {x: g - 6, y: Y(v) + 4, "text-anchor": "end"}, v + (v + pas > y1 ? " m" : "")));
  for (let u = t0 - local(t0).h * H + 24 * H; u < t1; u += 24 * H) { const x = X(u); s.append(S("line", {x1: x, x2: x, y1: h - b, y2: h - b + 4, class: "grille"})); const m = u + 12 * H; if (X(m) > g + 14 && X(m) < L - 18) s.append(S("text", {x: X(m), y: h - 3, "text-anchor": "middle"}, JOUR.format(m))); }
  if (P.length > 1 && P[0][2] != null) s.append(S("path", {d: "M" + P.map(p => pt(p, 2)).join("L") + "L" + [...P].reverse().map(p => pt(p, 3)).join("L") + "Z", class: "bande"}));
  s.append(S("path", {d: trait(C), class: "calcule"}), S("path", {d: trait(P), class: "prevu"}), S("path", {d: trait(O), class: "mesure"}), S("line", {x1: X(n), x2: X(n), y1: 12, y2: h - b, class: "ici"}), S("text", {x: X(n), y: 9, "text-anchor": X(n) > L - 40 ? "end" : "middle"}, "maintenant"));
  const c = S("line", {y1: 12, y2: h - b, class: "curseur"}), q = S("circle", {r: 4.5, class: "point"}); s.append(c, q); s.maj = u => { const v = loire(u), x = X(clip(u, t0, t1)); c.setAttribute("x1", x); c.setAttribute("x2", x); q.style.display = v ? "" : "none"; if (v) { q.setAttribute("cx", x); q.setAttribute("cy", Y(v.h)); } }; s.maj(t);
  const vise = e => { const r = s.getBoundingClientRect(); va(clip(t0 + ((e.clientX - r.left) / r.width * L - g) / (L - g - 4) * (t1 - t0), t0, t1)); }; s.addEventListener("pointerdown", e => { s.setPointerCapture(e.pointerId); vise(e); }); s.addEventListener("pointermove", e => { if (s.hasPointerCapture(e.pointerId)) vise(e); }); return s; }
const m2 = v => fmt(v, 2) + " m";
/** Les lignes de la fiche à un instant. */
export function dits(t) { const v = loire(t), d = D.obs.at(-1), n = Date.now(), P = D.prev.filter(p => p[0] > n), mx = P.length ? P.reduce((a, b) => b[1] > a[1] ? b : a) : null, mn = P.length ? P.reduce((a, b) => b[1] < a[1] ? b : a) : null;
  return [[maj(Math.abs(t - n) < 6e4 ? "maintenant" : quand(t)), v ? `${m2(v.h)}, ${v.genre}` : "pas de donnée"], ["Fourchette prévue", v?.bas != null ? `${fmt(v.bas, 2)} à ${m2(v.haut)}` : null], ["Dernière mesure", d ? `${m2(d[1])}, ${quand(d[0], true)}` : null], ["Plus haut prévu", mx ? `${m2(mx[1])}, ${quand(mx[0], true)}` : null], ["Plus bas prévu", mn ? `${m2(mn[1])}, ${quand(mn[0], true)}` : null], ["Plus haute marée calculée", (c => c ? `${m2(c[1])}, ${quand(c[0], true)}` : null)(suite().reduce((a, b) => !a || b[1] > a[1] ? b : a, null))], ["Pente dans Nantes", (s => s >= .02 ? `${Math.round(s * 100)} cm par km vers l'amont, estimée d'après le débit` : null)(pente(t))]]; }
const maj = t => t[0].toUpperCase() + t.slice(1);
export const note = () => "Hauteur lue à l'échelle du pont Anne-de-Bretagne : ce n'est pas la profondeur. La marée se fait sentir jusqu'ici. Mesures : Hub'Eau." + (D.prod ? ` Prévision : Vigicrues, publiée ${quand(D.prod)} ; la vraie hauteur a 8 chances sur 10 d'être dans la fourchette.` : " Aucune prévision publiée en ce moment.") + (D.LO && D.q.length ? " Trait fin, sur 7 jours : marée calculée par le projet d'après le débit de la Loire à Montjean, sans le vent ni la pression ; le plus souvent à 25 cm près, parfois 65 cm." : "") + " Glissez sur la courbe pour changer d'heure.";
