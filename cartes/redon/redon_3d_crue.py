"""Le film de la crue du grand Redon : l'eau qui monte avec les pluies de l'hiver 2024-2025, la crue de janvier, l'eau qui se retire ; puis un scénario
fictif, un mètre au-dessus de janvier 2025. La caméra survole la scène 3D de cartes/redon/redon_3d_blender.py (CADRE3D=grand) pendant que l'eau bouge.

  1. python cartes/redon/redon_3d_crue.py prepare
       -> data/redon_grand_3d/crue.npz (les nappes d'eau et leurs poids), crue.json (les niveaux de chaque image, les légendes)
  2. /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/redon/redon_3d_crue.py      (ESSAI=1 : petit, une image sur cinq)
       -> data/redon_grand_3d/crue[_essai]/0001.png…, cameras.json
  3. python cartes/redon/redon_3d_crue.py montage  -> out/france/redon_grand_crue[_essai].mp4

L'eau : le niveau du modèle est, en tout point, la moyenne des quatre stations pondérée par la distance dans la vallée (redon_eau.niveau) ; il est donc
linéaire en leurs hauteurs. Une nappe (une grille de 4 m sur le cadre, de 10 m sur le pourtour, seulement là où l'eau peut arriver : ce que couvre le
scénario fictif, relié à la rivière) porte une clé de forme par station, qui la monte de son poids × 1 m ; la valeur de chaque clé, image par image, est
la hauteur de la station ce jour-là. Le relief cache l'eau là où il est plus haut qu'elle. La couleur dit la profondeur (l'eau moins le relief dessous).
Limite : une cuvette sous le niveau mais coupée de la rivière par une digue paraît en eau, ce que la carte statique, elle, écarte.
"""
import json, math, os, sys

R0 = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")) if "__file__" in globals() else os.environ.get("DEPOT", os.getcwd())
VD = f"{R0}/data/redon_grand_3d"; ESSAI = bool(os.environ.get("ESSAI")); FPS = 25
DOSSIER = f"{VD}/crue{'_essai' if ESSAI else ''}"
DEBUT, FIN = "2024-12-24", "2025-02-28"                            # l'hiver 2024-2025, jour par jour (environ deux jours par seconde)
PLUS = 1.0                                                         # le scénario fictif : la crue de janvier 2025 plus PLUS mètres, partout
# le déroulé, en secondes
T_ETE, T_HIVER0, T_HIVER1, T_PAUSE, T_CATA0, T_CATA1, T_FIN = 3.0, 5.0, 37.0, 41.0, 43.0, 51.0, 58.0
# la caméra : (seconde, position, point regardé), en mètres depuis le coin sud-ouest du cadre (Redon vers x 7200, y 5100 ; z grossi 4 fois)
CLES = [(0.0, (7200, -6500, 6200), (7200, 4200, 0)),
        (10.0, (5200, -1800, 3600), (6600, 4600, 0)),
        (20.0, (5600, 1400, 2000), (7100, 5100, 0)),               # Redon et la confluence, de près, à la crue
        (30.0, (9200, 1500, 2300), (8600, 5900, 0)),               # vers l'est, les marais de la Vilaine
        (40.0, (8800, -2000, 4200), (7400, 5000, 0)),
        (50.0, (6800, -5500, 6200), (7100, 4700, 0)),              # on remonte : tout le scénario fictif
        (58.0, (7200, -7600, 7600), (7200, 4600, 0))]


def lisse(t, a, b):                                                # de 0 à 1 entre a et b, départ et arrivée lents
    x = min(1.0, max(0.0, (t - a) / (b - a))); return x * x * (3 - 2 * x)


def prepare():
    import numpy as np
    from scipy import ndimage
    os.environ["ZOOM"] = "grand"
    import redon_zoom as Zm
    M = Zm.M; ST = list(M.ST); EX = 4.0
    # les niveaux : l'été, l'hiver 2024-2025 jour par jour (les stations sans mesure estimées, comme pour le marais des Bandes), le scénario fictif
    NV = Zm.NV.loc[DEBUT:FIN]; jours = [str(d.date()) for d in NV.index]
    ETE = [M.ETE[k] for k in ST]; CAT = {k: M.C25[k] + PLUS for k in ST}
    n_im = int(round(T_FIN * FPS)) + 1; niv = np.zeros((n_im, len(ST)), "f4"); date = [""] * n_im; phase = [""] * n_im
    serie = NV[ST].to_numpy("f4"); nj = len(serie)
    for f in range(n_im):
        t = f / FPS
        if t < T_HIVER0:                                           # l'été, puis on glisse vers le 1er novembre
            a = lisse(t, T_ETE, T_HIVER0); niv[f] = np.array(ETE) * (1 - a) + serie[0] * a; phase[f] = "ete" if t < T_ETE else "vers"
        elif t < T_HIVER1:                                         # l'hiver, jour par jour, interpolé entre les jours
            x = (t - T_HIVER0) / (T_HIVER1 - T_HIVER0) * (nj - 1); i = min(int(x), nj - 2); u = x - i
            niv[f] = serie[i] * (1 - u) + serie[i + 1] * u; date[f] = jours[i if u < 0.5 else i + 1]; phase[f] = "hiver"
        elif t < T_CATA0:
            niv[f] = serie[-1]; date[f] = jours[-1]; phase[f] = "pause"
        else:                                                      # le scénario fictif : on monte, on reste
            a = lisse(t, T_CATA0, T_CATA1); niv[f] = serie[-1] * (1 - a) + np.array([CAT[k] for k in ST]) * a; phase[f] = "cata"
    # où l'eau peut arriver : le scénario fictif, relié à la rivière ; sur le cadre (2 m, puis 4 m) et sur le pourtour (5 m, puis 10 m)
    h_cat, _ = Zm.inonde1(CAT); m2 = ndimage.binary_dilation(np.isfinite(h_cat) | Zm.LIT1 | Zm.PLANS1, iterations=3)
    H1, W1 = Zm.H1 // 2 * 2, Zm.W1 // 2 * 2; m4 = m2[:H1, :W1].reshape(H1 // 2, 2, W1 // 2, 2).any((1, 3))
    z4 = Zm.Z1[:H1, :W1].reshape(H1 // 2, 2, W1 // 2, 2).mean((1, 3))
    h5, _ = M.inonde(CAT); m5 = ndimage.binary_dilation(np.isfinite(h5) | M.LIT, iterations=2); m10 = m5.reshape(M.H // 2, 2, M.W // 2, 2).any((1, 3))
    z10 = M.Z.reshape(M.H // 2, 2, M.W // 2, 2).mean((1, 3))
    # les poids des stations : à 5 m sur le cadre de la carte de Redon ; ramenés aux grilles de 4 et 10 m
    def poids(x0, y1, pas, h, w):
        jj = (x0 - M.XA + (np.arange(w) + 0.5) * pas) / 5 - 0.5; ii = (M.YB - y1 + (np.arange(h) + 0.5) * pas) / 5 - 0.5
        gi, gj = np.meshgrid(ii, jj, indexing="ij"); return np.stack([ndimage.map_coordinates(M.POIDS[k], [gi, gj], order=1, mode="nearest") for k in ST]).astype("f4")
    P4 = poids(Zm.XA, Zm.YB, 4.0, *m4.shape); P10 = poids(M.XA, M.YB, 10.0, *m10.shape)
    np.savez_compressed(f"{VD}/crue.npz", m4=m4, z4=z4.astype("f4"), p4=P4, m10=m10, z10=z10.astype("f4"), p10=P10)
    # ce que touche le scénario fictif, pour la légende ; la crue de janvier 2025, pour comparer
    BID = Zm.BID; tc = Zm.touches(h_cat); t25 = Zm.touches(Zm.R["2025"])
    st = dict(stations=ST, niv=niv.round(3).tolist(), date=date, phase=phase, ete=ETE, cat=[CAT[k] for k in ST], plus=PLUS,
              redon=ST.index("redon"), jours=jours, serie_redon=NV["redon"].round(3).tolist(), pic=str(NV["redon"].idxmax().date()), pic_redon=float(NV["redon"].max()),
              ha_cat=float(np.isfinite(h_cat).sum() * Zm.A1), ha_25=float(np.isfinite(Zm.R["2025"]).sum() * Zm.A1), bat_cat=len(tc), bat_25=len(t25),
              cadre=[Zm.XA, Zm.YA, Zm.XB, Zm.YB], lointain=[M.XA, M.YA, M.XB, M.YB], exag=EX)
    json.dump(st, open(f"{VD}/crue.json", "w"), ensure_ascii=False)
    print(f"{n_im} images ; nappe du cadre {m4.sum():_} cases de 4 m, du pourtour {m10.sum():_} de 10 m ; pic à Redon {st['pic_redon']:.2f} m le {st['pic']} ; "
          f"scénario fictif : {st['ha_cat']:.0f} ha, {st['bat_cat']} bâtiments (janvier 2025 : {st['ha_25']:.0f} ha, {st['bat_25']})".replace("_", " "), flush=True)


def blender():
    import bpy
    import numpy as np
    from mathutils import Vector
    C = json.load(open(f"{VD}/crue.json")); E = np.load(f"{VD}/crue.npz"); EX = C["exag"]; BAS = 0.10
    S = json.load(open(f"{VD}/scene.json")); S.update(dossier=VD, sans_rendu=True, sans_reperes=True, px=[1920, 1080], lointain=True, brume=[40000.0, 0.45],
                                                     texture="sol_nu.png", texture_lointain="lointain_nu.png")
    exec(open(f"{R0}/cartes/redon/redon_3d_blender.py").read(), {"SCENE": S, "__name__": "redon3d"})
    sc = bpy.context.scene; cam = sc.camera; XA, YA = C["cadre"][:2]; ns = len(C["stations"])

    def nappe(nom, m, z, P, x0, y1, pas, decal=0.0):
        """Une grille de sommets sur les cases m ; la base un peu sous zéro (BAS, contre le scintillement avec le lit peint, et decal comme le
        pourtour, plus bas que le cadre) ; une clé de forme par station ; l'altitude du sol dessous en attribut (decal compris)."""
        ny, nx = m.shape; mm = m.copy(); mm[1:, :] |= m[:-1, :]; mm[:, 1:] |= m[:, :-1]; mm[1:, 1:] |= m[:-1, :-1]   # les coins des quads retenus
        idx = -np.ones((ny, nx), np.int64); ii, jj = np.nonzero(mm); idx[ii, jj] = np.arange(ii.size)
        co = np.c_[x0 + (jj + 0.5) * pas, y1 - (ii + 0.5) * pas, np.full(ii.size, -(BAS + decal) * EX)].astype(np.float32)
        q = m[:-1, :-1]; a, b, c, d = idx[:-1, :-1][q], idx[1:, :-1][q], idx[1:, 1:][q], idx[:-1, 1:][q]; ok = (a >= 0) & (b >= 0) & (c >= 0) & (d >= 0)
        quads = np.stack([a[ok], b[ok], c[ok], d[ok]], 1)
        me = bpy.data.meshes.new(nom); me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
        me.loops.add(quads.size); me.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel()); me.polygons.add(len(quads))
        me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
        at = me.attributes.new("sol", "FLOAT", "POINT"); at.data.foreach_set("value", ((z[ii, jj] - decal) * EX).astype(np.float32))
        ob = bpy.data.objects.new(nom, me); sc.collection.objects.link(ob); ob.shape_key_add(name="base")
        for k, st in enumerate(C["stations"]):
            kb = ob.shape_key_add(name=st); kb.slider_min, kb.slider_max = -5.0, 12.0
            c2 = co.copy(); c2[:, 2] += P[k][ii, jj] * EX; kb.data.foreach_set("co", c2.ravel())
        print(f"   {nom} : {len(co):,} sommets".replace(",", " "), flush=True); return ob
    oX = C["lointain"][0] - XA; oY = C["lointain"][3] - YA; W_, H_ = C["cadre"][2] - XA, C["cadre"][3] - YA
    m10 = E["m10"].copy(); xs = oX + (np.arange(m10.shape[1]) + 0.5) * 10; ys = oY - (np.arange(m10.shape[0]) + 0.5) * 10
    m10 &= ~(((xs > 10) & (xs < W_ - 10))[None, :] & ((ys > 10) & (ys < H_ - 10))[:, None])   # le pourtour seulement : le cadre a sa nappe fine
    eaux = [nappe("eau", E["m4"], E["z4"], E["p4"], 0.0, H_, 4.0), nappe("eau du pourtour", m10, E["z10"], E["p10"], oX, oY, 10.0, decal=0.8)]
    # la matière : la profondeur (l'eau moins le sol, en mètres) en bleus, du clair au soutenu ; un peu de reflet ; la brume comme le reste
    mat = bpy.data.materials.new("eau animée"); nt = mat.node_tree or (setattr(mat, "use_nodes", True) or mat.node_tree)
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); bs.inputs["Roughness"].default_value = 0.25
    ge = nt.nodes.new("ShaderNodeNewGeometry"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "sol"
    mo = nt.nodes.new("ShaderNodeMath"); mo.operation = "SUBTRACT"; dv = nt.nodes.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = EX
    rp = nt.nodes.new("ShaderNodeValToRGB"); el = rp.color_ramp.elements; lin = lambda h: tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)) + (1.0,)
    el[0].position, el[0].color = 0.0, lin("#b4dbf7"); el[1].position, el[1].color = 2.5, lin("#1550b0")
    rp.color_ramp.interpolation = "EASE"; e2 = el.new(0.8); e2.color = lin("#5f9fe6")
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Max"].default_value = 3.0
    nt.links.new(ge.outputs["Position"], sx.inputs[0]); nt.links.new(sx.outputs["Z"], mo.inputs[0]); nt.links.new(at.outputs["Fac"], mo.inputs[1])
    nt.links.new(mo.outputs[0], dv.inputs[0]); nt.links.new(dv.outputs[0], mr.inputs["Value"]); nt.links.new(mr.outputs[0], rp.inputs["Fac"])
    for e_, p_ in zip(el, (0.0, 0.27, 1.0)): e_.position = p_
    nt.links.new(rp.outputs["Color"], bs.inputs["Base Color"])
    for ob in eaux: ob.data.materials.append(mat)
    if S.get("brume"):                                              # la même brume que le reste de la scène
        Lb, mx = S["brume"]; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        cdn = nt.nodes.new("ShaderNodeCameraData"); m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "DIVIDE"; m1.inputs[1].default_value = -Lb
        m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "EXPONENT"; m3 = nt.nodes.new("ShaderNodeMapRange"); m3.inputs["From Min"].default_value = 1; m3.inputs["From Max"].default_value = 0
        m3.inputs["To Max"].default_value = mx; em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = lin("#dfe5ec"); mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(cdn.outputs["View Distance"], m1.inputs[0]); nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(m2.outputs[0], m3.inputs["Value"])
        nt.links.new(m3.outputs[0], mix.inputs["Fac"]); nt.links.new(bs.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    # au-delà du pourtour : une grande plaine (60 km) un peu plus bas, couleur de bocage, que la brume fond dans l'horizon ; plus de bord net
    zp = float(np.percentile(np.load(f"{VD}/lointain_z.npy"), 2)) - 1.5 - 0.8        # sous les vallées, comme le pourtour (0,8 m plus bas)
    bpy.ops.mesh.primitive_plane_add(size=60000, location=(W_ / 2, H_ / 2, zp * EX)); pl = bpy.context.active_object; pl.name = "plaine"
    mp = bpy.data.materials.new("plaine"); mp.use_nodes = True; bp = next(n for n in mp.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bp.inputs["Base Color"].default_value = lin("#b7c690"); bp.inputs["Roughness"].default_value = 1.0
    if S.get("brume"):
        ntp = mp.node_tree; outp = next(n for n in ntp.nodes if n.type == "OUTPUT_MATERIAL")
        c1 = ntp.nodes.new("ShaderNodeCameraData"); d1 = ntp.nodes.new("ShaderNodeMath"); d1.operation = "DIVIDE"; d1.inputs[1].default_value = -S["brume"][0] * 0.6
        e1 = ntp.nodes.new("ShaderNodeMath"); e1.operation = "EXPONENT"; r1 = ntp.nodes.new("ShaderNodeMapRange"); r1.inputs["From Min"].default_value = 1; r1.inputs["From Max"].default_value = 0
        em1 = ntp.nodes.new("ShaderNodeEmission"); em1.inputs["Color"].default_value = lin("#dfe5ec"); mx1 = ntp.nodes.new("ShaderNodeMixShader")
        ntp.links.new(c1.outputs["View Distance"], d1.inputs[0]); ntp.links.new(d1.outputs[0], e1.inputs[0]); ntp.links.new(e1.outputs[0], r1.inputs["Value"])
        ntp.links.new(r1.outputs[0], mx1.inputs["Fac"]); ntp.links.new(bp.outputs[0], mx1.inputs[1]); ntp.links.new(em1.outputs[0], mx1.inputs[2]); ntp.links.new(mx1.outputs[0], outp.inputs["Surface"])
    pl.data.materials.append(mp)
    # les niveaux, image par image : une clé par image et par station (interpolation constante : la valeur exacte du jour)
    niv = np.array(C["niv"]); n_im = len(niv)
    for ob in eaux:
        kbs = ob.data.shape_keys.key_blocks
        for k in range(ns):
            kb = kbs[k + 1]
            for f in range(n_im): kb.value = float(niv[f, k]); kb.keyframe_insert("value", frame=f + 1)
        ak = ob.data.shape_keys.animation_data.action
        courbes = ak.fcurves if hasattr(ak, "fcurves") else [fc for l in ak.layers for s_ in l.strips for cb in s_.channelbags for fc in cb.fcurves]
        for fc in courbes:
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    # la caméra
    cible = bpy.data.objects.new("mire", None); sc.collection.objects.link(cible)
    cam.constraints.clear(); c_ = cam.constraints.new("TRACK_TO"); c_.target = cible; c_.track_axis = "TRACK_NEGATIVE_Z"; c_.up_axis = "UP_Y"
    cd = cam.data; cd.type = "PERSP"; cd.lens = 30; cd.shift_x = cd.shift_y = 0; cd.clip_start = 10; cd.clip_end = 60000
    for t, p, m in CLES:
        f = 1 + round(t * FPS); cam.location = Vector(p); cible.location = Vector(m); cam.keyframe_insert("location", frame=f); cible.keyframe_insert("location", frame=f)
    for o in (cam, cible):
        a_ = o.animation_data.action; courbes = a_.fcurves if hasattr(a_, "fcurves") else [fc for l in a_.layers for s_ in l.strips for cb in s_.channelbags for fc in cb.fcurves]
        for fc in courbes:
            for kp in fc.keyframe_points: kp.interpolation = "BEZIER"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
            fc.update()
    sc.frame_start, sc.frame_end = 1, n_im; sc.render.fps = FPS
    for nom in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):                # EEVEE : vingt fois plus rapide que Cycles, presque la même image
        try: sc.render.engine = nom; break
        except TypeError: continue
    ev = sc.eevee; ev.taa_render_samples = 4 if ESSAI else 32
    for a_, v in (("use_shadows", True), ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_raytracing", False), ("use_gtao", True), ("gtao_distance", 60.0)):
        if hasattr(ev, a_): setattr(ev, a_, v)
    sc.render.resolution_x, sc.render.resolution_y = (480, 270) if ESSAI else (1920, 1080); sc.render.film_transparent = False
    sc.render.image_settings.color_mode = "RGB"; os.makedirs(DOSSIER, exist_ok=True); sc.frame_step = 5 if ESSAI else 1
    cams = {}
    for f in range(sc.frame_start, sc.frame_end + 1, sc.frame_step):
        sc.frame_set(f); cams[f] = dict(matrice=[list(r) for r in cam.matrix_world], lens=cd.lens, capteur=cd.sensor_width, shift=[0, 0], px=[sc.render.resolution_x, sc.render.resolution_y])
    json.dump(cams, open(f"{DOSSIER}/cameras.json", "w"))
    if os.environ.get("IMAGES"):
        import time
        for f in map(int, os.environ["IMAGES"].split(",")):
            t = time.time(); sc.frame_set(f); sc.render.filepath = f"{DOSSIER}/{f:04d}.png"; bpy.ops.render.render(write_still=True); print(f"image {f} : {time.time() - t:.1f} s", flush=True)
        return
    sc.render.use_overwrite = not os.environ.get("REPRENDRE")      # REPRENDRE=1 : garder les images déjà faites, reprendre après elles
    if os.environ.get("DEPUIS"): sc.frame_start = int(os.environ["DEPUIS"])          # DEPUIS=576 : reprendre un rendu interrompu à cette image
    sc.render.filepath = f"{DOSSIER}/"; bpy.ops.render.render(animation=True); print("CRUE_OK", flush=True)


def montage():
    """Les images, les noms, la date et le niveau à Redon, une petite courbe de l'hiver avec son curseur, les légendes du récit ; vers ffmpeg."""
    import subprocess
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    C = json.load(open(f"{VD}/crue.json")); cams = json.load(open(f"{DOSSIER}/cameras.json")); D = json.load(open(f"{VD}/donnees.json")); ST = json.load(open(f"{VD}/stats.json"))
    XA, YA, XB, YB = D["cadre"]; Z = np.load(f"{VD}/relief.npy"); EX = D["exag"]
    def zsol(X, Y): return float(Z[min(max(int((YB - Y) / 2), 0), Z.shape[0] - 1), min(max(int((X - XA) / 2), 0), Z.shape[1] - 1)])
    def projette(X, Y, Cm):
        M_ = np.array(Cm["matrice"]); RX, RY = Cm["px"]; p = np.linalg.inv(M_) @ np.array([X - XA, Y - YA, zsol(X, Y) * EX, 1.0]); k = Cm["lens"] / Cm["capteur"]
        return 0.5 + p[0] / -p[2] * k, 1 - (0.5 + p[1] / -p[2] * k * RX / RY), -p[2]
    W, H = cams[next(iter(cams))]["px"]; k = W / 1920
    F = lambda s, t: ImageFont.truetype(f"{R0}/data/france/polices/avenir_{s}.ttf", max(6, int(t * k)))
    ENC, BLEU, ROUGE = (28, 39, 51), (28, 88, 181), (176, 60, 40)
    NOMS = [("Redon", 318617, 6740094, "demi", 36, ENC), ("Saint-Nicolas-de-Redon", 319705, 6739111, "demi", 24, ENC), ("Saint-Perreux", 317047, 6742099, "demi", 24, ENC),
            ("Saint-Jean-la-Poterie", 315347, 6738747, "demi", 24, ENC), ("Allaire", 312620, 6739037, "demi", 24, ENC), ("Sainte-Marie", 325142, 6744531, "demi", 22, ENC),
            ("les Bandes d'en Haut", 315765, 6740981, "demi", 22, ENC), ("l'Oust", 317200, 6737700, "demi_italique", 28, BLEU),
            ("la Vilaine", 321900, 6741000, "demi_italique", 30, BLEU), ("l'Arz", 313300, 6742900, "demi_italique", 26, BLEU)]
    tj = lambda d: T_HIVER0 + C["jours"].index(d) / (len(C["jours"]) - 1) * (T_HIVER1 - T_HIVER0)   # la seconde du film où passe ce jour
    tp = tj(C["pic"])
    RECIT = [(0.0, T_ETE, "L'été : l'eau reste dans son lit"),
             (T_HIVER0, tp - 7, "Les pluies de l'hiver : l'Oust et la Vilaine montent, les prairies basses se remplissent"),
             (tp - 6, tp + 2.5, f"Fin janvier 2025 : la crue, {C['pic_redon']:.2f} m à Redon, la plus haute depuis 2005"),
             (tp + 3, T_HIVER1 + 1, "Février : la Vilaine redescend, l'eau quitte les prairies"),
             (T_PAUSE - 1, T_CATA0 + 1, "Et si l'eau montait plus haut ?"),
             (T_CATA0 + 1, T_FIN + 1, f"Scénario fictif : {C['plus']:.0f} m de plus qu'en janvier 2025 · {C['ha_cat']:.0f} ha sous l'eau, {C['bat_cat']} bâtiments touchés")]
    MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
    jour = lambda d: f"{int(d[8:])} {MOIS[int(d[5:7]) - 1]} {d[:4]}".replace("1 ", "1er ", 1) if d[8:] == "01" else f"{int(d[8:])} {MOIS[int(d[5:7]) - 1]} {d[:4]}"
    serie = np.array(C["serie_redon"]); niv = np.array(C["niv"]); ir = C["redon"]
    out = f"{R0}/out/france/redon_grand_crue{'_essai' if ESSAI else ''}.mp4"; fps = FPS // (5 if ESSAI else 1)
    SEULES = [int(v) for v in os.environ.get("SEULES", "").split(",") if v]          # SEULES=1,575 : ces images-là seulement, en PNG, pour vérifier
    if SEULES: cams = {str(f): cams[str(f)] for f in SEULES}
    ff = None if SEULES else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "slow", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for n, (f, Cm) in enumerate(sorted(cams.items(), key=lambda kv: int(kv[0]))):
        f = int(f); t = (f - 1) / FPS; im = Image.open(f"{DOSSIER}/{f:04d}.png").convert("RGBA"); cq = Image.new("RGBA", im.size); d = ImageDraw.Draw(cq)
        for nom, X, Y, st, ts, coul in NOMS:
            u, v, dist = projette(X, Y, Cm); x, y = u * W, v * H
            if dist <= 0: continue
            a = min(1.0, max(0.0, min(x / (0.08 * W), (W - x) / (0.08 * W), (y - 0.14 * H) / (0.08 * H), (0.80 * H - y) / (0.08 * H))))
            if a <= 0: continue
            fo = F(st, ts * min(1.5, max(1.05, 6000 / dist))); al = int(255 * a)
            d.text((x, y), nom, font=fo, fill=(*coul, al), anchor="mm", stroke_width=max(2, int(3 * k)), stroke_fill=(255, 255, 255, int(al * 0.9)))
        # le bandeau du bas : la date et le niveau à Redon, la petite courbe
        d.rounded_rectangle([20 * k, H - 150 * k, W - 20 * k, H - 18 * k], 14 * k, fill=(255, 255, 255, 222))
        ph = C["phase"][f - 1]; nr = float(niv[f - 1, ir])
        quand = {"ete": "l'été (médiane d'août)", "vers": "", "cata": "scénario fictif"}.get(ph) or jour(C["date"][f - 1])
        d.text((44 * k, H - 128 * k), quand, font=F("demi", 30), fill=ENC, anchor="la")
        d.text((44 * k, H - 82 * k), f"la Vilaine à Redon : {nr:.2f} m", font=F("medium", 26), fill=ROUGE if ph == "cata" else BLEU, anchor="la")
        gx0, gx1, gy0, gy1 = 560 * k, W - 50 * k, H - 138 * k, H - 46 * k; lo, hi = 1.5, max(C["cat"][ir], serie.max()) + 0.3
        py = lambda h: gy1 - (h - lo) / (hi - lo) * (gy1 - gy0); px = lambda i: gx0 + i / (len(serie) - 1) * (gx1 - gx0)
        for h_ in (2, 3, 4, 5, 6):
            if lo < h_ < hi: d.line([(gx0, py(h_)), (gx1, py(h_))], fill=(210, 214, 220, 255), width=1); d.text((gx0 - 8 * k, py(h_)), f"{h_} m", font=F("regular", 15), fill=(120, 126, 134), anchor="rm")
        d.line([(px(i), py(h)) for i, h in enumerate(serie)], fill=BLEU, width=max(2, int(3 * k)))
        if ph in ("hiver", "pause"):
            i_ = C["jours"].index(C["date"][f - 1]); d.ellipse([px(i_) - 7 * k, py(serie[i_]) - 7 * k, px(i_) + 7 * k, py(serie[i_]) + 7 * k], fill=BLEU, outline="white", width=int(2 * k))
            d.line([(px(i_), gy0), (px(i_), gy1)], fill=(*BLEU, 120), width=max(1, int(2 * k)))
        if ph == "cata":
            yc = py(nr); x_ = gx0
            while x_ < gx1: d.line([(x_, yc), (min(x_ + 12 * k, gx1), yc)], fill=ROUGE, width=max(2, int(3 * k))); x_ += 22 * k
        for i_, d_ in enumerate(C["jours"]):
            if d_[8:] == "01": d.text((px(i_), gy1 + 4 * k), MOIS[int(d_[5:7]) - 1], font=F("medium", 17), fill=(120, 126, 134), anchor="ma")
        # le récit, en haut, et le titre au début
        for a_, b_, txt in RECIT:
            if a_ <= t < b_:
                al = int(255 * min(1, (t - a_) / 0.6, (b_ - t) / 0.6))
                fo = F("demi", 34); tw = d.textlength(txt, font=fo)
                d.rounded_rectangle([W / 2 - tw / 2 - 24 * k, 30 * k, W / 2 + tw / 2 + 24 * k, 92 * k], 14 * k, fill=(255, 255, 255, int(al * 0.85)))
                d.text((W / 2, 61 * k), txt, font=fo, fill=(*(ROUGE if "fictif" in txt else ENC), al), anchor="mm")
        at = int(255 * min(1.0, max(0.0, (T_ETE + 0.5 - t) / 1.0)))
        if t < T_ETE + 0.5:
            d.text((44 * k, 120 * k), "Le grand Redon", font=F("demi", 64), fill=(*ENC, at), anchor="la", stroke_width=int(3 * k), stroke_fill=(246, 243, 236, at))
            d.text((46 * k, 196 * k), "l'eau qui monte, l'eau qui se retire · hiver 2024-2025", font=F("medium", 30), fill=(47, 111, 200, at), anchor="la",
                   stroke_width=int(2 * k), stroke_fill=(246, 243, 236, at))
        if t > T_FIN - 2.5:                                         # la fin : la source et les limites
            af = int(255 * min(1.0, (t - (T_FIN - 2.5)) / 0.8))
            d.text((W - 40 * k, 120 * k), "Niveaux : Hub'Eau (Redon, Avessac, Rieux, l'Île aux Pies) · relief : IGN LiDAR HD\nmodèle statique, sans digues ni pluie locale : ni PPRI ni Vigicrues",
                   font=F("regular", 20), fill=(*ENC, af), anchor="ra", align="right", stroke_width=int(2 * k), stroke_fill=(255, 255, 255, af))
        im.alpha_composite(cq)
        if SEULES: im.convert("RGB").save(f"{DOSSIER}/titre_{f:04d}.jpg", quality=90); continue
        ff.stdin.write(np.asarray(im.convert("RGB")).tobytes())
        if n % 100 == 0: print(f"{n}/{len(cams)}", flush=True)
    if ff: ff.stdin.close(); ff.wait(); print("ok", out)


try:
    import bpy  # noqa: F401
    DANS_BLENDER = True
except ImportError:
    DANS_BLENDER = False
if DANS_BLENDER: blender()
elif __name__ == "__main__":
    {"prepare": prepare, "montage": montage}[(sys.argv[1:] or ["prepare"])[0]]()
