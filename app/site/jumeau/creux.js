// Le mémorial de l'abolition de l'esclavage descend sous le quai : ici, le sol tiré du LiDAR s'ouvre au-dessus de sa cour,
// et l'esplanade reçoit ses plaques de verre. Repère du quai : u vers l'amont, v vers la ville, le même que cartes/jumeau/blender_ville.py.
const O = [117.8, 410], A = 19.97 * Math.PI / 180, C = Math.cos(A), S = Math.sin(A), HAUT = 7.42, BAS = 3.4;
const COUR = [71.3, 83.4, -13.4, .72], PUITS = [-21.1, -16.2, -5.3, .75], n = x => x.toFixed(5);
/** Altitude du pied dans la cour : les 25 marches, puis le platelage. null : hors de la cour. */
export function creux(x, z) {
  const e = x - O[0], y = -z - O[1], u = e * C + y * S, v = y * C - e * S; if (u < COUR[0] || u > COUR[1] || v < COUR[2] || v > COUR[3]) return null;
  return Math.max(BAS, HAUT - Math.floor((v - COUR[2]) / .27 + 1) * (HAUT - BAS) / 25, HAUT - .72 + v); }
const dans = ([a, b, c, d]) => `mq.x > ${n(a)} && mq.x < ${n(b)} && mq.y > ${n(c)} && mq.y < ${n(d)}`;
/** L'ouverture carrée de la place Aristide-Briand, au-dessus de la cour du parking souterrain : centre (x, y nord), cap du grand côté, demi-côtés. Contour d'OpenStreetMap recalé sur le LiDAR. Le sol ne s'ouvre (uPuits) qu'une fois ses murs dessinés (ajouts/places_est.js). */
export const PUITS_BRIAND = [375.9, 1286.1, -55.3, 3.62, 3.55];
const [PX, PY, PC, PL, PP] = PUITS_BRIAND, pc = Math.cos(PC * Math.PI / 180), ps = Math.sin(PC * Math.PI / 180);
/** À poser dans le nuanceur du sol, une fois sa couleur connue. Nombre et place des plaques : types, au pas vu sur les photos. */
export const NUANCE = `if (uPuits > .5) { vec2 pq = vec2(vMonde.x - ${n(PX)}, -vMonde.z - ${n(PY)}); if (abs(dot(pq, vec2(${n(pc)}, ${n(ps)}))) < ${n(PL)} && abs(dot(pq, vec2(${n(-ps)}, ${n(pc)}))) < ${n(PP)}) discard; }
{ vec2 mq = vec2(vMonde.x - ${n(O[0])}, -vMonde.z - ${n(O[1])}); mq = vec2(dot(mq, vec2(${n(C)}, ${n(S)})), dot(mq, vec2(${n(-S)}, ${n(C)})));
  if (abs(mq.x - 42.) < 108. && abs(mq.y + 4.) < 13.) {
    if (${dans([70, 84.4, COUR[2], COUR[3]])} || ${dans(PUITS)}) discard;
    float es = vMonde.y < 6.5 ? 0. : mq.x < -33. ? step(-66., mq.x) * step(-7.6, mq.y) * step(mq.y, 6.) : mq.x < 92.6 ? step(mq.y, .8) : step(mq.x, 148.) * step(-.4, mq.y) * step(mq.y, 8.);
    if (es > 0.) { vec3 gr = texture2D(uGrain, vMonde.xz * 1.9).rgb; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.046, .045, .045) * mix(1., .45 + 1.1 * gr.r, pres) * (.9 + .2 * texture2D(uGrain, vMonde.xz / 9.).g), .85);
      vec2 ce = floor(mq / 1.9), al = fract(sin(vec2(dot(ce, vec2(12.98, 78.2)), dot(ce, vec2(39.3, 11.1)))) * 43758.5), pq = mq - (ce + .22 + .56 * al) * 1.9; float an = fract(al.x * 17.3 + al.y * 5.1) * 3.1416; pq = abs(vec2(cos(an) * pq.x + sin(an) * pq.y, cos(an) * pq.y - sin(an) * pq.x));
      vec2 fl = fwidth(mq) * .7 + .002; float pl = (1. - smoothstep(.15 - fl.x, .15 + fl.x, pq.x)) * (1. - smoothstep(.05 - fl.y, .05 + fl.y, pq.y)); diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(.08, .27, .32), vec3(.30, .47, .42), al.y), pl); lisse = max(lisse, .9 * pl); } } }`;
