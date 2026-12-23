// Les formes simples dont les objets de la maquette sont faits : un tas de triangles colorés qu'on remplit pièce par pièce, des boîtes, des cylindres, des prismes, des silhouettes.
// Rien ici ne touche à la page : objets.js s'en sert, les chantiers de ajouts/ aussi, et app/scripts/ajouts/essai.mjs les essaie hors du navigateur.
import * as THREE from "three";
export {THREE};
export const fmt = (v, n = 0) => v.toLocaleString("fr-FR", {minimumFractionDigits: n, maximumFractionDigits: n});
export const VITRE = [.03, .045, .055], BRONZE = [.10, .14, .11], PIERRE = [.45, .42, .36], ACIER = [.20, .21, .21], CORTEN = [.24, .11, .06], BOIS = [.33, .22, .12];
/** Un maillage qu'on remplit pièce par pièce ; `debut` et `fin` encadrent un objet, pour retrouver sous le doigt celui qu'on touche. */
export function tas() {
  const P = [], N = [], C = [], objets = [], m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), un = new THREE.Vector3(1, 1, 1), nm = new THREE.Matrix3(); let base = new THREE.Matrix4(), cours = null;
  return {P, objets,
    debut(o, x, y, z, cap) { base = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, cap, 0)), un); cours = {o, a: P.length / 9}; },
    fin() { cours.b = P.length / 9; objets.push(cours); },
    /** Une forme de three.js, posée dans le repère de l'objet : x vers l'avant, y vers le haut, z vers la droite. */
    pose(g0, c, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) { const g = g0.index ? g0.toNonIndexed() : g0; m.compose(new THREE.Vector3(x, y, z), q.setFromEuler(e.set(rx, ry, rz)), un).premultiply(base); nm.getNormalMatrix(m); const p = g.attributes.position, n = g.attributes.normal, v = new THREE.Vector3();
      for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m); P.push(v.x, v.y, v.z); v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize(); N.push(v.x, v.y, v.z); C.push(c[0], c[1], c[2]); } g0.dispose(); },
    maille(mat) { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute("normal", new THREE.BufferAttribute(new Float32Array(N), 3)); g.setAttribute("color", new THREE.BufferAttribute(new Float32Array(C), 3)); g.computeBoundingSphere(); g.computeBoundingBox(); const o = new THREE.Mesh(g, mat); o.castShadow = o.receiveShadow = true; o.userData.objets = objets; return o; }};
}
export const B = (a, b, c) => new THREE.BoxGeometry(a, b, c), Y = (r, h, n = 8, r2 = r) => new THREE.CylinderGeometry(r2, r, h, n), S = (r, n = 8) => new THREE.SphereGeometry(r, n, Math.max(4, n - 2));
/** Un prisme droit : contour [[x, z]…] (x vers l'avant, z vers la droite), de y0 à y1. */
export function prisme(l, y0, y1) { const f = new THREE.Shape(l.map(([x, z]) => new THREE.Vector2(x, -z))), g = new THREE.ExtrudeGeometry(f, {depth: y1 - y0, bevelEnabled: false}); g.rotateX(-Math.PI / 2); g.translate(0, y0, 0); return g; }
export const lin = v => { const c = v / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4; }, ton = (r, g, b, k = 1) => [lin(r) * k, lin(g) * k, lin(b) * k];
export const GRANIT = [.34, .34, .35], MARBRE = [.76, .75, .70], EAU = [.05, .11, .13], NOIR = [.06, .06, .06];
/** Une silhouette debout de hauteur h, les pieds en (x, y, z), penchée de `p` vers l'avant. */
export function debout(T, c, x, y, z, h, p = 0) { T.pose(Y(h * .1, h * .5, 6, h * .08), c, x, y + h * .25, z); T.pose(Y(h * .12, h * .32, 8, h * .1), c, x + p * h * .3, y + h * .66, z, 0, 0, -p); T.pose(S(h * .07, 8), c, x + p * h * .55, y + h * .9, z); }
/** Une figure assise, tournée vers l'angle a. */
export function assise(T, c, x, y, z, h, a) { T.pose(B(h * .5, h * .3, h * .42), c, x, y + h * .15, z, 0, a); T.pose(Y(h * .16, h * .42, 8, h * .13), c, x, y + h * .5, z); T.pose(S(h * .11, 8), c, x, y + h * .8, z); }
/** Un socle de pierre mouluré, large de w et haut de s. */
export const socle = (T, w, s, c = PIERRE, x = 0, z = 0) => { T.pose(B(w * 1.35, s * .12, w * 1.35), c, x, s * .06, z); T.pose(B(w, s * .76, w), c, x, s * .5, z); T.pose(B(w * 1.2, s * .12, w * 1.2), c, x, s * .94, z); };
/** Une figure en robe ou en manteau long, debout sur y0. */
export const robe = (T, c, y0, h, x = 0, z = 0) => { T.pose(Y(h * .2, h * .62, 10, h * .1), c, x, y0 + h * .31, z); T.pose(Y(h * .11, h * .22, 8, h * .13), c, x, y0 + h * .72, z); T.pose(S(h * .075, 8), c, x, y0 + h * .9, z); };
/** Un bras, une épée ou une hampe : long de l, partant de (x, y, z), incliné de a depuis la verticale vers l'avant. */
export const bras = (T, c, x, y, z, l, a, r = .05) => T.pose(Y(r, l, 5), c, x + Math.sin(a) * l / 2, y + Math.cos(a) * l / 2, z, 0, 0, -a);
