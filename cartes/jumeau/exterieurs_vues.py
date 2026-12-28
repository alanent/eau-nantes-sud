"""Chaque modèle d'exterieurs/ photographié depuis le point exact d'une vraie photo, les deux images côte à côte.
    Blender -b $EXT_SORTIE/<lieu>.blend --python cartes/jumeau/exterieurs_vues.py -- <lieu> <sortie.jpg> <vue> [<vue> …] </dev/null
<vue> : « 04 » (la photo 04, tournée vers le lieu), « 04:cap:hauteur:champ » (cap depuis le nord, hauteur de visée en degrés, champ horizontal en degrés), ou « libre:x:y:z:cap:hauteur:champ » (sans photo ; x est, y nord, z altitude).
Photos et poses : data/jumeau/brut/exterieurs/<lieu>/<n>.jpg et poses.json (Panoramax, position au GPS à quelques mètres près : un décalage de 1 à 4 m est normal). Photo à gauche, modèle à droite.
Le sol gris est le relief de l'IGN ; les volumes beiges, les emprises voisines de la BD TOPO à leur hauteur, seulement pour se repérer."""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Euler, Matrix
A = sys.argv[sys.argv.index("--") + 1:]; lieu, sortie, vues = A[0], A[1], A[2:]; E = "data/jumeau/brut/exterieurs/"; S = json.load(open(E + "scenes.json"))[lieu]; W, H = 760, 500
sc = bpy.context.scene


def maille(nom, v, f, c): m = bpy.data.meshes.new(nom); m.from_pydata(v, [], f); o = bpy.data.objects.new(nom, m); sc.collection.objects.link(o); t = bpy.data.materials.new(nom); t.use_nodes = True; b = next(n for n in t.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 1.; m.materials.append(t); return o


z = np.array(S["sol"]["z"]); h, l = z.shape; x0, y1, p = S["sol"]["x0"], S["sol"]["y1"], S["sol"]["pas"]; maille("sol", [(x0 + p * i, y1 - p * j, float(z[j, i])) for j in range(h) for i in range(l)], [(j * l + i, (j + 1) * l + i, (j + 1) * l + i + 1, j * l + i + 1) for j in range(h - 1) for i in range(l - 1)], (.32, .32, .3))
masque = set(json.loads(os.environ.get("MASQUE", "[]"))); v, f = [], []
for q in S["voisins"]:
    if q["id"] in masque: continue
    P = q["p"]; n = len(P); a = len(v); v += [(*c, q["z0"] - 2) for c in P] + [(*c, q["z1"]) for c in P]; f += [(a + i, a + (i + 1) % n, a + n + (i + 1) % n, a + n + i) for i in range(n)] + [tuple(a + n + i for i in range(n))]
if v: maille("voisins", v, f, (.62, .56, .46))
s = bpy.data.lights.new("soleil", "SUN"); s.energy = 3.2; s.angle = .02; o = bpy.data.objects.new("soleil", s); o.rotation_euler = Euler((math.radians(48), 0, math.radians(float(os.environ.get("SOLEIL", "150")) - 180 + 360))); sc.collection.objects.link(o)      # SOLEIL : cap d'où vient la lumière
w = bpy.data.worlds.new("ciel"); sc.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.55, .7, .9, 1); b.inputs[1].default_value = .75
sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"; sc.render.threads_mode = "FIXED"; sc.render.threads = 3
cam = bpy.data.cameras.new("c"); C = bpy.data.objects.new("c", cam); sc.collection.objects.link(C); sc.camera = C; cam.clip_end = 3000; cam.sensor_fit = "HORIZONTAL"; tm = sortie + ".vue.png"


def lit(f): im = bpy.data.images.load(os.path.abspath(f)); im.colorspace_settings.name = "Non-Color"; l_, h_ = im.size; a = np.empty(l_ * h_ * 4, "f4"); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h_, l_, 4)[::-1, :, :3]


def rayons(cap, haut, champ):                                       # directions du monde (est, nord, haut) de chaque point de l'image
    t = math.tan(math.radians(champ / 2)); X, Y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); d = np.stack([X * t, np.ones_like(X), Y * t * H / W], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True); a, b = math.radians(haut), math.radians(cap)
    y, z_ = d[..., 1] * math.cos(a) - d[..., 2] * math.sin(a), d[..., 1] * math.sin(a) + d[..., 2] * math.cos(a); return np.stack([d[..., 0] * math.cos(b) + y * math.sin(b), -d[..., 0] * math.sin(b) + y * math.cos(b), z_], -1)


def coupe(n, q, cap, haut, champ):                                  # la vraie photo, redressée dans la même direction
    im = lit(f"{E}{lieu}/{n}.jpg"); h_, l_ = im.shape[:2]; d = rayons(cap, haut, champ); az = math.radians(q["az"]); x = d[..., 0] * math.cos(az) - d[..., 1] * math.sin(az); y = d[..., 0] * math.sin(az) + d[..., 1] * math.cos(az); z_ = d[..., 2]
    r, t = math.radians(q.get("roulis") or 0), math.radians(q.get("tangage") or 0); y, z_ = y * math.cos(t) + z_ * math.sin(t), -y * math.sin(t) + z_ * math.cos(t); x, z_ = x * math.cos(r) - z_ * math.sin(r), x * math.sin(r) + z_ * math.cos(r)
    if q["pano"]: u, v_ = (np.arctan2(x, y) / (2 * math.pi) + .5) % 1 * l_, (.5 - np.arcsin(np.clip(z_, -1, 1)) / math.pi) * h_
    else: k = l_ / 2 / math.tan(math.radians((q["fov"] or 68) / 2)); y = np.where(y > .05, y, np.nan); u, v_ = np.nan_to_num(l_ / 2 + k * x / y, nan=-1), np.nan_to_num(h_ / 2 - k * z_ / y, nan=-1)
    ok = (u >= 0) & (u < l_) & (v_ >= 0) & (v_ < h_); return np.where(ok[..., None], im[np.clip(v_.astype(int), 0, h_ - 1), np.clip(u.astype(int), 0, l_ - 1)], 0)


L = []
for q in vues:
    t = q.split(":")
    if t[0] == "libre": x, y, z_, cap, haut, champ = map(float, t[1:]); ph = np.zeros((H, W, 3))
    else: k = S["poses"][t[0]]; x, y, z_ = k["x"], k["y"], k["z"]; cap, haut, champ = map(float, t[1:]) if len(t) == 4 else (math.degrees(math.atan2(S["centre"][0] - x, S["centre"][1] - y)) % 360, 6., 80.); ph = coupe(t[0], k, cap, haut, champ)
    C.matrix_world = Matrix.Translation((x, y, z_)) @ Euler((math.radians(90 + haut), 0, -math.radians(cap))).to_matrix().to_4x4(); cam.angle = math.radians(champ); sc.render.filepath = os.path.abspath(tm); bpy.ops.render.render(write_still=True); L.append(np.concatenate([ph, np.ones((H, 6, 3)), lit(tm)], 1)); L.append(np.ones((6, 2 * W + 6, 3))); print(q, "cap", round(cap), "œil", round(x, 1), round(y, 1), round(z_, 1), flush=True)
a = np.concatenate(L[:-1])[::-1]; im = bpy.data.images.new("s", a.shape[1], a.shape[0]); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2])]).astype("f4").ravel()); im.filepath_raw = os.path.abspath(sortie); im.file_format = "JPEG"; im.save(); os.remove(tm)
