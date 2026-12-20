"""Le survol des Bandes d'en Haut : la scène 3D de cartes/redon/redon_3d_blender.py, une caméra qui descend de la vue large vers le marais et les
Bandes, longe l'Arz et l'Oust jusqu'à leur confluence et finit sur Redon et la Vilaine. Les noms et la légende sont posés image par image.

  1. les images, dans Blender en arrière-plan (ESSAI=1 : petites, peu de passes, une image sur cinq) :
       /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/redon/redon_3d_film.py
     -> data/redon_3d/film[_essai]/0001.png…, et cameras.json (la caméra de chaque image)
  2. le montage : python cartes/redon/redon_3d_film.py   (ESSAI=1 de même)
     -> out/france/redon_bandes_3d_survol[_essai].mp4
PX=1280x720 : la taille des images ; DEPUIS=751 : ne refaire que la fin.
Dans un Blender ouvert : SCENE = …; exec(open(".../redon_3d_film.py").read()) pose la trajectoire sur la scène « Bandes d'en Haut 3D » sans rendre.
"""
import json, math, os, sys

R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")) if "__file__" in globals() else os.environ.get("DEPOT", os.getcwd())
VD = f"{R}/data/redon_3d"; ESSAI = bool(os.environ.get("ESSAI")); FPS = 25
DOSSIER = f"{VD}/film{'_essai' if ESSAI else ''}"
# la trajectoire : (seconde, position de la caméra, point regardé), en mètres depuis le coin sud-ouest du cadre (x = X − 312300, y = Y − 6737400, z grossi 4 fois)
CLES = [(0.0, (4200, -3600, 5200), (4200, 3000, 0)),          # la vue large, du sud : Allaire, Saint-Jean-la-Poterie, les vallées, Redon
        (6.0, (3300, -400, 3100), (4100, 3500, 10)),           # on descend vers le marais
        (12.0, (3000, 1700, 1150), (3900, 3600, 10)),          # au-dessus du marais, les Bandes d'en Haut à gauche
        (17.0, (3500, 2350, 800), (4500, 4100, 10)),           # le long du marais vers la confluence de l'Arz et de l'Oust
        (22.0, (4700, 1900, 1300), (5600, 3600, 10)),          # l'Oust vers Redon
        (28.0, (5600, -300, 2900), (5600, 3000, 10))]          # on remonte : Redon, la Vilaine, et tout le marais derrière
AUTO = set()                                                       # les clés aux poignées libres (sans à-coups)
DUREE = CLES[-1][0]
BRUME = 22000.0                                                    # la distance (m) où la brume a pris 63 % de ce qu'elle prendra (au plus 60 %)


def trajectoire(sc, cam):
    """Les images clés de la caméra et de son point de mire, adoucies (Bézier, départ et arrivée lents)."""
    import bpy
    from mathutils import Vector
    cible = bpy.data.objects.get("mire") or bpy.data.objects.new("mire", None)
    if cible.name not in sc.collection.objects: sc.collection.objects.link(cible)
    cam.constraints.clear(); c = cam.constraints.new("TRACK_TO"); c.target = cible; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    cd = cam.data; cd.type = "PERSP"; cd.lens = 30; cd.shift_x = cd.shift_y = 0; cd.clip_start = 10; cd.clip_end = 40000
    for o in (cam, cible): o.animation_data_clear()
    for t, p, m in CLES:
        f = 1 + round(t * FPS); cam.location = Vector(p); cible.location = Vector(m)
        cam.keyframe_insert("location", frame=f); cible.keyframe_insert("location", frame=f)
    for o in (cam, cible):
        acts = [o.animation_data.action]
        for a in acts:
            courbes = a.fcurves if hasattr(a, "fcurves") else [fc for l in a.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
            for fc in courbes:
                for i_, k in enumerate(fc.keyframe_points): k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO" if i_ in AUTO else "AUTO_CLAMPED"
                fc.update()
    sc.frame_start, sc.frame_end = 1, 1 + round(DUREE * FPS); sc.render.fps = FPS


def blender():
    import bpy
    S = json.load(open(f"{VD}/scene.json")); S.update(dossier=VD, sans_rendu=True, sans_reperes=True, px=[1920, 1080], lointain=True, brume=[BRUME, 0.6])
    g = {"SCENE": S, "__name__": "redon3d"}; exec(open(f"{R}/cartes/redon/redon_3d_blender.py").read(), g)
    sc = bpy.context.scene if bpy.app.background else bpy.context.window.scene; cam = sc.camera
    trajectoire(sc, cam)
    sc.render.image_settings.color_mode = "RGB"
    if os.environ.get("VUE") and bpy.app.background:                # VUE=nom:x,y,z,cx,cy,cz,focale : une image fixe (coordonnées de la scène), pour comparer à une photo
        from mathutils import Vector
        nom_, v_ = os.environ["VUE"].split(":"); v_ = list(map(float, v_.split(",")))
        for o in (cam, bpy.data.objects["mire"]): o.animation_data_clear()
        cam.location = Vector(v_[:3]); bpy.data.objects["mire"].location = Vector(v_[3:6]); cam.data.lens = v_[6]; cam.data.clip_start = 0.3
        sc.render.resolution_x, sc.render.resolution_y = tuple(map(int, os.environ.get("PX", "1920x1080").split("x"))); sc.cycles.samples = int(os.environ.get("PASSES", 64))
        os.makedirs(DOSSIER, exist_ok=True); sc.render.filepath = f"{DOSSIER}/vue_{nom_}.png"; bpy.ops.render.render(write_still=True); return
    if not bpy.app.background: print("trajectoire posée", sc.frame_start, sc.frame_end); return
    sc.render.resolution_x, sc.render.resolution_y = (480, 270) if ESSAI else tuple(map(int, os.environ.get("PX", "1920x1080").split("x")))
    sc.cycles.samples = 4 if ESSAI else int(os.environ.get("PASSES", 24)); sc.render.use_persistent_data = True
    if os.environ.get("MOTEUR", "").upper() == "EEVEE":           # EEVEE : bien plus rapide que Cycles, les ombres un peu moins justes
        for nom in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try: sc.render.engine = nom; break
            except TypeError: continue
        ev = sc.eevee; ev.taa_render_samples = int(os.environ.get("PASSES", 32))
        for at, v in (("use_shadows", True), ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_raytracing", False), ("use_gtao", True), ("gtao_distance", 60.0)):
            if hasattr(ev, at): setattr(ev, at, v)
        for o in sc.objects:
            if o.type == "LIGHT" and hasattr(o.data, "shadow_softness_factor"): o.data.shadow_softness_factor = 0.3
    os.makedirs(DOSSIER, exist_ok=True); sc.frame_step = 5 if ESSAI else 1
    cams = {}
    for f in range(sc.frame_start, sc.frame_end + 1, sc.frame_step):   # la caméra de chaque image : pour y poser les noms ensuite
        sc.frame_set(f); m = cam.matrix_world; cams[f] = dict(matrice=[list(r) for r in m], lens=cam.data.lens, capteur=cam.data.sensor_width, shift=[0, 0],
                                                         px=[sc.render.resolution_x, sc.render.resolution_y])
    json.dump(cams, open(f"{DOSSIER}/cameras.json", "w"))
    if os.environ.get("IMAGES"):                                    # IMAGES=1,301 : seulement ces images, pour juger le rendu et sa durée
        import time
        for f in map(int, os.environ["IMAGES"].split(",")):
            t = time.time(); sc.frame_set(f); sc.render.filepath = f"{DOSSIER}/{f:04d}.png"; bpy.ops.render.render(write_still=True)
            print(f"image {f} : {time.time() - t:.1f} s", flush=True)
        return
    if os.environ.get("DEPUIS"): sc.frame_start = int(os.environ["DEPUIS"])   # DEPUIS=751 : refaire seulement la fin
    sc.render.filepath = f"{DOSSIER}/"; bpy.ops.render.render(animation=True); print("FILM_OK", flush=True)


def montage():
    """Les images, les noms (qui suivent le relief, s'effacent au bord), la légende en bas à gauche, un titre au début ; vers ffmpeg."""
    import subprocess
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    import redon_3d_perspective as P
    cams = json.load(open(f"{DOSSIER}/cameras.json")); ST = json.load(open(f"{VD}/stats.json"))
    W, H = cams[next(iter(cams))]["px"]; k = W / 1920
    F = lambda s, t: ImageFont.truetype(f"{R}/data/france/polices/avenir_{s}.ttf", int(t * k))
    bx, by = ST["bandes"]
    NOMS = [("les Bandes d'en Haut", bx, by, "demi", 34, (28, 39, 51), True), ("le marais des Bandes", 316150, 6740650, "demi_italique", 28, (23, 74, 154), False),
            ("l'Arz", 314600, 6741500, "demi_italique", 30, (28, 88, 181), False), ("l'Oust", 316560, 6740300, "demi_italique", 30, (28, 88, 181), False),
            ("Redon", 318617, 6740094, "demi", 32, (28, 39, 51), True), ("Saint-Perreux", 317047, 6742099, "demi", 26, (28, 39, 51), True),
            ("Saint-Jean-la-Poterie", 315347, 6738747, "demi", 26, (28, 39, 51), True), ("la Vilaine", 320000, 6740020, "demi_italique", 28, (28, 88, 181), False),
            ("canal de Nantes à Brest", 317800, 6740240, "demi_italique", 20, (28, 88, 181), False)]
    BLEU_ETE, BLEUS, BORD25 = (47, 111, 200), [(207, 230, 247), (162, 204, 239), (112, 169, 227)], (168, 64, 42)
    out = f"{R}/out/france/redon_bandes_3d_survol{'_essai' if ESSAI else ''}.mp4"; fps = FPS // (5 if ESSAI else 1)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "slow", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n_im = len(cams)
    for n, (f, C) in enumerate(sorted(cams.items(), key=lambda kv: int(kv[0]))):
        im = Image.open(f"{DOSSIER}/{int(f):04d}.png").convert("RGBA"); calque = Image.new("RGBA", im.size); d = ImageDraw.Draw(calque)
        t = (int(f) - 1) / FPS
        for nom, X, Y, st, ts, coul, epingle in NOMS:
            u, v, dist = P.projette(X, Y, cam=C); x, y = u * W, v * H
            if dist <= 0: continue
            a = min(1.0, max(0.0, min(x / (0.08 * W), (W - x) / (0.08 * W), (y - 0.12 * H) / (0.08 * H), (H - y) / (0.12 * H))))   # s'efface près des bords
            taille = ts * min(1.25, max(0.75, 2600 / dist))         # plus grand de près
            if a <= 0: continue
            fo = F(st, taille); al = int(255 * a)
            if epingle:
                d.line([(x, y), (x, y - 26 * k)], fill=(*coul, al), width=max(1, int(2 * k))); d.ellipse([x - 4 * k, y - 4 * k, x + 4 * k, y + 4 * k], fill=(*coul, al), outline=(255, 255, 255, al))
                y -= 30 * k
            d.text((x, y), nom, font=fo, fill=(*coul, al), anchor="md" if epingle else "mm", stroke_width=max(2, int(3 * k)), stroke_fill=(255, 255, 255, int(al * 0.92)))
        # la légende, en bas à gauche
        x0, y0 = 30 * k, H - 150 * k; d.rounded_rectangle([x0 - 14 * k, y0 - 16 * k, x0 + 560 * k, H - 22 * k], 12 * k, fill=(255, 255, 255, 215))
        fl = F("medium", 19)
        d.rectangle([x0, y0, x0 + 40 * k, y0 + 16 * k], fill=BLEU_ETE); d.text((x0 + 54 * k, y0 + 8 * k), f"l'été : l'eau reste dans son lit ({ST['niv'][0]:.2f} m)", font=fl, fill=(28, 39, 51), anchor="lm")
        y1 = y0 + 34 * k
        for i, c in enumerate(BLEUS): d.rectangle([x0 + i * 13.3 * k, y1, x0 + (i + 1) * 13.3 * k, y1 + 16 * k], fill=c)
        d.text((x0 + 54 * k, y1 + 8 * k), f"un hiver sur deux, en plus ({ST['niv'][1]:.2f} m)", font=fl, fill=(28, 39, 51), anchor="lm")
        y2 = y1 + 34 * k; d.line([(x0, y2 + 8 * k), (x0 + 40 * k, y2 + 8 * k)], fill=BORD25, width=int(4 * k))
        d.text((x0 + 54 * k, y2 + 8 * k), f"janvier 2025 : jusqu'où l'eau est montée ({ST['niv'][2]:.2f} m)", font=fl, fill=(28, 39, 51), anchor="lm")
        # le titre, les quatre premières secondes, puis il s'efface
        at = int(255 * min(1.0, max(0.0, (5.0 - t) / 1.0)))
        if at:
            d.text((50 * k, 50 * k), "Les Bandes d'en Haut", font=F("demi", 60), fill=(28, 39, 51, at), anchor="la", stroke_width=int(3 * k), stroke_fill=(246, 243, 236, at))
            d.text((52 * k, 125 * k), "l'eau de l'été, l'eau de l'hiver · Saint-Jean-la-Poterie et Redon", font=F("medium", 30), fill=(47, 111, 200, at), anchor="la",
                   stroke_width=int(2 * k), stroke_fill=(246, 243, 236, at))
        im.alpha_composite(calque); ff.stdin.write(np.asarray(im.convert("RGB")).tobytes())
        if n % 50 == 0: print(f"{n}/{n_im}", flush=True)
    ff.stdin.close(); ff.wait(); print("ok", out)


if "bpy" in sys.modules or __name__ == "__main__" and "--" not in sys.argv and os.path.basename(sys.executable).lower().startswith("blender"):
    blender()
elif __name__ == "__main__":
    montage()
