// Les aperçus de la galerie des intérieurs, pris dans la maquette, dans un Chrome sans fenêtre. Rien n'est envoyé ailleurs.
//
//   node cartes/jumeau/apercus.mjs entrees <cles.json> <dossier> [adresse] --large=960 --haut=640    trois vues depuis l'entrée : <cle>_0, _1, _2
//   node cartes/jumeau/apercus.mjs salles  <cles.json> <dossier> [adresse] --large=960 --haut=640    deux vues de la plus grande pièce : <cle>_3, _4
//
// cles.json : la liste des clés de interieurs/liste.js. Un passage dure environ une minute et traite une vingtaine de lieux (six pour « salles ») ; relancer reprend où l'on en était.
// On choisit ensuite une vue par lieu, réduite à 480 × 320 en WebP dans app/site/jumeau/interieurs/apercus/<cle>.webp.
import {spawn} from "node:child_process"; import {mkdirSync, readFileSync, writeFileSync, mkdtempSync, rmSync} from "node:fs"; import {tmpdir} from "node:os"; import {join} from "node:path"; import {existsSync, renameSync} from "node:fs";

const opt = Object.fromEntries(process.argv.slice(2).filter(a => a.startsWith("--")).map(a => a.slice(2).split("="))), [quoi, fic, dossier, adresse = "http://localhost:8766/jumeau/"] = process.argv.slice(2).filter(a => !a.startsWith("--"));
const L = +(opt.large || 1920), H = +(opt.haut || 1080), Q = +(opt.qualite || 92), IPS = 25, plans = JSON.parse(readFileSync(fic)).filter(p => !opt.plan || opt.plan.split(",").includes(p.nom)); mkdirSync(dossier, {recursive: true});
const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", w = ms => new Promise(r => setTimeout(r, ms));
const profil = mkdtempSync(join(tmpdir(), "film-")); process.on("exit", () => { try { rmSync(profil, {recursive: true, force: true, maxRetries: 5, retryDelay: 200}); } catch {} });      // le profil jetable pèse 200 Mo
const chrome = spawn(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profil}`, `--window-size=${L},${H}`, "--hide-scrollbars", "--mute-audio", "--no-first-run", "--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist", "about:blank"], {stdio: ["ignore", "ignore", "pipe"]});
setTimeout(() => { console.log("trop long, arrêt"); chrome.kill("SIGKILL"); process.exit(2); }, 85000);
const ws = await new Promise((ok, non) => { let t = ""; chrome.stderr.on("data", b => { t += b; const m = t.match(/ws:\/\/\S+/); if (m) ok(m[0]); }); chrome.on("exit", () => non(new Error("Chrome s'est arrêté : " + t.slice(-300)))); });
const port = new URL(ws).port, page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(p => p.type === "page"), so = new WebSocket(page.webSocketDebuggerUrl); await new Promise(r => so.onopen = r);
let n = 0; const att = new Map(); so.onmessage = e => { const m = JSON.parse(e.data); if (m.method === "Runtime.exceptionThrown") console.log("  page :", m.params.exceptionDetails.exception?.description?.slice(0, 200)); const f = att.get(m.id); if (f) { att.delete(m.id); m.error ? f[1](new Error(m.error.message)) : f[0](m.result); } };
const cdp = (method, params = {}) => new Promise((a, b) => { att.set(++n, [a, b]); so.send(JSON.stringify({id: n, method, params})); });
const dans = async (f, ...a) => { const r = await cdp("Runtime.evaluate", {expression: `(${f})(...${JSON.stringify(a)})`, awaitPromise: true, returnByValue: true}); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
const photo = async f => writeFileSync(f, Buffer.from((await cdp("Page.captureScreenshot", {format: "jpeg", quality: Q})).data, "base64"));
await cdp("Page.enable"); await cdp("Runtime.enable"); await cdp("Emulation.setDeviceMetricsOverride", {width: L, height: H, deviceScaleFactor: 1, mobile: false});
// L'horloge : vraie pendant les chargements, tenue par le script pendant le film.
await cdp("Page.addScriptToEvaluateOnNewDocument", {source: `(() => { const vn = performance.now.bind(performance), vd = Date.now.bind(Date), vr = requestAnimationFrame.bind(window); let t = null, d0 = 0, t0 = 0, recul = 0, file = []; const F = window.__film = {
  fige() { t0 = t = performance.now(); d0 = Date.now(); }, libre() { if (t == null) return; recul += t - (vn() - recul) ; recul = vn() - t; t = null; const l = file; file = []; for (const f of l) requestAnimationFrame(f); }, pas(ms) { t += ms; const l = file; file = []; for (const f of l) f(t); }};
  performance.now = () => t ?? vn() - recul; Date.now = () => t == null ? vd() : d0 + t - t0; window.requestAnimationFrame = f => t == null ? vr(() => t == null ? f(performance.now()) : file.push(f)) : file.push(f);
  try { localStorage.setItem("jumeau-rendu", "detaille"); localStorage.setItem("jumeau-transport", "non"); localStorage.setItem("jumeau-points", "non"); } catch {} })()`});
await cdp("Page.navigate", {url: adresse}); const t0 = Date.now();
await dans(async () => { const w = ms => new Promise(r => setTimeout(r, ms)); while (!document.getElementById("temps")?.options?.length) await w(200); const v = new URL(performance.getEntriesByType("resource").find(r => /scene\.js/.test(r.name)).name).search, S = window.S = await import("/jumeau/scene.js" + v); while (!S.etat.sc.getObjectByName("ajout_cimetieres")) await w(300); await w(3000);
  const s = document.createElement("style"); s.textContent = `body.nu :is(#titre,#recherche,#actives,#zoom,#btNouvelles,#fiche,#couches,#nouvelles,#barre,#marche,#etiquettes,#entrer,#dedans,#btRadio,#radio,#btGalerie,#galerie,#invite,#cle,#suivi){display:none!important} #aide,#revenir{display:none!important}
  #carton{position:fixed;left:5vw;bottom:7vh;z-index:99;color:#fff;font-family:inherit;text-shadow:0 2px 18px rgba(5,15,25,.75),0 1px 3px rgba(5,15,25,.6);opacity:0;pointer-events:none;max-width:70vw;padding:2vh 2.6vh;border-radius:1.6vh;background:rgba(12,24,34,.62)} #carton b{display:block;font-size:4.6vh;line-height:1.15;font-weight:600} #carton span{display:block;font-size:2.6vh;line-height:1.35;margin-top:.8vh;font-weight:500}
  #carton.plein{left:0;right:0;top:0;bottom:0;max-width:none;padding:0;border-radius:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;background:radial-gradient(ellipse at center,rgba(10,22,32,.62),rgba(10,22,32,.12) 72%)} #carton.plein b{font-size:9vh} #carton.plein span{font-size:3.4vh}`; document.head.append(s); const c = document.createElement("div"); c.id = "carton"; c.append(document.createElement("b"), document.createElement("span")); document.body.append(c);
  window.crue = u => { const k = document.getElementById("crK"); if (!k) return; const v = Math.round(u * k.max); if (+k.value !== v || !window.crue.vu) { window.crue.vu = true; k.value = v; k.dispatchEvent(new Event("input")); } }; });
console.log("page prête en", ((Date.now() - t0) / 1000).toFixed(0), "s");
const cles = JSON.parse(readFileSync(fic)).filter(k => !existsSync(join(dossier, k + (quoi === "salles" ? "_4.jpg" : "_2.jpg"))));
await dans(() => { document.body.classList.add("nu"); window.S.choisit("soleil"); window.S.etat.fil.touche = true; window.S.force(14, null); });
try { for (const k of cles) { if (Date.now() - t0 > (quoi === "salles" ? 52000 : 62000)) break; const t = Date.now();
  try { const p = await dans(async k => { const w = ms => new Promise(r => setTimeout(r, ms)), I = await import("/jumeau/interieurs.js" + new URL(performance.getEntriesByType("resource").find(r => /interieurs\.js/.test(r.name)).name).search);
      await I.visite(k); for (let i = 0; i < 20 && !window.S.etat.monde; i++) await w(200); if (!window.S.etat.monde) return null; let c = 0, d = -1; for (let i = 0; i < 20 && c < 3; i++) { await w(250); const q = performance.getEntriesByType("resource").length; c = q === d ? c + 1 : 0; d = q; window.S.demande(); } const m = window.S.etat.cam, e = m.matrixWorld.elements, l = Math.hypot(e[8], e[10]); return [m.position.x, m.position.z, Math.atan2(-e[8] / l, e[10] / l)]; }, k);
    if (!p) { console.log(k, "PAS ENTRÉ"); continue; }
    if (quoi === "salles") {
    const vs = await dans(async () => { const S = window.S, T = await import("three"), W = S.etat.monde, F = W.F, r = F.M.parcourt(...(q => [q[0], q[2], q[1]])(F.depart()), .5, 30000), L = [...(r.vus || r.points || r)].map(q => q.length === 2 && Array.isArray(q[1]) ? q[1] : q).filter(q => Array.isArray(q) && q.length >= 3); if (!L.length) return "aucun point";
      const g = new T.Raycaster(), N = 24, res = [], t0 = performance.now(); let h = 7; const al = () => (h = h * 16807 % 2147483647) / 2147483647; const ms = []; W.scene.traverse(o => o.isMesh && o.visible && o.material.colorWrite !== false && ms.push(o));
      for (let k = 0; k < 40 && performance.now() - t0 < 5000; k++) { const p = L[Math.floor(al() * L.length)], [X, Z] = F.P.monde(p[0], p[2]), o = new T.Vector3(X, p[1] + F.P.base + 1.72, Z), D = []; for (let i = 0; i < N; i++) { const a = i / N * 2 * Math.PI; let d = 0; for (const e of [-.12, .16]) { g.set(o, new T.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e))); const m = g.intersectObjects(ms, false)[0]; d += m ? Math.min(m.distance, 45) : 6; } D.push(d / 2); } for (let i = 0; i < N; i += 1) { let s = 0, pres = 0; for (let j = -3; j <= 3; j++) { const d = D[(i + j + N) % N]; s += Math.sqrt(d); if (d < 2.2) pres++; } res.push({s: s - pres * 2.5, X, Z, y: p[1] + F.P.base, a: i / N * 2 * Math.PI}); } }
      res.sort((a, b) => b.s - a.s); const un = res[0], deux = res.find(q => Math.hypot(q.X - un.X, q.Z - un.Z) > 4 || Math.abs(Math.sin((q.a - un.a) / 2)) > .8) || res[1]; return [un, deux, L.length, Math.round(performance.now() - t0)]; });
    if (typeof vs === "string") { console.log(k, vs); continue; }
    for (const n of [0, 1]) { await dans(async q => { window.S.auSol(q.X, q.Z, q.a, .02, q.y + .05); for (let i = 0; i < 6; i++) { window.S.demande(); await new Promise(r => setTimeout(r, 230)); } }, vs[n]); await photo(join(dossier, `${k}_${3 + n}.jpg`)); } console.log(k, JSON.stringify(vs.slice(2)));
    } else {
    for (const [n, av, tour] of [[0, 0, 0], [1, 5, .45], [2, 5, -.45]]) { if (n) await dans(async (x, z, r) => { window.S.auSol(x, z, r, .02); for (let q = 0; q < 3; q++) { window.S.demande(); await new Promise(r => setTimeout(r, 230)); } }, p[0] + Math.sin(p[2]) * av, p[1] - Math.cos(p[2]) * av, p[2] + tour); await photo(join(dossier, `${k}_${n}.jpg`)); }
    }
    console.log(k, ((Date.now() - t) / 1000).toFixed(1)); } catch (e) { console.log(k, "ERREUR", e.message.slice(0, 120)); } }
} finally { so.close(); chrome.kill(); }
process.exit(0);
