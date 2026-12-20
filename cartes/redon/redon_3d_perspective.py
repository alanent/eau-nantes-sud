"""La vue en perspective des Bandes d'en Haut, nommée : le rendu de Blender (data/redon_3d/perspective_brut.png, la scène de cartes/redon/redon_3d_blender.py
vue du sud-sud-ouest, caméra dans perspective_camera.json), et par-dessus les noms, un cartouche (titre, l'eau en trois lignes), les sources.

    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/redon/redon_3d_perspective.py
        ->  data/redon_3d/perspective_brut.png (la scène avec son pourtour jusqu'à l'Île aux Pies et la brume, 3000 × 2000, 128 passes)
    python cartes/redon/redon_3d_perspective.py   ->  out/france/redon_bandes_3d_perspective.png, .jpg

projette(X, Y, z) : où tombe sur l'image un point en Lambert-93 (z : altitude réelle, grossie ici comme dans la scène), en fractions depuis le haut à gauche.
"""
import json, os, textwrap
import numpy as np

VD = "data/redon_3d"; D = json.load(open(f"{VD}/donnees.json")); XA, YA, XB, YB = D["cadre"]; EX = D["exag"]
Z = np.load(f"{VD}/relief.npy")
def zsol(X, Y): return float(Z[min(max(int((YB - Y) / 2), 0), Z.shape[0] - 1), min(max(int((X - XA) / 2), 0), Z.shape[1] - 1)])
def projette(X, Y, z=None, cam=None):
    C = cam or json.load(open(f"{VD}/perspective_camera.json")); M = np.array(C["matrice"]); RX, RY = C["px"]
    p = np.linalg.inv(M) @ np.array([X - XA, Y - YA, (zsol(X, Y) if z is None else z) * EX, 1.0]); k = C["lens"] / C["capteur"]
    if RX >= RY: u = 0.5 + p[0] / -p[2] * k - C["shift"][0]; v = 0.5 + (p[1] / -p[2] * k - C["shift"][1]) * RX / RY   # le décalage de l'objectif fait glisser l'image
    else: u = 0.5 + (p[0] / -p[2] * k - C["shift"][0]) * RY / RX; v = 0.5 + p[1] / -p[2] * k - C["shift"][1]
    return u, 1 - v, -p[2]

def rendu_blender():
    import bpy
    from mathutils import Matrix
    R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); os.chdir(R)
    S = json.load(open(f"{VD}/scene.json")); S.update(dossier=VD, sans_rendu=True, sans_reperes=True, px=[3000, 2000], lointain=True, brume=[22000.0, 0.6])
    exec(open("cartes/redon/redon_3d_blender.py").read(), {"SCENE": S, "__name__": "redon3d"})
    sc = bpy.context.scene; cam = sc.camera; C = json.load(open(f"{VD}/perspective_camera.json")); cd = cam.data
    cd.type = "PERSP"; cd.lens = C["lens"]; cd.sensor_width = C["capteur"]; cd.shift_x, cd.shift_y = C["shift"]; cd.clip_start = 10; cd.clip_end = 60000
    cam.matrix_world = Matrix(C["matrice"]); sc.render.resolution_x, sc.render.resolution_y = C["px"]
    sc.cycles.samples = int(os.environ.get("PASSES", 128)); sc.render.image_settings.color_mode = "RGB"; sc.render.filepath = f"{R}/{VD}/perspective_brut.png"
    bpy.ops.render.render(write_still=True); print("PERSPECTIVE_OK", flush=True)


try:
    import bpy  # noqa: F401
    DANS_BLENDER = True
except ImportError:
    DANS_BLENDER = False
if DANS_BLENDER and __name__ == "__main__": rendu_blender()
elif __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patheffects as pe
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Rectangle, FancyBboxPatch
    from PIL import Image
    from shapely.geometry import shape, box
    from shapely.ops import linemerge, unary_union
    ST = json.load(open(f"{VD}/stats.json")); I = Image.open(f"{VD}/perspective_brut.png").convert("RGB"); RX, RY = I.size
    P = "data/france/polices/avenir_"; pol = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
    ENCRE, GRIS, BLEU, BLEU_ETE, BLEUS, ROUGE, BORD25 = "#1c2733", "#56606a", "#1c58b5", "#2f6fc8", ["#cfe6f7", "#a2ccef", "#70a9e3"], "#c8442f", "#a8402a"
    DPI = 300; W, H = RX / DPI * 25.4, RY / DPI * 25.4                    # la feuille en mm, un pixel du rendu par point d'impression
    fig = plt.figure(figsize=(W / 25.4, H / 25.4), dpi=DPI); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    ax.imshow(np.asarray(I), extent=(0, W, 0, H), zorder=1)
    mm = lambda u, v: (u * W, (1 - v) * H); dans = lambda u, v: 0.02 < u < 0.98 and 0.25 < v < 0.97
    halo = lambda w=3.0: [pe.withStroke(linewidth=w, foreground="white", alpha=0.92)]
    def epingle(X, Y, t, fs, style="demi", haut=14, coul=ENCRE, point=True):       # le nom au-dessus du lieu, relié par un trait
        u, v, _ = projette(X, Y)
        if not dans(u, v): return
        x, y = mm(u, v)
        if point: ax.plot(x, y, "o", ms=3.2, color=coul, mec="white", mew=0.9, zorder=5)
        ax.plot([x, x], [y, y + haut], color=coul, lw=0.7, zorder=5, path_effects=halo(2))
        ax.text(x, y + haut + 1.2, t, fontproperties=pol(style, fs), color=coul, ha="center", va="bottom", zorder=6, path_effects=halo())
    # les Bandes d'en Haut, le marais, la confluence
    bx, by = ST["bandes"]; u, v, _ = projette(bx, by); x, y = mm(u, v)
    ax.plot(x, y, marker="*", ms=17, color=ROUGE, mec="white", mew=1.3, zorder=7)
    ax.plot([x, x], [y + 2, y + 13], color=ENCRE, lw=0.8, zorder=6, path_effects=halo(2))
    ax.text(x, y + 18.5, "les Bandes d'en Haut", fontproperties=pol("demi", 12.5), color=ENCRE, ha="center", va="bottom", zorder=7, path_effects=halo(3.2))
    ax.text(x, y + 14.2, f"{zsol(bx, by):.0f} m d'altitude : toujours au sec", fontproperties=pol("medium", 7.5), color=GRIS, ha="center", va="top", zorder=7, path_effects=halo())
    u, v, _ = projette(316150, 6740650); x, y = mm(u, v)
    ax.text(x, y, "le marais des Bandes", fontproperties=pol("demi_italique", 10.5), color="#174a9a", ha="center", va="center", zorder=6, path_effects=halo(3))
    ax.text(x, y - 4.2, f"sol à {ST.get('sol_marais', 2.96):.2f} m · sous l'eau {ST['jours']:.0f} jours par an en médiane (jusqu'à {ST['jours_max']:.0f})",
            fontproperties=pol("medium", 6.8), color="#174a9a", ha="center", va="center", zorder=6, path_effects=halo(2.5))
    # les rivières : leur nom posé sur le trait, à l'angle qu'il prend à l'image
    TR = [f for f in json.load(open("data/redon/troncons_hydro.geojson"))["features"] if f["geometry"]]
    for nom, cle, frac, fs in (("l'Arz", ("l'Arz",), 0.35, 11), ("l'Oust", ("l'Oust", "Rivière l'Oust"), 0.42, 12),
                               ("canal de Nantes à Brest", ("Canal de Nantes à Brest",), 0.5, 8), ("la Vilaine", ("la Vilaine", "Fleuve la Vilaine"), 0.5, 11)):
        g = linemerge(unary_union([shape(f["geometry"]) for f in TR if f["properties"].get("cpx_toponyme_de_cours_d_eau") in cle]).intersection(box(XA, YA, XB, YB)))
        if g.is_empty: continue
        l = max(getattr(g, "geoms", [g]), key=lambda l: l.length)
        for s_ in (frac, frac + 0.06, frac - 0.06, frac + 0.12):
            a, b = l.interpolate(s_ * l.length - 80), l.interpolate(s_ * l.length + 80); pa, pb = projette(a.x, a.y), projette(b.x, b.y)
            if dans(*pa[:2]) and dans(*pb[:2]): break
        else: continue
        (xa, ya), (xb, yb) = mm(*pa[:2]), mm(*pb[:2]); ang = np.degrees(np.arctan2(yb - ya, xb - xa)); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
        ax.text((xa + xb) / 2, (ya + yb) / 2 + 3.2, nom, fontproperties=pol("demi_italique", fs), color=BLEU, ha="center", va="center", rotation=ang, rotation_mode="anchor",
                zorder=6, path_effects=halo(3))
    for t, X, Y in ST["lieux"]:
        if t in ("Redon", "Saint-Perreux", "Saint-Jean-la-Poterie", "Saint-Vincent-sur-Oust", "Allaire", "Saint-Nicolas-de-Redon"):
            epingle(X, Y, t, 11 if t == "Redon" else 9.5, haut=8)
    # le cartouche, dans le ciel en haut à gauche
    x0, y0 = 12, H - 6
    ax.add_patch(FancyBboxPatch((x0 - 5, y0 - 40), 118, 44, boxstyle="round,pad=0,rounding_size=2.5", fc="white", ec="none", alpha=0.86, zorder=8))
    ax.text(x0, y0, "Les Bandes d'en Haut", fontproperties=pol("demi", 19), color=ENCRE, va="top", zorder=9)
    ax.text(x0, y0 - 9.5, "l'eau de l'été, l'eau de l'hiver", fontproperties=pol("medium", 11), color=BLEU_ETE, va="top", zorder=9)
    yy = y0 - 19; dy = 5.0; tx = x0 + 12
    ax.add_patch(Rectangle((x0, yy - 1.4), 9, 2.8, color=BLEU_ETE, zorder=9))
    ax.text(tx, yy, f"l'été, l'eau reste dans son lit : {ST['niv'][0]:.2f} m", fontproperties=pol("medium", 7.5), color=ENCRE, va="center", zorder=9)
    yy -= dy
    for i, c in enumerate(BLEUS): ax.add_patch(Rectangle((x0 + i * 3, yy - 1.4), 3, 2.8, color=c, zorder=9))
    ax.text(tx, yy, f"un hiver sur deux, elle monte à {ST['niv'][1]:.2f} m ; le bleu fonce avec la profondeur", fontproperties=pol("medium", 7.5), color=ENCRE, va="center", zorder=9)
    yy -= dy
    ax.plot([x0, x0 + 9], [yy, yy], color=BORD25, lw=1.8, zorder=9)
    ax.text(tx, yy, f"janvier 2025 : jusqu'où l'eau est montée ({ST['niv'][2]:.2f} m)", fontproperties=pol("medium", 7.5), color=ENCRE, va="center", zorder=9)
    yy -= dy
    ax.plot(x0 + 4.5, yy, "s", ms=3.5, color=ROUGE, zorder=9)
    ax.text(tx, yy, f"maisons qui ont l'eau au pied un hiver sur deux : {ST['bat_hiver']}", fontproperties=pol("medium", 7.5), color=ENCRE, va="center", zorder=9)
    ax.text(W - 8, 4, "Vue du sud-sud-ouest ; le relief grossi 4 fois, arbres et maisons 1,5 fois. Niveaux : médiane d'août (été), médiane des maxima annuels (hiver), "
            "stations de Redon, Avessac, Rieux et l'Île aux Pies (Hub'Eau).\nRelief et arbres : IGN LiDAR HD · BD TOPO · CoSIA · RPG · Blender (Cycles)",
            fontproperties=pol("regular", 5.5), color=GRIS, ha="right", va="bottom", ma="right", zorder=9, path_effects=halo(2))
    out = "out/france/redon_bandes_3d_perspective"; fig.savefig(f"{out}.png", dpi=DPI)
    Image.open(f"{out}.png").convert("RGB").save(f"{out}.jpg", quality=92); print("ok", out)
