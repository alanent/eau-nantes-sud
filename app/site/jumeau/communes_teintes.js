// Les 24 communes teintées d'après une donnée : ce que « Délinquance enregistrée » et « Moustique tigre » ont en commun. Le coloriage, le recul qui montre toute la métropole, la commune sous le doigt, et le retour à la vue d'avant.
import * as THREE from "three";
import {$, clip, dansPoly} from "./outils.js";
import {U} from "./matieres.js";
import {bascule, etatCouches, panneau} from "./couches.js";
import {donnees} from "./metropole_communes.js";

export const CALME = matchMedia("(prefers-reduced-motion: reduce)").matches; const FONDU = .5, CLARTE = 1.2;      // FONDU : le passage d'une année à l'autre (s)
/** Les couleurs de la légende, telles qu'elles doivent sortir à l'écran : on remonte l'étalonnage de scene.js et la courbe ACES de three.js, pour qu'à midi comme à minuit une commune ait la teinte de sa case. */
const M1 = [[.59719, .35458, .04823], [.076, .90834, .01566], [.0284, .13383, .83777]], M2 = [[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]], par = (M, v) => M.map(l => l[0] * v[0] + l[1] * v[1] + l[2] * v[2]);
function sortie(x, e, k) { const g = e.uGain.value, c = [x[0] * g.x, x[1] * g.y, x[2] * g.z], l = .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; return par(M2, par(M1, c.map(v => .18 * (Math.max(l + (v - l) * e.uSat.value, 0) / .18) ** e.uCon.value * k / .6)).map(v => (v * (v + .0245786) - .000090537) / (v * (.983729 * v + .432951) + .238081))).map(v => clip(v, 1e-4, 1)); }
function avant(but, e, k) { let x = [...but]; for (let i = 0; i < 60; i++) { const s = sortie(x, e, k); x = x.map((v, j) => clip(v * (but[j] / s[j]) ** .7, 1e-5, 20)); } return x; }

/** Les contours fermés de chaque commune, bout à bout depuis les limites partagées de communes.json : [[contour, trous…]…], en mètres de la scène (x, z). */
function contours(d) {
  const L = d.arcs.map(([a, b, q]) => { const p = []; let x = 0, y = 0; for (let i = 0; i < q.length; i += 3) { x += q[i]; y += q[i + 1]; p.push([x, -y]); } return {a, b, p}; }), cle = p => p[0] + "," + p[1];
  return d.communes.map((_, i) => { const reste = L.filter(l => l.a === i || l.b === i).map(l => l.p), R = []; while (reste.length) { let r = [...reste.pop()]; for (let k; cle(r[0]) !== cle(r.at(-1)) && (k = reste.findIndex(p => cle(p[0]) === cle(r.at(-1)) || cle(p.at(-1)) === cle(r.at(-1)))) >= 0;) { const p = reste.splice(k, 1)[0]; r = r.concat((cle(p[0]) === cle(r.at(-1)) ? p : [...p].reverse()).slice(1)); } r.pop(); if (r.length > 2) R.push(r); }
    const pere = r => R.find(q => q !== r && dansPoly(r[0][0] + .01, r[0][1] + .01, q)); return R.filter(r => !pere(r)).map(r => [r, ...R.filter(q => pere(q) === r)]); }); }

/** Les outils viennent de scene.js. nom : celui du module branché ; A : le panneau de la couche ; teintes : toutes les couleurs possibles ; teinteDe(commune) → l'une d'elles ; montre(code) : la commune touchée ; choisie() : vrai si sa fiche est ouverte ; avance() → vrai si la lecture tourne. */
export function carteCommunes({etat, demande, V, LIM, dmax, auCiel, auSol, sous, enMesure}, {nom, A, teintes, teinteDe, montre, choisie, avance}) {
  const {R, cam} = etat; let C = null, P = null, sud = LIM[3], ouvert = false, G = null, rt = null, scene = null, mat = null, cadre = null, fondu = 1, tenue = null, retour = null, garde = null, vue = null, serre = false, caches = []; const oeil = new THREE.Camera(), de = new Float32Array(72), vers = new Float32Array(72);

  // ---------------------------------------------------------------- les teintes : les 24 communes dessinées dans une image, que la ville lit comme les autres couches
  function prepare() {
    const T = [], K = []; let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (const L of P) for (const [r] of L) for (const [x, z] of r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); } cadre = {x0: x0 - 200, z0: z0 - 200, l: x1 - x0 + 400, h: z1 - z0 + 400};
    P.forEach((L, i) => { for (const [r, ...t] of L) { const v = [r, ...t].map(q => q.map(p => new THREE.Vector2(...p))), tout = v.flat(); for (const f of THREE.ShapeUtils.triangulateShape(v[0], v.slice(1))) for (const k of f) { T.push((tout[k].x - cadre.x0) / cadre.l * 2 - 1, (tout[k].y - cadre.z0) / cadre.h * 2 - 1, 0); K.push(i); } } });
    G = new THREE.BufferGeometry(); G.setAttribute("position", new THREE.Float32BufferAttribute(T, 3)); G.setAttribute("rang", new THREE.Float32BufferAttribute(K, 1));
    mat = new THREE.ShaderMaterial({uniforms: {uC: {value: Array.from({length: 24}, () => new THREE.Color())}}, side: THREE.DoubleSide, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: "attribute float rang; uniform vec3 uC[24]; varying vec3 vC; void main() { vC = uC[int(rang + .5)]; gl_Position = vec4(position, 1.); }", fragmentShader: "varying vec3 vC; void main() { gl_FragColor = vec4(vC, 1.); }"});
    const o = new THREE.Mesh(G, mat); o.frustumCulled = false; scene = new THREE.Scene(); scene.add(o); const l = etat.rendu.econome || Math.min(innerWidth, innerHeight) < 600 ? 2048 : 4096;
    rt = new THREE.WebGLRenderTarget(l, Math.round(l * cadre.h / cadre.l), {depthBuffer: false, type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, anisotropy: 4}); }
  function dessine() { const u = fondu * fondu * (3 - 2 * fondu), L = mat.uniforms.uC.value; for (let i = 0; i < C.length; i++) L[i].setRGB(...[0, 1, 2].map(k => de[3 * i + k] + (vers[3 * i + k] - de[3 * i + k]) * u));
    const av = R.getRenderTarget(), fond = R.getClearColor(new THREE.Color()), al = R.getClearAlpha(), auto = R.autoClear; R.autoClear = true; R.setRenderTarget(rt); R.setClearColor(0x808080, 0); R.clear(); R.render(scene, oeil); R.setRenderTarget(av); R.setClearColor(fond, al); R.autoClear = auto; }
  const teinte = new THREE.Color(), JUSTES = new Map(); let lumiere = "";
  /** Les teintes suivent l'heure et le temps qu'il fait ; vrai si elles ont changé. */
  function etalonne() { const e = etat.etal, k = R.toneMappingExposure, l = [k, e.uSat.value, ...e.uGain.value].map(v => v.toFixed(3)).join(); if (l === lumiere) return false; lumiere = l; for (const h of teintes) { teinte.set(h); JUSTES.set(h, avant([teinte.r, teinte.g, teinte.b], e, k)); } return true; }
  /** Donne à chaque commune sa teinte du moment, en fondu depuis la précédente ; net : tout de suite. */
  function peint(net) { const u = fondu * fondu * (3 - 2 * fondu); for (let i = 0; i < 72; i++) de[i] += (vers[i] - de[i]) * u; C.forEach((c, i) => vers.set(JUSTES.get(teinteDe(c)), 3 * i)); if (net || CALME) de.set(vers); fondu = net || CALME ? 1 : 0; dessine(); demande(); }

  // ---------------------------------------------------------------- branché sur la page
  /** De très haut, le regard dépasse la portée de « sous » : le sol y est pris à plat, à 20 m d'altitude. */
  const auPlan = (px, py) => { const o = cam.position, d = new THREE.Vector3(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2, .5).unproject(cam).sub(o), t = (20 - o.y) / d.y; return t > 0 ? d.multiplyScalar(t).add(o) : null; };
  const branchee = {nom,
    /** De haut, un clic donne la commune touchée ; un nom posé par-dessus ne l'emporte que si la commune touchée montre aussi le sien : sinon les petites ne s'ouvriraient jamais. De près, le clic revient aux bâtiments et aux rues, sauf sur le nom d'une commune. « Mesurer » passe avant. */
    clic(px, py) { if (!ouvert || etat.monde || etat.simu || V.mode !== "ciel") return false; if (enMesure()) return false; const M = etat.metropole?.communes, p = V.d < 2500 ? null : sous(px, py) || auPlan(px, py), i = p ? P.findIndex(L => L.some(([r, ...t]) => dansPoly(p.x, p.z, r) && !t.some(q => dansPoly(p.x, p.z, q)))) : -1; const n = i < 0 ? M?.nomSous(px, py) : M?.nomme(C[i].code) && M.nomSous(px, py, 0) || C[i]; if (!n) return false; montre(n.code); return true; },
    anime(dt) { if (!ouvert) return false; U.uFixe.value.set(.92 - .22 * clip((9000 - V.d) / 7000, 0, 1) * (1 - clip(U.uNuit.value, 0, 1)), CLARTE); if (etalonne()) peint(true); const l = etat.metropole?.communes; if (l && l !== tenue) { tenue = l; l.tient?.(true); } if (fondu < 1) { fondu = Math.min(1, fondu + dt / FONDU); dessine(); }
      return avance() || fondu < 1; }};

  // ---------------------------------------------------------------- ouvrir, fermer
  /** Vrai si le visiteur a quitté la vue que la couche avait choisie. */
  const bouge = () => !vue || V.mode !== "ciel" || Math.hypot(V.x - vue.x, V.z - vue.z) >= 1 || Math.abs(V.d - vue.d) >= 1 || Math.abs(Math.sin((V.yaw - vue.yaw) / 2)) > .01 || Math.abs(V.pitch - vue.pitch) > .01;
  /** Ouvre la couche : retient d'où l'on vient (ou d'où l'on venait avant « Et si… ? »), puis recule. */
  function recule() { retour = garde || {...V}; garde = null; cadrage(); }
  /** Montre les 24 communes dans la place que laissent le panneau et, sur un écran assez large, la fiche d'une commune. */
  function cadrage() {
    const tel = innerWidth <= 760, a = A.getBoundingClientRect(), g = tel ? 8 : a.right + 16, f = !tel && choisie() ? $("fiche").getBoundingClientRect().left - 16 : 0; serre = f - g > 300;
    const d = tel ? innerWidth - 8 : serre ? f : innerWidth - 84, h = tel ? 104 : Math.max(74, $("actives").getBoundingClientRect().bottom + 10), b = tel ? a.top - 10 : innerHeight - ($("barre").offsetHeight + 34), pitch = 1.3, s = Math.max(cadre.l / (d - g), cadre.h * Math.sin(pitch) / Math.max(b - h, 120)), rap = 2 * Math.tan(cam.fov * Math.PI / 360) / innerHeight, D_ = Math.min(s / rap, Math.max(dmax(), 9e4)), e = D_ * rap;
    const o = {x: cadre.x0 + cadre.l / 2 - ((g + d) / 2 - innerWidth / 2) * e, z: cadre.z0 + cadre.h / 2 - ((h + b) / 2 - innerHeight / 2) * e / Math.sin(pitch), d: D_, yaw: 0, pitch}; LIM[4] = D_; auCiel(o); vue = o; }
  return {
    get ouvert() { return ouvert; }, get cadree() { return !!vue; }, peint, recule,
    /** Lit les communes et leurs contours ; rend la liste des communes. */
    pret: () => donnees().then(c => { C = c.communes; P = contours(c); return C; }),
    /** Avant de régler l'année : l'image est prête, ses couleurs aussi. */
    prepare() { LIM[3] = 2e4; if (!rt) prepare(); etalonne(); },      // au téléphone, le panneau tient le bas de l'écran : on vise plus au sud pour que les communes restent au-dessus
    /** Pose les teintes sur la ville et montre le panneau ; recul : vrai pour prendre la vue d'ensemble. */
    ouvre(recul) {
      const nouveau = !ouvert; ouvert = true; U.uCarte.value = rt.texture; U.uCadre.value.set(cadre.x0, cadre.z0, cadre.l, cadre.h); U.uMode.value = 4;      // mode 4 : hors des 24 communes, le paysage garde ses couleurs
      if (nouveau) { etat.ajouts.unshift(branchee); for (const id of ["transport", "points"]) if (etatCouches.ajout[id]?.visible) { caches.push([id, etatCouches.parClic.delete(id)]); bascule(id, false, false); } }      // les lignes et les points brouilleraient les teintes : ils reviennent à la fermeture
      $("fiche").hidden = true; panneau(false); A.hidden = false; A.scrollTop = 0; if (recul) recule(); demande(); },
    /** Recadre, sauf si le visiteur a pris la main. */
    recadre() { if (!bouge()) cadrage(); },
    /** La fiche d'une commune est partie : la carte reprend la place libérée. */
    libere() { if (ouvert && serre && $("fiche").hidden && !bouge()) cadrage(); },
    /** Ferme la couche ; range() remet le panneau et la fiche en ordre. Vrai si elle était ouverte. */
    ferme(autre, range) {
      const si = document.body.classList.contains("simule"); if (!ouvert) { if (autre && !si) garde = null; return false; } const v = retour, reste = bouge(); garde = si ? reste ? {...V} : v : null; ouvert = serre = false; LIM[3] = sud; LIM[4] = 0; const f = A.contains(document.activeElement); A.hidden = true; range(); if (f) $("vue").focus({preventScroll: true}); tenue?.tient?.(false); tenue = null; const k = etat.ajouts.indexOf(branchee); if (k >= 0) etat.ajouts.splice(k, 1);
      for (const [id, clic] of caches) if (!etatCouches.parClic.has(id)) { bascule(id, true, false); if (clic) etatCouches.parClic.add(id); } caches = []; U.uFixe.value.set(0, 0); rt.dispose(); G.dispose(); mat.dispose(); rt = null; fondu = 1;
      if (v && !reste && !etat.simu && !si) { if (v.mode === "sol") auSol(v.px, v.pz, v.ry, v.rp); else { const {x, z, d, yaw, pitch} = v; auCiel({x, z, d, yaw, pitch}); } } else if (V.d > dmax()) V.d = dmax(); retour = vue = null; demande(); return true; },      // la vue d'avant revient, sauf si le visiteur a bougé entre-temps
    /** La page s'ouvre sur un lien vers cette couche : les lignes et les points de l'ouverture attendent sa fermeture. */
    garde(id) { if (!ouvert || id === "trafic") return false; caches.push([id, false]); return true; }}; }
