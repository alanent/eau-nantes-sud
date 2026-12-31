"""Bouffay, Écluse, Saint-Pierre, Maréchal-Foch et Aristide-Briand dans la carte des revêtements (revet.webp) : quelques polygones repeints. Le terrain, les bordures et la circulation ne changent pas.
Appelé par revetement.py, carte(), juste avant d'écrire l'image. A : l'image d'un carré, 2048 px pour 500 m, ligne 0 au nord ; rouge la chaussée, vert l'espace piéton, bleu 128 si c'est planté, + nature x 16, + sens de pose.
    .venv/bin/python -I cartes/jumeau/places_sol.py [dossier]     refait seulement ces places dans les cartes déjà livrées (ou écrit dans un autre dossier, pour essayer) ; relancer ne change plus rien
Contours lus sur la photo aérienne de l'IGN (2024), pelouses de Briand d'OpenStreetMap recalées de 1,3 m sur elle. Coordonnées : x vers l'est, y vers le nord, en mètres depuis Lambert 93 (354500, 6688350).
Supposé : le damier du Bouffay sous les terrasses et dans l'ombre (à l'ouest et au nord), prolongé au même pas ; la chaussée du cours des 50-Otages là où elle est dans l'ombre."""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES
TROTTOIR, DALLES, PAVES, BETON, DAMIER_N, TRAM, SABLE, DALLES_F = range(8); N = 2048; O = (354500, 6688350)      # 4 et 7 : le damier du Bouffay et les dalles gris foncé, dessinés par REVET dans matieres.js
sens = lambda deg: int(round((deg % 90) / 15)) % 6
def repere(x, y, deg): c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return lambda u, v: (x + u * c - v * s, y + u * s + v * c)

# le cours des 50-Otages : la chaussée d'enrobé que la BD TOPO ne porte plus
CHAUSSEE_E = [(823., 1247.), (824.9, 1239.6), (826.8, 1228.), (830.4, 1210.), (832.9, 1196.), (835.2, 1185.), (839.4, 1170.2), (841.6, 1165.7), (845.3, 1158.), (848.4, 1151.2), (850.3, 1147.3), (851.5, 1143.8), (852., 1140.), (851.8, 1137.), (851.3, 1134.), (850.3, 1128.8), (849.8, 1123.), (849.7, 1118.), (850., 1112.), (851.5, 1100.), (855., 1080.), (858.4, 1065.), (861.4, 1053.), (862.8, 1047.)]
CHAUSSEE_O = [(852.4, 1047.), (850.3, 1057.), (843.4, 1087.), (841.2, 1100.), (838., 1113.), (833., 1127.), (831.5, 1130.), (831., 1137.), (831.5, 1142.), (830., 1146.), (830.2, 1156.), (831., 1166.3), (829.2, 1172.), (827.7, 1182.), (825.4, 1195.), (822.4, 1215.), (819.4, 1225.), (816.3, 1234.), (813.7, 1247.)]
PLACETTE = CHAUSSEE_E[5:20] + [(866., 1100.), (882., 1122.), (872., 1150.), (869., 1165.), (864., 1186.)]
_d = lambda l: [(x - .9, y + .9) for x, y in l]                    # OpenStreetMap est décalé d'autant à Briand, d'après la photo aérienne et le LiDAR de l'ouverture centrale
PELOUSES_BRIAND = [_d(q) for q in ([(364.3, 1296.9), (370.4, 1301.1), (372.6, 1298.), (366.4, 1293.8)], [(370.3, 1288.3), (368.2, 1291.4), (374.4, 1295.5), (376.5, 1292.5)], [(383.2, 1269.3), (389.3, 1273.5), (387.3, 1276.6), (381.1, 1272.4)], [(383.3, 1282.1), (385.4, 1279.1), (379.3, 1274.9), (377.2, 1277.9)],
    [(380.9, 1267.9), (372.7, 1279.8), (369.6, 1277.7), (377.9, 1265.8)], [(394.1, 1276.7), (385.8, 1288.8), (382.8, 1286.7), (391.2, 1274.7)], [(383.7, 1292.), (375.2, 1304.3), (372.1, 1302.2), (380.6, 1289.9)], [(370.6, 1283.1), (362., 1295.4), (359., 1293.3), (367.5, 1281.)])]
PELOUSE_FOCH = [(1370.7, 1495.7), (1373.5, 1495.9), (1376.3, 1494.9), (1379.4, 1491.9), (1381.5, 1486.7), (1384.3, 1481.2), (1386., 1477.), (1385.9, 1473.9), (1384.3, 1471.1), (1380.4, 1468.3), (1373.5, 1464.9), (1368.3, 1462.3), (1365.2, 1461.7), (1361.7, 1463.1), (1359.6, 1465.2), (1356.9, 1472.1), (1354.1, 1476.7), (1352., 1480.8), (1352.1, 1483.9), (1353.7, 1487.), (1356.9, 1488.8), (1362.4, 1491.9), (1368., 1494.7)]


# le damier du Bouffay : une seule nature (4) sur toute son étendue ; le nuanceur (damier() dans matieres.js) y dessine les bandes, à bords nets
_b = repere(1084., 960., 11.5); DAMIER = [_b(-24., -14.9), _b(24., -14.9), _b(24., 22.5), _b(-24., 22.5)]
gare = repere(1330., 1463., -64.5)
# (genre, contour, nature, sens de pose, nature ou natures d'origine à remplacer, ou None). « nature » : le revêtement de l'espace piéton ; « pave » : une chaussée pavée ; « chaussee » : enrobé ; « pelouse » : planté, au vrai contour ; « tout » : tout le contour devient piéton de cette nature
RETOUCHES = [
    ("nature", [(1050., 934.), (1050., 995.), (1100., 1000.), (1112., 985.), (1116., 962.), (1112., 951.5)], PAVES, 11.5, DALLES),
    ("nature", DAMIER, DAMIER_N, 11.5, PAVES),
    ("nature", PLACETTE, DALLES_F, 9, None),
    ("tout", [(832., 1141.), (829., 1136.5), (815., 1134.5), (803., 1132.5), (803., 1124.), (818., 1126.), (834., 1127.5)], TROTTOIR, 9, None),
    ("chaussee", CHAUSSEE_E + CHAUSSEE_O, TROTTOIR, 0, None),
    ("nature", [(1233., 1330.), (1238., 1321.), (1250., 1318.5), (1271., 1322.), (1272., 1330.), (1290., 1356.), (1262., 1362.), (1240., 1358.), (1233., 1345.)], DALLES, 9, None),
    ("pave", [(1301., 1480.), (1325., 1500.), (1385., 1525.), (1412., 1478.), (1420., 1462.), (1412., 1455.), (1384., 1452.), (1352., 1432.), (1332., 1420.), (1322., 1432.)], PAVES, 25.5, None),
    ("tout", [(1344., 1484.), (1377., 1501.), (1381., 1500.), (1394., 1474.), (1393., 1471.), (1362., 1457.), (1358., 1457.)], PAVES, 25.5, None),
    ("tout", [gare(-20, 8.3), gare(20, 8.3), gare(20, -17.7), gare(-20, -17.7)], PAVES, 25.5, None),
    ("tout", [gare(-12.8, 5.3), gare(14., 5.3), gare(14., -13.5), gare(-12.8, -13.5)], BETON, 25.5, None),
    ("tout", [gare(-20, -13.5), gare(20, -13.5), gare(20, -17.7), gare(-20, -17.7)], DALLES, 25.5, None),
    ("pelouse", PELOUSE_FOCH, TROTTOIR, 0, None),
    ("nature", [(354., 1301.), (373., 1314.), (400., 1275.), (383., 1260.)], DALLES, 34.7, (TROTTOIR, DALLES, SABLE)),
    ("pave", [(350.5, 1299.5), (361., 1302.), (385., 1265.), (370., 1255.)], PAVES, 34.7, None),
    ("pave", [(372., 1304.), (380.5, 1313.), (407., 1277.), (394., 1270.)], PAVES, 34.7, None),
    *[("pelouse", q, DALLES, 34.7, None) for q in PELOUSES_BRIAND]]


def retouche(nom, A):
    if nom not in CADRES: return A
    c = CADRES[nom]; k = N / (c[2] - c[0]); x4 = lambda p: (4 * (p[0] + O[0] - c[0]) * k, 4 * (c[3] - p[1] - O[1]) * k); A = A.copy()
    for genre, pts, nature, deg, avant in RETOUCHES:
        q = [x4(p) for p in pts]; x0, y0 = (max(0, int(min(p[i] for p in q) // 4) - 1) for i in (0, 1)); x1, y1 = (min(N, int(max(p[i] for p in q) // 4) + 2) for i in (0, 1))
        if x0 >= x1 or y0 >= y1: continue
        im = Image.new("L", (4 * (x1 - x0), 4 * (y1 - y0))); ImageDraw.Draw(im).polygon([(a - 4 * x0, b - 4 * y0) for a, b in q], fill=255); p = np.asarray(im.reduce(4)).astype(int); m = p > 127; Z = A[y0:y1, x0:x1]; R, G, B = (Z[..., i] for i in range(3)); b = np.uint8(nature * 16 + sens(deg))
        if genre == "nature": m &= (R < 128) & (G > 127); m &= True if avant is None else np.isin((B % 128) // 16, avant); B[m] = b
        elif genre == "pave": m &= R > 127; G[m] = 255; R[m] = 0; B[m] = b
        elif genre == "tout": G[:] = np.maximum(G, p); R[m] = 0; B[m] = b
        elif genre == "chaussee": R[:] = np.maximum(R, p); G[:] = np.minimum(G, 255 - p); B[m] = b
        elif genre == "pelouse": G[:] = np.maximum(G, p); R[m] = 0; B[m] = b | 128
    return A


if __name__ == "__main__":
    for n in ("v24", "v33", "v34", "v44"):
        f = f"app/site/jumeau/tuiles/{n}/revet.webp"; A = np.asarray(Image.open(f).convert("RGB")); Z = retouche(n, A); dos = f"{sys.argv[1]}/{n}/" if len(sys.argv) > 1 else os.path.dirname(f) + "/"; os.makedirs(dos, exist_ok=True); t = os.path.getsize(f)
        if (Z != A).any() or len(sys.argv) > 1:
            Image.fromarray(Z).save(dos + "revet.webp", lossless=True, method=6); p = Z[..., :2].reshape(N // 2, 2, N // 2, 2, 2).mean((1, 3)).round().astype("u1"); Image.fromarray(np.dstack([p, Z[::2, ::2, 2]])).save(dos + "revet_1024.webp", lossless=True, method=6)
        print(n, f"{(Z != A).any(-1).mean() * 25e4:.0f} m² repeints, {t // 1024} puis {os.path.getsize(dos + 'revet.webp') // 1024} Ko")
