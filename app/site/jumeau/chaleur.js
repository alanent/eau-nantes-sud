// La carte de chaleur de la circulation, quand on regarde la ville de loin : chaque rue prend la couleur de ce qui y passe, en véhicules par heure.
// Les débits sont ceux de circulation.js : mesurés sur les axes équipés, moyens publiés sur les grandes routes, estimés ailleurs.
// Deux temps : les rues sont dessinées dans une petite image où chaque point garde le débit le plus fort (les croisements ne s'additionnent pas), puis cette image est colorée et posée sur la vue.
import * as THREE from "three";
import {clip, el} from "./outils.js";

const TEL = Math.min(innerWidth, innerHeight) < 600, BAS = 50, DEC = 1.9;      // de 50 à 4 000 véhicules par heure, les deux sens ensemble sauf sur les chaussées séparées ; échelle logarithmique
const TEINTES = ["#ffe58f", "#ffb03b", "#ef5a2a", "#a3123f"], part = q => clip(Math.log10(Math.max(q, 1) / BAS) / DEC, 0, 1);
const doux = (a, b, v) => { const t = clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

export function chaleur({etat, N, REG, sc, U, sol, debit}) {
  const cam = etat.cam, R = etat.R; let G = null, rue = null, scene = null, cible = null, voile = null, cle = null, cles = null, k = 0;
  /** Les rues qui portent assez de monde pour se voir de loin, en segments droits ; un point tous les 25 m au plus serré. */
  function rues() {
    const C = N.C, D = N.D, S = [], E = []; for (let e = 0; e < N.n; e++) { if (!C.v[e] || C.imp[e] > 4 && !C.axe[e] && !C.tmj[e]) continue; const a = D.deb[e], b = D.deb[e + 1]; let x = D.X[a], z = D.Z[a], h = haut(a);
      for (let i = a + 1; i < b; i++) { const l = Math.hypot(D.X[i] - x, D.Z[i] - z); if (i < b - 1 && l < 25) continue; if (l < .5) continue; const y = haut(i); S.push(x, h, z, D.X[i], y, D.Z[i]); E.push(e); x = D.X[i]; z = D.Z[i]; h = y; } }
    function haut(i) { return (C.z[i] ? C.z[i] / 10 : sol(D.X[i], D.Z[i])) + 1; }
    G = new THREE.InstancedBufferGeometry(); G.setAttribute("position", new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); G.setIndex([0, 1, 2, 0, 2, 3]); const B = new THREE.InstancedInterleavedBuffer(new Float32Array(S), 6); G.setAttribute("aA", new THREE.InterleavedBufferAttribute(B, 3, 0)); G.setAttribute("aB", new THREE.InterleavedBufferAttribute(B, 3, 3)); G.setAttribute("aQ", new THREE.InstancedBufferAttribute(new Float32Array(E.length), 1)); G.instanceCount = E.length;
    // Dans l'image : rouge, le débit ; vert, la force du trait, qui s'éteint vers les bords. Chaque segment est un trait aux bouts ronds, d'épaisseur fixe à l'écran ; rien ne le cache, on lit la carte à travers les bâtiments
    const m = new THREE.ShaderMaterial({uniforms: {uT: {value: new THREE.Vector2()}, uL: {value: 1}}, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, toneMapped: false,
      vertexShader: `attribute vec3 aA, aB; attribute float aQ; uniform vec2 uT; uniform float uL; varying vec2 vP; varying float vL, vR, vQ;
        void main() { vec4 a = projectionMatrix * viewMatrix * vec4(aA, 1.), b = projectionMatrix * viewMatrix * vec4(aB, 1.); vQ = aQ; vR = uL * mix(1.8, 10., pow(aQ, 1.6)); if (aQ < .03 || min(a.w, b.w) < 1.) { gl_Position = vec4(2., 2., 2., 1.); vP = vec2(0.); vL = 0.; return; }
          vec2 p = a.xy / a.w * uT * .5, q = b.xy / b.w * uT * .5, d = q - p; float l = length(d); d = l > 1e-4 ? d / l : vec2(1., 0.); vec2 n = vec2(-d.y, d.x), c = position.x < 0. ? p - d * vR : q + d * vR; c += n * position.y * vR; vL = l; vP = vec2(position.x < 0. ? -vR : l + vR, position.y * vR); gl_Position = vec4(c / uT * 2., 0., 1.); }`,
      fragmentShader: `varying vec2 vP; varying float vL, vR, vQ; void main() { float d = length(vec2(vP.x - clamp(vP.x, 0., vL), vP.y)) / vR; if (d > 1.) discard; gl_FragColor = vec4(vQ, exp(-2.2 * d * d) * (1. - d * d), 0., 1.); }`});
    rue = {e: Int32Array.from(E), q: G.attributes.aQ, m}; const o = new THREE.Mesh(G, m); o.frustumCulled = false; o.layers.enable(1); scene = new THREE.Scene(); scene.add(o);
    cible = new THREE.WebGLRenderTarget(4, 4, {depthBuffer: false, type: THREE.UnsignedByteType, format: THREE.RGBAFormat});
    const c = TEINTES.map(t => new THREE.Color(t)); voile = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({uniforms: {uI: {value: cible.texture}, uK: {value: 0}, uE: {value: 1}, uC: {value: c}, uN: U.uNuit}, transparent: true, depthTest: false, depthWrite: false,
      vertexShader: "varying vec2 vU; void main() { vU = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }",
      fragmentShader: `uniform sampler2D uI; uniform float uK, uE, uN; uniform vec3 uC[4]; varying vec2 vU; void main() { vec4 i = texture2D(uI, vU); float t = i.r; if (i.g < .02) discard; float s = t * 3.; vec3 c = s < 1. ? uC[0] : s < 2. ? mix(uC[0], uC[1], s - 1.) : mix(uC[1], uC[2], s - 2.); c = t > .8 ? mix(mix(uC[1], uC[2], .4 + (t - .8) * 3.), uC[3], smoothstep(.8, 1., t)) : c; gl_FragColor = vec4(pow(c, vec3(1.15)) * uE, uK * smoothstep(.02, .55, i.g) * mix(.45, .95, smoothstep(.0, .45, t)) * mix(1., .88, uN)); }`}));
    voile.frustumCulled = false; voile.renderOrder = 7; voile.layers.set(1); voile.name = "chaleur"; voile.onBeforeRender = r => { voile.material.uniforms.uE.value = .8 / Math.max(r.toneMappingExposure, .05); }; sc.add(voile);
    cles = el("div", {id: "chaleur", hidden: true, role: "img", "aria-label": "Échelle de la carte de chaleur : de moins de 50 à plus de 4 000 véhicules par heure"}, el("b", {}, "Véhicules par heure"), el("i", {}), el("p", {}, ...["50", "150", "450", "1 300", "4 000"].map(t => el("span", {}, t)))); document.body.append(cles);
  }
  const T = new THREE.Vector2(); return {
    get force() { return k; },
    cache() { k = 0; if (voile) { voile.visible = false; cles.hidden = true; } },
    /** À chaque image. `quand` change dès que les débits ne sont plus les mêmes. */
    anime(m, quand) {
      k = REG.chaleur && REG.voitures && N.pret && !etat.simu && etat.couches.actif?.genre !== "commune" ? doux(680, 980, cam.position.y * cam.zoom ** -1) : 0; if (k < .01) { if (voile?.visible) this.cache(); return; } if (!G) rues();
      if (cle !== quand) { cle = quand; const q = rue.q.array; let der = -1, v = 0; for (let i = 0; i < q.length; i++) { const e = rue.e[i]; if (e !== der) { der = e; v = part(debit(e)); } q[i] = v; } rue.q.needsUpdate = true; }
      R.getDrawingBufferSize(T); const f = TEL ? .5 : .6, w = Math.max(8, Math.round(T.x * f)), h = Math.max(8, Math.round(T.y * f)); if (cible.width !== w || cible.height !== h) cible.setSize(w, h); rue.m.uniforms.uT.value.set(w, h); rue.m.uniforms.uL.value = h / innerHeight * (TEL ? .8 : 1) * (.8 + .5 * doux(1500, 5000, 6500 - cam.position.y));
      const av = R.getRenderTarget(), fond = R.getClearColor(new THREE.Color()), al = R.getClearAlpha(), auto = R.autoClear; R.autoClear = true; R.setRenderTarget(cible); R.setClearColor(0, 0); R.clear(); R.render(scene, cam); R.setRenderTarget(av); R.setClearColor(fond, al); R.autoClear = auto;
      voile.visible = true; voile.material.uniforms.uK.value = k; cles.hidden = k < .3;
    }};
}
