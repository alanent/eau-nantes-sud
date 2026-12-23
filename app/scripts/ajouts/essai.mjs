// Essaie le dessin d'un chantier hors du navigateur :    node app/scripts/ajouts/essai.mjs <nom> [x y rayon]
// Charge ajouts/<nom>.js et couches/ajouts/<nom>.json, dessine, puis dit le nombre d'objets et de triangles, les défauts (nombres invalides, objets démesurés, fiche manquante).
// Avec x y rayon (repère de la page, y vers le nord), écrit aussi les triangles de ce cercle dans data/jumeau/objets/ajouts/<nom>_tri.json, pour vue.py.
import {registerHooks} from "node:module";
import {pathToFileURL} from "node:url";
import fs from "node:fs";
const J = "app/site/jumeau/", u = f => pathToFileURL(f).href;
registerHooks({resolve(s, c, n) { return s === "three" ? {url: u(J + "lib/three.module.js"), shortCircuit: true} : n(s, c); }});
const [nom, cx, cy, r] = process.argv.slice(2); if (!nom) { console.error("usage : essai.mjs <nom> [x y rayon]"); process.exit(2); }
const F = await import(u(J + "formes.js")), mod = await import(u(J + `ajouts/${nom}.js`)), d = JSON.parse(fs.readFileSync(J + `couches/ajouts/${nom}.json`, "utf8"));
const t = F.tas(), T = {...t, debut: (q, ...a) => t.debut({ajout: nom, q}, ...a)}; mod.dessine(T, d, F); const P = t.P, m = t.maille(null), C = m.geometry.attributes.color.array; let mauvais = 0; for (const v of P) if (!Number.isFinite(v)) mauvais++;
let grands = 0, sansFiche = 0, hors = 0; const tailles = [], titres = new Map(); for (const o of t.objets) { let a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]; for (let i = o.a * 9; i < o.b * 9; i += 3) for (let k = 0; k < 3; k++) { a[k] = Math.min(a[k], P[i + k]); b[k] = Math.max(b[k], P[i + k]); }
  const s = Math.max(b[0] - a[0], b[1] - a[1], b[2] - a[2]); tailles.push(s); if (s > 400) grands++; if (o.b === o.a) hors++; let f = null; try { f = mod.fiche?.(o.o.q, F); } catch (e) { f = null; } if (!f || !f.titre || !f.note) sansFiche++; else titres.set(f.titre, (titres.get(f.titre) || 0) + 1); }
tailles.sort((a, b) => a - b); const tri = P.length / 9;
console.log(`${nom} : ${t.objets.length} objets, ${tri} triangles (${(tri / Math.max(1, t.objets.length)).toFixed(0)} par objet), taille médiane ${(tailles[tailles.length >> 1] || 0).toFixed(1)} m, la plus grande ${(tailles.at(-1) || 0).toFixed(1)} m`);
console.log("fiches :", [...titres].sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, n]) => `${k} ${n}`).join(" · "));
const D = []; if (mauvais) D.push(`${mauvais} nombres invalides`); if (grands) D.push(`${grands} objets de plus de 400 m`); if (hors) D.push(`${hors} objets sans triangle`); if (sansFiche) D.push(`${sansFiche} objets sans fiche complète (titre et note)`); if (tri > 80000) D.push("plus de 80 000 triangles : trop lourd, simplifier"); if (!t.objets.length) D.push("rien n'est dessiné");
console.log(D.length ? "DÉFAUTS : " + D.join(" ; ") : "aucun défaut");
if (r) { const X = +cx, Z = -cy, R = +r, o = []; for (let i = 0; i < P.length; i += 9) { if (Math.hypot(P[i] - X, P[i + 2] - Z) > R) continue; o.push([...Array.from(P.slice(i, i + 9), v => +v.toFixed(2)), +C[i].toFixed(3), +C[i + 1].toFixed(3), +C[i + 2].toFixed(3)]); }
  fs.mkdirSync("data/jumeau/objets/ajouts", {recursive: true}); fs.writeFileSync(`data/jumeau/objets/ajouts/${nom}_tri.json`, JSON.stringify(o)); console.log(`${o.length} triangles autour de (${cx}, ${cy})`); }
process.exit(D.length ? 1 : 0);
