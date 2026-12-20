"""Les Bandes d'en Haut en 3D façon « dessin », côté Blender (lancé par cartes/redon/redon_3d.py) :

    Blender -b --factory-startup --python cartes/redon/redon_3d_blender.py -- data/redon_3d/scene.json

Le relief (grille de 2 m, grossi EXAG fois) habillé de sol.png, un socle sous ses bords ; un arbre par houppier (boule ou cône, posés par les
nœuds de géométrie) ; les maisons à deux pans, les grands bâtiments en toit plat. Une caméra orthographique, vue du sud. Écrit la vue
(PNG RGBA, fond transparent) et, dans reperes.json, où tombent sur l'image les lieux à nommer (fractions de la largeur et de la hauteur,
depuis le haut à gauche). Coordonnées : x = X − XA, y = Y − YA (m), z = altitude × EXAG.
"""
import json, math, sys, time
import bpy, bmesh, numpy as np
from mathutils import Vector

S = globals().get("SCENE") or json.load(open(sys.argv[sys.argv.index("--") + 1])); VD = S["dossier"]; t0 = time.time()   # SCENE : lancé dans un Blender ouvert
D = json.load(open(f"{VD}/donnees.json")); ST = json.load(open(f"{VD}/stats.json"))
XA, YA, XB, YB = D["cadre"]; R = D["pas"]; EX, HT = D["exag"], D["haut"]; W, H = XB - XA, YB - YA
if bpy.app.background:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc = bpy.context.scene
else:                                                               # dans un Blender ouvert : une scène à elle, refaite à neuf
    NOM = "Bandes d'en Haut 3D"
    if NOM in bpy.data.scenes:
        for o in list(bpy.data.scenes[NOM].objects): bpy.data.objects.remove(o)
        bpy.data.scenes.remove(bpy.data.scenes[NOM])
    sc = bpy.data.scenes.new(NOM); bpy.context.window.scene = sc
log = lambda *a: print("  ", *a, f"· {time.time() - t0:.0f} s", flush=True)
lin = lambda c: tuple((int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)) + (1.0,)   # sRGB vers linéaire

def maille(nom, co, faces):
    me = bpy.data.meshes.new(nom); me.vertices.add(len(co)); me.vertices.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel())
    if len(faces):
        q = np.asarray(faces); me.loops.add(q.size); me.loops.foreach_set("vertex_index", np.ascontiguousarray(q, np.int32).ravel())
        me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, q.shape[1], dtype=np.int32))
    me.update(calc_edges=True); ob = bpy.data.objects.new(nom, me); sc.collection.objects.link(ob); return ob, me

def matiere(nom, couleur=None, image=None, varie=0.0, cadre=None):   # cadre : (x0, y0, largeur, hauteur) que l'image couvre, en coordonnées de la scène
    mat = bpy.data.materials.new(nom); nt = mat.node_tree if mat.node_tree else None
    if nt is None: mat.use_nodes = True; nt = mat.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); bs.inputs["Roughness"].default_value = 1.0
    for nm in ("Specular IOR Level", "Specular"):
        if nm in bs.inputs: bs.inputs[nm].default_value = 0.0
    if couleur: bs.inputs["Base Color"].default_value = lin(couleur)
    if image:                                                       # l'image posée à plat sur tout le cadre
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); x0_, y0_, w_, h_ = cadre or (0, 0, W, H)
        mp.inputs["Scale"].default_value = (1 / w_, 1 / h_, 1); mp.inputs["Location"].default_value = (-x0_ / w_, -y0_ / h_, 0)
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(image); tx.extension = "EXTEND"; tx.interpolation = "Cubic"
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    if varie:                                                       # une teinte qui varie d'un arbre à l'autre (le hasard de chaque instance)
        oi = nt.nodes.new("ShaderNodeObjectInfo"); hs = nt.nodes.new("ShaderNodeHueSaturation"); mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 1 - varie; mr.inputs["To Max"].default_value = 1 + varie
        hs.inputs["Color"].default_value = lin(couleur); nt.links.new(oi.outputs["Random"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], hs.inputs["Value"])
        nt.links.new(hs.outputs["Color"], bs.inputs["Base Color"])
    return mat

# ---------- le relief ----------
MA = int(D.get("maille", 1))                                         # le relief maillé MA fois plus large que sa grille (le grand Redon : 4 m)
z = np.load(f"{VD}/relief.npy").astype(np.float32)
if MA > 1: z = z[:z.shape[0] // MA * MA, :z.shape[1] // MA * MA].reshape(z.shape[0] // MA, MA, z.shape[1] // MA, MA).mean((1, 3))
R = R * MA; I0 = J0 = 0
if S.get("fenetre"):                                                 # pour les essais : seulement le relief, les arbres et les bâtiments de cette fenêtre (X0, Y0, X1, Y1)
    fx0, fy0, fx1, fy1 = S["fenetre"]; I0, J0 = int((YB - fy1) / R), int((fx0 - XA) / R); z = z[I0:int((YB - fy0) / R), J0:int((fx1 - XA) / R)].copy()
z *= EX; ny, nx = z.shape
x = (J0 + np.arange(nx) + 0.5) * R; y = H - (I0 + np.arange(ny) + 0.5) * R
co = np.empty((ny, nx, 3), np.float32); co[..., 0] = x[None]; co[..., 1] = y[:, None]; co[..., 2] = z
q = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); quads = np.stack([q, q + nx, q + nx + 1, q + 1], 1)
sol, me = maille("sol", co.reshape(-1, 3), quads); me.shade_smooth(); sol.data.materials.append(matiere("sol", image=f"{VD}/{S.get('texture', 'sol.png')}")); log("relief", ny * nx)
# le socle : les bords descendus jusqu'à une base commune
Zb = float(z.min()) - 40.0
bord = np.r_[np.arange(nx), np.arange(1, ny) * nx + nx - 1, (ny - 1) * nx + np.arange(nx - 2, -1, -1), np.arange(ny - 2, 0, -1) * nx]
bc = co.reshape(-1, 3)[bord]; n_ = len(bord); k_ = np.arange(n_); k1 = (k_ + 1) % n_
so, _ = maille("socle", np.r_[bc, np.c_[bc[:, :2], np.full(n_, Zb)]], np.stack([k_, k1, k1 + n_, k_ + n_], 1))
so.data.materials.append(matiere("socle", "#d8c6a2"))
zg = lambda X, Y: float(z[min(max(int((YB - Y) / R) - I0, 0), ny - 1), min(max(int((X - XA) / R) - J0, 0), nx - 1)])

# ---------- le pourtour (vues en perspective, film) : le cadre de la carte de Redon à 10 m, troué là où est le relief fin, un peu plus bas ----------
if S.get("lointain"):
    L = json.load(open(f"{VD}/lointain.json")); zl = np.load(f"{VD}/lointain_z.npy").astype(np.float32) * EX - 0.8 * EX; pl_ = L["pas"]; ly, lx = zl.shape
    ox, oy = L["cadre"][0] - XA, L["cadre"][3] - YA                    # son coin nord-ouest, dans la scène
    xs = ox + (np.arange(lx) + 0.5) * pl_; ys = oy - (np.arange(ly) + 0.5) * pl_
    cl = np.empty((ly, lx, 3), np.float32); cl[..., 0] = xs[None]; cl[..., 1] = ys[:, None]; cl[..., 2] = zl
    dedans = ((xs > pl_) & (xs < W - pl_))[None, :] & ((ys > pl_) & (ys < H - pl_))[:, None]
    k = ~(dedans[:-1, :-1] & dedans[1:, :-1] & dedans[1:, 1:] & dedans[:-1, 1:])
    q2 = (np.arange(ly - 1)[:, None] * lx + np.arange(lx - 1)[None])[k]; qq = np.stack([q2, q2 + lx, q2 + lx + 1, q2 + 1], 1)
    pris = np.zeros(ly * lx, bool); pris[qq.ravel()] = True; rang = np.cumsum(pris) - 1
    lo_, me_ = maille("pourtour", cl.reshape(-1, 3)[pris], rang[qq]); me_.shade_smooth()
    lo_.data.materials.append(matiere("pourtour", image=f"{VD}/{S.get('texture_lointain', 'lointain.png')}", cadre=(ox, oy - ly * pl_, lx * pl_, ly * pl_))); log("pourtour", int(pris.sum()))

# ---------- les arbres : des points, une boule (ou un cône) posée sur chacun par les nœuds de géométrie ----------
A = dict(np.load(f"{VD}/arbres.npz"))
if S.get("fenetre"):
    k_ = (A["x"] > fx0 - XA) & (A["x"] < fx1 - XA) & (A["y"] > fy0 - YA) & (A["y"] < fy1 - YA); A = {c_: v_[k_] for c_, v_ in A.items()}
def foret(nom, m, cone, couleur):
    r = A["r"][m] * 1.15; h = A["h"][m] * HT; zc = A["sol"][m] * EX + h - (r if not cone else h * 0.85) * 1.0
    co_ = np.c_[A["x"][m], A["y"][m], A["sol"][m] * EX + (h - r * 0.9 if not cone else 0.0)]
    ob, me_ = maille(nom, co_, [])
    at = me_.attributes.new("taille", "FLOAT_VECTOR", "POINT")
    sz = np.c_[r, r, r * 0.95] if not cone else np.c_[r * 0.8, r * 0.8, h]
    at.data.foreach_set("vector", np.ascontiguousarray(sz, np.float32).ravel())
    gn = bpy.data.node_groups.new(nom, "GeometryNodeTree")
    gn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); gn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = gn.nodes.new("NodeGroupInput"); go = gn.nodes.new("NodeGroupOutput")
    if cone:
        fo = gn.nodes.new("GeometryNodeMeshCone"); fo.inputs["Vertices"].default_value = 10; fo.inputs["Radius Top"].default_value = 0.0
        fo.inputs["Radius Bottom"].default_value = 1.0; fo.inputs["Depth"].default_value = 1.0
        tr = gn.nodes.new("GeometryNodeTransform"); tr.inputs["Translation"].default_value = (0, 0, 0.5); gn.links.new(fo.outputs["Mesh"], tr.inputs["Geometry"]); forme = tr.outputs[0]
    else:
        fo = gn.nodes.new("GeometryNodeMeshIcoSphere"); fo.inputs["Radius"].default_value = 1.0; fo.inputs["Subdivisions"].default_value = 2; forme = fo.outputs["Mesh"]
    sm = gn.nodes.new("GeometryNodeSetShadeSmooth"); gn.links.new(forme, sm.inputs["Geometry"])
    ma = gn.nodes.new("GeometryNodeSetMaterial"); ma.inputs["Material"].default_value = matiere(nom, couleur, varie=0.22); gn.links.new(sm.outputs[0], ma.inputs["Geometry"])
    io = gn.nodes.new("GeometryNodeInstanceOnPoints"); na = gn.nodes.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT_VECTOR"; na.inputs["Name"].default_value = "taille"
    gn.links.new(gi.outputs[0], io.inputs["Points"]); gn.links.new(ma.outputs[0], io.inputs["Instance"]); gn.links.new(na.outputs["Attribute"], io.inputs["Scale"])
    gn.links.new(io.outputs["Instances"], go.inputs[0])
    md = ob.modifiers.new(nom, "NODES"); md.node_group = gn; log(nom, int(m.sum()))
foret("feuillus", ~A["con"], False, "#4f8a3c"); foret("conifères", A["con"], True, "#2f5f35")

# ---------- les bâtiments ----------
bm = bmesh.new(); n_toit = 0
TOIT, MUR, TOIT_EAU, MUR_EAU, PLAT = 0, 1, 2, 3, 4
for b in D["batiments"]:
    if S.get("fenetre") and not (fx0 - XA < np.mean([p_[0] for p_ in b.get("toit", b.get("c"))]) < fx1 - XA and fy0 - YA < np.mean([p_[1] for p_ in b.get("toit", b.get("c"))]) < fy1 - YA): continue
    z0 = b["z"] * EX - 1.5; hm = max(b["h"], 3.0) * HT
    if "toit" in b:                                                 # deux pans : le faîte sur le long côté, une pente de 40°
        p = [Vector((x_, y_, 0)) for x_, y_ in b["toit"]]; larg = (p[2] - p[1]).length; zm = b["z"] * EX + min(hm, 6.5 * HT); zf = zm + 0.42 * larg * HT
        lo = [bm.verts.new((v.x, v.y, z0)) for v in p]; hi = [bm.verts.new((v.x, v.y, zm)) for v in p]
        fa = bm.verts.new(((p[3] + p[0]) / 2).to_2d().to_3d() + Vector((0, 0, zf))); fb = bm.verts.new(((p[1] + p[2]) / 2).to_2d().to_3d() + Vector((0, 0, zf)))
        faces = [((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]), MUR) for i in range(4)]
        faces += [((hi[0], hi[1], fb, fa), TOIT), ((hi[2], hi[3], fa, fb), TOIT), ((hi[1], hi[2], fb), MUR), ((hi[3], hi[0], fa), MUR)]
    else:
        c = b["c"]; zm = b["z"] * EX + hm
        lo = [bm.verts.new((x_, y_, z0)) for x_, y_ in c]; hi = [bm.verts.new((x_, y_, zm)) for x_, y_ in c]
        faces = [((lo[i], lo[(i + 1) % len(c)], hi[(i + 1) % len(c)], hi[i]), MUR) for i in range(len(c))] + [(tuple(hi), PLAT)]
    for vs, m in faces:
        try: f = bm.faces.new(vs)
        except ValueError: continue
        f.material_index = {TOIT: TOIT_EAU, MUR: MUR_EAU}.get(m, m) if b["eau"] else m
me = bpy.data.meshes.new("bâtiments"); bm.normal_update(); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new("bâtiments", me); sc.collection.objects.link(ob)
for nm, c in (("toits", "#56606e"), ("murs", "#f1ece2"), ("toits dans l'eau", "#c8442f"), ("murs dans l'eau", "#f3d9cf"), ("toits plats", "#9aa0a8")): ob.data.materials.append(matiere(nm, c))
log("bâtiments", len(D["batiments"]))

# ---------- la caméra : orthographique, du sud, plongeant de PLONGEE degrés ; le cadre rempli en largeur, calé en haut ----------
az, pl = math.radians(S["azimut"]), math.radians(S["plongee"]); cible = Vector((W / 2, H / 2, float(np.median(z))))
dirc = Vector((math.sin(az) * math.cos(pl), math.cos(az) * math.cos(pl), math.sin(pl)))
cd = bpy.data.cameras.new("vue"); cd.type = "ORTHO"; cam = bpy.data.objects.new("vue", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = cible + dirc * 30000; cam.rotation_euler = (-dirc).to_track_quat("-Z", "Y").to_euler(); cd.clip_end = 80000
sc.view_layers[0].update()
mw = cam.matrix_world; RT, UP = Vector(mw.col[0][:3]), Vector(mw.col[1][:3])
pts = [Vector((x_, y_, z_)) for x_ in (0, W) for y_ in (0, H) for z_ in (Zb, float(z.max()))]
u = [(p_ - cible).dot(RT) for p_ in pts]; v = [(p_ - cible).dot(UP) for p_ in pts]
RX, RY = S["px"]; asp = RX / RY; cd.ortho_scale = (max(u) - min(u)) * 1.035
HAUT_LIBRE = 0.035                                                  # la marge en haut de l'image, en fraction de sa hauteur
cd.shift_x = (max(u) + min(u)) / 2 / cd.ortho_scale; cd.shift_y = (max(v) / cd.ortho_scale) - (0.5 - HAUT_LIBRE) / asp
def place(X, Y, zz=None):                                           # où tombe un point du terrain sur l'image : (fraction depuis la gauche, depuis le haut)
    p_ = Vector((X - XA, Y - YA, zg(X, Y) if zz is None else zz)) - cible
    uu, vv = p_.dot(RT) / cd.ortho_scale - cd.shift_x, p_.dot(UP) / cd.ortho_scale - cd.shift_y
    return 0.5 + uu, 0.5 - vv * asp
rep = dict(lieux=[(t, *place(X, Y)) for t, X, Y in ST["lieux"]], rivieres=[(t, *place(X, Y), a) for t, X, Y, a in ST["rivieres"]],
           bandes=place(*ST["bandes"]), bas=max(place(X, YA, Zb)[1] for X in (XA, XB)), sud=[place(X, YA)[1] for X in np.linspace(XA, XB, 50)],
           echelle=[place(XA + W / 2, YA + H / 2), place(XA + W / 2 + 1000, YA + H / 2)], ortho_scale=cd.ortho_scale, px=[RX, RY])
if not S.get("sans_reperes"): json.dump(rep, open(f"{VD}/reperes{'_essai' if RX < 2000 else ''}.json", "w"), ensure_ascii=False)

# ---------- la lumière : un soleil rasant de l'ouest-sud-ouest, un ciel clair ----------
ld = bpy.data.lights.new("soleil", "SUN"); ld.energy = S["soleil"][2]; ld.angle = math.radians(2.5); ld.color = lin("#fff0d8")[:3]
sun = bpy.data.objects.new("soleil", ld); sc.collection.objects.link(sun)
a_, e_ = map(math.radians, S["soleil"][:2]); d_ = Vector((-math.sin(a_) * math.cos(e_), -math.cos(a_) * math.cos(e_), -math.sin(e_)))
sun.rotation_euler = Vector((0, 0, -1)).rotation_difference(d_).to_euler()
wo = bpy.data.worlds.new("ciel"); sc.world = wo
if not wo.node_tree: wo.use_nodes = True
bg = next(n for n in wo.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = lin("#dfe8f5"); bg.inputs[1].default_value = 0.55

if S.get("brume"):                                                  # la brume : chaque matière tirée vers la couleur de l'air avec la distance, et un ciel assorti
    BR = lin("#dfe5ec"); Lb, mx = S["brume"]
    for mat in bpy.data.materials:
        if not mat.node_tree: continue
        nt = mat.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket
        cdn = nt.nodes.new("ShaderNodeCameraData"); m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "DIVIDE"; m1.inputs[1].default_value = -Lb
        m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "EXPONENT"; m3 = nt.nodes.new("ShaderNodeMapRange"); m3.inputs["From Min"].default_value = 1; m3.inputs["From Max"].default_value = 0
        m3.inputs["To Max"].default_value = mx; em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = BR; mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(cdn.outputs["View Distance"], m1.inputs[0]); nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(m2.outputs[0], m3.inputs["Value"])
        nt.links.new(m3.outputs[0], mix.inputs["Fac"]); nt.links.new(src, mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    wnt = wo.node_tree; bg_ = next(n for n in wnt.nodes if n.type == "BACKGROUND"); wout = next(n for n in wnt.nodes if n.type == "OUTPUT_WORLD")
    lp = wnt.nodes.new("ShaderNodeLightPath"); tc = wnt.nodes.new("ShaderNodeTexCoord"); sx = wnt.nodes.new("ShaderNodeSeparateXYZ"); rp = wnt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = BR; rp.color_ramp.elements[1].position = 0.35; rp.color_ramp.elements[1].color = lin("#a9c3e2")
    ciel = wnt.nodes.new("ShaderNodeBackground"); mixw = wnt.nodes.new("ShaderNodeMixShader")
    wnt.links.new(tc.outputs["Generated"], sx.inputs[0]); wnt.links.new(sx.outputs["Z"], rp.inputs["Fac"]); wnt.links.new(rp.outputs["Color"], ciel.inputs["Color"])
    wnt.links.new(lp.outputs["Is Camera Ray"], mixw.inputs["Fac"]); wnt.links.new(bg_.outputs[0], mixw.inputs[1]); wnt.links.new(ciel.outputs[0], mixw.inputs[2]); wnt.links.new(mixw.outputs[0], wout.inputs["Surface"])
    sc.render.film_transparent = False

sc.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
for t in ("METAL", "OPTIX", "CUDA"):
    try: pr.compute_device_type = t
    except TypeError: continue
    pr.get_devices()
    if any(dv.type != "CPU" for dv in pr.devices): break
for dv in pr.devices: dv.use = True
sc.cycles.device = "GPU" if any(dv.type != "CPU" for dv in pr.devices) else "CPU"
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.resolution_percentage = 100; sc.render.film_transparent = not S.get("brume")
sc.cycles.samples = S["passes"]; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3
try: sc.view_settings.view_transform = "Standard"
except TypeError: pass
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.filepath = S["sortie"]
log(f"vue {RX}×{RY} sur {sc.cycles.device}")
if bpy.app.background and not S.get("sans_rendu"): bpy.ops.render.render(write_still=True); log("VUE3D_OK")
