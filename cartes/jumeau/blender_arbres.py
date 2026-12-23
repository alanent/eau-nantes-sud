"""Les modèles d'arbres de la maquette, fabriqués par Blender, sans image téléchargée :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_arbres.py -- essai
Sorties, dans data/jumeau/ile/<cadre>/ : arbres.glb (objets « <type>_0 » proche, « _1 » moyen, « _2 » loin) et arbres_atlas.png.
Chaque modèle : pied en (0,0,0), hauteur 1, couronne de rayon 1 ; la page le multiplie par (rayon, rayon, hauteur). Il est dessiné à ses proportions
habituelles (H/R de TYPES) puis ramené à 1, pour que les feuilles ne soient presque pas étirées.
L'atlas (1024 x 1280) : en haut 8 rameaux (rendus ici, feuille par feuille), au milieu les vues de loin de chaque arbre, puis les écorces, et en bas les
rameaux du saule, du séquoia et du peuplier avec l'écorce du séquoia. ARBRES_SORTIE=<dossier/> écrit ailleurs, pour essayer."""
import json, math, os, struct, sys, time
import bpy, numpy as np
from mathutils import Matrix, Vector

t0 = time.time(); R_ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); CADRE = (sys.argv[sys.argv.index("--") + 1:] or ["essai"])[0]
S_ = os.environ.get("ARBRES_SORTIE") or f"{R_}/data/jumeau/ile/{CADRE}/"; TMP = os.environ.get("TMPDIR", "/tmp") + "/arbres_"; N, NY = 1024, 1280; rng = np.random.default_rng(11)
#            H/R  bas de couronne, forme (rayon selon la hauteur 0..1 dans la couronne), touffes, rayon des touffes, rameau, touffe, écorce, teinte (r, v, b)
TYPES = {
    "rond":     dict(hr=2.3, bas=.24, forme=[(0, .55), (.18, .9), (.42, 1), (.7, .84), (.88, .55), (1, .22)], n=44, rt=.29, ram=0, touf=3, ec=0, t=(1.0, 1.0, .95)),
    "haut":     dict(hr=4.0, bas=.20, forme=[(0, .5), (.2, .92), (.42, 1), (.68, .8), (.88, .48), (1, .15)], n=46, rt=.32, ram=0, touf=3, ec=0, t=(.92, 1.0, .85)),
    "platane":  dict(hr=3.1, bas=.27, forme=[(0, .45), (.2, .9), (.5, 1), (.75, .85), (.92, .52), (1, .25)], n=46, rt=.29, ram=1, touf=3, ec=1, t=(1.06, 1.04, .9)),
    "bouleau":  dict(hr=4.2, bas=.18, forme=[(0, .6), (.25, 1), (.5, .85), (.78, .5), (1, .1)], n=40, rt=.30, ram=2, touf=2, ec=2, t=(1.1, 1.06, .85), fin=True),
    "peuplier": dict(hr=9.0, bas=.045, forme=[(0, .34), (.07, .66), (.22, .92), (.42, 1), (.64, .84), (.84, .52), (.95, .24), (1, .07)], ram=10, touf=10, ec=0, t=(.95, 1.0, .86)),      # peuplier d'Italie : une colonne, feuillue dès le bas
    "pin":      dict(hr=3.0, bas=.42, forme=[(0, .6), (.3, 1), (.65, .9), (1, .35)], n=19, rt=.36, ram=5, touf=5, ec=3, t=(.95, 1.0, .95), plat=.6),
    "conifere": dict(hr=3.4, bas=.085, forme=[(0, .66), (.07, .93), (.19, 1), (.38, .86), (.58, .64), (.78, .39), (.92, .18), (1, .04)], ram=9, touf=9, ec=4, t=(1.18, 1.18, 1.1)),      # séquoia : cône ample, gros tronc rouge
    "jeune":    dict(hr=3.4, bas=.33, forme=[(0, .4), (.25, .95), (.5, 1), (.78, .7), (1, .15)], n=22, rt=.36, ram=0, touf=3, ec=0, t=(1.12, 1.1, .85), fin=True),
    "buisson":  dict(hr=1.7, bas=.02, forme=[(0, .8), (.35, 1), (.7, .85), (1, .35)], n=16, rt=.40, ram=3, touf=3, ec=0, t=(.95, .98, .9)),
    "haie":     dict(hr=1.5, ram=3, touf=3, ec=0, t=(.82, .9, .78)),
    "palmier":  dict(hr=2.0, ram=6, touf=6, ec=3, t=(1, 1, 1)),
    "saule":    dict(hr=2.0, bas=.12, forme=[(0, .78), (.15, .97), (.38, 1), (.62, .88), (.82, .64), (1, .28)], ram=8, touf=8, ec=0, t=(1, 1, 1)),
}
NOMS = list(TYPES); LV = N // len(NOMS)                              # 85 px par vue de loin
case = lambda k: (k % 4 * 256, k // 4 * 256 if k < 8 else 1024, 256, 256)               # x, y depuis le haut, largeur, hauteur
cote = lambda k: (k * LV, 512, LV, 256); dessus = lambda k: (k * LV, 768, LV, LV); ecorce = lambda k: (k * 256, 868, 256, 156) if k < 4 else (768, 1024, 256, 256)


def uvr(c, u, v, m=1.2):                                             # (u, v) 0..1 dans une case, v vers le haut → coordonnées glTF/Blender
    x, y, w, h = c; return (x + m + u * (w - 2 * m)) / N, 1 - (y + h - m - v * (h - 2 * m)) / NY


# ---------- outils de scène ----------
def vide():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.render.threads_mode = "FIXED"; s.render.threads = 4
    s.view_settings.view_transform = "Standard"; s.render.film_transparent = True; s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA"; s.cycles.use_denoising = False
    w = bpy.data.worlds.new("m"); s.world = w; w.use_nodes = True; s.cycles.filter_width = 1.0; return s


def fond(force): next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = force; next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (1, 1, 1, 1)


def camera(vers, haut, larg, hautr, centre, d=20):                  # orthographique ; vers : direction du regard
    s = bpy.context.scene; c = bpy.data.cameras.new("c"); c.type = "ORTHO"; o = bpy.data.objects.new("c", c); s.collection.objects.link(o); s.camera = o; v = Vector(vers).normalized(); h = Vector(haut); x = v.cross(h).normalized(); h = x.cross(v)
    o.matrix_world = Matrix((x, h, -v)).transposed().to_4x4(); o.matrix_world.translation = Vector(centre) - v * d; c.ortho_scale = max(larg, hautr); c.clip_end = 100
    s.render.resolution_x, s.render.resolution_y = 1000, 1000; return o


def rendre(f, w, h, passes):
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.cycles.samples = passes; s.render.filepath = f; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f, check_existing=False); a = np.empty(w * h * 4, "f4"); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1]      # ligne 0 en haut, valeurs sRVB


def objet(nom, V, F, UV=None, C=None, NO=None, mat=None):            # F : quadrilatères ou triangles ; UV par coin, C et NO par sommet
    me = bpy.data.meshes.new(nom); me.from_pydata(V, [], F); li = np.array([l.vertex_index for l in me.loops])
    if UV is not None: me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(UV, "f4").ravel())
    if C is not None: c = np.ones((len(V), 4), "f4"); c[:, :3] = C; me.color_attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel()); me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update()
    if NO is not None: me.normals_split_custom_set_from_vertices(np.asarray(NO, float).tolist())
    o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o


# ---------- 1. les rameaux, feuille par feuille ----------
def feuille(forme):                                                  # contour (x en travers, y le long, 0..1) et axe plié
    if forme == "ovale": t = np.linspace(0, 1, 9); l = .30 * np.sin(np.pi * t ** .82) ** .85 * (1 - .15 * t); return np.r_[np.c_[-l, t], np.c_[l, t][::-1][1:-1]]
    if forme == "bouleau": return np.array([[0, 0], [-.2, .08], [-.36, .28], [-.24, .55], [-.09, .8], [0, 1], [.09, .8], [.24, .55], [.36, .28], [.2, .08]])
    if forme == "platane":
        p = [(0, 0), (-.14, .02), (-.34, -.06), (-.32, .14), (-.62, .28), (-.36, .40), (-.50, .72), (-.19, .62), (-.1, .84), (0, 1.05)]; return np.array(p + [(-x, y) for x, y in p[::-1][1:-1]])
    if forme == "peuplier": return np.array([[0, 0], [-.44, .10], [-.40, .32], [-.18, .66], [0, 1], [.18, .66], [.40, .32], [.44, .10]])
    if forme == "saule": return np.array([[0, 0], [-.075, .22], [-.095, .48], [-.055, .78], [0, 1], [.055, .78], [.095, .48], [.075, .22]])


def rameau(k):                                                       # → sommets, faces, couleurs d'un rameau dans le carré 0..1, tige en (0,5 ; 0)
    V, F, C = [], [], []
    def poly(P, c):
        n = len(V); V.extend(map(tuple, P)); F.append(tuple(range(n, n + len(P)))); C.extend([c] * len(P))
    def tige(a, b, w0, w1, c=(.10, .075, .045)):
        a, b = np.array(a), np.array(b); d = b - a; q = np.array([-d[1], d[0], 0]); q /= np.linalg.norm(q) + 1e-9; poly([a - q * w0, a + q * w0, b + q * w1, b - q * w1], c)
    def pose(P2, p, an, l, tan, pli, c):                             # une feuille : contour 2D, au point p, d'angle an, inclinée et pliée le long de sa nervure
        x = P2[:, 0] * l; y = P2[:, 1] * l; z = np.abs(x) * pli - (y / l) ** 2 * l * .25; r = np.array([[math.cos(tan[0]), 0, math.sin(tan[0])], [0, 1, 0], [-math.sin(tan[0]), 0, math.cos(tan[0])]]); q = np.c_[x, y, z] @ r.T
        ct, st = math.cos(tan[1]), math.sin(tan[1]); q = np.c_[q[:, 0], q[:, 1] * ct - q[:, 2] * st, q[:, 1] * st + q[:, 2] * ct]; ca, sa = math.cos(an), math.sin(an); q = np.c_[q[:, 0] * ca + q[:, 1] * sa, -q[:, 0] * sa + q[:, 1] * ca, q[:, 2]] + p
        ax = q[0], q[len(q) // 2]; g = np.linspace(.0, 1, len(q) // 2 + 1); m = len(q) // 2; A = [ax[0] + (ax[1] - ax[0]) * t for t in g]
        cl = np.array(c)
        for s in range(m): poly([q[s], q[s + 1], A[s + 1], A[s]], tuple(cl * .96)); poly([A[s], A[s + 1], q[(len(q) - s - 1) % len(q)], q[(len(q) - s) % len(q)]], tuple(cl * 1.05))
    vert = lambda a=.0: np.array([.105, .165, .040]) * rng.uniform(.72, 1.22) * np.array([1 + rng.uniform(-.05, .22) + a, 1, 1 + rng.uniform(-.2, .2)])
    if k == 3:                                                       # la touffe : des paquets de petites feuilles en désordre, au bord déchiré, plus sombre au fond
        P2 = feuille("ovale")
        for m in range(26):
            a = m * 2.39996; d = .37 * math.sqrt((m + .5) / 26) * rng.uniform(.85, 1.12); cx, cy = .5 + d * math.sin(a), .5 + d * math.cos(a); rr = rng.uniform(.055, .115); ton = rng.uniform(.68, 1.22); tige((.5, .5, -.1), (cx, cy, -.02), .004, .002)
            for w in range(int(20 + 190 * rr)): e = rr * math.sqrt(rng.random()); b = rng.uniform(0, 2 * math.pi); z = .06 * (1 - (e / rr) ** 2) + rng.uniform(-.03, .03); pose(P2, np.array([cx + e * math.sin(b), cy + e * math.cos(b), z]), b + rng.normal(0, .9), .058 * rng.uniform(.7, 1.2), (rng.uniform(-.8, .8), rng.uniform(-.7, .4)), rng.uniform(.1, .5), vert() * ton * (.8 + 3.5 * z))
    elif k in (0, 1, 2):                                         # feuillus : une tige, des pousses alternes, des feuilles le long ; du vide entre les pousses
        f, L, npo, nf, el = [("ovale", .080, 14, 18, 1.), ("platane", .088, 13, 14, 1.), ("bouleau", .058, 15, 20, 1.)][k]; P2 = feuille(f); ax = [np.array([.5 + .04 * math.sin(3 * t + k), .01 + .84 * t, 0]) for t in np.linspace(0, 1, 12)]
        for a, b in zip(ax, ax[1:]): tige(a, b, .0055, .004)
        for m in range(npo):
            t = .06 + .94 * m / (npo - 1); p = ax[min(int(t * 11), 10)]; s = 1 if m % 2 else -1; an = s * (rng.uniform(.65, 1.25) * (1.08 - .85 * t)); l = el * (.47 * math.sin(math.pi * min(t * .70 + .24, 1)) ** .7) * rng.uniform(.72, 1.1) + .05; z = rng.uniform(-.12, .12)
            q = p + np.array([math.sin(an) * l, math.cos(an) * l * .8 - (.16 * l if k == 2 else 0), z]); co = np.array([math.cos(an), -math.sin(an), 0]) * rng.uniform(-.09, .09) * l; cb = lambda u: p + (q - p) * u + co * math.sin(math.pi * u)
            for u in (0, .34, .67): tige(cb(u), cb(u + .33), .003, .002)
            for w in range(nf):
                u = (w + 1.2) / nf; e = 1 if w % 2 else -1; aa = an + e * rng.uniform(.35, 1.25) * (1 - .5 * u); c = cb(min(u, 1.0)) + np.array([rng.normal(0, .012), rng.normal(0, .012), rng.uniform(-.02, .03)]); pose(P2, c, aa, L * rng.uniform(.68, 1.15), (rng.uniform(-.8, .8), rng.uniform(-.7, .35)), rng.uniform(.1, .5), vert())
    elif k in (4, 7):                                                # séquoia : rameaux plats d'aiguilles, dressés sur deux rangs
        np_ = 15 if k == 4 else 30
        tige((.5, 0, 0), (.5, .93, 0), .008, .003, (.11, .06, .035))
        for m in range(np_):
            t = (m + .6) / np_; p = np.array([.5, .02 + .9 * t, 0]); s = 1 if m % 2 else -1; an = s * rng.uniform(.62, 1.0) * (1.05 - .55 * t); l = .52 * (math.sin(math.pi * min(t * .75 + .22, 1)) ** .8) * rng.uniform(.75, 1.1) + .03; d = np.array([math.sin(an), math.cos(an), 0]); z = rng.uniform(-.1, .1) if k == 4 else rng.uniform(-.2, .2); q = p + d * l + np.array([0, -.04 * l, z]); tige(p, q, .0035, .0018, (.10, .07, .035)); g = np.array([.045, .088, .038]) * rng.uniform(.75, 1.25)
            for w in range(int(l * 105)):
                u = (w + .5) / (l * 105); c = p + (q - p) * u; e = 1 if w % 2 else -1; aa = an + e * rng.uniform(.75, 1.1); ln = .058 * (1.05 - .45 * u) * rng.uniform(.8, 1.15); dd = np.array([math.sin(aa), math.cos(aa), rng.uniform(-.3, .3)]); n = np.array([dd[1], -dd[0], 0]) * .0062; gg = tuple(g * rng.uniform(.8, 1.25) * (1 + .25 * u)); poly([c - n * .6, c + n * .6, c + dd * ln * .6 + n, c + dd * ln, c + dd * ln * .6 - n], gg)
    elif k == 8:                                                     # saule : des brins souples qui retombent ensemble (le bas de l'image est leur attache), feuilles étroites, revers argenté
        P2 = feuille("saule")
        for m in range(15):
            u = .5 + .43 * ((m + .5) / 15 * 2 - 1) + rng.normal(0, .02); L = rng.uniform(.60, .97) * (1 - .55 * abs(u - .5)); w = rng.uniform(-.05, .05); z = rng.uniform(-.12, .12); B = lambda t, u=u, L=L, w=w, z=z: np.array([.5 + (u - .5) * min(1, t * 2.6) ** .6 + w * math.sin(3 * t), .01 + L * t, z]); n = int(L * 46); clair = rng.uniform(.8, 1.2)
            for i in range(9): tige(B(i / 9), B((i + 1) / 9), .0032, .002, (.13, .115, .05))
            for i in range(n):
                t = (i + 1.) / n; p = B(t); d = B(t) - B(t - .04); an = math.atan2(d[0], d[1]) + (1 if i % 2 else -1) * rng.uniform(.22, .75); g = (np.array([.105, .145, .058]) if rng.random() < .68 else np.array([.175, .20, .135])) * rng.uniform(.75, 1.2) * clair; pose(P2, p, an, rng.uniform(.085, .125), (rng.uniform(-.7, .7), rng.uniform(-.4, .3)), .15, g)
    elif k == 9:                                                     # séquoia : un plumet touffu, brins courts d'aiguilles tout le long de rameaux secondaires
        def brin(p, an, l, z, g):
            d = np.array([math.sin(an), math.cos(an), 0]); co = np.array([math.cos(an), -math.sin(an), 0]) * rng.uniform(-.12, .12) * l; n = max(6, int(l * 125)); q = lambda t: p + d * l * t + co * math.sin(2 * t) + np.array([0, 0, z * t]); tige(q(0), q(1), .003, .0014, (.13, .062, .032))
            for w in range(n):
                t = (w + .5) / n; aa = an + (1 if w % 2 else -1) * rng.uniform(.5, 1.05); ln = .036 * (1.1 - .5 * t) * rng.uniform(.75, 1.2); dd = np.array([math.sin(aa), math.cos(aa), rng.uniform(-.5, .5)]); e = np.array([dd[1], -dd[0], 0]) * .0050; c = q(t); poly([c - e * .6, c + e * .6, c + dd * ln * .6 + e, c + dd * ln, c + dd * ln * .6 - e], tuple(g * rng.uniform(.75, 1.25) * (.85 + .5 * t)))
        ax = lambda t: np.array([.5 + .05 * math.sin(2.6 * t), .01 + .80 * t, 0]); [tige(ax(i / 9), ax((i + 1) / 9), .009 - .0006 * i, .008 - .0006 * i, (.15, .07, .038)) for i in range(9)]
        for m in range(17):
            t = .10 + .90 * m / 16; p = ax(t); s = 1 if m % 2 else -1; an = s * rng.uniform(.55, 1.15) * (1.1 - .75 * t); l = .47 * math.sin(math.pi * min(t * .62 + .28, 1)) ** .7 * rng.uniform(.70, 1.12) + .04; z = rng.uniform(-.2, .2); d = np.array([math.sin(an), math.cos(an), 0]); g = np.array([.052, .088, .032]) * rng.uniform(.7, 1.35); brin(p, an, l, z, g); nb = int(3 + l * 17)
            for i in range(nb): u = (i + .7) / nb; brin(p + d * l * u * .95 + np.array([0, 0, z * u]), an + (1 if i % 2 else -1) * rng.uniform(.45, .95), (.05 + .30 * l) * (1.1 - .7 * u) * rng.uniform(.75, 1.2), rng.uniform(-.05, .05), g * rng.uniform(.85, 1.25))
    elif k == 10:                                                    # peuplier d'Italie : pousses dressées, serrées contre la tige, petites feuilles en triangle
        P2 = feuille("peuplier"); ax = lambda t: np.array([.5 + .03 * math.sin(4 * t), .01 + .86 * t, 0]); [tige(ax(i / 9), ax((i + 1) / 9), .0065 - .0004 * i, .006 - .0004 * i) for i in range(9)]
        for m in range(19):
            t = .02 + .86 * m / 18; p = ax(t); s = 1 if m % 2 else -1; an = s * rng.uniform(.22, .62) * (1.1 - .6 * t); l = min(.52 * rng.uniform(.6, 1.05), .97 - p[1]); z = rng.uniform(-.14, .14); d = np.array([math.sin(an), math.cos(an), 0]); co = np.array([-s * .10 * l, 0, 0]); B = lambda u, p=p, d=d, l=l, co=co, z=z: p + d * l * u + co * u * u + np.array([0, 0, z * u]); n = int(5 + l * 40)
            for i in range(4): tige(B(i / 4), B((i + 1) / 4), .003, .002)
            for i in range(n): u = (i + 1) / n; pose(P2, B(u) + np.array([rng.normal(0, .010), rng.normal(0, .010), rng.uniform(-.03, .03)]), an + (1 if i % 2 else -1) * rng.uniform(.4, 1.7), rng.uniform(.045, .070), (rng.uniform(-.9, .9), rng.uniform(-.8, .4)), rng.uniform(.05, .3), vert(-.05) * np.array([.92, .95, 1.1]))
    elif k == 5:                                                     # pin : bouquets d'aiguilles
        tige((.5, 0, 0), (.5, .7, 0), .012, .008, (.12, .085, .055))
        for m in range(16):
            t = rng.uniform(.15, 1); s = 1 if m % 2 else -1; p = np.array([.5, .7 * t, 0]); an = s * rng.uniform(.2, 1.3) * (1.1 - .6 * t); l = rng.uniform(.12, .33); q = p + np.array([math.sin(an) * l, math.cos(an) * l, rng.uniform(-.1, .1)]); tige(p, q, .007, .004, (.12, .085, .055)); g = np.array([.055, .100, .046]) * rng.uniform(.75, 1.25)
            for w in range(75): aa = an + rng.normal(0, .95); ln = rng.uniform(.10, .17); c = p + (q - p) * rng.uniform(.55, 1.05); dd = np.array([math.sin(aa), math.cos(aa), rng.uniform(-.5, .5)]); n = np.array([dd[1], -dd[0], 0]) * .0034; poly([c - n, c + n, c + dd * ln], tuple(g * rng.uniform(.75, 1.3)))
    else:                                                            # palmier chanvre : un éventail
        tige((.5, 0, 0), (.5, .36, 0), .011, .008, (.10, .13, .05))
        for m in range(34):
            an = -2.0 + 4.0 * m / 33 + rng.uniform(-.03, .03); l = .50 * (1 - .13 * abs(an) / 2) * rng.uniform(.93, 1.05); c = np.array([.5, .40, 0]); d = np.array([math.sin(an), math.cos(an), 0]); n = np.array([d[1], -d[0], 0]); g = np.array([.075, .125, .045]) * rng.uniform(.75, 1.3); b = c + d * l * .62; e = c + d * l + np.array([0, -.05 * l, -.02])
            poly([c, b - n * .018, e], tuple(g * .85)); poly([c, e, b + n * .018], tuple(g * 1.15))
    return np.array(V), F, np.array(C)


def matiere_couleur(nom, ombre=True):
    m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Color"; o = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfDiffuse"); nt.links.new(a.outputs["Color"], b.inputs["Color"]); nt.links.new(b.outputs[0], o.inputs["Surface"]); return m


def bave(a, n=24):                                                  # étale la couleur sous la transparence : pas de liseré sombre dans les niveaux réduits
    c = a[..., :3].copy(); p = a[..., 3] > .5
    for _ in range(n):
        s = np.zeros_like(c); w = np.zeros(p.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): q = np.roll(p, (dy, dx), (0, 1)); s += np.roll(c, (dy, dx), (0, 1)) * q[..., None]; w += q
        k = ~p & (w > 0); c[k] = s[k] / w[k][:, None]; p = p | k
    if (~p).any() and p.any(): c[~p] = c[p].mean(0)
    return np.dstack([c, a[..., 3]])


def rameaux(atlas):
    for k in range(11):
        s = vide(); fond(1.0); V, F, C = rameau(k); V = V - [.5, .5, 0]; o = objet("r", V, F, C=np.clip(C * 1.0, 0, 1), mat=matiere_couleur("r")); su = bpy.data.lights.new("s", "SUN"); su.energy = 1.1; su.angle = .6; so = bpy.data.objects.new("s", su); so.rotation_euler = (.55, .35, 0); s.collection.objects.link(so)
        camera((0, 0, -1), (0, 1, 0), 1, 1, (0, 0, 0)); a = rendre(f"{TMP}ram{k}.png", 256, 256, 48); a[..., :3] = np.clip(a[..., :3] * ((1.13, 1.13, 1.17) if k < 4 or k in (8, 10) else (1.15, 1.13, 1.08)), 0, 1); a[..., 3] = np.clip((a[..., 3] - .12) * 1.25, 0, 1); a[-3:, :, 3] *= np.r_[np.zeros(118), np.ones(20), np.zeros(118)][None]; a[:2, :, 3] = 0; a[:, :2, 3] = 0; a[:, -2:, 3] = 0
        x, y, w, h = case(k); atlas[y:y + h, x:x + w] = bave(a); print(f"rameau {k} · couvert {(a[..., 3] > .4).mean():.2f} · {time.time() - t0:.0f} s", flush=True)


def bruit(h, w, pas, g):                                             # bruit lisse qui se raccorde en largeur
    a = g.random((max(2, h // pas[0]) + 1, max(2, w // pas[1]))); a = np.c_[a, a[:, :1]]; yi = np.linspace(0, a.shape[0] - 1.001, h); xi = np.linspace(0, a.shape[1] - 1.001, w); i, j = yi.astype(int), xi.astype(int); f, e = (yi - i)[:, None], (xi - j)[None]; f = f * f * (3 - 2 * f); e = e * e * (3 - 2 * e)
    return a[i][:, j] * (1 - f) * (1 - e) + a[i][:, j + 1] * (1 - f) * e + a[i + 1][:, j] * f * (1 - e) + a[i + 1][:, j + 1] * f * e


def ecorces(atlas):
    g = np.random.default_rng(5); h, w = 156, 256
    for k in range(4):
        b = .5 * bruit(h, w, (26, 9), g) + .3 * bruit(h, w, (12, 5), g) + .2 * bruit(h, w, (5, 3), g); m = bruit(h, w, (22, 26), g) * .6 + bruit(h, w, (10, 12), g) * .4; c = np.zeros((h, w, 3))
        if k == 0: c[:] = np.array([112, 100, 86]) / 255; c *= (.45 + 1.1 * b)[..., None]                     # crevassée gris-brun
        elif k == 1: m2 = bruit(h, w, (30, 34), g) * .6 + bruit(h, w, (13, 15), g) * .4; c[:] = np.array([146, 138, 112]) / 255; c[m > .56] = np.array([112, 108, 86]) / 255; c[m2 > .60] = np.array([178, 172, 142]) / 255; c *= (.88 + .24 * b)[..., None]      # platane, plaques
        elif k == 2:                                                 # bouleau : blanc, traits noirs couchés
            c[:] = np.array([214, 210, 200]) / 255; c *= (.86 + .25 * b)[..., None]; t = bruit(h, w, (4, 30), g) * .6 + bruit(h, w, (3, 14), g) * .4; c[t > .70] *= .32
        else: c[:] = np.array([112, 84, 68]) / 255; c *= (.42 + 1.15 * b)[..., None]                           # conifère, brun-rouge
        x, y, _, _ = ecorce(k); atlas[y:y + h, x:x + w, :3] = np.clip(c, 0, 1); atlas[y:y + h, x:x + w, 3] = 1
    h = 256; f = .45 * bruit(h, w, (90, 13), g) + .35 * bruit(h, w, (60, 6), g) + .2 * bruit(h, w, (22, 3), g); c = np.array([116, 76, 60]) / 255 * (.42 + .85 * np.clip((f - .28) / .44, 0, 1) ** .8)[..., None] * (.9 + .2 * bruit(h, w, (50, 40), g))[..., None]; g_ = bruit(h, w, (70, 30), g)[..., None]; c = c * (1 - .28 * g_) + .28 * g_ * c.mean(-1, keepdims=True) * 1.15      # séquoia : fibres rouges, sillons profonds
    x, y, _, _ = ecorce(4); atlas[y:y + h, x:x + w, :3] = np.clip(c, 0, 1); atlas[y:y + h, x:x + w, 3] = 1


# ---------- 2. les arbres ----------
class Maille:
    def __init__(s): s.V, s.F, s.U, s.C, s.N, s.fe = [], [], [], [], [], []

    def carte(s, p, axe, trav, l, w, c, no, ao, tete=1.0, ombre=.75, v0=0., v1=1., cor=None):    # un rameau : pied p, vers axe, largeur selon trav ; no : normales douces
        n = len(s.V); p, axe, trav = np.asarray(p, float), np.asarray(axe, float), np.asarray(trav, float); a, b = p + axe * l * v0, p + axe * l * v1
        if np.dot(np.cross(trav, axe), no(p + axe * l * .5)) < 0: trav = -trav
        q = [a - trav * w / 2, a + trav * w / 2, b + trav * w / 2 * tete, b - trav * w / 2 * tete]; s.V += [tuple(x) for x in q]; s.fe += [n, n + 1, n + 2, n + 3]; s.N += [tuple(no(x)) for x in q]; u = rng.random() < .5
        k = [uvr(c, uu, vv) for uu, vv in ((0, v0), (1, v0), (1, v1), (0, v1))]; k = [k[1], k[0], k[3], k[2]] if u else k; s.F.append((n, n + 1, n + 2, n + 3)); s.U += k; ta = cor if cor is not None else np.ones(3); s.C += [tuple(ta * ao * ombre), tuple(ta * ao * ombre), tuple(ta * ao), tuple(ta * ao)]

    def tube(s, P, R, cotes, ec, ao=(.6, .6), boucle=1):              # tronc ou branche ; l'écorce fait l'aller-retour d'un anneau à l'autre
        P = np.asarray(P, float); n0 = len(s.V); m = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; ref = np.array([1, 0, 0]) if abs(T[0][2]) > .7 else np.array([0, 0, 1.])
        for i in range(m):
            x = np.cross(T[i], ref); x /= np.linalg.norm(x) + 1e-9; y = np.cross(T[i], x)
            for j in range(cotes): an = 2 * math.pi * j / cotes; d = x * math.cos(an) + y * math.sin(an); s.V.append(tuple(P[i] + d * R[i])); s.N.append(tuple(d)); a = ao[0] + (ao[1] - ao[0]) * i / (m - 1); s.C.append((a, a, a))
        for i in range(m - 1):
            for j in range(cotes): a, b = n0 + i * cotes + j, n0 + i * cotes + (j + 1) % cotes; s.F.append((a, b, b + cotes, a + cotes)); s.U += [uvr(ecorce(ec), uu, vv, 3) for uu, vv in ((j / cotes * boucle % 1.001, i % 2), ((j + 1) / cotes * boucle % 1.001, i % 2), ((j + 1) / cotes * boucle % 1.001, (i + 1) % 2), (j / cotes * boucle % 1.001, (i + 1) % 2))]

    def fini(s, nom, H, R, mat, niv=0):
        V = np.array(s.V) / [R, R, H]
        if s.fe: q = np.array(s.fe); rr = np.percentile(np.hypot(V[q, 0], V[q, 1]), 97.5 if niv == 0 else 86); zz = np.percentile(V[q, 2], 99.3 if niv == 0 else 95); V[:, :2] /= rr; V[:, 2] /= max(zz, .5); V[:, 2] = np.maximum(V[:, 2], 0)
        NO = np.array(s.N) * [R, R, H]; NO /= np.linalg.norm(NO, axis=1)[:, None] + 1e-9; return objet(nom, V, s.F, s.U, np.clip(s.C, 0, 1), NO, mat)


def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-9)


def feuillu(nom, q, niv, g):                                         # tronc, charpentières vers des touffes, touffes en rameaux qui rayonnent
    H = q["hr"]; bas = q["bas"] * H; hc = H - bas; plat = q.get("plat", 1); fx, fy = zip(*q["forme"]); R = lambda t: np.interp(t, fx, fy); m = Maille(); fin = .72 if q.get("fin") else 1; T = np.array(q["t"])
    # les touffes : réparties à la surface de la couronne (angle d'or), plus quelques-unes dedans ; la silhouette est bosselée, jamais une boule
    rt = q["rt"]; K = []; n = q["n"]; tirage = np.random.default_rng(abs(hash_(nom)) % 2 ** 31)
    tt = np.linspace(0, 1, 60); cum = np.cumsum(R(tt) + .12); cum = (cum - cum[0]) / (cum[-1] - cum[0])
    for k in range(n):
        t = float(np.interp((k + .5) / n, cum, tt)); an = k * 2.39996 + tirage.uniform(-.35, .35); r = R(t); inn = k % 5 == 4; rr = rt * tirage.uniform(.78, 1.22) * (.75 + .35 * r); rad = max(0, (r - rr * .82) * (tirage.uniform(.25, .6) if inn else tirage.uniform(.80, 1.10))); z = bas + rr * .55 * plat + t * (hc - rr * 1.3 * plat) + tirage.uniform(-.05, .05) * hc; K.append((np.array([math.cos(an) * rad, math.sin(an) * rad, z]), rr))
    ctr = np.array([0, 0, bas + hc * .42]); demi = np.array([1, 1, hc * .55]); ext = lambda p: (np.asarray(p) - ctr) / demi
    # tronc légèrement courbe
    cour = tirage.uniform(-.05, .05, 2); r0 = .030 * H ** .5 * 1.55 * fin * (.8 if q.get("dresse") else 1); fut = bas + hc * (.72 if not q.get("dresse") else .85); axe = lambda z: np.array([cour[0] * math.sin(z / fut * 2.2), cour[1] * math.sin(z / fut * 2.6), z])
    if nom != "buisson":
        zs = [0, .05 * H, bas * .55, bas, bas + hc * .22, bas + hc * .45, fut] if niv == 0 else [0, bas, fut]; ro = lambda z: r0 * (1.0 - .82 * (z / fut) ** 1.1); m.tube([axe(z) for z in zs], [ro(z) * (1.35 if z == 0 else 1) for z in zs], 8 if niv == 0 else 5, q["ec"], (1.0, .45))
    if niv == 0:
        cible = [(p, rr) for p, rr in K]
        for k, (p, rr) in enumerate(cible):
            if nom == "buisson": dep = np.array([p[0] * .12, p[1] * .12, 0]); zz = 0
            else: zz = np.clip(p[2] - np.hypot(p[0], p[1]) * (.75 if not q.get("dresse") else 2.6) - .12, bas * .82, fut * .97); dep = axe(zz)
            fi = p + (p - dep) * .06; mi = (dep + fi) / 2 + np.array([0, 0, -.05 * H * .4]) + tirage.uniform(-.03, .03, 3); gr = k % 3 != 1; re = r0 * (.36 if gr else .22) * (1 - .4 * zz / H); m.tube([dep, mi, fi], [re, re * .62, re * .25], 5 if gr else 3, q["ec"], (.55, .5))
    # les rameaux
    nc = {0: q.get("nc", int(round(960 / len(K)))), 1: max(2, int(round(108 / len(K))))}[niv]; c = case(q["ram"] if niv == 0 else q["touf"]); lo = {0: 1.0, 1: 2.15}[niv]
    if nom == "buisson": nc = {0: 38, 1: 6}[niv]
    if nom == "jeune": nc = {0: 34, 1: 4}[niv]
    for p, rr in K:
        dehors = unit(ext(p) + 1e-6)
        for k in range(nc):
            zu = 1 - 2 * (k + .5) / nc; an = k * 2.39996 + tirage.uniform(-.5, .5) + p[2] * 7; d = np.array([math.sqrt(max(0, 1 - zu * zu)) * math.cos(an), math.sqrt(max(0, 1 - zu * zu)) * math.sin(an), zu]); d = unit(d + .45 * dehors + [0, 0, .12 if not q.get("dresse") else .7])
            if nom == "bouleau": d = unit(d + [0, 0, -.55])
            l = lo * (rr * .55 + .16) * tirage.uniform(.75, 1.25); sortie = d
            if k % 3: ta = unit(np.cross(d, tirage.normal(size=3))); d = unit(ta + d * tirage.uniform(.0, .75) + [0, 0, .25 if nom != "bouleau" else -.6]); tr = unit(np.cross(d, sortie) + tirage.normal(0, .22, 3)); tr = unit(tr - d * np.dot(tr, d)); pied = p + sortie * rr * tirage.uniform(.45, 1.0) * [1, 1, plat] - d * l * .5
            else: tr = unit(np.cross(d, tirage.normal(size=3))); pied = p + d * rr * tirage.uniform(.1, .55) * [1, 1, plat]
            e = ext(pied + d * l * .6); prof = np.clip(np.linalg.norm(e), .2, 1.15); ao = np.clip(.32 + .48 * prof ** 1.7 + .13 * sortie[2] + .16 * np.dot(sortie, dehors) + .10 * (pied[2] - bas) / hc, .34, 1.0); no = lambda x, p=p, e0=dehors: unit(.55 * unit(ext(x)) + .55 * unit(np.asarray(x) - p) + np.array([0, 0, .22]))
            m.carte(pied, d, tr, l, l * tirage.uniform(.85, 1.05), c, no, ao, ombre=.72, cor=T * tirage.uniform(.88, 1.1) * np.array([tirage.uniform(.94, 1.1), 1, .97]))
    if niv == 1: fantome(m, nom, H)
    return m, H


CV = 1.12                                                            # les vues de loin débordent un peu du modèle : cime et bords ne sont pas coupés net


def fantome(m, nom, H, e=.86):                                       # deux vues de loin croisées au coeur du modèle : elles bouchent les trous et portent le tronc
    n = len(m.fe); o = np.array([0, 0, .0]); k = NOMS.index(nom)
    for a in (.4, .4 + math.pi / 2): t = np.array([math.cos(a), math.sin(a), 0]); m.carte(o, (0, 0, 1), t, H * .97 * CV, 2 * e * CV, cote(k), lambda x: unit([x[0], x[1], .35]), .8, ombre=1)
    del m.fe[n:]


def hash_(s): return sum(ord(c) * 131 ** i for i, c in enumerate(s))


def sequoia(nom, q, niv, g):                                         # gros tronc rouge évasé au pied, couronne en cône ample faite de plumets, bosselée, un peu tombante en bas
    H = q["hr"]; bas = q["bas"] * H; hc = H - bas; fx, fy = zip(*q["forme"]); R = lambda t: np.interp(t, fx, fy); m = Maille(); t_ = np.random.default_rng(8); T = np.array(q["t"]); c = case(q["ram"] if niv == 0 else q["touf"])
    zs, rs = ([0, .02, .06, .13, .32, .6, .85, .985], [.215, .165, .130, .112, .088, .050, .020, .004]) if niv == 0 else ([0, .06, .34], [.19, .125, .07]); m.tube([(.012 * math.sin(5 * z), .010 * math.sin(4 * z + 1), z * H) for z in zs], rs, 10 if niv == 0 else 6, q["ec"], (1.0, .5), 2 if niv == 0 else 1)
    nb = 92 if niv == 0 else 40; tt = np.linspace(0, 1, 80); cum = np.cumsum(R(tt) + .18); cum = (cum - cum[0]) / (cum[-1] - cum[0])
    for b in range(nb):
        t = float(np.interp((b + .5) / nb, cum, tt)); an = b * 2.39996 + t_.uniform(-.3, .3); L = R(t) * (1 + .10 * math.sin(an * 3 + 9 * t)) * t_.uniform(.76, 1.06); z = bas + hc * t * .97; pente = -.24 + .95 * t + t_.uniform(-.08, .08); rad = np.array([math.cos(an), math.sin(an), 0]); lat = np.array([-math.sin(an), math.cos(an), 0]); ton = t_.uniform(.84, 1.14)
        P = lambda s: np.array([0, 0, z]) + rad * L * s + np.array([0, 0, L * (pente * s + .16 * s * s)])
        if niv == 0 and t < .9: m.tube([P(0), P(.45), P(.9)], [.026 * (1.1 - t), .016 * (1.1 - t), .004], 3, q["ec"], (.45, .4))
        n = (max(8, int(6 + 11.5 * L ** .8)) if niv == 0 else 3)
        for i in range(n):
            s = .24 + .74 * ((i + t_.uniform(.2, .8)) / n) ** .8; ec_ = t_.uniform(-1, 1); p = P(s) + lat * ec_ * .20 * L * s + np.array([0, 0, t_.uniform(-.05, .07)]); d = unit(rad * (.55 + .4 * s) + lat * (ec_ * .75 + t_.uniform(-.25, .25)) + np.array([0, 0, pente * .7 + t_.uniform(-.45, .35)])); l = (t_.uniform(.25, .39) * (.50 + .55 * R(t)) if niv == 0 else t_.uniform(.52, .72) * (.35 + .72 * R(t)))
            tr = unit(np.cross(d, [0, 0, 1.]) + np.array([0, 0, 1.]) * t_.uniform(-1.1, 1.1)); tr = unit(tr - d * np.dot(tr, d)); e = np.clip((np.hypot(*(p + d * l * .5)[:2])) / max(R(t), .08), 0, 1.15); ao = np.clip(.30 + .52 * e ** 1.5 + .16 * t + .10 * d[2], .3, 1.) * ton
            m.carte(p - d * l * .35, d, tr, l, l * .92, c, lambda x, rad=rad: unit(.75 * rad + .35 * unit([x[0], x[1], .001]) + [0, 0, .50]), ao, ombre=.62, cor=T * np.array([t_.uniform(.94, 1.12), 1, t_.uniform(.9, 1.05)]))
    for a in (0, 1.05, 2.1): m.carte((0, 0, H * .90), (0, 0, 1), (math.cos(a), math.sin(a), 0), H * .10, .20, c, lambda x: np.array([0, 0, 1.]), 1)
    if niv == 1: fantome(m, nom, H, .92)
    return m, H


def peuplier(nom, q, niv, g):                                        # peuplier d'Italie : des branches dressées le long du tronc, chacune une flamme de feuilles ; du vert dès le bas
    H = q["hr"]; bas = q["bas"] * H; hc = H - bas; fx, fy = zip(*q["forme"]); R = lambda t: np.interp(t, fx, fy); m = Maille(); t_ = np.random.default_rng(12); T = np.array(q["t"]); c = case(q["ram"])
    axe = lambda z: np.array([.05 * math.sin(z * .55), .05 * math.sin(z * .43 + 1), z]); zs = [0, .012, .05, .2, .5, .78, .96] if niv == 0 else [0, .04, .5, .93]; ro = lambda t: .175 * (1 - t) ** .85 * (1.45 if t == 0 else 1.12 if t < .02 else 1) + .006; m.tube([axe(t * H) for t in zs], [ro(t) for t in zs], 8 if niv == 0 else 5, q["ec"], (.95, .45))
    nb = 58 if niv == 0 else 26
    for b in range(nb):
        t0_ = -.02 + .90 * ((b + .5) / nb) ** 1.08; an = b * 2.39996 + t_.uniform(-.3, .3); rad = np.array([math.cos(an), math.sin(an), 0]); lat = np.array([-math.sin(an), math.cos(an), 0]); Lz = hc * min(.30, 1.0 - t0_) * t_.uniform(.70, 1.0); ex = t_.uniform(.74, .98); ton = t_.uniform(.84, 1.14)
        def P(s): z = bas + max(t0_, -.01) * hc + Lz * s; t = (z - bas) / hc; return axe(z) * [1, 1, 1] + rad * (R(t) * ex * min(1, s * 2.3) ** .7 * .86)
        if niv == 0: m.tube([P(0), P(.3), P(.85)], [.050 * (1.05 - t0_), .032 * (1.05 - t0_), .006], 3, q["ec"], (.5, .5))
        n = 15 if niv == 0 else 4
        for i in range(n):
            s = (i + t_.uniform(.1, .9)) / n; p = P(s); t = np.clip((p[2] - bas) / hc, 0, 1); w = R(t); l = (t_.uniform(.62, .92) if niv == 0 else t_.uniform(1.25, 1.6)) * (.55 + .45 * w); ec_ = t_.uniform(-1, 1); q0 = p + lat * ec_ * .30 * w - rad * t_.uniform(-.02, .34) * w; d = unit(np.array([0, 0, 1.]) + rad * t_.uniform(-.05, .42) + lat * (ec_ * .25 + t_.uniform(-.18, .18)))
            tr = unit(lat * t_.uniform(.35, 1) + rad * t_.uniform(-1, 1)); tr = unit(tr - d * np.dot(tr, d)); haut = q0[2] + l * .62; l = l if haut < H else max(.2, l * (1 - (haut - H) / l)); e = np.clip(np.hypot(*(q0[:2] - axe(q0[2])[:2])) / max(w, .1), 0, 1.1); ao = np.clip(.40 + .48 * e + .12 * t + .10 * (s - .5), .35, 1) * ton
            m.carte(q0 - d * l * .38, d, tr, l, l * (.78 if niv == 0 else .72), c, lambda x, rad=rad: unit(.6 * rad + .45 * unit([x[0], x[1], .001]) + [0, 0, .30]), ao, ombre=.78, cor=T * np.array([t_.uniform(.92, 1.14), 1, t_.uniform(.9, 1.1)]))
    for a in (0, 1.05, 2.1): m.carte((0, 0, H * .915), (0, 0, 1), (math.cos(a), math.sin(a), 0), H * .085, .30, c, lambda x: unit([x[0], x[1], .6]), 1, cor=T)
    if niv == 1: fantome(m, nom, H, .95)
    return m, H


def saule(nom, q, niv, g):                                           # saule de rive : tronc court et fourchu, dôme large et bas, brins gris-vert qui retombent
    H = q["hr"]; bas = q["bas"] * H; hc = H - bas; fx, fy = zip(*q["forme"]); R = lambda t: np.interp(t, fx, fy); m = Maille(); t_ = np.random.default_rng(21); T = np.array(q["t"]); c = case(q["ram"]); fo = np.array([.05, -.03, .15 * H]); n = 44 if niv == 0 else 24; K = []
    m.tube([(0, 0, 0), (.02, -.01, .05 * H), fo] if niv == 0 else [(0, 0, 0), fo], [.115, .085, .080] if niv == 0 else [.10, .08], 8 if niv == 0 else 5, q["ec"], (.95, .75)); mait = [(np.array([math.cos(a) * .36, math.sin(a) * .36, H * z])) for a, z in ((.3, .50), (1.9, .58), (3.3, .47), (4.8, .55))]
    if niv == 0:
        for p in mait: m.tube([fo - [0, 0, .03], fo * .55 + p * .45 + [0, 0, .05], p], [.062, .048, .026], 6, q["ec"], (.7, .5))
    for k in range(n):
        t = (k + .5) / n; t = t ** 1.05; an = k * 2.39996 + t_.uniform(-.3, .3); w = R(t) * (1 + .09 * math.sin(3 * an + 5 * t)); rr = .29 * t_.uniform(.8, 1.2); inn = k % 6 == 5; rad = (w - rr * .8) * (t_.uniform(.3, .6) if inn else t_.uniform(.82, 1.04)); p = np.array([math.cos(an) * rad, math.sin(an) * rad, bas + hc * (.12 + .80 * t) + t_.uniform(-.04, .04)]); K.append(p)
        if niv == 0: a = min(mait, key=lambda e: np.linalg.norm(e - p)); m.tube([a, (a + p) / 2 + [0, 0, .07], p], [.022, .013, .004], 3, q["ec"], (.5, .45))
        nc = 21 if niv == 0 else 4; ton = t_.uniform(.86, 1.12)
        for i in range(nc):
            zu = 1 - 1.55 * (i + .5) / nc; b = i * 2.39996 + 7 * t; so = np.array([math.sqrt(max(0, 1 - zu * zu)) * math.cos(b), math.sqrt(max(0, 1 - zu * zu)) * math.sin(b), zu]); de = unit([p[0], p[1], .25]); so = unit(so + .55 * de); hor = unit([so[0], so[1], 0]); s0 = p + so * rr * t_.uniform(.55, 1.05); ch = t_.uniform(.35, 1.25) if zu < .55 else t_.uniform(-.10, .45); d = unit(hor * t_.uniform(.45, .9) + [0, 0, -ch] + t_.normal(0, .16, 3)); l = (t_.uniform(.40, .66) if niv == 0 else t_.uniform(.75, .95)); fond_ = s0[2] + d[2] * l
            if fond_ < .035 * H: l = max(.16, l * (s0[2] - .035 * H) / max(1e-3, -d[2] * l)) if d[2] < 0 else l
            tr = unit(np.cross(d, hor + [0, 0, .01]) + t_.normal(0, .35, 3)); tr = unit(tr - d * np.dot(tr, d)); f = s0 + d * l * .5; e = np.clip(np.hypot(f[0], f[1]) / max(R(np.clip((f[2] - bas) / hc, 0, 1)), .2), 0, 1.15); ao = np.clip(.36 + .42 * e ** 1.5 + .22 * f[2] / H + .08 * zu, .34, 1) * ton
            m.carte(s0 - d * l * .15, d, tr, l, l * (.86 if niv == 0 else .95), c, lambda x, so=so: unit(.5 * so + .6 * unit([x[0], x[1], (x[2] - .35 * H) * .9]) + [0, 0, .25]), ao, ombre=.95, cor=T * np.array([t_.uniform(.93, 1.08), 1, t_.uniform(.92, 1.08)]))
    if niv == 1: fantome(m, nom, H)
    return m, H


def haie(nom, q, niv, g):                                            # un tronçon taillé, de section presque carrée, à enchaîner ; feuillage jusqu'au sol
    H = q["hr"]; m = Maille(); t_ = np.random.default_rng(3); T = np.array(q["t"]); n = 620 if niv == 0 else 90; c = case(3); L = .52 if niv == 0 else .92
    for k in range(n):
        f = t_.random(); u, v = t_.uniform(-1, 1, 2)
        if f < .34: p, d = np.array([u * .85, v * .72, H * .93]), np.array([0, 0, 1.])
        elif f < .80: s = 1 if t_.random() < .5 else -1; p, d = np.array([u * .85, s * .78, H * (.5 + .46 * v)]), np.array([0, s, 0.])
        else: s = 1 if t_.random() < .5 else -1; p, d = np.array([s * .85, u * .74, H * (.5 + .46 * v)]), np.array([s, 0, 0.])
        dd = unit(d + t_.normal(0, .55, 3) + [0, 0, .25]); l = L * t_.uniform(.75, 1.15); p = p - dd * l * .72 - d * t_.uniform(0, .10); p[2] = max(p[2], .0); tr = unit(np.cross(dd, t_.normal(size=3))); top = p + dd * l
        if top[2] > H: p[2] -= top[2] - H
        m.carte(p, dd, tr, l, l, c, lambda x, d=d: unit(d + .35 * unit(np.asarray(x) - [0, 0, H * .5])), np.clip(.45 + .5 * p[2] / H + .12 * (d[2] > 0), .35, 1), ombre=.6, cor=T * t_.uniform(.88, 1.1))
    return m, H


def palmier(nom, q, niv, g):
    H = q["hr"]; m = Maille(); t_ = np.random.default_rng(4); zc = H * .74; m.tube([(0, 0, 0), (.02, 0, zc * .4), (0, .02, zc * .8), (0, 0, zc)], [.075, .085, .115, .06], 8 if niv == 0 else 5, q["ec"], (.9, .6)); n = 46 if niv == 0 else 24
    for k in range(n):
        t = (k + .5) / n; el = math.radians(82 - 128 * t); an = k * 2.39996; d = np.array([math.cos(an) * math.cos(el), math.sin(an) * math.cos(el), math.sin(el)]); tr = np.array([-math.sin(an), math.cos(an), 0.]); up = unit(np.cross(d, tr)); up = up if up[2] > 0 else -up; l = .98 * t_.uniform(.88, 1.02) / (1 if el < 1 else 1.7); no = lambda x, d=d: unit(d + [0, 0, .5]); vieux = t > .85; col = np.array([1.15, .95, .6]) * .8 if vieux else np.ones(3)
        for r in ((-.42, .42) if niv == 0 else (0.,)): m.carte((0, 0, zc), d, tr * math.cos(r) + up * math.sin(r), l, l * .98, case(6), no, .62 + .38 * (1 - t), ombre=.7, cor=col * t_.uniform(.85, 1.1))
    return m, H


def loin(nom, k):                                                    # deux vues de côté croisées (silhouette, tronc), et douze paquets de feuilles tournés vers le dehors : du relief vu d'en bas comme du ciel
    m = Maille(); q = TYPES[nom]; H = q["hr"]; no = lambda x: unit([x[0], x[1], (x[2] / H - .35) * 1.6 + .3]); t_ = np.random.default_rng(6)
    for a in ((0, math.pi / 3, 2 * math.pi / 3) if nom in ("conifere", "palmier") else (0, math.pi / 2)): t = np.array([math.cos(a), math.sin(a), 0]); m.carte((0, 0, 0), (0, 0, 1), t, H * CV, 2 * CV, cote(k), no, 1, ombre=1)
    if nom in ("conifere", "palmier"):                               # des disques étagés
        for z, r in (((.16, .74), (.32, .66), (.48, .52), (.64, .38), (.80, .22)) if nom == "conifere" else ((.74, 1.), (.84, .8))): m.carte((0, -r * CV, z * H), (0, 1, 0), (1, 0, 0), 2 * r * CV, 2 * r * CV, dessus(k), lambda x: unit([x[0], x[1], 1.2]), .8 + .2 * z, ombre=1)
    else:
        fx, fy = zip(*q["forme"]) if "forme" in q else ((0, 1), (1, 1)); b = q.get("bas", .0) * H; hc = H - b; lot = [(.30, i * 2 * math.pi / 5) for i in range(5)] + [(.66, .6 + i * 2 * math.pi / 5) for i in range(5)] + [(.93, 0), (.78, 2.0)]
        for t, an in lot:
            an += t_.uniform(-.2, .2); R = float(np.interp(t, fx, fy)); fl = t > .9; d = unit([math.cos(an) * (0 if fl else 1), math.sin(an) * (0 if fl else 1), (t - .32) * 1.7 if not fl else 1]); c = np.array([math.cos(an) * R * (0 if fl else .62), math.sin(an) * R * (0 if fl else .62), b + hc * (.84 if fl else t)]); l = min(1.6, 1.2 * R + .55) * t_.uniform(.9, 1.1) * (.8 if fl else 1); lz = l * (1 if fl else min(1.7, max(1, hc / 2.3))); tr = unit(np.cross([0, 0, 1.], d) if not fl else [1, 0, 0.]); up = np.cross(d, tr); m.carte(c - up * lz / 2, up, tr, lz, l, case(q["touf"]), lambda x: unit(.7 * d + .5 * no(x)), (.78 + .22 * t) * t_.uniform(.9, 1.05), ombre=.85)
    m.fe = []; V = np.array(m.V); V[:, 2] = np.clip(V[:, 2], 0, H * CV); m.V = [tuple(v) for v in V]
    return m, H


FAIRE = {"conifere": sequoia, "peuplier": peuplier, "saule": saule, "haie": haie, "palmier": palmier}


def materiau(img, plat=False):                                       # une seule matière : atlas × couleur de sommet ; plat : lumière propre, pour les vues de loin
    m = bpy.data.materials.new("arbres"); m.use_nodes = True; nt = m.node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; c = nt.nodes.new("ShaderNodeVertexColor"); c.layer_name = "Color"; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    co = [s for s in mx.inputs if s.type == "RGBA"]; nt.links.new(t.outputs["Color"], co[0]); nt.links.new(c.outputs["Color"], co[1]); so = next(s for s in mx.outputs if s.type == "RGBA"); al = nt.nodes.new("ShaderNodeMath"); al.operation = "GREATER_THAN"; al.inputs[1].default_value = .4; nt.links.new(t.outputs["Alpha"], al.inputs[0]); p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if plat:
        o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); e = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(so, e.inputs["Color"]); nt.links.new(al.outputs[0], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(e.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], o.inputs["Surface"])
    else: nt.links.new(so, p.inputs["Base Color"]); nt.links.new(al.outputs[0], p.inputs["Alpha"]); p.inputs["Roughness"].default_value = .82; p.inputs["Metallic"].default_value = 0; p.inputs["Specular IOR Level"].default_value = .3
    return m


def image(atlas, f):
    im = bpy.data.images.new("atlas", N, NY, alpha=True); im.colorspace_settings.name = "sRGB"; im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(atlas[::-1].astype("f4").ravel()); im.filepath_raw = f; im.file_format = "PNG"; im.save(); im2 = bpy.data.images.load(f, check_existing=False); im2.alpha_mode = "CHANNEL_PACKED"; bpy.data.images.remove(im); return im2


def masque_glb(f):                                                  # alphaMode MASK et double face, écrits à la main dans l'en-tête du fichier
    b = open(f, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); reste = b[20 + n:]
    for m in j["materials"]: m["alphaMode"] = "MASK"; m["alphaCutoff"] = .4; m["doubleSided"] = True
    t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4); open(f, "wb").write(b[:8] + struct.pack("<I", 20 + len(t) + len(reste)) + struct.pack("<I", len(t)) + b"JSON" + t + reste); return j


if __name__ == "__main__":
    f = f"{TMP}rameaux.npy"
    if os.path.exists(f) and "vite" in sys.argv: atlas = np.load(f)
    else: atlas = np.zeros((NY, N, 4)); rameaux(atlas); ecorces(atlas); np.save(f, atlas)
    s = vide(); fond(0); img = image(atlas, f"{TMP}atlas0.png"); mp = materiau(img, True)
    for k, nom in enumerate(NOMS):                                   # les vues de loin, prises sur le modèle proche
        m, H = FAIRE.get(nom, feuillu)(nom, TYPES[nom], 0, rng); o = m.fini(nom, H, 1, mp); s.cycles.transparent_max_bounces = 64
        o.scale = (1, 1, 2); c = camera((0, 1, 0), (0, 0, 1), 2 * CV, 2 * CV, (0, 0, CV))
        # la case est plus haute que large : on rend un carré et on le resserre
        a = rendre(f"{TMP}c.png", 372, 372, 16)
        def reduire(a, h, w): yi = np.linspace(0, a.shape[0], h + 1); xi = np.linspace(0, a.shape[1], w + 1); pm = a.copy(); pm[..., :3] *= a[..., 3:]; S = np.pad(pm.cumsum(0).cumsum(1), ((1, 0), (1, 0), (0, 0))); I = lambda y, x: (lambda i, j, fy, fx: (S[i][:, j] * (1 - fy) * (1 - fx) + S[np.minimum(i + 1, S.shape[0] - 1)][:, j] * fy * (1 - fx) + S[i][:, np.minimum(j + 1, S.shape[1] - 1)] * (1 - fy) * fx + S[np.minimum(i + 1, S.shape[0] - 1)][:, np.minimum(j + 1, S.shape[1] - 1)] * fy * fx))(y.astype(int), x.astype(int), (y % 1)[:, None, None], (x % 1)[None, :, None]); G = I(yi, xi); r = G[1:, 1:] - G[:-1, 1:] - G[1:, :-1] + G[:-1, :-1]; r /= (a.shape[0] / h) * (a.shape[1] / w); r[..., :3] /= np.maximum(r[..., 3:], 1e-4); return np.clip(r, 0, 1)
        a = reduire(a, 256, LV); a[..., 3] = np.clip(a[..., 3] * 1.15, 0, 1); a[0, :, 3] = 0; a[:, 0, 3] = 0; a[:, -1, 3] = 0; x, y, w, h = cote(k); atlas[y:y + h, x:x + w] = bave(a)
        camera((0, 0, -1), (0, 1, 0), 2 * CV, 2 * CV, (0, 0, 1)); a = rendre(f"{TMP}d.png", 372, 372, 16); a = reduire(a, LV, LV); g = np.random.default_rng(k); tr_ = bruit(LV, LV, (7, 7), g) * .6 + bruit(LV, LV, (3, 3), g) * .4; a[..., 3] = np.clip(a[..., 3] * 1.15, 0, 1) * (tr_ > .36); a[..., :3] = np.clip(a[..., :3] * (.55 + .9 * tr_)[..., None], 0, 1); a[0, :, 3] = 0; a[-1, :, 3] = 0; a[:, 0, 3] = 0; a[:, -1, 3] = 0; x, y, w, h = dessus(k); atlas[y:y + h, x:x + w] = bave(a)
        bpy.data.objects.remove(o); print(f"vue de loin {nom} · {time.time() - t0:.0f} s", flush=True)
    s = vide(); img = image(atlas, S_ + "arbres_atlas.png"); img.name = "arbres_atlas"; mat = materiau(img); bilan = {}
    for k, nom in enumerate(NOMS):
        for niv in (0, 1, 2):
            m, H = (loin(nom, k) if niv == 2 else FAIRE.get(nom, feuillu)(nom, TYPES[nom], niv, rng)); o = m.fini(f"{nom}_{niv}", H, 1, mat, niv); o.data.calc_loop_triangles(); V = np.array([v.co for v in o.data.vertices]); bilan[f"{nom}_{niv}"] = (len(o.data.loop_triangles), round(float(np.hypot(V[:, 0], V[:, 1]).max()), 2), round(float(V[:, 2].min()), 3), round(float(V[:, 2].max()), 3))
    bpy.ops.export_scene.gltf(filepath=S_ + "arbres.glb", export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_animations=False, export_apply=False)
    j = masque_glb(S_ + "arbres.glb"); print({k: v for k, v in bilan.items()}); print(j["materials"], [m["primitives"][0]["attributes"].keys() for m in j["meshes"][:1]]); print(f"arbres.glb {os.path.getsize(S_ + 'arbres.glb') / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
