"""Un quartier en 3D : le relief LiDAR, la carte façon Sèvre ou Erdre posée dessus, les bâtiments de la BD TOPO montés à leur
hauteur et les arbres tirés du LiDAR (une boule par houppier), un peu grossis pour la lisibilité.

En deux temps :
  1. la texture, puis les données (relief à 4 m, bâtiments, arbres) dans data/nm/vue3d/<zone>.npz :
       ZONE=vertou FOND=data/nm/vue3d/vertou_fond.png FOND_BATI="#e7e2d9" .venv/bin/python -I france/zone.py
       ZONE=vertou .venv/bin/python -I france/vue3d_ville.py
  2. la scène, dans Blender (onglet Scripting, ou par le serveur MCP) ; elle se construit dans sa propre scène « vertou 3D » :
       VILLE = dict(zone="vertou", sol=3.0, haut=2.0); exec(open("<dépôt>/france/vue3d_ville.py").read())
     sol : l'exagération du relief ; haut : celle des bâtiments et des arbres, en plus de celle du relief sous eux.
"""
import json, os, re, time
import numpy as np

ZONES = {"vertou": dict(bbox=(359600, 6680800, 363800, 6683768)),      # la Sèvre à Vertou, 4,2 × 3 km (les cadres de zone.py, du même nom)
         "erdre_nantes": dict(bbox=(355000, 6690400, 357968, 6694600)),   # l'Erdre dans Nantes, des Facultés à la Jonelière, 3 × 4,2 km
         "erdre_chapelle": dict(bbox=(356300, 6697200, 359268, 6701400),  # l'Erdre large, entre La Chapelle et Carquefou, 3 × 4,2 km :
                                mns=[("data/mns/erdre_chapelle.npy", 356300, 6701400)]),   # son LiDAR de surface : python scripts/download_mns.py erdre_chapelle
         # les cadres entiers des cartes de zone.py, vus de biais sans perspective ; le LiDAR de surface de la grande vue, complété (download_mns.py)
         "sevre": dict(bbox=(352000, 6677000, 371200, 6690400), maillage=8, ortho=True,
                       mns=[("data/mns/grand.npy", 341000, 6694600), ("data/mns/sevre_est.npy", 367000, 6690400)]),
         "erdre": dict(bbox=(351200, 6686000, 364800, 6705000), maillage=8, ortho=True,
                       mns=[("data/mns/grand.npy", 341000, 6694600), ("data/mns/erdre_nord.npy", 351200, 6705000)])}
P = 2.0                                                            # le pas du relief et du LiDAR, en mètres
try:
    import bpy
except ImportError:
    bpy = None


def prepare(zone):
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy.ndimage import binary_dilation, gaussian_filter, maximum_filter
    import shapely
    from shapely.geometry import box, shape
    from shapely.geometry.polygon import orient
    t0 = time.time(); x0, y0, x1, y1 = ZONES[zone]["bbox"]; H, W = int((y1 - y0) / P), int((x1 - x0) / P)

    def coupe(f, ox, oy, pas=P):                                   # une grille nord en haut, de coin haut gauche (ox, oy)
        m = np.load(f, mmap_mode="r"); i0, j0 = int(round((oy - y1) / pas)), int(round((x0 - ox) / pas))
        return np.array(m[i0:i0 + int((y1 - y0) / pas), j0:j0 + int((x1 - x0) / pas)], "f4")
    mnt = coupe("data/nm/mnt_2m.npy", 328000, 6705000); mns = np.full((H, W), np.nan, "f4")
    for f, ox, oy in ZONES[zone].get("mns", [("data/mns/grand.npy", 341000, 6694600)]):   # le LiDAR de surface, assemblé de ses morceaux
        m = np.load(f, mmap_mode="r"); di, dj = int(round((oy - y1) / P)), int(round((x0 - ox) / P))
        i0, i1, j0, j1 = max(0, -di), min(H, m.shape[0] - di), max(0, -dj), min(W, m.shape[1] - dj)
        if i1 > i0 and j1 > j0: mns[i0:i1, j0:j1] = m[i0 + di:i1 + di, j0 + dj:j1 + dj]
    print(f"LiDAR de surface : {100 * float(np.isfinite(mns).mean()):.1f} % du cadre", flush=True); mns = np.where(np.isfinite(mns), mns, mnt)
    sol = np.repeat(np.repeat(coupe("data/nm/cosia_4m.npy", 328000, 6705000, 4.0), 2, 0), 2, 1)[:H, :W]   # 3 : l'eau
    assert mnt.shape == mns.shape == sol.shape == (H, W), (mnt.shape, mns.shape, sol.shape)

    # les bâtiments : le fichier de 600 Mo lu d'un bloc, mais seuls ceux du cadre décodés
    txt = open("data/nm/batiments.geojson", encoding="utf-8").read(); dec = json.JSONDecoder(); cadre = box(x0, y0, x1, y1)
    num = re.compile(r"\[+\s*(-?[\d.]+),\s*(-?[\d.]+)"); polys, haut, natures = [], [], {}
    k = txt.find('{"type": "Feature"')
    while k >= 0:
        c = txt.find('"coordinates"', k); m_ = num.search(txt, c, c + 200)
        x, y = float(m_.group(1)), float(m_.group(2)); suite = txt.find('{"type": "Feature"', c)
        if x0 - 300 < x < x1 + 300 and y0 - 300 < y < y1 + 300:
            f, _ = dec.raw_decode(txt, k); p = f["properties"]
            g = shapely.force_2d(shape(f["geometry"])).buffer(0)
            if g.intersects(cadre):
                h = p.get("hauteur") or ((p.get("altitude_maximale_toit") or 0) - (p.get("altitude_minimale_sol") or 0)) or 3.0 * (p.get("nombre_d_etages") or 1)
                h = float(np.clip(h, 2.5, 80)); natures[p.get("nature")] = natures.get(p.get("nature"), 0) + 1
                for q in getattr(g.intersection(cadre), "geoms", [g.intersection(cadre)]):
                    if q.geom_type == "Polygon" and q.area > 4: polys.append(orient(q.simplify(0.3), 1.0)); haut.append(h)
        k = suite
    del txt
    print(f"{len(polys)} bâtiments ({', '.join(f'{n} {v}' for n, v in sorted(natures.items(), key=lambda a: -a[1]))}), {time.time() - t0:.0f} s", flush=True)

    # le sol sous chaque bâtiment : le point le plus bas du relief sous son contour
    def z_sous(xy):
        j = np.clip(((xy[:, 0] - x0) / P).astype(int), 0, W - 1); i = np.clip(((y1 - xy[:, 1]) / P).astype(int), 0, H - 1); return mnt[i, j]
    xy, off, base = [], [0], []
    for q in polys:
        c_ = np.asarray(q.exterior.coords)[:-1]; xy.append(c_); off.append(off[-1] + len(c_)); base.append(float(z_sous(c_).min()))
    xy = np.concatenate(xy).astype("f8") if xy else np.zeros((0, 2))

    # les arbres : le LiDAR moins le relief, hors des bâtiments et de l'eau ; un arbre par sommet local du houppier
    bati = rasterize(((q, 1) for q in polys), out_shape=(H, W), transform=from_origin(x0, y1, P, P), dtype="uint8").astype(bool)
    chm = np.where(binary_dilation(bati, iterations=1) | (sol == 3), 0, np.clip(mns - mnt, 0, 45)); s = gaussian_filter(chm, 0.8)
    pic = (s >= 3.0) & (s == maximum_filter(s, 3)); pic &= (s < 9) | (s == maximum_filter(s, 5)); pic &= (s < 18) | (s == maximum_filter(s, 7))
    i, j = np.nonzero(pic); h = s[i, j]; rng = np.random.default_rng(1)
    ax_ = x0 + (j + 0.5 + rng.uniform(-0.3, 0.3, i.size)) * P; ay_ = y1 - (i + 0.5 + rng.uniform(-0.3, 0.3, i.size)) * P
    r = np.clip(1.5 + 0.32 * h, 2.0, 8.0)                          # le rayon du houppier, d'après la hauteur
    def dans_bassin(x, y):                                         # 1 dans le bassin de la rivière de la carte, 0 dehors (zone.py, FOND) ; 1 partout sans bassin
        f = f"data/nm/vue3d/{zone}_fond_bassin.png"
        if not os.path.exists(f): return np.ones(len(x), "f4")
        from PIL import Image
        b = np.asarray(Image.open(f)); e = json.load(open(f"data/nm/vue3d/{zone}_fond.json"))["bbox"]
        j = np.clip(((x - e[0]) / (e[2] - e[0]) * b.shape[1]).astype(int), 0, b.shape[1] - 1); i = np.clip(((e[3] - y) / (e[3] - e[1]) * b.shape[0]).astype(int), 0, b.shape[0] - 1)
        return (b[i, j] / 255).astype("f4")
    print(f"{i.size} arbres (hauteur médiane {np.median(h):.1f} m, couvert {100 * float((s >= 3).mean()):.0f} % du cadre), {time.time() - t0:.0f} s", flush=True)

    from scipy.ndimage import distance_transform_edt              # le couvert des arbres à moins de 100 m de l'eau, et plus loin (hors de l'eau)
    eau = sol == 3; pres = (distance_transform_edt(~eau) * P <= 100) & ~eau; arbre = s >= 3.0
    stats = dict(couvert_pres=float(arbre[pres].mean()), couvert_loin=float(arbre[~pres & ~eau].mean()), z_bas=float(np.percentile(mnt, 1)), z_haut=float(np.percentile(mnt, 99)))
    json.dump(stats, open(f"data/nm/vue3d/{zone}_chiffres.json", "w")); print(stats, flush=True)
    pm = float(ZONES[zone].get("maillage", 4)); f_ = int(pm / P)    # le relief du maillage : 4 m, 8 m pour les grands cadres
    m4 = mnt[:H // f_ * f_, :W // f_ * f_].reshape(H // f_, f_, W // f_, f_).mean((1, 3))
    cen = np.array([np.asarray(q.centroid.coords)[0] for q in polys]).reshape(-1, 2)
    np.savez_compressed(f"data/nm/vue3d/{zone}.npz", bbox=np.array([x0, y0, x1, y1], "f8"), mnt=m4.astype("f4"), pas=pm,
                        bat_xy=(xy - [x0, y0]).astype("f4"), bat_off=np.array(off, "i4"), bat_h=np.array(haut, "f4"), bat_base=np.array(base, "f4"),
                        bat_dans=dans_bassin(cen[:, 0], cen[:, 1]), arb_xy=np.c_[ax_ - x0, ay_ - y0].astype("f4"), arb_sol=mnt[i, j], arb_h=h.astype("f4"), arb_r=r.astype("f4"),
                        arb_dans=dans_bassin(ax_, ay_))
    print(f"ok data/nm/vue3d/{zone}.npz, {time.time() - t0:.0f} s", flush=True)


def rgb_lin(h):                                                    # une couleur #rrggbb en linéaire, pour Blender
    c = np.array([int(h[k:k + 2], 16) / 255 for k in (1, 3, 5)]); return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


def scene(V):
    import bmesh
    zone = V.get("zone", "vertou"); ex_s, ex_h = float(V.get("sol", 3.0)), float(V.get("haut", 2.0)); racine = V["racine"]
    d = np.load(f"{racine}/data/nm/vue3d/{zone}.npz"); x0, y0, x1, y1 = d["bbox"]; L, Hh = x1 - x0, y1 - y0
    mnt = d["mnt"]; pas = float(d["pas"]); z0 = float(np.percentile(mnt, 0.5)); Z = lambda z: (np.asarray(z) - z0) * ex_s
    nom = f"{zone} 3D"; sc = bpy.data.scenes.get(nom) or bpy.data.scenes.new(nom); bpy.context.window.scene = sc
    for o in list(sc.collection.all_objects): bpy.data.objects.remove(o, do_unlink=True)   # seulement les objets de cette scène-ci

    def objet(n, me, mat):
        o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.append(mat); return o

    def pale(m, b, sorte):                                          # hors du bassin de la carte, la couleur pâlit vers le papier, comme la carte
        nt = m.node_tree; at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "dans"; at.attribute_type = sorte
        src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].is_linked else None
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = b.inputs["Base Color"].default_value
        mx.inputs[7].default_value = rgb_lin("#f6f3ec"); ma = nt.nodes.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"
        ma.inputs[1].default_value = -float(V.get("pale", 0.55)); ma.inputs[2].default_value = float(V.get("pale", 0.55))   # (1 - dans) × pâleur
        nt.links.new(at.outputs["Fac"], ma.inputs[0]); nt.links.new(ma.outputs[0], mx.inputs[0])
        if src is not None: nt.links.new(src, mx.inputs[6])
        nt.links.new(mx.outputs[2], b.inputs["Base Color"])

    def matiere(n, coul=None, rough=0.85):
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True
        b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = rough
        if coul: b.inputs["Base Color"].default_value = rgb_lin(coul)
        return m, b

    # le relief, texturé par la carte à plat (calée par son emprise)
    ny, nx = mnt.shape; jj, ii = np.meshgrid(np.arange(nx), np.arange(ny))
    co = np.c_[((jj + 0.5) * pas).ravel(), (Hh - (ii + 0.5) * pas).ravel(), Z(mnt).ravel()]
    q = (ii[:-1, :-1] * nx + jj[:-1, :-1]).ravel(); faces = np.c_[q, q + nx, q + nx + 1, q + 1]
    me = bpy.data.meshes.new(f"{zone}_relief"); me.from_pydata(co, [], faces); me.update()
    try: me.shade_smooth()
    except AttributeError: pass
    m_sol, b = matiere(f"{zone}_carte", rough=0.95); nt = m_sol.node_tree
    tex = next((x for x in nt.nodes if x.type == "TEX_IMAGE"), None) or nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(f"{racine}/data/nm/vue3d/{zone}_fond.png", check_existing=True); tex.image.reload(); tex.extension = "EXTEND"
    e = json.load(open(f"{racine}/data/nm/vue3d/{zone}_fond.json"))["bbox"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = ((x0 - e[0]) / (e[2] - e[0]), (y0 - e[1]) / (e[3] - e[1]), 0)
    mp.inputs["Scale"].default_value = (1 / (e[2] - e[0]), 1 / (e[3] - e[1]), 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"]); nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    objet(f"{zone}_relief", me, m_sol)

    # les bâtiments : chaque contour monté de son pied (le plus bas du relief sous lui) à sa hauteur, exagérée
    xy, off, h, base = d["bat_xy"], d["bat_off"], d["bat_h"], d["bat_base"]; N = len(xy); n_ = np.diff(off)
    zb = np.repeat(Z(base) - 1.0, n_); zt = np.repeat(Z(base) + h * ex_h, n_)       # d'un bloc : le pied et le toit de chaque sommet, puis les faces
    co = np.r_[np.c_[xy, zb], np.c_[xy, zt]]; v = np.arange(N); suiv = v + 1; suiv[off[1:] - 1] = off[:-1]
    faces = np.c_[v, suiv, N + suiv, N + v].tolist() + [list(range(N + off[k], N + off[k + 1])) for k in range(len(h))]
    me = bpy.data.meshes.new(f"{zone}_batiments"); me.from_pydata(co, [], faces); me.validate(clean_customdata=False); me.update()
    dans_b = np.repeat(d["bat_dans"] if "bat_dans" in d else np.ones(len(h), "f4"), n_)
    if len(me.vertices) == 2 * N: me.attributes.new("dans", "FLOAT", "POINT").data.foreach_set("value", np.r_[dans_b, dans_b].astype("f4"))
    m_bat, b = matiere(f"{zone}_bati", V.get("coul_bati", "#c4b8ab"), 0.8); pale(m_bat, b, "GEOMETRY"); objet(f"{zone}_batiments", me, m_bat)

    # les arbres : un nuage de points (le centre de chaque houppier), une boule posée sur chacun par les nœuds de géométrie
    a_xy, g, ha, r = d["arb_xy"], d["arb_sol"], d["arb_h"], d["arb_r"]
    H_ = ha * ex_h; r = r * float(V.get("houppier", 1.2))       # le houppier, un peu grossi, de 0,3 H au sommet ; le tronc dessous
    m_arb, b = matiere(f"{zone}_arbres", None, 0.9); nt = m_arb.node_tree
    oi = nt.nodes.new("ShaderNodeObjectInfo"); cr = nt.nodes.new("ShaderNodeValToRGB")   # chaque arbre un peu plus clair ou plus foncé
    cr.color_ramp.elements[0].color = rgb_lin(V.get("arbre_fonce", "#4f7f45")); cr.color_ramp.elements[1].color = rgb_lin(V.get("arbre_clair", "#86b06a"))
    nt.links.new(oi.outputs["Random"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"]); pale(m_arb, b, "INSTANCER")
    m_tr, _ = matiere(f"{zone}_troncs", "#6b5a48", 0.9)
    def semis(n, centre, echelle, forme, mat):                     # un nuage de points ; les nœuds de géométrie posent une forme sur chacun
        me = bpy.data.meshes.new(n); me.from_pydata(centre, [], []); me.update()
        me.attributes.new("echelle", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", echelle.astype("f4").ravel()); o = objet(n, me, mat)
        me.attributes.new("dans", "FLOAT", "POINT").data.foreach_set("value", (d["arb_dans"] if "arb_dans" in d else np.ones(len(centre))).astype("f4"))
        ng = bpy.data.node_groups.get(n) or bpy.data.node_groups.new(n, "GeometryNodeTree"); ng.nodes.clear()
        if not ng.interface.items_tree:
            ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        n_in, n_out = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
        if forme == "boule": f = ng.nodes.new("GeometryNodeMeshIcoSphere"); f.inputs["Subdivisions"].default_value = 2; f.inputs["Radius"].default_value = 1.0
        else: f = ng.nodes.new("GeometryNodeMeshCylinder"); f.inputs["Vertices"].default_value = 6; f.inputs["Radius"].default_value = 1.0; f.inputs["Depth"].default_value = 2.0
        sm = ng.nodes.new("GeometryNodeSetShadeSmooth"); att = ng.nodes.new("GeometryNodeInputNamedAttribute"); att.data_type = "FLOAT_VECTOR"; att.inputs["Name"].default_value = "echelle"
        iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); smat = ng.nodes.new("GeometryNodeSetMaterial"); smat.inputs["Material"].default_value = mat
        ng.links.new(f.outputs["Mesh"], sm.inputs["Geometry"]); ng.links.new(n_in.outputs[0], iop.inputs["Points"]); ng.links.new(sm.outputs["Geometry"], iop.inputs["Instance"])
        ng.links.new(att.outputs["Attribute"], iop.inputs["Scale"]); ng.links.new(iop.outputs["Instances"], smat.inputs["Geometry"]); ng.links.new(smat.outputs["Geometry"], n_out.inputs[0])
        o.modifiers.new("formes", "NODES").node_group = ng
    semis(f"{zone}_arbres", np.c_[a_xy, Z(g) + 0.65 * H_], np.c_[r, r, np.maximum(0.35 * H_, 0.8 * r)], "boule", m_arb)
    ortho = bool(V.get("ortho", ZONES.get(zone, {}).get("ortho", False)))
    if V.get("troncs", not ortho): semis(f"{zone}_troncs", np.c_[a_xy, Z(g) + 0.2 * H_], np.c_[0.07 * r + 0.15, 0.07 * r + 0.15, 0.2 * H_ + 0.5], "tronc", m_tr)   # invisibles sur un grand cadre

    # la lumière : le soleil du nord-ouest des cartes, un ciel couleur papier ; la caméra au sud, plongeante
    so = bpy.data.objects.new("soleil", bpy.data.lights.new("soleil", "SUN")); sc.collection.objects.link(so)
    so.data.energy = V.get("soleil", 3.2); so.data.angle = np.radians(3); so.rotation_euler = (np.radians(90 - V.get("hauteur_soleil", 35)), 0, np.radians(V.get("azimut", 225)))   # 225 : du nord-ouest
    w = bpy.data.worlds.get(f"{zone}_ciel") or bpy.data.worlds.new(f"{zone}_ciel"); w.use_nodes = True; sc.world = w
    bg = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND"); bg.inputs["Color"].default_value = rgb_lin("#f6f3ec"); bg.inputs["Strength"].default_value = V.get("ciel", 0.75)
    if not any(x.type == "LIGHT_PATH" for x in w.node_tree.nodes):   # vu directement, le fond est le papier exact ; il n'éclaire qu'à V["ciel"]
        nt_ = w.node_tree; lp = nt_.nodes.new("ShaderNodeLightPath"); b2 = nt_.nodes.new("ShaderNodeBackground"); b2.inputs["Color"].default_value = rgb_lin("#f6f3ec")
        ms = nt_.nodes.new("ShaderNodeMixShader"); so_ = next(x for x in nt_.nodes if x.type == "OUTPUT_WORLD")
        nt_.links.new(lp.outputs["Is Camera Ray"], ms.inputs[0]); nt_.links.new(bg.outputs[0], ms.inputs[1]); nt_.links.new(b2.outputs[0], ms.inputs[2]); nt_.links.new(ms.outputs[0], so_.inputs["Surface"])
    cible = bpy.data.objects.new("cible", None); sc.collection.objects.link(cible); cible.location = (L / 2, Hh * (0.5 + V.get("nord", -0.10)), float(Z(np.median(mnt))))   # un peu au sud du milieu : pas de ciel dans le cadre
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); sc.collection.objects.link(cam); sc.camera = cam
    el, dist = np.radians(V.get("plongee", 58)), V.get("distance", 1.0) * max(L, Hh); cam.data.lens = V.get("focale", 50); cam.data.clip_end = 5 * L; cam.data.clip_start = 5
    sc.render.resolution_x, sc.render.resolution_y = V.get("px", (3000, 2000)); sc.render.film_transparent = False; ech = 0.0
    if ortho:                                                       # de biais, sans perspective : tout le cadre, à la même échelle partout ; le papier autour
        a = sc.render.resolution_x / sc.render.resolution_y; mg = float(V.get("marge", 1.03)); zc = float(Z(np.median(mnt)))
        lh, lv = L * mg, (Hh * np.sin(el) + float(Z(np.percentile(mnt, 99.5)) - Z(np.median(mnt))) * np.cos(el)) * mg   # ce que l'image doit montrer, en largeur et en hauteur
        ech = max(lh, lv * a) if a >= 1 else max(lv, lh / a); cam.data.type = "ORTHO"; cam.data.ortho_scale = ech
        D = 3 * max(L, Hh); cam.rotation_euler = (float(np.pi / 2 - el), 0.0, 0.0); cam.data.clip_end = 3 * D
        cam.location = (L / 2, Hh / 2 - D * np.cos(el) + float(V.get("decale", 0.0)) * Hh, zc + D * np.sin(el))
    else:
        cam.location = (L / 2, Hh / 2 - dist * np.cos(el), float(Z(np.median(mnt))) + dist * np.sin(el))
        t = cam.constraints.new("TRACK_TO"); t.target = cible; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
    try: sc.eevee.taa_render_samples = 64; sc.eevee.use_raytracing = True     # EEVEE : l'ombre portée douce et l'occlusion entre les arbres
    except AttributeError: pass
    try: sc.view_settings.view_transform = "Standard"              # les couleurs de la carte telles quelles (AgX les délave)
    except TypeError: pass
    sc.view_layers[0].update()                                      # la caméra, pour poser les noms sur l'image (habille)
    json.dump(dict(matrice=[list(r_) for r_ in cam.matrix_world], focale=cam.data.lens, capteur=cam.data.sensor_width, z0=z0, sol=ex_s, haut=ex_h,
                   houppier=float(V.get("houppier", 1.2)), plongee=float(V.get("plongee", 58)), ortho=ech), open(f"{racine}/data/nm/vue3d/{zone}_camera.json", "w"))
    print(f"scène « {nom} » : {len(h)} bâtiments, {len(ha)} arbres, relief ×{ex_s:g}, hauteurs ×{ex_h:g}")
    return sc


PAPIER, ENCRE, GRIS, TEXTE = "#f6f3ec", "#1c2733", "#56606a", "#0b3470"
TEXTES = {                                                         # le titre, le chapeau (les chiffres viennent de prepare), le coin de l'encart
    "vertou": dict(titre="LA SÈVRE À VERTOU", coin="bas_gauche",
                   chapeau="La Sèvre Nantaise traverse Vertou entre {z_bas} et {z_haut} m d'altitude. À moins de 100 m de l'eau, "
                           "les arbres couvrent {pres} % du sol ; plus loin, sur le plateau des champs et des serres, {loin} %."),
    "erdre_nantes": dict(titre="L'ERDRE À NANTES", coin="bas_droite",
                         chapeau="L'Erdre traverse le nord de Nantes. La ville vient jusqu'à ses rives, mais à moins de 100 m de l'eau les arbres "
                                 "couvrent encore {pres} % du sol, contre {loin} % dans les quartiers alentour."),
    "erdre_chapelle": dict(titre="L'ERDRE ENTRE LA CHAPELLE-SUR-ERDRE ET CARQUEFOU", coin="bas_droite",
                           chapeau="Au nord de Nantes, l'Erdre s'élargit en un long plan d'eau. À moins de 100 m de ses rives, les arbres couvrent {pres} % "
                                   "du sol, contre {loin} % plus loin, entre prés, champs et lotissements."),
    "sevre": dict(titre="LA SÈVRE NANTAISE", coin="bas_gauche", riviere="la Sèvre Nantaise",                # les cadres et les textes des cartes à plat (zone.py)
                  chapeau="Née dans les collines des Deux-Sèvres, elle a fait plus de cent kilomètres quand elle arrive ici, et rejoint la Loire entre Rezé "
                          "et Nantes. À moins de 100 m de l'eau, les arbres couvrent {pres} % du sol, contre {loin} % plus loin."),
    "erdre": dict(titre="L'ERDRE", coin="bas_droite", riviere="l'Erdre",
                  chapeau="Née en Anjou, elle s'étale entre Sucé et Nantes en un long plan d'eau tranquille, y reçoit le Gesvres puis le Cens, et rejoint "
                          "la Loire à Nantes. À moins de 100 m de l'eau, les arbres couvrent {pres} % du sol, contre {loin} % plus loin.")}
SOURCES = ("Relief et arbres : IGN, LiDAR HD · Bâtiments, cours d'eau et plans d'eau : IGN, BD TOPO® · Occupation du sol : IGN, CoSIA · "
           "Zones humides : © les contributeurs d'OpenStreetMap (ODbL) · Communes : geo.api.gouv.fr · Rendu 3D : Blender (EEVEE)")


def habille(zone):                                                 # le rendu (brut, ou agrandi par super-résolution) avec son encart, ses noms et le nord
    import glob
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, matplotlib.patheffects as pe
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Circle, FancyArrow, Rectangle
    from matplotlib.textpath import TextPath
    from PIL import Image
    import shapely
    from shapely.geometry import box, shape
    from shapely.ops import polylabel
    from pyproj import Transformer
    Image.MAX_IMAGE_PIXELS = None; t0 = time.time()
    brut = os.environ.get("BRUT") or sorted(glob.glob(f"france/out/super_resolution/{zone}_3d_A1_brut_*.png"))[-1]
    im = Image.open(brut).convert("RGB"); W, H = im.size; pw = 841 if W > H else 594   # A1, à l'italienne ou à la française
    DPI = W / (pw / 25.4); MM = DPI / 25.4; PT = DPI / 72
    cam = json.load(open(f"data/nm/vue3d/{zone}_camera.json")); ch = json.load(open(f"data/nm/vue3d/{zone}_chiffres.json")); d = np.load(f"data/nm/vue3d/{zone}.npz")
    x0, y0, x1, y1 = d["bbox"]; Lx, Ly = x1 - x0, y1 - y0; mnt, pas = d["mnt"], float(d["pas"])
    Mi = np.linalg.inv(np.array(cam["matrice"])); k_ = cam["focale"] / cam["capteur"] * max(W, H)

    def page(x, y, dz=0.0):                                        # Lambert-93 -> pixels de l'image, comme la caméra de Blender (capteur sur le grand côté)
        x, y = np.asarray(x, "f8") - x0, np.asarray(y, "f8") - y0
        i = np.clip(((Ly - y) / pas).astype(int), 0, mnt.shape[0] - 1); j = np.clip((x / pas).astype(int), 0, mnt.shape[1] - 1)
        q = np.c_[x, y, (mnt[i, j] - cam["z0"]) * cam["sol"] + dz, np.ones(x.size)] @ Mi.T; z = -q[:, 2]
        if cam.get("ortho"): return W / 2 + q[:, 0] / cam["ortho"] * max(W, H), H / 2 - q[:, 1] / cam["ortho"] * max(W, H)
        return W / 2 + k_ * q[:, 0] / z, H / 2 - k_ * q[:, 1] / z
    police = lambda st: FontProperties(fname=f"france/data/polices/avenir_{st}.ttf")
    def large(s_, st, t): return TextPath((0, 0), s_, size=t, prop=police(st)).get_extents().width * PT   # en pixels
    def coupe(texte, st, t, lg):                                    # les lignes d'un paragraphe de largeur lg (pixels)
        out, l_ = [], ""
        for m_ in texte.split():
            if l_ and large(l_ + " " + m_, st, t) > lg: out.append(l_); l_ = m_
            else: l_ = (l_ + " " + m_).strip()
        return out + [l_]

    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
    ax.imshow(np.asarray(im), extent=(0, W, H, 0), interpolation="none", zorder=0)
    halo = lambda t, f=0.28: [pe.withStroke(linewidth=f * t + 1.6, foreground=PAPIER, alpha=0.92)]
    pris = []                                                       # ce qui est déjà posé (polygones en pixels) : rien ne s'y superpose

    # l'encart : titre, chapeau, détails, légende, sources
    T = TEXTES[zone]; Lg, pad = 178 * MM, 9 * MM; li = Lg - 2 * pad
    chap = T["chapeau"].format(z_bas=round(ch["z_bas"]), z_haut=round(ch["z_haut"]), pres=round(100 * ch["couvert_pres"]), loin=round(100 * ch["couvert_loin"]))
    ent = lambda v: f"{v:,}".replace(",", " "); km = lambda v: f"{v / 1000:.1f}".replace(".0", "").replace(".", ",")
    vue = ("Vue du sud, de biais et sans perspective : tout est à la même échelle, ce qui est haut remonte vers le nord." if cam.get("ortho") else "Vue du sud, en plongée.")
    bassin = " Hors du bassin de la rivière, la vue pâlit, comme la carte." if os.path.exists(f"data/nm/vue3d/{zone}_fond_bassin.png") else ""
    det = (f"{vue} {ent(len(d['bat_h']))} bâtiments de la BD TOPO montés à leur hauteur, {ent(len(d['arb_h']))} arbres tirés du LiDAR, "
           f"un par houppier. Pour la lisibilité, le relief est grossi {cam['sol']:g} fois, les bâtiments et les arbres {cam['haut']:g} fois, "
           f"les houppiers élargis d'un cinquième. Le cadre fait {km(Lx)} × {km(Ly)} km.{bassin}")
    BLOCS = [(coupe(T["titre"], "demi", 40, li), "demi", 40, ENCRE, 1.08), (coupe(chap, "regular", 15.5, li), "regular", 15.5, ENCRE, 1.32),
             (coupe(det, "regular", 10.5, li), "regular", 10.5, GRIS, 1.35)]
    LEG = [("arbre", "Arbres (LiDAR)"), ("bati", "Bâtiments (BD TOPO)"), ("#aac9e6", "Cours d'eau, plans d'eau"), ("humide", "Zones humides"),
           ("#dde7bf", "Prairies, pelouses"), ("#f4eed6", "Cultures"), ("#e7e2d9", "Serres, bâti léger, cours"), ("#d8d2c8", "Routes, parkings")]
    src = coupe(SOURCES, "regular", 7.5, li)
    h_ = sum(len(l_) * t * PT * e for l_, _, t, _, e in BLOCS) + 2 * 4.5 * MM + 4 * 8.5 * MM + 3 * MM + len(src) * 7.5 * PT * 1.35 + 2 * pad
    m_ = 14 * MM; cx = m_ if T["coin"].endswith("gauche") else W - m_ - Lg; cy = H - m_ - h_ if T["coin"].startswith("bas") else m_
    ax.add_patch(Rectangle((cx, cy), Lg, h_, facecolor=PAPIER, alpha=0.94, edgecolor=ENCRE, lw=0.6, zorder=8)); pris.append(box(cx - 4 * MM, cy - 4 * MM, cx + Lg + 4 * MM, cy + h_ + 4 * MM))
    y = cy + pad
    for k, (lignes, st, t, coul, e) in enumerate(BLOCS):
        for l_ in lignes: ax.text(cx + pad, y, l_, fontproperties=police(st), fontsize=t, color=coul, va="top", zorder=9); y += t * PT * e
        y += 4.5 * MM if k < 2 else 3 * MM
    for n_, (sorte, lib) in enumerate(LEG):                         # la légende, sur deux colonnes
        x = cx + pad + (n_ % 2) * li / 2; yy = y + (n_ // 2) * 8.5 * MM; c_ = yy + 2.6 * MM
        if sorte == "arbre":
            ax.plot([x + 3 * MM, x + 3 * MM], [c_ + 0.6 * MM, c_ + 3.0 * MM], color="#6b5a48", lw=1.2, zorder=9)
            ax.add_patch(Circle((x + 3 * MM, c_ - 0.3 * MM), 2.3 * MM, facecolor="#6f9a58", edgecolor="#3f6a3a", lw=0.6, zorder=10))
        elif sorte == "bati":
            ax.add_patch(Rectangle((x + 0.8 * MM, c_ - 1.2 * MM), 4.4 * MM, 3.4 * MM, facecolor="#b3a698", edgecolor="#7d7266", lw=0.5, zorder=9))
            ax.add_patch(Rectangle((x + 0.8 * MM, c_ - 2.6 * MM), 4.4 * MM, 1.4 * MM, facecolor="#d6ccc1", edgecolor="#7d7266", lw=0.5, zorder=9))
        else:
            ax.add_patch(Rectangle((x, c_ - 2.2 * MM), 6 * MM, 4.4 * MM, facecolor="#cfe3da" if sorte == "humide" else sorte, edgecolor="#b5aea4", lw=0.5, zorder=9))
            if sorte == "humide":
                for q_ in (-1.1, 0.3, 1.6): ax.plot([x + 1.2 * MM, x + 4.8 * MM], [c_ + q_ * MM] * 2, color="#4f8fbd", lw=0.9, zorder=10)
        ax.text(x + 8.5 * MM, c_, lib, fontproperties=police("regular"), fontsize=11, color=ENCRE, va="center", zorder=9)
    y += 4 * 8.5 * MM + 3 * MM
    for l_ in src: ax.text(cx + pad, y, l_, fontproperties=police("regular"), fontsize=7.5, color=GRIS, va="top", zorder=9); y += 7.5 * PT * 1.35

    # le nord, dans le coin du haut opposé à l'encart
    u_, v_ = page(np.array([x0 + Lx / 2, x0 + Lx / 2]), np.array([y0 + Ly / 2, y0 + Ly / 2 + 400])); a_ = np.arctan2(v_[1] - v_[0], u_[1] - u_[0])
    nx_ = W - 24 * MM if T["coin"].endswith("gauche") else 24 * MM; ny_ = 26 * MM; Ln = 16 * MM
    ax.add_patch(FancyArrow(nx_ - Ln / 2 * np.cos(a_), ny_ - Ln / 2 * np.sin(a_), Ln * np.cos(a_), Ln * np.sin(a_), width=1.0 * MM, head_width=4.4 * MM, head_length=5 * MM,
                            length_includes_head=True, fc=ENCRE, ec=PAPIER, lw=1.2, zorder=9))
    ax.text(nx_ + (Ln / 2 + 5 * MM) * np.cos(a_), ny_ + (Ln / 2 + 5 * MM) * np.sin(a_), "N", fontproperties=police("demi"), fontsize=18, color=ENCRE, ha="center", va="center", zorder=9, path_effects=halo(18))
    pris.append(box(nx_ - 16 * MM, ny_ - 22 * MM, nx_ + 16 * MM, ny_ + 16 * MM))

    def place(s_, st, t, u, v, ang, coul):                          # un nom, s'il tient dans l'image et ne couvre rien de déjà posé
        w, h = large(s_, st, t), 0.95 * t * PT; ca, sa = np.cos(np.radians(ang)), -np.sin(np.radians(ang))
        g = shapely.Polygon([(u + ca * a * w / 2 - sa * b * h / 2, v + sa * a * w / 2 + ca * b * h / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).buffer(1.5 * MM)
        if not box(8 * MM, 8 * MM, W - 8 * MM, H - 8 * MM).contains(g) or any(g.intersects(q) for q in pris): return False
        ax.text(u, v, s_, fontproperties=police(st), fontsize=t, color=coul, ha="center", va="center", rotation=ang, rotation_mode="anchor", zorder=7, path_effects=halo(t)); pris.append(g); return True

    # les communes : à leur mairie si elle est dans le cadre, sinon au cœur de leur part du cadre
    tr = Transformer.from_crs(4326, 2154, always_xy=True); cadre = box(x0, y0, x1, y1)
    C44 = json.load(open("france/data/geo_api/communes_44.json")); grand = max(Lx, Ly) > 8000
    mairies = {c["nom"]: tr.transform(*(c.get("mairie") or c["centre"])["coordinates"]) for c in C44}; pop = {c["nom"]: c.get("population") or 0 for c in C44}
    CAND = {n: [xy_] for n, xy_ in mairies.items() if cadre.buffer(-300).contains(shapely.Point(xy_))}   # la mairie dans le cadre
    for f in json.load(open("data/nm_communes.geojson"))["features"]:   # sinon, une grande part du cadre : au cœur de cette part
        g = shapely.transform(shape(f["geometry"]), lambda a: np.c_[tr.transform(a[:, 0], a[:, 1])]).intersection(cadre); nom = f["properties"]["nom"]
        if g.area < 0.05 * cadre.area or nom in CAND: continue
        g = max(getattr(g, "geoms", [g]), key=lambda q: q.area); c_ = polylabel(g.buffer(-200) if not g.buffer(-200).is_empty else g, 20)
        CAND[nom] = [(c_.x, c_.y), tuple(g.representative_point().coords[0])]
    n_com = 0
    for nom, pts in sorted(CAND.items(), key=lambda q: -pop.get(q[0], 0)):
        t = (24 if nom == "Nantes" else 14) if grand else 17
        for px_, py_ in pts:
            u, v = page(np.array([px_]), np.array([py_]), 30.0)
            if any(place(nom.upper(), "demi", t, u[0], v[0] + dv * MM, 0, ENCRE) for dv in (0, -9, 9, -18, 18)): n_com += 1; break

    # les cours d'eau nommés (BD TOPO), le long de leur tracé vu dans l'image, là où il est assez droit
    def propre(n): return re.sub(r"^(Rivière|Fleuve) ", "", n.split("/")[0]).strip()
    RIV = {}
    for f in json.load(open("data/nm/troncons_hydro.geojson"))["features"]:
        n = f["properties"].get("cpx_toponyme_de_cours_d_eau")
        if n:
            g = shapely.force_2d(shape(f["geometry"])).intersection(cadre)
            if not g.is_empty: RIV.setdefault(propre(n), []).append(g)
    RIV = sorted(((n, shapely.line_merge(shapely.unary_union(v))) for n, v in RIV.items()), key=lambda q: (q[0] != T.get("riviere"), q[0] != "la Loire", -q[1].length))   # la rivière de la carte d'abord
    EAU_S = shapely.unary_union([shapely.force_2d(shape(f["geometry"])) for f in json.load(open("data/nm/surfaces_hydro.geojson"))["features"] if f["geometry"]]).intersection(cadre).buffer(5)
    EAU_S = EAU_S.buffer(15); shapely.prepare(EAU_S); n_riv = 0           # un peu large : les ponts et les jointures des surfaces ne coupent pas le lit
    for k, (nom, g) in enumerate(RIV[:16 if grand else 8]):
        if g.length < (0.08 * max(Lx, Ly) if grand else 500): continue
        fort = nom in (T.get("riviere"), "la Loire") if grand else k == 0   # la rivière de la carte et la Loire : en grand, plusieurs fois sur un grand cadre
        st, t = ("demi_italique", 19 if grand else 22) if fort else ("medium_italique", 13 if grand else 15)
        nmax = (min(3 if nom == T.get("riviere") else 2, 1 + int(g.length / 7000)) if grand else 2) if fort else 1; tol = (0.85, 0.5) if grand else (0.92, 0.35)
        w = large(nom, st, t); poses = []
        suites = []; mouille = g.intersection(EAU_S).length >= 0.3 * g.length   # une rivière large : son nom sur son lit en eau, pas sur un bief qui s'en écarte
        for l_ in getattr(g, "geoms", [g]):
            c_ = np.asarray(shapely.segmentize(l_, 10).coords); u, v = page(c_[:, 0], c_[:, 1], 3.0)
            dedans = (u > 0) & (u < W) & (v > 0) & (v < H) & (shapely.contains_xy(EAU_S, c_[:, 0], c_[:, 1]) if mouille else True); q = np.nonzero(dedans)[0]
            suites += [(u[b], v[b]) for b in np.split(q, np.nonzero(np.diff(q) > 1)[0] + 1) if b.size > 4]
        for u, v in sorted(suites, key=lambda q: -len(q[0])):
            sl = np.r_[0, np.cumsum(np.hypot(np.diff(u), np.diff(v)))]
            if sl[-1] < 1.2 * w: continue
            cibles = list(np.linspace(0.15, 0.85, nmax)) if nmax > 1 else [0.5]
            for c0 in cibles:
                debuts = np.arange(0, sl[-1] - 1.15 * w, max(w / 10, 3))
                for s0 in debuts[np.argsort(np.abs(debuts + 0.575 * w - c0 * sl[-1]))]:
                    a, b = np.searchsorted(sl, [s0, s0 + 1.15 * w]); b = min(b, len(sl) - 1)
                    du, dv = u[b] - u[a], v[b] - v[a]; corde = np.hypot(du, dv)
                    if corde < tol[0] * (sl[b] - sl[a]) or corde < w: continue
                    ecart = np.abs((u[a:b + 1] - u[a]) * dv - (v[a:b + 1] - v[a]) * du) / corde
                    if ecart.max() > tol[1] * t * PT: continue
                    if any(np.hypot((u[a] + u[b]) / 2 - p_[0], (v[a] + v[b]) / 2 - p_[1]) < 0.25 * max(W, H) for p_ in poses): continue
                    ang = np.degrees(np.arctan2(-dv, du)); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
                    if place(nom, st, t, (u[a] + u[b]) / 2, (v[a] + v[b]) / 2, ang, TEXTE): poses.append(((u[a] + u[b]) / 2, (v[a] + v[b]) / 2)); break
                if len(poses) >= nmax: break
            if len(poses) >= nmax: break
        n_riv += bool(poses)
    PL = {}                                                          # les plans d'eau qui ont un nom : une fois chacun, sur sa plus grande part
    for f in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]:
        n = f["properties"].get("cpx_toponyme_de_plan_d_eau")
        if n and f["geometry"]:
            g = shapely.force_2d(shape(f["geometry"])).intersection(cadre)
            if g.area > PL.get(propre(n), shapely.Point()).area: PL[propre(n)] = g
    for n, g in sorted(PL.items(), key=lambda q: -q[1].area):
        if g.area > (5e4 if grand else 1e4) and n != T.get("riviere"):
            c_ = g.representative_point(); u, v = page(np.array([c_.x]), np.array([c_.y]), 3.0)
            any(place(n, "italique", 12, u[0], v[0] + dv * MM, 0, TEXTE) for dv in (0, -7, 7))

    nom = f"france/out/{zone}_3d_A1"; fig.canvas.draw(); out = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)
    out.save(nom + ".png", dpi=(DPI, DPI)); out.save(nom + ".pdf", resolution=DPI, quality=94, subsampling=0, title=T["titre"].title() + " en 3D")
    out.thumbnail((2400, 2400)); out.save(nom + "_apercu.jpg", quality=88)
    print(f"ok {nom}.png ({W}×{H}, {DPI:.0f} ppp en A1) · {n_com} communes, {n_riv} cours d'eau nommés · {time.time() - t0:.0f} s", flush=True)


if bpy is not None and "VILLE" in globals():
    scene(VILLE)
elif bpy is None and __name__ == "__main__":
    (habille if os.environ.get("HABILLE") else prepare)(os.environ.get("ZONE", "vertou"))
