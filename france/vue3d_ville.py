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
                                mns=("data/mns/erdre_chapelle.npy", 356300, 6701400))}   # son LiDAR de surface : python scripts/download_mns.py erdre_chapelle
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
    mnt = coupe("data/nm/mnt_2m.npy", 328000, 6705000); mns = coupe(*ZONES[zone].get("mns", ("data/mns/grand.npy", 341000, 6694600)))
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
    print(f"{i.size} arbres (hauteur médiane {np.median(h):.1f} m, couvert {100 * float((s >= 3).mean()):.0f} % du cadre), {time.time() - t0:.0f} s", flush=True)

    m4 = mnt[:H // 2 * 2, :W // 2 * 2].reshape(H // 2, 2, W // 2, 2).mean((1, 3))   # le relief à 4 m pour le maillage
    np.savez_compressed(f"data/nm/vue3d/{zone}.npz", bbox=np.array([x0, y0, x1, y1], "f8"), mnt=m4.astype("f4"), pas=4.0,
                        bat_xy=(xy - [x0, y0]).astype("f4"), bat_off=np.array(off, "i4"), bat_h=np.array(haut, "f4"), bat_base=np.array(base, "f4"),
                        arb_xy=np.c_[ax_ - x0, ay_ - y0].astype("f4"), arb_sol=mnt[i, j], arb_h=h.astype("f4"), arb_r=r.astype("f4"))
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
    xy, off, h, base = d["bat_xy"], d["bat_off"], d["bat_h"], d["bat_base"]; bm = bmesh.new()
    for k in range(len(h)):
        c_ = xy[off[k]:off[k + 1]]; zb = float(Z(base[k])) - 1.0; zt = float(Z(base[k])) + float(h[k]) * ex_h
        bas = [bm.verts.new((float(a), float(b_), zb)) for a, b_ in c_]; haut_ = [bm.verts.new((float(a), float(b_), zt)) for a, b_ in c_]
        try:
            bm.faces.new(haut_)
            for i in range(len(c_)): bm.faces.new((bas[i], bas[(i + 1) % len(c_)], haut_[(i + 1) % len(c_)], haut_[i]))
        except ValueError: pass
    me = bpy.data.meshes.new(f"{zone}_batiments"); bm.to_mesh(me); bm.free()
    m_bat, _ = matiere(f"{zone}_bati", V.get("coul_bati", "#c4b8ab"), 0.8); objet(f"{zone}_batiments", me, m_bat)

    # les arbres : un nuage de points (le centre de chaque houppier), une boule posée sur chacun par les nœuds de géométrie
    a_xy, g, ha, r = d["arb_xy"], d["arb_sol"], d["arb_h"], d["arb_r"]
    H_ = ha * ex_h; r = r * float(V.get("houppier", 1.2))       # le houppier, un peu grossi, de 0,3 H au sommet ; le tronc dessous
    m_arb, b = matiere(f"{zone}_arbres", None, 0.9); nt = m_arb.node_tree
    oi = nt.nodes.new("ShaderNodeObjectInfo"); cr = nt.nodes.new("ShaderNodeValToRGB")   # chaque arbre un peu plus clair ou plus foncé
    cr.color_ramp.elements[0].color = rgb_lin(V.get("arbre_fonce", "#4f7f45")); cr.color_ramp.elements[1].color = rgb_lin(V.get("arbre_clair", "#86b06a"))
    nt.links.new(oi.outputs["Random"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    m_tr, _ = matiere(f"{zone}_troncs", "#6b5a48", 0.9)
    def semis(n, centre, echelle, forme, mat):                     # un nuage de points ; les nœuds de géométrie posent une forme sur chacun
        me = bpy.data.meshes.new(n); me.from_pydata(centre, [], []); me.update()
        me.attributes.new("echelle", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", echelle.astype("f4").ravel()); o = objet(n, me, mat)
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
    semis(f"{zone}_troncs", np.c_[a_xy, Z(g) + 0.2 * H_], np.c_[0.07 * r + 0.15, 0.07 * r + 0.15, 0.2 * H_ + 0.5], "tronc", m_tr)

    # la lumière : le soleil du nord-ouest des cartes, un ciel couleur papier ; la caméra au sud, plongeante
    so = bpy.data.objects.new("soleil", bpy.data.lights.new("soleil", "SUN")); sc.collection.objects.link(so)
    so.data.energy = V.get("soleil", 3.2); so.data.angle = np.radians(3); so.rotation_euler = (np.radians(90 - V.get("hauteur_soleil", 35)), 0, np.radians(V.get("azimut", 225)))   # 225 : du nord-ouest
    w = bpy.data.worlds.get(f"{zone}_ciel") or bpy.data.worlds.new(f"{zone}_ciel"); w.use_nodes = True; sc.world = w
    bg = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND"); bg.inputs["Color"].default_value = rgb_lin("#f6f3ec"); bg.inputs["Strength"].default_value = V.get("ciel", 0.75)
    cible = bpy.data.objects.new("cible", None); sc.collection.objects.link(cible); cible.location = (L / 2, Hh * (0.5 + V.get("nord", -0.10)), float(Z(np.median(mnt))))   # un peu au sud du milieu : pas de ciel dans le cadre
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); sc.collection.objects.link(cam); sc.camera = cam
    el, dist = np.radians(V.get("plongee", 58)), V.get("distance", 1.0) * max(L, Hh); cam.data.lens = V.get("focale", 50); cam.data.clip_end = 5 * L; cam.data.clip_start = 5
    cam.location = (L / 2, Hh / 2 - dist * np.cos(el), float(Z(np.median(mnt))) + dist * np.sin(el))
    t = cam.constraints.new("TRACK_TO"); t.target = cible; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
    sc.render.resolution_x, sc.render.resolution_y = V.get("px", (3000, 2000)); sc.render.film_transparent = False
    try: sc.eevee.taa_render_samples = 64; sc.eevee.use_raytracing = True     # EEVEE : l'ombre portée douce et l'occlusion entre les arbres
    except AttributeError: pass
    try: sc.view_settings.view_transform = "Standard"              # les couleurs de la carte telles quelles (AgX les délave)
    except TypeError: pass
    print(f"scène « {nom} » : {len(h)} bâtiments, {len(ha)} arbres, relief ×{ex_s:g}, hauteurs ×{ex_h:g}")
    return sc


if bpy is not None and "VILLE" in globals():
    scene(VILLE)
elif bpy is None and __name__ == "__main__":
    prepare(os.environ.get("ZONE", "vertou"))
