"""L'extérieur de lieux qu'on visite et qui restaient sommaires dehors : Zénith, aérogare, Pôle Sud, Mixt, La Cigale. Un fichier par lieu dans cartes/jumeau/exterieurs/, dessiné avec les outils de blender_ville.py.
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_exterieurs.py -- zenith|aerogare|pole_sud|mixt|cigale </dev/null
Chaque fichier de lieu donne FICHE = {nom: dict(masque=[bâtiments de la BD TOPO remplacés], source=…)} et fait() -> liste de Bat, un par nom de FICHE.
Essai : vers $EXT_SORTIE/<nom>.glb et <nom>.blend (scène complète, pour cartes/jumeau/exterieurs_vues.py). Livraison, avec EXT_LIVRE=1 : vers data/jumeau/ile/ile/emblemes_<nom>.glb et .json, un fichier par lieu pour que la page ne charge que les proches."""
import importlib, json, math, os, sys, time
import bpy, numpy as np, mathutils as mu
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ICI, os.path.join(ICI, "exterieurs")]
import blender_ville as V
R, G, B, D, COPIES, MODELES = V.R, V.G, V.B, V.D, V.COPIES, V.MODELES

if __name__ == "__main__":
    t0 = time.time(); k = sys.argv[sys.argv.index("--") + 1]; livre = bool(os.environ.get("EXT_LIVRE")); bpy.ops.wm.read_factory_settings(use_empty=True); mats = R.matieres(); N, FICHE = {}, {}
    M = importlib.import_module(k); FICHE.update(M.FICHE)
    for s in M.fait(): s = s.elague(); N[s.nom] = (s.pose(mats), s); print("   ", s.nom, N[s.nom][0], f"{time.time() - t0:.0f} s", flush=True)
    assert set(N) == set(FICHE), (set(N), set(FICHE)); P = {m: MODELES[m](m).pose(mats) for m in dict.fromkeys(n for _, n in COPIES)}; total = {e: t + sum(len(M) * P[m] for (q, m), M in COPIES.items() if q == e) for e, (t, _) in N.items()}
    f = f"{D}emblemes_{k}.glb" if livre else f"{os.environ['EXT_SORTIE']}/{k}.glb"
    if not livre:                                                        # l'essai garde la scène complète, copies comprises
        for (e, m), L in COPIES.items():
            for M in L: o = bpy.data.objects.new(f"c_{e}_{m}", bpy.data.objects[m].data); o.matrix_world = mu.Matrix(M.tolist()); bpy.context.scene.collection.objects.link(o)
        for m in P: bpy.data.objects[m].hide_render = True
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f[:-4] + ".blend"); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith("c_")]
        for m in P: bpy.data.objects[m].hide_render = False
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); G.copies(f)
    if livre:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=e, x=round(s.o[0], 2), y=round(s.o[1], 2), azimut=round(math.degrees(s.az), 2), triangles=total[e], **FICHE[e]) for e, (_, s) in N.items()]}
        J["masque"] = sorted(c for e in J["emblemes"] for c in e["masque"]); json.dump(J, open(f"{D}emblemes_{k}.json", "w"), ensure_ascii=False, indent=1)
    print("TRIANGLES", total, sum(total.values()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
