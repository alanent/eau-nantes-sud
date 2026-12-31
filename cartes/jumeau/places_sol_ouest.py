"""Royale, Graslin, cours Cambronne, Commerce et Bourse dans la carte des revêtements (revet.webp) : quelques polygones repeints, d'après la photo aérienne et les photos de rue. Le terrain ne change pas.
Appelé par revetement.py, carte(), juste avant d'écrire l'image. A : l'image d'un carré, 2048 px pour 500 m, ligne 0 au nord ; rouge la chaussée, vert l'espace piéton, bleu 128 si c'est planté, + nature x 16, + sens de pose.
Rien n'est changé sur la chaussée ni sur ce qui est planté. Coordonnées : x vers l'est, y vers le nord, en mètres depuis Lambert 93 (354500, 6688350)."""
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES
TROTTOIR, DALLES, PAVES, BETON, HERBE, TRAM, SABLE = range(7); N = 2048; O = (354500, 6688350)
sens = lambda deg: int(round((deg % 90) / 15)) % 6
# (nom, nature, sens de pose en degrés, contour ; True : l'espace piéton est aussi étendu à tout le contour, là où la photo aérienne transparaissait)
SURFACES = [
    # place Royale : le centre en petits pavés gris foncé, entre de grandes dalles claires (limites lues sur la photo aérienne ; à l'ouest, à l'ombre, elle est supposée)
    ("royale", PAVES, 23, [(665.5, 973.), (690., 982.5), (703., 988.), (720., 947.5), (702., 940.), (684., 933.), (675., 941.), (670., 949.), (668.5, 960.), (667., 967.)], False),
    # place Graslin : petits pavés partout sur la partie piétonne (photos de rue de 2025)
    ("graslin", PAVES, 0, [(358.5, 844.), (358., 852.), (384., 850.), (384., 845.), (407., 843.), (411., 852.), (425., 849.), (429., 838.), (427., 812.), (425., 806.), (414., 806.), (410., 797.), (402., 790.5), (391., 787.), (380., 790.5), (371., 799.), (367., 809.), (357., 809.5), (357., 821.)], False),
    # place du Commerce : la moitié sud-est, entre la place et le tram puis jusqu'à Feydeau, en grandes dalles gris clair (photo aérienne et photos de rue)
    ("commerce", DALLES, 30, [(704., 795.), (707., 787.), (720., 772.), (716., 762.), (728., 756.), (738., 759.), (778., 781.), (793., 789.), (802., 799.), (794., 815.), (820., 829.), (812., 846.), (786., 841.), (766., 829.), (758., 831.), (748., 830.), (735., 830.), (728., 815.), (716., 802.)], True),
    # place de la Bourse : pavés en éventail (les bandes de dalles qui passent par les bornes sont dessinées par ajouts/places_ouest.js)
    ("bourse", PAVES, 45, [(616., 757.), (626., 758.), (637., 754.), (645., 762.), (642.5, 766.5), (652.5, 779.), (647., 787.), (633., 799.), (627., 799.), (622., 780.)], False),
    # cours Cambronne : l'allée centrale en sable clair, et son élargissement autour de la statue
    ("cambronne", SABLE, 0, [(379.6, 763.), (321.6, 714.9), (316., 713.), (300.7, 700.), (301.8, 698.4), (239.6, 646.6), (247.2, 637.4), (308., 690.5), (311., 688.), (325.5, 700.), (324.6, 703.4), (386.9, 754.3)], True)]


def retouche(nom, A):
    if nom not in CADRES: return A
    c = CADRES[nom]; k = N / (c[2] - c[0]); px = lambda p: ((p[0] + O[0] - c[0]) * k, (c[3] - p[1] - O[1]) * k); A = A.copy()
    def masque(f): im = Image.new("L", (N * 4, N * 4)); f(ImageDraw.Draw(im)); return np.asarray(im.reduce(4)) > 127
    dedans = lambda pts: any(-60 < px(p)[0] < N + 60 and -60 < px(p)[1] < N + 60 for p in pts); x4 = lambda p: tuple(4 * v for v in px(p))
    for _, nature, deg, pts, etend in SURFACES:
        if not dedans(pts): continue
        m = masque(lambda d: d.polygon([x4(p) for p in pts], fill=255)) & (A[..., 0] < 128) & (A[..., 2] < 128)
        if etend: A[..., 1][m] = 255; A[..., 0][m] = 0
        A[..., 2][m] = nature * 16 + sens(deg)
    return A
