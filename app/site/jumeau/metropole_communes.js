// Les 24 communes de Nantes Métropole : un trait fin posé sur le relief, un nom à la mairie, une fiche au clic, et la liste « Aller à… ».
// Rien ne s'affiche sur le centre en vue basse. Les données (couches/communes.json) viennent de app/scripts/jumeau_communes.py.
import * as THREE from "three";
import {$, clip, el, fmt, json} from "./outils.js";
import {VILLE} from "./carres.js";

const VER = new URL(import.meta.url).search, CALME = matchMedia("(prefers-reduced-motion: reduce)").matches, COUCHE = 5;      // COUCHE : la couche three.js du trait, que le reflet de la Loire ne dessine pas
const HAUT = [3400, 4300], DEHORS = [450, 800];      // à partir de quelle distance de vue le trait paraît, puis est entier : au-dessus de Nantes et des carrés détaillés, puis ailleurs
let attente = null, vers = null;
/** Les communes : {pop, communes, arcs}, lues une seule fois ; après un échec, la tentative suivante recommence. */
export const donnees = () => attente ||= json("couches/communes.json" + VER).catch(e => { attente = null; throw e; });
/** Pour la recherche : se rend à la mairie d'une commune et ouvre sa fiche. Rend faux si les communes ne sont pas branchées sur la page. */
export const allerA = code => vers ? vers(code) : false;

/** Le trait : un ruban de largeur constante à l'écran, blanc, bordé de sombre pour rester lisible sur l'eau comme sur les champs. */
function trait(arcs) {
  let n = 0; for (const a of arcs) n += a.length / 3 - 1; const P = new Float32Array(12 * n), A = new Float32Array(12 * n), C = new Int8Array(8 * n), I = new Uint32Array(6 * n); let k = 0;
  for (const a of arcs) for (let i = 0; i + 5 < a.length; i += 3, k++) { for (let j = 0; j < 4; j++) { const f = j > 1, o = 12 * k + 3 * j; for (let q = 0; q < 3; q++) { P[o + q] = a[i + (f ? 3 : 0) + q]; A[o + q] = a[i + (f ? 0 : 3) + q]; } C[8 * k + 2 * j] = j % 2 ? 1 : -1; C[8 * k + 2 * j + 1] = f ? -1 : 1; } I.set([0, 1, 2, 2, 1, 3].map(q => q + 4 * k), 6 * k); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(P, 3)); g.setAttribute("autre", new THREE.BufferAttribute(A, 3)); g.setAttribute("cote", new THREE.BufferAttribute(C, 2)); g.setIndex(new THREE.BufferAttribute(I, 1));
  const m = new THREE.ShaderMaterial({transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: {uTaille: {value: new THREE.Vector2()}, uPres: {value: 1}, uHaut: {value: 5}, uVoit: {value: 0}, uClair: {value: 1}, uBrume: {value: 0}, uDemi: {value: 2.2}},
    vertexShader: `uniform vec2 uTaille; uniform float uPres, uHaut, uDemi; attribute vec3 autre; attribute vec2 cote; varying float vC, vD;
void main() { vec3 h = vec3(0., uHaut, 0.); vec4 a = viewMatrix * vec4(position + h, 1.), b = viewMatrix * vec4(autre + h, 1.); vC = cote.x * uDemi; vD = -a.z;
  if (a.z > -uPres && b.z > -uPres) { gl_Position = vec4(2., 2., 2., 1.); return; }
  if (a.z > -uPres) a = mix(a, b, (a.z + uPres) / (a.z - b.z)); else if (b.z > -uPres) b = mix(b, a, (b.z + uPres) / (b.z - a.z));      // un bout derrière la caméra : coupé au plus près
  vec4 p = projectionMatrix * a, q = projectionMatrix * b; vec2 d = (q.xy / q.w - p.xy / p.w) * uTaille; float l = length(d); d = l > 1e-3 ? d / l * cote.y : vec2(1., 0.);
  p.xy += (vec2(-d.y, d.x) * cote.x * uDemi - d * cote.y * .4) * 2. / uTaille * p.w; gl_Position = p; }`,
    fragmentShader: `uniform float uVoit, uClair, uBrume, uDemi; varying float vC, vD;
void main() { float e = abs(vC), c = 1. - smoothstep(.45, 1.1, e), b = 1. - smoothstep(.9, uDemi, e), loin = exp(-uBrume * uBrume * vD * vD); gl_FragColor = vec4(mix(vec3(.02, .035, .045), vec3(uClair), c), max(c * .92, b * .42) * uVoit * mix(.05, 1., loin)); }`});
  const o = new THREE.Mesh(g, m); o.name = "communes"; o.frustumCulled = false; o.matrixAutoUpdate = false; o.renderOrder = 15; o.layers.set(COUCHE); o.visible = false; return o; }

/** Branche les communes sur la page. auCiel({x, z, d, yaw, pitch}) déplace la vue ; fiche et lignes viennent de scene.js (facultatifs : sinon une fiche simple). À ajouter à etat.ajouts. */
export function communes({etat, demande, auCiel, fiche = simple, lignes = (t, v) => v ? [el("dt", {}, t), el("dd", {}, v)] : []}) {
  const {cam, sc, R} = etat, cv = $("vue"), boite = el("div", {id: "communes", "aria-hidden": "true"}), derP = new THREE.Vector3(1e9, 0, 0), derQ = new THREE.Quaternion(), av = new THREE.Vector3(), pe = new THREE.Vector3(), sous = $("titre")?.querySelector("p"), accueil = sous?.textContent;
  let D = null, L = [], ruban = null, voulu = true, tenu = false, f = 0, ici = -1, refaire = true;
  $("etiquettes").after(boite); cam.layers.enable(COUCHE);
  donnees().then(d => {
    D = d; const arcs = d.arcs.map(([, , q]) => { const p = new Float32Array(q.length); let x = 0, y = 0; for (let i = 0; i < q.length; i += 3) { x += q[i]; y += q[i + 1]; p[i] = x; p[i + 1] = q[i + 2]; p[i + 2] = -y; } return p; }); d.traits = arcs; ruban = trait(arcs); sc.add(ruban);
    L = d.communes.map((c, i) => ({c, i, e: el("span", {}, c.nom), b: null})).sort((a, b) => b.c.hab - a.c.hab); boite.append(...L.map(q => q.e)); document.fonts?.ready.then(mesure); mesure();
    $("lieux").append(el("optgroup", {label: "Communes de la métropole"}, ...d.communes.map(c => el("option", {value: "commune:" + c.code}, c.nom)))); demande(); }).catch(e => console.info("communes :", e.message));
  const mesure = () => { for (const q of L) { q.l = q.e.offsetWidth; q.h = q.e.offsetHeight; } refaire = true; demande(); }; addEventListener("resize", mesure); new ResizeObserver(() => { refaire = true; demande(); }).observe($("fiche"));

  /** Le rang de la commune qui contient un point, ou -1 : chaque arc croisé fait entrer ou sortir des deux communes qu'il sépare. */
  function communeEn(x, z) { const r = new Uint8Array(D.communes.length + 1); D.traits.forEach((p, k) => { let n = 0; for (let i = 0; i + 5 < p.length; i += 3) if ((p[i + 2] > z) !== (p[i + 5] > z) && x < (p[i + 3] - p[i]) * (z - p[i + 2]) / (p[i + 5] - p[i + 2]) + p[i]) n ^= 1; if (n) { r[D.arcs[k][0]] ^= 1; if (D.arcs[k][1] >= 0) r[D.arcs[k][1]] ^= 1; } }); return r.indexOf(1); }
  const detail = (x, z) => { for (const c of VILLE.carres.values()) if (Math.abs(x - c.x) <= 250 && Math.abs(z - c.z) <= 250) return true; return false; };
  function montreFiche(c, bouton = true) { fiche(c.nom, [["Superficie", `${fmt(c.km2, 1)} km²`], ["Habitants", `${fmt(c.hab)} en ${D.pop}`], ["Densité", `${fmt(Math.round(c.hab / c.km2 / 10) * 10)} habitants au km²`], ["Bâtiments", fmt(c.bat)]].flatMap(([t, v]) => lignes(t, v)),
    `Commune de Nantes Métropole. Superficie calculée d'après les contours de l'IGN et de l'INSEE ; habitants : recensement de l'INSEE ; bâtiments comptés dans la BD TOPO de l'IGN, dont ${fmt(c.leger)} abris et autres constructions légères. Le nom est posé à la mairie, que l'INSEE place à moins de ${c.p === 1 ? 100 : 500} m près. Le trait des limites est simplifié, à 10 m près. Hors du cœur de Nantes, la maquette est plus simple.`,
    bouton ? {texte: "Aller à la mairie", fait: () => va(c)} : null); }
  function va(c) { auCiel({x: c.x, z: -c.y, d: 1100, yaw: 0, pitch: .6}); montreFiche(c, false); demande(); return true; }
  vers = code => { const c = D?.communes.find(q => q.code === code); return c ? va(c) : false; };
  $("lieux").addEventListener("change", e => { const v = e.target.value; if (!v.startsWith("commune:")) return; e.target.value = ""; cv.focus({preventScroll: true}); vers(v.slice(8)); });

  /** Les noms : la commune regardée d'abord, puis les plus peuplées ; un nom qui en toucherait un autre, ou un panneau, attend. */
  function noms() {
    const tel = innerWidth <= 760 || innerHeight <= 500, pris = [$("titre"), $("recherche"), $("btNouvelles"), $("btRadio"), $("radio"), $("nouvelles"), $("couches"), $("barre"), $("zoom"), $("fiche"), $("marche"), $("delinq"), $("air"), $("moustiques"), $("bouchon"), $("bouchonFrise"), ...$("actives").children, ...$("etiquettes").children, ...document.querySelectorAll("#airBornes b, #bouchonBornes b")].flatMap(q => { const r = q?.getBoundingClientRect(); return r?.width ? [[r.left, r.top, r.right, r.bottom]] : []; }); let n = 0;
    for (const q of [...L].sort((a, b) => (b.i === ici) - (a.i === ici))) { q.b = null; if (f > .02 && n < (tel ? 12 : 24)) { pe.set(q.c.x, q.c.z + ruban.material.uniforms.uHaut.value, -q.c.y).project(cam); if (Math.abs(pe.z) < 1) { const x = (pe.x + 1) / 2 * innerWidth, y = (1 - pe.y) / 2 * innerHeight, b = [x - q.l / 2, y - q.h, x + q.l / 2, y]; if (b[0] > 4 && b[1] > 4 && b[2] < innerWidth - 4 && b[3] < innerHeight - 4 && !pris.some(p => b[0] - 5 < p[2] && b[2] + 5 > p[0] && b[1] - 2 < p[3] && b[3] + 2 > p[1])) { q.b = b; pris.push(b); n++; } } }
      q.e.style.visibility = q.b ? "visible" : "hidden"; if (q.b) q.e.style.transform = `translate(${q.b[0].toFixed(1)}px,${q.b[1].toFixed(1)}px)`; } boite.style.opacity = f.toFixed(2); }
  const nomEn = (px, py, m) => f > .5 ? L.find(q => q.b && px > q.b[0] - m && px < q.b[2] + m && py > q.b[1] - m && py < q.b[3] + m) : null;
  let doigt = false; cv.addEventListener("pointermove", e => { const d = e.pointerType === "mouse" && !e.buttons && !!nomEn(e.clientX, e.clientY, 3); if (d !== doigt) { doigt = d; cv.style.cursor = d ? "pointer" : ""; } });
  const dit = t => { if (sous && sous.textContent !== t) sous.textContent = t; };

  return {
    get visible() { return voulu; }, montre(v) { voulu = v; refaire = true; demande(); }, communeEn: (x, z) => D ? D.communes[communeEn(x, z)] || null : null,
    /** Pour une couche par commune : le trait et les noms restent là à toute distance. */
    tient(v) { tenu = v; refaire = true; demande(); }, revoit() { refaire = true; }, nomSous: (px, py, m = matchMedia("(hover: none)").matches ? 9 : 3) => nomEn(px, py, m)?.c || null, nomme: code => f > .5 && !!L.find(q => q.c.code === code)?.b,
    clic(px, py) { const q = nomEn(px, py, matchMedia("(hover: none)").matches ? 9 : 3); if (!q) return false; montreFiche(q.c); return true; },
    anime(dt) {
      if (!D) return false; const bouge = refaire || derP.distanceTo(cam.position) > .05 || derQ.angleTo(cam.quaternion) > 2e-4; if (!bouge && this.but === f) return false; derP.copy(cam.position); derQ.copy(cam.quaternion); refaire = false;
      cam.getWorldDirection(av); let but = 0; const vol = !etat.monde && !cv.classList.contains("sol") && av.y < -.02;
      if (vol) { const d = (cam.position.y - 15) / -av.y, x = cam.position.x + av.x * d, z = cam.position.z + av.z * d; ici = communeEn(x, z); const c = D.communes[ici], coeur = c?.nom === "Nantes" || detail(x, z), [a, b] = coeur ? HAUT : DEHORS; but = tenu ? 1 : voulu ? clip((d - a) / (b - a), 0, 1) : 0;
        const u = ruban.material.uniforms; u.uHaut.value = clip(d / 110, 6, 45); u.uPres.value = cam.near; u.uTaille.value.set(innerWidth, innerHeight); u.uBrume.value = sc.fog?.density || 0; u.uClair.value = 1.15 / Math.max(R.toneMappingExposure, .3); u.uDemi.value = innerWidth <= 760 ? 1.8 : 2.2; dit(d > 15000 ? "Vous survolez Nantes Métropole et ses 24 communes" : c && !coeur ? `Vous survolez ${c.nom}, commune de Nantes Métropole` : !c && (x < -3300 || x > 5700 || z < -5650 || z > 3350) ? "Vous survolez les environs de Nantes Métropole" : accueil); } else dit(accueil);
      this.but = but; f = CALME || !vol || Math.abs(but - f) < .01 ? but : f + (but - f) * Math.min(1, dt * 6); ruban.material.uniforms.uVoit.value = f; ruban.visible = f > .01; noms(); return f !== but; }}; }

/** La fiche de la page, en plus simple, si scene.js ne prête pas la sienne. */
function simple(titre, l, note, action) { const q = $("fiche"); q.replaceChildren(el("button", {class: "fermer", type: "button", "aria-label": "Fermer", onclick: () => { q.hidden = true; }}, "×"), el("h2", {}, titre), el("dl", {}, ...l), el("p", {class: "note tout"}, note), ...(action ? [el("button", {class: "action", type: "button", onclick: action.fait}, action.texte)] : [])); q.hidden = false; }
