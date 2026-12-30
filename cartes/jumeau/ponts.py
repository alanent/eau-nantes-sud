"""Mesure les ponts de l'île, du centre, de la butte Sainte-Anne, de Pirmil, du nord de Rezé et de l'anneau du centre (Erdre, Malakoff, Procé) sur le nuage LiDAR (classe 17 : tabliers) : axe, bords, altitude, dévers, lampadaires ; dit où sont les piles.
    .venv/bin/python -I cartes/jumeau/ponts.py [nom...]          → data/jumeau/ile/ile/ponts.json et ponts_images/, lus par blender_ponts.py
Repère « île » : mètres depuis (354500, 6688350), x est, y nord, z altitude IGN69. Pour chaque tablier : axe [[x, y]...], coupes [[s, gauche, droite, z, dévers]...]
(s : mètres le long de l'axe ; gauche > 0, droite < 0 : bords comptés depuis l'axe ; dévers : montée vers la gauche, en m par m), piles [[s, source]...], lampes [[s, v, hauteur]...] : amas du nuage au-dessus du tablier ; mats [[s, v, hauteur, saillie, têtes, couleur]...] : éclairage public (Nantes Métropole).
Le tracé de départ vient de la BD TOPO de l'IGN. Une pile est placée par le LiDAR (points sous le tablier), la photo aérienne (balcons, socles) ou, faute de mieux,
par visée depuis des photos de rue Panoramax (à 6 m près environ) : le champ « source » le dit ; « suppose » : rien ne la montre, elle est placée par symétrie ou par alignement.
Les ouvrages droits des quartiers hors de l'île (OUVRAGES) sont des dalles, souvent biaises : une surface lisse ajustée au nuage, avec en plus bouts [[s du coin gauche, s du coin droit] au début, puis à la fin],
pied [altitude du sol devant chaque appui], ecart (médiane des écarts au nuage, en m) et marches (s où un escalier commence). remblai : s où le tablier finit et où la chaussée continue sur un remblai entre deux murs ; rue : niveau du sol au pied de ces murs, lu par sous_ponts.py. Les coupes donnent la chaussée ; les trottoirs montent de « ht » (COUPES). couverts : la galerie du CHU, un toit et non un tablier.
Avec un nom en argument, les tabliers déjà dans ponts.json sont gardés tels quels, sauf ceux de ce nom ; ni les autres images ni luminaires.json ne sont refaits.
    .venv/bin/python -I cartes/jumeau/ponts.py luminaires [inventaire.geojson]     → luminaires.json seul : les mâts déjà rangés restent, ceux des carrés de l'anneau s'ajoutent (inventaire téléchargé, ou lu dans le fichier donné)"""
import io, json, math, os, sys, time, unicodedata, urllib.parse, urllib.request
import laspy, numpy as np, pyproj, rasterio, shapely
from PIL import Image
from shapely.geometry import shape
from scipy.ndimage import map_coordinates, median_filter
from scipy.signal import savgol_filter
from scipy.spatial import cKDTree
from scipy.cluster.hierarchy import fcluster, linkage
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D, ZONES, dalles, plans

O = np.array([354500., 6688350.]); SORTIE = D + "ile/ponts.json"
L, A, P = "lidar", "photo aerienne", "visee photo de rue"
# nom, tablier, tracé de départ (Lambert 93), couloir (gauche, droite), piles (s le long du tracé de départ)
VIADUC = [(356171, 6687957), (356120, 6687943.5), (356060, 6687927.5), (356010, 6687912), (355967, 6687894), (355952, 6687887), (355920, 6687867), (355880, 6687838), (355840, 6687807)]
BRANCHE = [(355952, 6687887), (355925, 6687872.5), (355890, 6687860), (355850, 6687855.5), (355810, 6687858), (355773, 6687867)]
PONTS = [
    ("Pont Anne de Bretagne", "route", [(354545.5, 6688723.9), (354615.1, 6688598.2)], (13, -14), [(33, A), (112, A)]),
    ("Passerelle Victor Schœlcher", "passerelle", [(354909, 6688801), (354926, 6688654)], (7, -7), [(50, L), (102, L)]),
    ("Pont Haudaudine", "route", [(355374.4, 6688713.2), (355394.3, 6688515.8)], (14, -13), [(57, P), (146, P)]),
    ("Pont Général Audibert", "route", [(355816, 6688604), (355872, 6688455)], (24, 3.5), [(45, L), (112, L)]),
    ("Pont Général Audibert", "tram", [(355816, 6688604), (355872, 6688455)], (.5, -22), [(45, L), (112, L)]),
    ("Pont Aristide Briand", "route", [(356343, 6688853.5), (356444, 6688647)], (14, -14), [(3, A), (78.5, L), (152, L), (208, A)]),
    ("Pont Willy Brandt", "route", [(356841.8, 6689004.7), (356898.9, 6688795.2)], (15, -15), [(63, A), (155, A)]),
    ("Pont Résal", "rail", [(357014, 6689071), (356989, 6688738)], (9, -9), [(13, L), (78, L), (142, L), (206, L), (271, L)]),
    ("Pont Éric Tabarly", "route", [(357371, 6689063), (357398, 6688853)], (18, -16), [(144, A), (200, L)]),
    ("Pont Léopold Sédar Senghor", "route", [(357532, 6688317), (357749, 6688102)], (12, -12), [(56, P), (122, P), (188, P), (254, P)]),
    ("Pont Georges Clemenceau", "route", [(356789, 6687934), (356937, 6687630)], (14, -14), [(25, L), (109.5, L), (227.5, L), (311, A)]),
    ("Pont de Pirmil", "tram", [(356196, 6687647), (356286, 6687428)], (22, 4), [(61, L), (169, L)]),
    ("Pont de Pirmil", "route", [(356196, 6687647), (356286, 6687428)], (3, -22), [(61, L), (169, L)]),
    ("Pont de Pornic", "treillis", [(355752, 6687596), (355738, 6687341)], (8, -9), [(57.5, L), (127.5, L), (197.5, L)]),
    ("Pont des Trois Continents", "route", [(354837, 6687648), (354797, 6687357)], (16, -22), [(83, A), (207, A)]),
    ("Pont de Tbilissi", "route", [(356536, 6689095), (356450, 6689042)], (12, -13), [(47, P)]),
    ("Ponts de la Vendée", "nord", [(358274, 6689078), (358108, 6689368)], (10, -10), [(q, L) for q in (8.8, 42.3, 75.6, 109.2, 142.8, 176.2, 209.8, 243.1, 276.6, 309.1)]),
    ("Ponts de la Vendée", "centre", [(358455, 6688755), (358321, 6688987)], (10, -10), [(q, L) for q in (41.5, 74.9, 108.4, 141.9, 175.8, 209.5, 245.3)]),
    ("Ponts de la Vendée", "sud", [(358620, 6688459), (358563, 6688549)], (10, -10), [(30, A), (53.5, A), (77.3, L)]),
    ("Viaduc ferroviaire de l'île", "principal", VIADUC, (6, -6), []),
    ("Viaduc ferroviaire de l'île", "branche", BRANCHE, (6, -6), []),
    ("Pont-rail boulevard Gustave-Roch", "rail", [(355600, 6688023), (355562, 6688064)], (12, -12), []),
    ("Pont-rail ouest", "rail", [(356300, 6688011), (356362, 6688041)], (8, -8), []),
    ("Pont-rail boulevard de Gaulle", "rail", [(356608, 6688212), (356657, 6688257)], (9, -9), []),
    ("Pont-rail est", "rail", [(356900, 6688501), (356909, 6688516)], (9, -9), []),
    ("Passerelle Porthcawl", "passerelle", [(358406, 6688499), (358417, 6688432)], (4, -5), []),
    ("Passerelle promenade Europa", "passerelle", [(356620, 6688599), (356595, 6688587)], (4, -4), []),
    ("Passerelle de la cale", "passerelle", [(354168, 6688262), (354177, 6688295)], (3, -3), []),
]

# Les autres quartiers (centre-ville, butte Sainte-Anne, Pirmil) : dalles droites, souvent biaises, mesurées par dalle(). axe : deux points de départ (Lambert 93) ; couloir : (gauche, droite) ; fen : bornes en s ; coins : (s, v) gauche et
# droite au début, droite et gauche à la fin, là où le nuage ne dit pas le bord ; marches : (s, longueur, altitude du bas, gauche, droite), escalier au bout du tablier ; piles : comme plus haut, S = ni nuage ni photo nette, place supposée
S = "suppose"
OUVRAGES = [
    dict(nom="Pont sud de l'île de Versailles", tab="passerelle", axe=[(355608.3, 6690430), (355608, 6690454)], couloir=(2.6, -2.6), coins=[(1., 2.3), (1., -2.2), (21.5, -2.2), (21.5, 2.3)]),
    dict(nom="Pont Saint-Mihiel", tab="route", axe=[(355636, 6690216.3), (355683, 6690219.5)], couloir=(8, -8), piles=[(15.5, L), (31, P)]),
    dict(nom="Passage de la rue du Pont-Sauvetout", tab="route", axe=[(355210.5, 6689609.5), (355226, 6689594.5)], couloir=(12, -12.5)),
    dict(nom="Passerelles de la rue des Deux-Ponts", tab="sud", axe=[(355198, 6689561), (355211, 6689564)], couloir=(-.4, -4.6), fen=(-3, 13), marches=(13.7, 4.2, 15.95, -.3, -3.2)),
    dict(nom="Passerelles de la rue des Deux-Ponts", tab="nord", axe=[(355198, 6689561), (355211, 6689564)], couloir=(6.4, 2.6), fen=(1, 16), marches=(16.2, 3.8, 16., 5., 2.8)),
    dict(nom="Pont de la rue de Feltre", tab="route", axe=[(355195, 6689460.5), (355207, 6689464)], couloir=(10, -11.5)),
    dict(nom="Pont de l'allée des Généraux-Patton-et-Wood", tab="route", axe=[(356118, 6689418), (356133, 6689433)], couloir=(9, -9)),
    dict(nom="Pont du quai Malakoff", tab="route", axe=[(356142, 6689400), (356183, 6689416)], couloir=(-3.6, -21)),
    dict(nom="Pont-rail du canal Saint-Félix", tab="rail", axe=[(356142, 6689400), (356183, 6689416)], couloir=(15, -2.6)),
    dict(nom="Pont de la Rotonde", tab="route", axe=[(356078, 6689403), (356096, 6689361)], couloir=(9.5, -8.4), coins=[(-1., 8.7), (-1., -8.3), (16., -8.3), (16., 8.25)], piles=[(16., A)], mats=[(15.5, 6.75, 7.86, 1.2, 2, "VERT NANTAIS")]),      # jusqu'à la pile seulement : au-delà, le tablier tourne de 3° et se rétrécit (RAMPE)
    dict(nom="Pont de la Rotonde", tab="dalle ouest", axe=[(356068.44, 6689398.9), (356086.44, 6689356.9)], couloir=(2., -2.6), coins=[(-.5, 2.05), (-.5, -2.2), (14.5, -1.9), (14.5, 2.05)]),
    dict(nom="Pont du boulevard Saint-Aignan", tab="route", axe=[(353571, 6688554), (353583, 6688580)], couloir=(15, -15)),
    dict(nom="Passerelle de la carrière Misery", tab="passerelle", axe=[(353538, 6687950.5), (353564, 6687952)], couloir=(4.5, -4.5), coins=[(1., 2.9), (1., -3.8), (24.5, -3.8), (24.5, 2.9)], zone=(-4, -1.2)),
    dict(nom="Passerelle de la carrière Misery", tab="estrade", axe=[(353538, 6687950.5), (353564, 6687952)], couloir=(4.5, -4.5), coins=[(1., 2.6), (1., -1.), (21., -1.), (21., 2.6)], zone=(-.8, 2.2)),
    dict(nom="Belvédère de l'Hermitage", tab="passerelle", axe=[(353609, 6687914), (353628, 6687888)], couloir=(2.2, -1.2), coins=[(-.6, 2.), (-.6, -1.), (33.6, -1.), (33.6, 2.6)], elargi=[(19.8, 26., 3.3, -1.9)]),
    dict(nom="Pont du boulevard de la Liberté", tab="route", axe=[(352804, 6687682), (352812, 6687658)], couloir=(13, -13)),
    dict(nom="Pont de la rue Chevreul", tab="route", axe=[(352710, 6687634), (352780, 6687642)], couloir=(13, -11.6)),
    dict(nom="Passerelle du barrage de Pont-Rousseau", tab="passerelle", axe=[(355958, 6687165), (356042, 6687250)], couloir=(1.4, -1.4), coins=[(-1., 1.1), (-1., -1.1), (119., -1.1), (119., 1.1)], piles=[(29.5, L), (52.5, L), (75.5, L), (98.5, L)]),
    dict(nom="Pont des Bataillons-FFI", tab="route", axe=[(356075, 6687093), (356121, 6687155)], couloir=(11, -9.5), piles=[(21., P), (55.5, S)]),
    dict(nom="Pont Rousseau", tab="route", axe=[(356103, 6687068), (356151, 6687138)], couloir=(14, -16.5), piles=[(26., S), (53., S)]),
    dict(nom="Pont du boulevard du Général-de-Gaulle", tab="route", axe=[(355705, 6686944), (355752, 6686959)], couloir=(14, -13.5), piles=[(17., L), (35.5, L)]),
    # nord de Rezé
    dict(nom="Pont de la Morinière", tab="route", axe=[(357068, 6685746), (357025, 6685679)], couloir=(4.4, -6.6), coins=[(6.9, 3.8), (7.3, -6.2), (70.6, -5.93), (70.6, 4.)], piles=[(32.6, L), (55.5, L)]),      # la classe 17 s'arrête à 70,6 m : au-delà l'IGN compte la chaussée comme du sol, la vraie culée est une dizaine de mètres plus loin
    dict(nom="Pont du tramway de la Jaguère", tab="tram", axe=[(353739.09, 6685801.61), (353812.32, 6685817.85)], couloir=(4.6, -4.6), coins=[(4.6, 4.3), (4.6, -4.3), (75.6, -4.3), (75.6, 4.3)]),      # deux poutres en treillis de 5 à 75 m, sans pile : le nuage montre leurs membrures (blender_ponts.py)
    dict(nom="Passerelle de l'allée Adrienne-Bolland", tab="passerelle", axe=[(353748, 6685785.5), (353835, 6685779)], couloir=(2.6, -3.3), coins=[(2.8, 2.27), (2.8, -2.98), (86.2, -2.98), (86.2, 2.2)], piles=[(23.6, S), (44.5, S), (65.4, S)]),
    dict(nom="Passerelle basse de la Jaguère", tab="passerelle", axe=[(353770, 6685793), (353799, 6685793)], couloir=(1.5, -2.), coins=[(.3, 1.1), (.3, -1.35), (27.8, -1.65), (27.8, .9)]),
    dict(nom="Pont de l'avenue André-Malraux", tab="route", axe=[(355496, 6686604), (355505, 6686583)], couloir=(7.6, -7.2), coins=[(-1.6, 7.), (1.6, -6.8), (24.5, -6.8), (22.5, 7.1)]),
    dict(nom="Pont de la rue Julien-Marchais", tab="route", axe=[(355597, 6686681), (355609, 6686669)], couloir=(3.1, -2.9), coins=[(2.2, 3.2), (2.2, -2.85), (13.6, -2.85), (13.6, 3.2)]),
    dict(nom="Passerelle du square du Marchand-de-Sable", tab="passerelle", axe=[(357127, 6685720), (357132, 6685716)], couloir=(1.8, -1.8), coins=[(.1, 1.5), (.1, -1.5), (5.8, -1.5), (5.8, 1.5)]),
    dict(nom="Passerelle du parc de la Carterie", tab="passerelle", axe=[(355668, 6686171), (355673, 6686174.5)], couloir=(2, -2)),
    dict(nom="Passerelle de la Maison Radieuse", tab="passerelle", axe=[(354298.5, 6686510.9), (354314, 6686512.2)], couloir=(.5, -1.25), coins=[(.4, .5), (.4, -1.25), (15., -1.25), (15., .5)], classe=2, deg=1),      # classée « sol » ; vue de 2 à 9 m, prolongée tout droit sous les arbres jusqu'à la rive du bassin
    # anneau du centre : Procé, l'Erdre de l'île de Versailles au Petit-Port, Malakoff, la Roche ; flancs : points (s, v) de plus sur le bord gauche et le bord droit ; mats : (s, v, hauteur, saillie, têtes, couleur) lus sur le nuage, là où l'inventaire n'a pas été relevé
    dict(nom="Pont du Général-de-la-Motte-Rouge", tab="route", axe=[(355683, 6690841), (355746, 6690770)], couloir=(9, -11), deg=8, piles=[(-.4, L), (5.4, L), (87.4, L), (93.1, L)], mats=[(q, v, h, 0, 1, None) for q, h in ((-.5, 4.2), (5.1, 4.2), (32.8, 3.5), (60., 3.5), (87.6, 4.2), (93.2, 4.2)) for v in (3.1, -8.7)]),
    dict(nom="Pont du quai de Versailles", tab="route", axe=[(355626.5, 6690799), (355633.8, 6690805.8)], couloir=(13, -13)),
    dict(nom="Passerelle nord de l'île de Versailles", tab="passerelle", axe=[(355503, 6690668.5), (355540, 6690638)], couloir=(2.6, -2.6), deg=8, piles=[(21.7, L)]),
    dict(nom="Pont de la Tortière", tab="route", axe=[(356016, 6691569), (356124, 6691586)], couloir=(17, -17), piles=[(11.5, S), (71., S)], mats=[(61.8, 14.3, 8.4, 0, 1, None), (86.1, 14., 8.6, 0, 1, None)]),
    dict(nom="Passerelle de la Houssinière", tab="passerelle", axe=[(355935, 6691926), (355969, 6691966.5)], couloir=(2.2, -2.2)),
    dict(nom="Passerelle de l'embouchure du Cens", tab="passerelle", axe=[(356136.4, 6692367), (356143.5, 6692388)], couloir=(1.6, -1.6), coins=[(.2, .85), (.2, -.85), (21.6, -.85), (21.6, .85)]),
    dict(nom="Ponton du bac de l'Erdre", tab="ponton", axe=[(356185, 6692446), (356208, 6692427.5)], couloir=(3.6, -3.6), fen=(13, 32), classe=2, deg=1),
    dict(nom="Pont du boulevard du Petit-Port", tab="route", axe=[(355510.5, 6692358), (355512, 6692373.5)], couloir=(19, -19)),
    dict(nom="Pont du chemin de la Censive-du-Tertre", tab="route", axe=[(355627, 6692482), (355639, 6692478.5)], couloir=(6.3, -9.6)),
    dict(nom="Pont du parking de la Censive", tab="route", axe=[(355611.5, 6692551), (355621, 6692552.5)], couloir=(7, -7)),
    dict(nom="Pont du Cens à la Censive", tab="route", axe=[(355726.7, 6692407), (355726.3, 6692422)], couloir=(4, -4)),
    dict(nom="Pont du boulevard Amiral-Courbet", tab="route", axe=[(355614, 6690914), (355576.2, 6690949.5)], couloir=(14, -14)),      # deux passages sous un même tablier : l'IGN n'en classe que les deux bouts, et son MNT garde un trou entre eux
    dict(nom="Pont-rail ouest du boulevard de Berlin", tab="rail", axe=[(357123, 6689380), (357145, 6689405)], couloir=(8, -8)),
    dict(nom="Pont-rail est du boulevard de Berlin", tab="rail", axe=[(357255, 6689302), (357304, 6689299.5)], couloir=(9, -9), coins=[(-6.2, 6.), (4.2, -4.), (51.6, -6.3), (45.3, 5.6)], flancs=([(2.5, 6.3), (9., 6.75), (16., 6.95), (24., 6.6), (32., 6.4), (38.5, 6.1)], [(16., -3.6), (24., -3.55), (32., -4.2), (38.5, -4.65), (45., -5.1)])),
    dict(nom="Pont-rail de l'Arche de Mauves", tab="rail", axe=[(357190, 6689710), (357228, 6689718)], couloir=(36, -36), piles=[(25.3, S)]),
    dict(nom="Pont-rail sud de la rue du Pont-de-l'Arche-de-Mauves", tab="rail", axe=[(357239, 6689487), (357252, 6689493.5)], couloir=(6.5, -6.5)),
    dict(nom="Pont-rail du raccordement de Malakoff", tab="rail", axe=[(357653, 6689656), (357686, 6689679.5)], couloir=(6.5, -6.5)),
    dict(nom="Pont-rail du chemin de la Roche", tab="rail", axe=[(357735, 6689725), (357760, 6689751)], couloir=(9, -9)),
    dict(nom="Pont-rail sur la ligne d'Angers", tab="rail", axe=[(357829, 6689843), (357848, 6689870)], couloir=(9, -9)),
    dict(nom="Pont-rail de la Roche", tab="rail", axe=[(357932.8, 6689959.8), (357929.71, 6689969.31)], couloir=(14, -22), coins=[(0., 12.1), (0., -12.1), (13., -20.4), (13., -9.8)], flancs=([(8., 9.1), (8.1, -5.8)], [(7.5, -13.8), (12., -20.7)])),      # l'axe va d'un mur à l'autre de la tranchée ; la voie passe en travers
    dict(nom="Pont de la Roche", tab="route", axe=[(357989.5, 6689880), (357981, 6689895)], couloir=(5, -6)),
    dict(nom="Pont de l'avenue du Parc-de-Procé", tab="route", axe=[(353511.2, 6690199), (353509.5, 6690209.5)], couloir=(11, -11)),
    dict(nom="Pont du boulevard des Anglais", tab="route", axe=[(353238, 6690375), (353272, 6690451)], couloir=(8, -8), piles=[(round(7.9 + 7.4 * i, 1), L if i in (0, 2, 3, 4, 5, 9) else S) for i in range(10)], mats=[(q, 4.2, 7.8, 0, 1, None) for q in (.2, 40.8, 81.6)]),
    dict(nom="Passerelles du parc de Procé", tab="seuil", axe=[(353241, 6690406), (353247, 6690423)], couloir=(3.2, -2.8)),
    dict(nom="Passerelles du parc de Procé", tab="amont", axe=[(353264, 6690393), (353270, 6690400)], couloir=(2.5, -.6), coins=[(-.3, 2.3), (-.3, -.4), (8., -.4), (8., 2.3)]),
    dict(nom="Passerelles du parc de Procé", tab="aval", axe=[(353418.4, 6690323.5), (353420.5, 6690334)], couloir=(1.5, -1.5), coins=[(-.2, 1.15), (-.2, -1.15), (10.6, -1.15), (10.6, 1.15)], deg=1),
    dict(nom="Pont de la rue Bouchaud", tab="route", axe=[(353793, 6689974), (353800, 6689982)], couloir=(9, -9)),
    dict(nom="Pont de la rue du Colonel-Desgrées-du-Lou", tab="route", axe=[(354035.5, 6689784.5), (354040.5, 6689794)], couloir=(4, -4)),
]
# Passerelles et pontons en ligne brisée, mesurés par brisee() : noeuds (x, y, altitude approchée), demi-couloir de recherche, classes du nuage ; bouts : demi-largeur imposée
BRISEES = [
    dict(nom="Passerelle de la Tortière", tab="passerelle", noeuds=[(355926.2, 6691693.5, 5.48), (355932.5, 6691680, 5.48), (355938., 6691671.5, 5.48), (355961.3, 6691643.5, 5.48)], large=1.9),
    dict(nom="Ponton du Rocher d'Enfer", tab="ponton", noeuds=[(356056.9, 6691859, 5.13), (356052.3, 6691874.8, 5.13), (356119.9, 6691969.3, 5.13), (356117.1, 6691983.9, 5.13), (356168.6, 6692059.5, 5.13), (356175.8, 6692059.4, 5.13), (356213.3, 6692116.1, 5.13), (356227.6, 6692113.5, 5.12)], large=1.5, classes=(2,)),
    dict(nom="Ponton du bac de l'Erdre", tab="passerelle", noeuds=[(356184.2, 6692446.6, 6.), (356196.5, 6692436.8, 5.35)], large=1.2, classes=(2,)),
    dict(nom="Passerelle des voies de la Roche", tab="passerelle", noeuds=[(357741.5, 6689812.8, 12.7), (357738.6, 6689826.2, 14.6), (357735., 6689845.8, 14.65), (357733.4, 6689866.3, 14.75), (357748.5, 6689885.2, 14.8), (357761.5, 6689901, 12.5)], large=1.3, classes=(17, 1), piles=[(33.4, L), (54.3, L), (78., L), (93.5, L)]),
    dict(nom="Passerelle des voies de la Roche", tab="rampe haute", noeuds=[(357744.1, 6689814.5, 12.65), (357742., 6689825.5, 10.8)], large=1.1, classes=(17, 1, 6)),
    dict(nom="Passerelle des voies de la Roche", tab="rampe basse", noeuds=[(357738.4, 6689828., 10.75), (357740.4, 6689815.5, 9.2)], large=1.1, classes=(17, 1, 6)),
]
BRETELLE = ("Bretelle du pont de la Rotonde", "route", [(356048.7, 6689399.7), (356055.4, 6689392.8), (356062.0, 6689385.8), (356068.7, 6689378.9), (356074.8, 6689371.7), (356080.5, 6689364.3), (356085.4, 6689356.7)], (4.6, -4.6), [(39., P)])
# Le sud du pont de la Rotonde : le tablier tourné de 3°, puis la rampe entre ses murs, d'un seul tenant, et la bretelle qui longe la rampe un mètre plus haut. Repère de mesure : s et v du tablier « route ».
ROTONDE = ((356077.25, 6689404.75), (356096.08, 6689360.81), -1.9)      # origine, direction, s de l'origine
RAMPE = dict(nom="Pont de la Rotonde", tab="rampe", bords=[(16., 6.25, -8.38), (103., 10.6, -4.02)], culee=45.6, piles=[(34.4, P)], mats=[(31., 6.95, 8., 0, 1, "VERT NANTAIS"), (37.1, -7., 8., 0, 1, "VERT NANTAIS")])      # le mât ouest : sur la photo aérienne, à s 37
SUITE = [(52., -6.65, -14.1), (56., -6.4, -13.7), (60., -6.15, -13.35), (66., -5.85, -13.1), (72., -5.55, -12.8), (78., -5.25, -12.45), (84., -4.95, -12.2), (90., -4.65, -11.9), (96., -4.35, -11.65), (102., -4.05, -11.35), (108., -3.75, -10.9), (114., -3.45, -10.6), (118., -3.25, -10.4)]      # la bretelle posée sur son remblai : (s, bord gauche, bord droit)
ESCALIERS = [dict(nom="Pont de la Rotonde", tab="escalier est", axe=[(356098.08, 6689374.94), (356112.78, 6689381.24)], large=2.1, coupes=[(0., 14.0), (2., 14.0), (7.8, 10.85), (9.2, 10.85), (15., 7.8)])]
COUVERTS = [dict(nom="Galerie du CHU", axe=[(355449, 6688735), (355470, 6688746)], large=2.7, s=(0, 23.5), haut=3.2)]      # une passerelle fermée : le nuage ne voit que son toit ; hors des tabliers, la page n'y fait pas marcher

BORDS = {"Pont des Trois Continents": (296, 12.6, -8.6, 10.4, -10.9), "Pont Willy Brandt": (207, 10.95, -10.95, 10.95, -10.95), "Pont Haudaudine": (208, 9.1, -9.05, 9.1, -9.05)}      # bords rectilignes (MNS et photo) là où la classe 17 est échancrée par un chantier ou élargie par les balcons : longueur, gauche et droite au début, à la fin


def nuage(b):
    o = []
    for d in dalles(b):
        f = f"{D}lidar/{d}.copc.laz"
        if not os.path.exists(f): print("   dalle absente :", d); continue
        with laspy.CopcReader.open(f) as r: q = r.query(laspy.Bounds(mins=np.array(b[:2], float), maxs=np.array(b[2:], float)))
        o.append(np.c_[q.x, q.y, q.z, q.classification])
    return np.concatenate(o)


def relief(n, b):
    with rasterio.open(f"{D}{n}_nantes.tif") as r: w = rasterio.windows.from_bounds(*b, r.transform).round_offsets().round_lengths(); a = r.read(1, window=w); T = r.window_transform(w)
    return lambda x, y, k=1: map_coordinates(a, [(T.f - np.asarray(y)) * 2 - .5, (np.asarray(x) - T.c) * 2 - .5], order=k, mode="nearest")


class Axe:                                                           # une ligne brisée adoucie, échantillonnée tous les mètres ; (x, y) ↔ (s, v)
    def __init__(s, P, marge=0.):
        P = np.asarray(P, float); d0, d1 = P[0] - P[1], P[-1] - P[-2]; P = np.vstack([P[0] + d0 / np.hypot(*d0) * marge, P, P[-1] + d1 / np.hypot(*d1) * marge]) if marge else P
        g = shapely.LineString(P); n = max(2, int(round(g.length))); Q = shapely.get_coordinates(shapely.line_interpolate_point(g, np.linspace(0, g.length, n + 1)))
        if len(P) > (4 if marge else 2) and n > 40:
            for _ in range(60): Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
        s.Q = Q; s.s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))] - marge; T = np.gradient(Q, axis=0); s.T = T / np.hypot(*T.T)[:, None]; s.N = np.c_[-s.T[:, 1], s.T[:, 0]]; s.arbre = cKDTree(Q)
    def sv(s, p): i = s.arbre.query(p)[1]; e = p - s.Q[i]; return s.s[i] + (e * s.T[i]).sum(1), (e * s.N[i]).sum(1)
    def xy(s, a, v): a = np.asarray(a, float); f = lambda M: np.c_[np.interp(a, s.s, M[:, 0]), np.interp(a, s.s, M[:, 1])]; return f(s.Q) + f(s.N) * np.broadcast_to(np.asarray(v, float), a.shape)[:, None]


def bords(s, v, z, c17, pas=3., marge=4.):                            # par tranches : bords du tablier, altitude au milieu, dévers
    o = []
    for q in np.arange(np.floor(s[c17].min()), s[c17].max(), pas):
        k = c17 & (s >= q - marge / 2) & (s < q + pas + marge / 2)
        if k.sum() < 40: continue
        for _ in range(3): a, b = np.polyfit(v[k], z[k], 1); k &= np.abs(z - (a * v + b)) < .5
        o.append((q + pas / 2, np.percentile(v[k], 99.4), np.percentile(v[k], .6), b, a))
    return np.array(o)


def lisse(a, n): n = min(n, len(a) // 2 * 2 - 1); return savgol_filter(median_filter(a, 5, mode="nearest"), n, 1 if n < 7 else 2, mode="interp") if n >= 5 else np.full(len(a), np.median(a))


def mesure(nom, tab, ligne, couloir, piles):
    P = np.array(ligne, float); b = (P[:, 0].min() - 40, P[:, 1].min() - 40, P[:, 0].max() + 40, P[:, 1].max() + 40); N = nuage(b); N = N[N[:, 3] != 7]; mns, mnt = relief("MNS", b), relief("MNT", b); a0 = Axe(P, 12)
    s, v = a0.sv(N[:, :2]); m = (v < couloir[0]) & (v > couloir[1]); B = bords(s, v, N[:, 2], m & (N[:, 3] == 17)); mil = lisse((B[:, 1] + B[:, 2]) / 2, 31 if len(P) == 2 else 9)
    if len(P) == 2: w = np.abs(mil - np.polyval(np.polyfit(B[:, 0], mil, 1), B[:, 0])) < .8; mil = np.polyval(np.polyfit(B[w, 0], (B[w, 1] + B[w, 2]) / 2, 1), B[:, 0])      # un pont droit reste droit
    ax = Axe(a0.xy(B[[0, -1], 0], mil[[0, -1]]) if len(P) == 2 else a0.xy(B[:, 0], mil), 16); s, v = ax.sv(N[:, :2]); m = np.abs(v) < np.abs(np.diff(couloir))[0] / 2 + 1.5; m &= (a0.sv(N[:, :2])[1] < couloir[0]) & (a0.sv(N[:, :2])[1] > couloir[1]); B = bords(s, v, N[:, 2], m & (N[:, 3] == 17))
    if nom in BORDS:                                                # l'axe repasse au milieu des bords imposés
        n, g0, d0, g1, d1 = BORDS[nom]; ax = Axe(ax.xy([0, n], [(g0 + d0) / 2, (g1 + d1) / 2]), 16); s, v = ax.sv(N[:, :2]); m = np.abs(v) < (g0 - d0) / 2 + 1; B = bords(s, v, N[:, 2], m & (N[:, 3] == 17)); q = np.interp(B[:, 0], [0, n], [(g0 - d0) / 2, (g1 - d1) / 2]); B[:, 1], B[:, 2] = q, -q
    g, d = lisse(B[:, 1], 9), lisse(B[:, 2], 9); z = lisse(B[:, 3], 15 if len(B) > 20 else 5); de = lisse(B[:, 4], 21)
    s0, s1 = s[m & (N[:, 3] == 17)][[0]].min(), 0; q = np.sort(s[m & (N[:, 3] == 17)]); s0, s1 = q[int(len(q) * .0005)], q[int(len(q) * .9995)]; larg = float(np.median(g - d))
    S = np.unique(np.r_[s0, np.arange(np.ceil(s0 / 4) * 4, s1, 4.), s1]); C = np.c_[S, np.interp(S, B[:, 0], g), np.interp(S, B[:, 0], d), np.interp(S, B[:, 0], z), np.interp(S, B[:, 0], de)]
    pente = [np.polyval(np.polyfit(B[i, 0], z[i], 1), e) for i, e in ((slice(0, 4), s0), (slice(-4, None), s1))] if len(B) > 5 else [z[0], z[-1]]; C[0, 3], C[-1, 3] = pente
    bout = []                                                       # de chaque côté : le tablier s'avance jusqu'à ce que le MNT le rejoigne, puis plonge sous le sol
    for e, i, sg in ((s0, 0, -1), (s1, -1, 1)):
        o = [];
        for k in np.arange(1., 13.):
            t = e + sg * k; q = ax.xy([t, t, t], [0, C[i, 1] * .8, C[i, 2] * .8]); zs, zt = float(np.median(mns(*q.T))), float(np.median(mnt(*q.T))); 
            if abs(zs - C[i, 3]) > 1.5: zs = zt
            if abs(zs - C[i, 3]) > 1.5: break                       # il part d'un autre tablier : pas de raccord au sol
            o.append((t, C[i, 1], C[i, 2], zs if k > 2 else .5 * (zs + C[i, 3]), C[i, 4]))
            if zs - zt < .08: break
        if not o: bout.append((o, 0.)); continue
        z_ = o[-1][3]; o.append((o[-1][0] + sg * 1.5, C[i, 1], C[i, 2], z_ - .25, 0)); bout.append((o, round(z_ - float(mnt(*ax.xy([o[-2][0]], 0).T)[0]), 2)))
    C = np.vstack([np.reshape(bout[0][0][::-1], (-1, 5)), C, np.reshape(bout[1][0], (-1, 5))]); garde = [0]                                                         # seulement les coupes utiles : flèche de 1,5 cm en altitude, 8 cm en plan, 12 m au plus
    while garde[-1] < len(C) - 1:
        i = garde[-1]; j = i + 1
        while j + 1 < len(C) and C[j + 1, 0] - C[i, 0] < 12.1:
            t = (C[i:j + 2, 0] - C[i, 0]) / (C[j + 1, 0] - C[i, 0]); e = np.abs(C[i:j + 2] - (C[i] + (C[j + 1] - C[i]) * t[:, None])).max(0)
            if e[1] > .08 or e[2] > .08 or e[3] > .015: break
            if len(P) > 2 and C[j + 1, 0] - C[i, 0] > 6.1: break
            j += 1
        garde.append(j)
    C = C[garde]; zd = np.interp(s, C[:, 0], C[:, 3]); h = N[:, 2] - zd; k = (h > 3.7) & (h < 13) & (np.abs(v) < larg / 2 + 2.5) & (s > s0) & (s < s1) & ~np.isin(N[:, 3], (3, 4, 5, 6)); la = []
    if k.sum() > 2 and "Tabarly" not in nom:
        Q = np.c_[s[k], v[k], h[k]]; e = fcluster(linkage(Q[:, :2], "single"), 1.2, "distance")
        for i in np.unique(e):
            w = Q[e == i]
            if len(w) > 1 and w[:, 2].max() > 3.9 and np.ptp(w[:, 0]) < 3 and np.ptp(w[:, 1]) < 5: la.append([round(float(x), 1) for x in (w[:, 0].mean(), w[:, 1].mean(), w[:, 2].max(), np.ptp(w[:, 1]))])
    d0 = P[1] - P[0]; d0 = d0 / np.hypot(*d0); pi = [[round(float(ax.sv((P[0] + d0 * q)[None])[0][0]) if "Vend" not in nom else q, 1), src] for q, src in piles]
    X = ax.xy(np.arange(np.floor(C[0, 0]), C[-1, 0] + 1, 4.) if len(P) > 2 else C[[0, -1], 0], 0) - O; s_axe = np.arange(np.floor(C[0, 0]), C[-1, 0] + 1, 4.)[0] if len(P) > 2 else C[0, 0]
    sol = [round(float(x), 2) for x in np.maximum(mnt(*ax.xy(np.arange(s0, s1 + 1, 5.), 0).T), -4)]
    print(f"{nom} / {tab} : {s1 - s0:.0f} m, large de {larg:.1f}, z {C[:, 3].min():.1f} à {z.max():.1f}, {len(C)} coupes, marche aux bouts {bout[0][1]:+.2f} {bout[1][1]:+.2f} m, {len(la)} lampes ou mâts, piles {pi}", flush=True)
    return {"nom": nom, "tablier": tab, "longueur": round(float(s1 - s0), 1), "largeur": round(larg, 2), "s0": round(float(s0), 2), "s1": round(float(s1), 2), "s_axe": round(float(s_axe), 3), "axe": np.round(X, 2).tolist(), "coupes": np.round(C, 3).tolist(), "sol": {"s": round(float(s0), 2), "pas": 5, "z": sol}, "piles": pi, "lampes": la}


def droite(x, y, pmax, tol=.12):                                     # la droite que suivent le plus de points, puis moindres carrés : (pente, ordonnée)
    i, j = np.triu_indices(len(x), 1); k = np.abs(x[i] - x[j]) > 1.5; i, j = i[k], j[k]; p = (y[i] - y[j]) / (x[i] - x[j]); k = np.abs(p) <= pmax; p, q = p[k], (y[i] - p * x[i])[k]
    if not len(p): return 0., float(np.median(y))
    b = np.abs(y[None] - p[:, None] * x[None] - q[:, None]) < tol; m = b[b.sum(1).argmax()]; return tuple(float(k) for k in np.polyfit(x[m], y[m], 1)) if m.sum() > 2 else (0., float(np.median(y)))


def dalle(nom, tab, axe, couloir, fen=(-99, 999), coins=None, piles=(), marches=None, zone=None, elargi=(), classe=17, deg=None, flancs=((), ()), mats=()):      # un tablier droit : ses quatre coins, une surface lisse, et ses appuis, même de biais
    a, b = np.array(axe, float); lon = np.hypot(*(b - a)); e = (b - a) / lon; q = (*(np.minimum(a, b) - 35), *(np.maximum(a, b) + 35)); N = nuage(q); mnt = relief("MNT", q); c17 = N[:, 3] == classe; k_ = COUPES.get(nom, COUPES.get(f"{nom}/{tab}", {})); T = sorted(k_.get("trottoirs", []), reverse=True); ht = k_.get("ht", .14)
    for tour in range(3):                                           # l'axe tourne autour de son départ jusqu'à être parallèle aux bords
        n = np.array([-e[1], e[0]]); p = N[:, :2] - a; s, v, z = p @ e, p @ n, N[:, 2]; m = c17 & (v < couloir[0]) & (v > couloir[1]) & (s > max(fen[0], -30)) & (s < min(fen[1], lon + 30))
        if coins: break
        g, d = [], []
        for x in np.arange(np.floor(s[m].min()), s[m].max(), 1.):
            k = m & (s >= x) & (s < x + 1)
            if k.sum() > 25: g.append((x + .5, np.percentile(v[k], 99.3))); d.append((x + .5, np.percentile(v[k], .7)))
        G, D_ = (droite(*np.array(w).T, .12) for w in (g, d)); pente = (G[0] + D_[0]) / 2
        if tour == 2 or abs(pente) < .002: break
        e = e + n * pente; e /= np.hypot(*e)
    if not coins:
        t0, t1 = [], []
        for x in np.arange(np.floor(v[m].min()), v[m].max(), 1.):
            k = m & (v >= x) & (v < x + 1)
            if k.sum() > 25: t0.append((x + .5, np.percentile(s[k], .7))); t1.append((x + .5, np.percentile(s[k], 99.3)))
        E0, E1 = (droite(*np.array(w).T, 3., .3) for w in (t0, t1)); croise = lambda E, B: (lambda y: (E[0] * y + E[1], y))((B[0] * E[1] + B[1]) / (1 - B[0] * E[0])); coins = [croise(E0, G), croise(E0, D_), croise(E1, D_), croise(E1, G)]
    (sg0, g0), (sd0, d0), (sd1, d1), (sg1, g1) = coins; X = .9        # le tablier entre de 90 cm dans le terrain, à chaque bout
    poly = np.array([(sg0 - X, g0), (sd0 - X, d0), *flancs[1], (sd1 + X, d1), (sg1 + X, g1), *flancs[0][::-1]]); bts = ((poly[0], poly[1]), (np.array([sd1 + X, d1]), np.array([sg1 + X, g1]))); y_ = lambda q: (lambda w: (max(w), min(w)))([p0[1] + (p1[1] - p0[1]) * (q - p0[0]) / (p1[0] - p0[0]) for p0, p1 in zip(poly, np.roll(poly, -1, 0)) if abs(p1[0] - p0[0]) > 1e-6 and min(p0[0], p1[0]) - 1e-6 <= q <= max(p0[0], p1[0]) + 1e-6])
    f = m & (z > np.median(z[m]) - 3); f &= (v > zone[0]) & (v < zone[1]) if zone else True; f &= (s > min(sg0, sd0) + .3) & (s < max(sg1, sd1) - .3); tr = np.zeros(len(s))
    for x, y in ([(couloir[0], T[0]), (T[-1], couloir[1])] if T else []) + ([(T[1], T[2])] if len(T) == 4 else []): tr[(v < x) & (v > y)] = ht
    L_ = max(sg1, sd1) - min(sg0, sd0); de = deg or (4 if L_ > 35 else 2); u = lambda s_: 2 * (s_ - min(sg0, sd0)) / L_ - 1; M = lambda s_, v_: np.stack([u(s_) ** i for i in range(de + 1)] + [v_ / 10, v_ / 10 * u(s_)], -1); w = f.copy()
    for tol in (1.5, .6, .3, .2, .2, .2): c = np.linalg.lstsq(M(s[w], v[w]), z[w] - tr[w], rcond=None)[0]; h = z - tr - M(s, v) @ c; w = f & (np.abs(h) < tol)
    ec = np.abs(h[f & (np.abs(h) < .6)]); Z = lambda q: (float(M(np.array(q), np.array(0.)) @ c), float(c[-2] + c[-1] * u(q)) / 10)
    B = [q for q, _ in poly]; Q = np.unique(np.round(np.r_[B, np.arange(min(B), max(B), 4. if L_ > 35 else 3.), [q for q0, q1, *_ in elargi for q in (q0, q0 + .02, q1, q1 + .02)]], 3))
    for t in T:                                                     # une coupe là où une bordure sort par un bout biais
        for (p0, p1) in bts:
            if min(p0[1], p1[1]) < t < max(p0[1], p1[1]) and abs(p1[0] - p0[0]) > .3: Q = np.unique(np.r_[Q, p0[0] + (p1[0] - p0[0]) * (t - p0[1]) / (p1[1] - p0[1])])
    Q = Q[np.r_[True, np.diff(Q) > .015]]; C = []
    for q in Q:
        g, d = y_(min(max(q, min(B)), max(B)))
        if g - d < .3: g, d = (g + d) / 2 + .15, (g + d) / 2 - .15
        for q0, q1, g_, d_ in elargi:
            if q0 < q <= q1 + .001: g, d = g_, d_
        C.append((q, g, d, *Z(q)))
    A_ = [a + e * Q[0], a + e * Q[-1]]; xy = lambda s_, v_: a + e * np.asarray(s_, float)[..., None] + n * np.asarray(v_, float)[..., None]; pied, jeu = [], []
    for (s0, v0), (s1, v1), sg in ((coins[0], coins[1], 1), (coins[3], coins[2], -1)):       # pied : le sol le plus bas devant l'appui ; jeu : marche entre le tablier et le terrain, 90 cm plus loin
        t = np.linspace(.05, .95, 15); si, vi = s0 + (s1 - s0) * t, v0 + (v1 - v0) * t; pied.append(round(float(np.percentile([mnt(*xy(si + sg * k, vi).T) for k in np.arange(0, 7., .5)], 5)), 2)); zt = mnt(*xy(si - sg * X, vi).T); jeu.append(round(float(np.median(zt - (M(si - sg * X, vi) @ c))), 2))
    if marches: q, l, zb, g, d = marches; C = [k for k in C if k[0] < q - .1] + [(q, *C[-1][1:3], Z(q)[0], 0), (q + .02, g, d, Z(q)[0], 0), (q + l, g, d, zb, 0), (q + l + .6, g, d, zb - .05, 0)]; A_[1] = a + e * C[-1][0]
    C = np.array(C); s0, s1 = float(C[0, 0]), float(C[-1, 0]); sol = mnt(*xy(np.arange(s0, s1 + 1, 2.), 0).T); larg = float(np.median([np.subtract(*y_(q)) for q in np.linspace(min(B) + .1, max(B) - .1, 21)])); aire = shapely.Polygon(coins).area
    print(f"{nom} / {tab} : {L_:.0f} m, {aire:.0f} m², z {C[:, 3].min():.2f} à {C[:, 3].max():.2f}, écart au nuage {np.median(ec) * 100:.0f} cm (9 points sur 10 : {np.percentile(ec, 90) * 100:.0f}), coins {[tuple(round(float(x), 1) for x in q) for q in coins]}, pied {pied}, marche aux bouts {jeu}, axe tourné de {np.degrees(np.arctan2(*(b - a)[::-1]) - np.arctan2(*e[::-1])):.1f}°", flush=True)
    return {"nom": nom, "tablier": tab, "longueur": round(float(L_), 1), "largeur": round(larg, 2), "s0": round(s0, 2), "s1": round(s1, 2), "s_axe": round(s0, 3), "axe": np.round(np.array(A_) - O, 2).tolist(), "coupes": np.round(C, 3).tolist(), "sol": {"s": round(s0, 2), "pas": 2, "z": np.round(sol, 2).tolist()}, "piles": [list(q) for q in piles], "lampes": [], **({"mats": [list(q) for q in mats]} if mats else {}),
            "bouts": np.round([[sg0, sd0], [sg1, sd1]], 2).tolist(), "pied": pied, "ecart": round(float(np.median(ec)), 3), **({"marches": list(marches)} if marches else {})}


def brisee(nom, tab, noeuds, large, classes=(17,), piles=()):         # une passerelle en ligne brisée : chaque pan est ajusté au nuage (axe, largeur, altitude), les noeuds sont à leur croisement
    P = np.array(noeuds, float); b = (*(P[:, :2].min(0) - 12), *(P[:, :2].max(0) + 12)); N = nuage(b); N = N[np.isin(N[:, 3], classes)]; mnt = relief("MNT", b); D_, ec = [], []
    for p, q in zip(P, P[1:]):
        c = p[:2]; e = (q - p)[:2]; l = np.hypot(*e); e = e / l; pz, z0 = (q[2] - p[2]) / l, p[2]
        for tour in range(4):                                       # l'axe puis l'altitude se resserrent sur les points du pan
            n = np.array([-e[1], e[0]]); s, v = (N[:, :2] - c) @ e, (N[:, :2] - c) @ n; k = (s > .4) & (s < l - .4) & (np.abs(v) < large) & (np.abs(N[:, 2] - z0 - pz * s) < (.4 if tour < 2 else .15)); B = []
            for x in np.arange(0, l, 1.):
                w = k & (s >= x) & (s < x + 1)
                if w.sum() > 5: B.append((x + .5, *np.percentile(v[w], (98, 2))))
            B = np.array(B); u = droite(B[:, 0], (B[:, 1] + B[:, 2]) / 2, .3, .15) if len(B) > 3 else (0., float(np.median(B[:, 1:]))); c = c + n * u[1]; e = e + n * u[0]; e /= np.hypot(*e); pz, z0 = np.polyfit(s[k], N[k, 2], 1) if l > 5 else (0., np.median(N[k, 2]))
        n = np.array([-e[1], e[0]]); v = (N[k, :2] - c) @ n; g, d = np.percentile(v, (99, 1)); D_.append((c + n * (g + d) / 2, e, (g - d) / 2 + .05, pz, z0)); ec.append(np.abs(N[k, 2] - z0 - pz * s[k]))
    Q = []
    for i, p in enumerate(P[:, :2]):
        A_ = [D_[j] for j in (i - 1, i) if 0 <= j < len(D_)]; proj = [c + e * ((p - c) @ e) for c, e, *_ in A_]
        if len(A_) == 2 and abs(A_[0][1][0] * A_[1][1][1] - A_[0][1][1] * A_[1][1][0]) > .15: x = np.linalg.solve(np.array([A_[0][1], -A_[1][1]]).T, A_[1][0] - A_[0][0]); proj = [A_[0][0] + A_[0][1] * x[0]]
        x = np.mean(proj, 0); Q.append((*x, float(np.mean([z0 + pz * ((x - c) @ e) for c, e, _, pz, z0 in A_]))))
    Q = np.array(Q); T = np.diff(Q[:, :2], axis=0); l = np.hypot(*T.T); T = T / l[:, None]; sa = np.r_[0, np.cumsum(l)]; r = 1.2; X = .5; pts, C = [Q[0, :2] - T[0] * X], [(-X, D_[0][2], -D_[0][2], Q[0, 2], 0.)]
    for i in range(len(Q)):                                         # trois points d'axe par noeud : la direction n'y tourne que sur 1,2 m de part et d'autre
        if 0 < i < len(Q) - 1:
            h = (D_[i - 1][2] + D_[i][2]) / 2 / max(math.cos(math.acos(np.clip(T[i - 1] @ T[i], -1, 1)) / 2), .5); zz = [np.interp(q, sa, Q[:, 2]) for q in (sa[i] - r, sa[i] + r)]
            pts += [Q[i, :2] - T[i - 1] * r, Q[i, :2], Q[i, :2] + T[i] * r]; C += [(sa[i] - r, D_[i - 1][2], -D_[i - 1][2], zz[0], 0.), (sa[i], h, -h, Q[i, 2], 0.), (sa[i] + r, D_[i][2], -D_[i][2], zz[1], 0.)]
    pts.append(Q[-1, :2] + T[-1] * X); C.append((sa[-1] + X, D_[-1][2], -D_[-1][2], Q[-1, 2], 0.)); pts, C = np.array(pts), np.array(C); s = np.arange(-X, sa[-1] + X, 2.); so = mnt(*np.stack([np.interp(s, C[:, 0], pts[:, k]) for k in (0, 1)])); ec = np.concatenate(ec); lg = 2 * float(np.median([d[2] for d in D_]))
    print(f"{nom} / {tab} : {sa[-1]:.0f} m, large de {lg:.1f} ({', '.join(f'{2 * d[2]:.1f}' for d in D_)}), z {C[:, 3].min():.2f} à {C[:, 3].max():.2f}, écart au nuage {np.median(ec) * 100:.0f} cm (9 points sur 10 : {np.percentile(ec, 90) * 100:.0f}), noeuds à {[round(float(x), 1) for x in sa]} m", flush=True)
    return {"nom": nom, "tablier": tab, "longueur": round(float(sa[-1]), 1), "largeur": round(lg, 2), "s0": -X, "s1": round(float(sa[-1] + X), 2), "s_axe": -X, "axe": np.round(pts - O, 2).tolist(), "coupes": np.round(C, 3).tolist(), "sol": {"s": -X, "pas": 2, "z": np.round(so, 2).tolist()}, "piles": [list(q) for q in piles], "lampes": [], "bouts": [[0., 0.], [round(float(sa[-1]), 2)] * 2], "pied": [round(float(so[0]), 2), round(float(so[-1]), 2)], "ecart": round(float(np.median(ec)), 3)}


def rotonde_sv():                                                   # le repère de mesure de la rampe : (s, v) → plan, et l'inverse, en mètres depuis O
    a, b = (np.array(q) - O for q in ROTONDE[:2]); e = (b - a) / np.hypot(*(b - a)); n = np.array([-e[1], e[0]]); s0 = ROTONDE[2]
    return (lambda s, v: a + e * (np.asarray(s, float)[..., None] - s0) + n * np.asarray(v, float)[..., None]), (lambda p: ((p - a) @ e + s0, (p - a) @ n))


def rue_dessous():                                                  # le niveau de la rue de part et d'autre du pont et de sa rampe : [x, y, z], tous les 3 m, au pied des murs. Entre les deux côtés, l'IGN a interpolé une fausse butte : sous_ponts.py la remplace
    xy, sv = rotonde_sv(); c = xy(70., 0.) + O; N = nuage((c[0] - 75, c[1] - 75, c[0] + 75, c[1] + 75)); N = N[(N[:, 3] == 2) & (N[:, 2] < 9.2)]; s, v = sv(N[:, :2] - O); o = []
    for q in np.arange(18., 121., 3.):
        for w in ((7.75 + .05 * (q - 46) + .5, 7.75 + .05 * (q - 46) + 3.), (-15.5 - 3. + .045 * min(q - 46, 60), -15.5 + .045 * min(q - 46, 60)) if q > 46 else (-17.5 - .35 * max(46 - q, 0) - 3, -17.5 - .35 * max(46 - q, 0)), *([(-2.5, 2.5)] if q > 105 else [])):      # le troisième : la chaussée, après le bas de la rampe
            k = (np.abs(s - q) < 1.5) & (v > w[0]) & (v < w[1])
            if k.sum() > 8: o.append([*np.round(xy(q, np.mean(w)), 2).tolist(), round(float(np.median(N[k, 2])), 2)])
    return o


def altitudes(P, large, N):                                         # altitude du dessus en chaque point d'un axe : médiane des points du nuage (sol ou tablier) sur la chaussée, lissée sur une quinzaine de mètres
    a = Axe(P + O); s, v = a.sv(N[:, :2]); k = np.isin(N[:, 3], (2, 17)) & (np.abs(v) < large); q = np.arange(0., a.s[-1] + .1, 1.5); z = []
    for x in q:
        h = N[k & (np.abs(s - x) < 1.2), 2]; h = h[h > 8.4]; z.append(np.median(h) if len(h) > 15 else np.nan)
    z = np.array(z); m = np.isfinite(z); return a.s, np.interp(a.s, q, lisse(np.interp(q, q[m], z[m]), 7))


def rampe(nom, tab, bords, culee, piles, mats):                      # tablier et remblai d'un seul tenant : axe droit au milieu des bords, altitude au nuage ; remblai : s où finit le tablier et où commencent les murs
    xy, sv = rotonde_sv(); (s0, g0, d0), (s1, g1, d1) = bords; a, b = xy(s0, (g0 + d0) / 2), xy(s1, (g1 + d1) / 2); L_ = float(np.hypot(*(b - a))); e = (b - a) / L_; n = np.array([-e[1], e[0]]); c = (a + b) / 2 + O; N = nuage((c[0] - 60, c[1] - 60, c[0] + 60, c[1] + 60))
    ax, z = altitudes(np.array([a, b]), 3.5, N); l = float((xy(s0, g0) - a) @ n); S = np.r_[np.arange(0., L_ - 1.5, 3.), L_]; C = np.array([(q, l, -l, np.interp(q, ax, z), 0.) for q in S]); C = np.vstack([[-.3, l, -l, C[0, 3], 0.], C, [L_ + 1.2, l, -l, C[-1, 3] - .24, 0.]]); ici = lambda s, v: ((xy(s, v) - a) @ e, (xy(s, v) - a) @ n)
    k = np.isin(N[:, 3], (2, 17)); p = N[k, :2] - O - a; s_, v_ = p @ e, p @ n; w = (s_ > 0) & (s_ < L_) & (np.abs(v_) < 3.5); ec = np.abs(N[k, 2][w] - np.interp(s_[w], C[:, 0], C[:, 3])); ec = ec[ec < 1]; sc = round(float(ici(culee, 0.)[0]), 2)
    print(f"{nom} / {tab} : {L_:.0f} m, dont {sc:.0f} de tablier, large de {2 * l:.1f}, z {C[:, 3].min():.2f} à {C[:, 3].max():.2f}, écart au nuage {np.median(ec) * 100:.0f} cm (9 points sur 10 : {np.percentile(ec, 90) * 100:.0f})", flush=True)
    return {"nom": nom, "tablier": tab, "longueur": round(L_, 1), "largeur": round(2 * l, 2), "s0": -.3, "s1": round(L_ + 1.2, 2), "s_axe": -.3, "axe": np.round([a - e * .3, a + e * (L_ + 1.2)], 2).tolist(), "coupes": np.round(C, 3).tolist(), "sol": {"s": 0., "pas": 5, "z": [7.8] * int(L_ / 5 + 2)}, "piles": [[round(float(ici(q, 0.)[0]), 1), w] for q, w in piles], "lampes": [],
            "mats": [[round(float(ici(q, v)[0]), 1), round(float(ici(q, v)[1]), 2), *r] for q, v, *r in mats], "bouts": [[0., 0.], [round(L_, 2)] * 2], "pied": [7.8, 7.8], "ecart": round(float(np.median(ec)), 3), "remblai": sc, "rue": rue_dessous()}


def bretelle():                                                      # la rampe courbe de la Rotonde : la classe 17 s'arrête à la culée ; ensuite la chaussée descend sur un remblai entre deux murs, mesurée sur les points « sol » (SUITE) ; la béquille est placée par son point au sol
    t = mesure(*BRETELLE); xy, _ = rotonde_sv(); A_ = np.array(t["axe"]); K = np.array([c for c in t["coupes"] if c[0] < t["s1"] + .1]); s = t["s_axe"] + np.r_[0, np.cumsum(np.hypot(*np.diff(A_, axis=0).T))]; k = s < t["s1"] - 2.5; M_ = np.array([xy(q, (g + d) / 2) for q, g, d in SUITE])
    A_ = np.vstack([A_[k], M_]); g_ = shapely.LineString(A_); Q = shapely.get_coordinates(shapely.line_interpolate_point(g_, np.r_[np.arange(0, g_.length - 2, 4.), g_.length]))      # un point tous les 4 m, adouci au raccord
    for _ in range(3): Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
    s = t["s_axe"] + np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; i0 = int(k.sum()); sm = np.array([s[0] + shapely.LineString(Q).project(shapely.Point(p)) for p in M_]); l = np.array([(g - d) / 2 for _, g, d in SUITE]); c = Q[-1] / 2 + Q[i0] / 2 + O; N = nuage((c[0] - 60, c[1] - 60, c[0] + 60, c[1] + 60)); j = max(i0 - 5, 0); ax, z = altitudes(Q[j:], 2.5, N); ax = ax + s[j]
    fin = K[-1, 0]; C = [[q, float(np.interp(q, [fin, *sm], [K[-1, 1], *l])), -float(np.interp(q, [fin, *sm], [-K[-1, 2], *l])), float(np.interp(q, ax, z)), 0.] for q in np.r_[np.arange(fin + 3, s[-1] - 1.5, 3.), s[-1]]]; d = (Q[-1] - Q[-2]) / np.hypot(*(Q[-1] - Q[-2])); C.append([s[-1] + 2.4, *C[-1][1:3], C[-1][3] - .27, 0.]); Q = np.vstack([Q, Q[-1] + d * 2.4]); sc = round(fin + 3.5, 2)
    print(f"   puis {s[-1] - sc:.0f} m de remblai, z {C[0][3]:.2f} à {C[-1][3]:.2f}, marche au raccord {C[0][3] - K[-1, 3]:+.2f} m", flush=True)
    t.update(axe=np.round(Q, 2).tolist(), coupes=np.round(np.vstack([K, C]), 3).tolist(), s1=round(float(s[-1] + 2.4), 2), longueur=round(float(s[-1]), 1), remblai=sc, piles=[[round(float(Axe(Q).sv(np.array([[356080.2, 6689364.8]]) - O)[0][0] + t["s_axe"]), 1), P]], mats=[[1.2, -3.1, 8.0, 0, 1, "VERT NANTAIS"]]); return t


def raccorde_rotonde(T):                                             # à la file de poteaux où le tablier tourne, les deux moitiés arrivent à la même hauteur : la pente est reprise sur les trois derniers mètres de l'une et le premier de l'autre ; à l'entrée nord, la première coupe descend de 7 cm : à pied, on voyait une lèvre de 10 cm au-dessus de la rue
    a, b = (next((t for t in T if t["nom"] == RAMPE["nom"] and t["tablier"] == n), None) for n in ("route", "rampe"))
    if not a or not b: return
    A, B = np.array(a["coupes"]), np.array(b["coupes"]); s0 = RAMPE["bords"][0][0]; za, zb = np.interp(s0, A[:, 0], A[:, 3]), B[B[:, 0] >= 0][0, 3]; z = (za + zb) / 2; k = np.clip((A[:, 0] - s0 + 3) / 3, 0, 1); A[:, 3] += (z - za) * k; A[:, 4] *= 1 - k; A[0, 3] -= .07; B[B[:, 0] <= 0, 3] = z; A[A[:, 0] > s0, 3] = np.interp(A[A[:, 0] > s0, 0] - s0, B[:, 0], B[:, 3]); a["coupes"], b["coupes"] = np.round(A, 3).tolist(), np.round(B, 3).tolist()
    print(f"   raccord de la rampe : le tablier arrivait à {za:.2f} m et la rampe à {zb:.2f} m, tous deux à {z:.2f} m", flush=True)


def escalier(nom, tab, axe, large, coupes):                          # une volée hors du tablier : départ, direction, largeur, (s, altitude) lues sur le nuage
    a, b = np.array(axe, float) - O; h = large / 2; C = [[s, h, -h, z, 0.] for s, z in coupes]; return {"nom": nom, "tablier": tab, "longueur": coupes[-1][0], "largeur": large, "s0": 0., "s1": coupes[-1][0], "s_axe": 0., "axe": np.round([a, a + (b - a) / np.hypot(*(b - a)) * coupes[-1][0]], 2).tolist(), "coupes": C, "sol": {"s": 0., "pas": 5, "z": [7.8] * 5}, "piles": [], "lampes": [], "bouts": [[0., 0.], [coupes[-1][0]] * 2], "pied": [7.8, 7.8]}


def couvert(nom, axe, large, s, haut):                               # une galerie fermée : axe, toit (le nuage), sol dessous
    a, b = np.array(axe, float); e = (b - a) / np.hypot(*(b - a)); n = np.array([-e[1], e[0]]); q = (*(np.minimum(a, b) - 8), *(np.maximum(a, b) + 8)); N = nuage(q); p = N[:, :2] - a; m = np.isin(N[:, 3], (1, 17)) & (N[:, 2] > 25.5) & (p @ e > s[0]) & (p @ e < s[1]) & (np.abs(p @ n) < 3); k, l = np.polyfit(p[m] @ e, p[m] @ n, 1); t = np.polyfit(p[m] @ e, N[m, 2], 1)
    P_ = [a + e * q_ + n * (k * q_ + l) - O for q_ in s]; print(f"{nom} : toit de {np.polyval(t, s[0]):.2f} à {np.polyval(t, s[1]):.2f} m, écart {np.median(np.abs(N[m, 2] - np.polyval(t, p[m] @ e))) * 100:.0f} cm"); return {"nom": nom, "axe": np.round(P_, 2).tolist(), "large": large, "haut": haut, "toit": np.round(np.polyval(t, s), 2).tolist()}


# ---- habillage : bandes de la chaussée relevées sur la photo aérienne, v en mètres depuis l'axe ; ligne : (v, largeur, trait, vide), trait 0 = continue
COUPES = {
    "Pont Anne de Bretagne": dict(trottoirs=[4., -4.], lignes=[(3.8, .15, 0, 0), (0, .12, 3, 3.5), (-3.8, .15, 0, 0)], fresque=(6.4, 4.05, 5., 141.), periode=13),
    "Pont Haudaudine": dict(trottoirs=[6.6, -5.6], lignes=[(5.4, .45, 3, 3.5), (1.5, .15, 0, 0), (-.9, .15, 0, 0), (-4.3, .3, 3, 3.5)], zebra=(1.5, -.9), periode=13),
    "Pont Général Audibert/route": dict(trottoirs=[5.7, -.7], lignes=[(2.5, .12, 3, 10)], teintes=[(-.7, -4.4, (150, 138, 118)), (-4.4, -7.6, (124, 104, 94))], periode=13),
    "Pont Général Audibert/tram": dict(trottoirs=[1.7, -5.2], lignes=[(-4.2, .15, 1.7, 1.55)], tram=[7.1, 3.9], plateforme=(9.2, 1.7), periode=13),
    "Pont Aristide Briand": dict(trottoirs=[7.7, -6.7], lignes=[(4., .3, 10.6, 1.4), (-3.2, .3, 10.6, 1.4)], teintes=[(3.8, -3., (118, 112, 105))], periode=12),
    "Pont Willy Brandt": dict(trottoirs=[7.7, -6.9], lignes=[(6.2, .2, 4.2, 2.3), (3.2, .15, 3., 3.5), (0, .15, 0, 0), (-3.7, .2, 0, 0)], fresque=(-3.85, -6.9, 0., 197.), periode=13),
    "Pont Éric Tabarly": dict(trottoirs=[10.6, 1.4, -1.2, -9.8], ilot=(1.4, -1.2), lignes=[(8.7, .2, 1.6, 1.65), (5.8, .15, 10, 3), (1.7, .2, 0, 0), (-1.5, .2, 0, 0), (-5.1, .15, 10, 3), (-8.3, .2, 1.6, 1.65)], periode=13),
    "Pont Léopold Sédar Senghor": dict(trottoirs=[5.1, -4.8], lignes=[(3.1, .15, 3, 3.5), (-3.2, .15, 3, 3.5)], periode=13),
    "Pont Georges Clemenceau": dict(trottoirs=[7.4, -7.], lignes=[(3.6, .3, 10.6, 1.4), (-3.6, .3, 10.6, 1.4)], teintes=[(3.4, -3.4, (118, 112, 105))], periode=12),
    "Pont de Pirmil/tram": dict(trottoirs=[3., -3.5], lignes=[], tram=[1.4, -1.9], plateforme=(3., -3.5), teintes=[(5.4, 3., (138, 124, 106))], periode=12),
    "Pont de Pirmil/route": dict(trottoirs=[7.6, -6.3], lignes=[(4.6, .15, 3, 3.5), (.95, .12, 0, 0), (.65, .12, 0, 0), (-2.3, .12, 1.5, 5), (-5.1, .2, 3, 3.5)], periode=13),
    "Pont des Trois Continents": dict(trottoirs=[7.1, -6.75], lignes=[(6.1, .25, 3, 1.33), (3., .1, 1.5, 5), (-.15, .15, 0, 0)], fresque=(-3.8, -6.7, 0., 285.), periode=13),
    # autres quartiers ; ht : hauteur des trottoirs au-dessus de la chaussée, quand le nuage ne dit pas 14 cm
    "Pont Saint-Mihiel": dict(trottoirs=[3.9, -4.3], lignes=[(-2.1, .12, 1.5, 1.)], periode=10),
    "Passage de la rue du Pont-Sauvetout": dict(trottoirs=[5.6, -.2], lignes=[], tram=[4.25, 1.2], plateforme=(5.6, -.2), periode=8, ht=.21),
    "Pont de la rue de Feltre": dict(trottoirs=[5.2, -4.4], lignes=[], periode=8, ht=.08),
    "Pont de l'allée des Généraux-Patton-et-Wood": dict(trottoirs=[3.3, -2.7], lignes=[(.4, .15, 0, 0), (-2.35, .12, 3, 3.)], periode=12),
    "Pont du quai Malakoff": dict(trottoirs=[-7., -15.3], lignes=[(-11.2, .15, 3, 3.5)], periode=13, ht=.05),
    "Pont de la Rotonde/route": dict(trottoirs=[3.3, -5.9], lignes=[(.3, .22, 3, 1.1)], teintes=[(.3, -5.9, (113, 109, 104))], periode=12.3, ht=.1),      # bordures et ligne dans le prolongement de celles de la rampe
    "Pont de la Rotonde/rampe": dict(trottoirs=[4.35, -4.82], lignes=[(1.4, .25, 0, 0)], teintes=[(1.4, -4.82, (113, 109, 104))], periode=13, ht=.1),      # à droite de la ligne, d'un enrobé plus sombre, la file partagée par les voitures et les vélos (chevrons) ; à gauche, les bus (photos de rue de 2025 et 2026)
    "Bretelle du pont de la Rotonde": dict(trottoirs=[3.25, -3.25], lignes=[(.8, .14, 0, 0), (.45, .12, 3, 3), (.1, .14, 0, 0)], teintes=[(3.25, -3.25, (115, 109, 102))], periode=12),      # à sens unique vers le sud : les voitures à l'est de la double ligne, les vélos à l'ouest (photos de rue) ; aucun trottoir, les bords ne sont que le pied des glissières
    "Pont du boulevard Saint-Aignan": dict(trottoirs=[9.9, -7.9], lignes=[(8.3, .15, 2, 1.5), (-6.4, .15, 2, 1.5), (1.9, .12, 0, 0), (0, .12, 0, 0)], zebra=(1.8, .1), periode=10.5),
    "Pont du boulevard de la Liberté": dict(trottoirs=[5.4, -4.3], lignes=[(.4, .15, 0, 0)], periode=10),
    "Pont de la rue Chevreul": dict(trottoirs=[7.9, -5.], lignes=[(-.75, .25, 3, 1.5), (6.6, .15, 3, 1.5)], periode=13.5, ht=.1),
    "Pont des Bataillons-FFI": dict(trottoirs=[5.9, -4.8], lignes=[(3.8, .18, 0, 0), (-1.7, .12, 1.5, 5)], periode=13),
    "Pont Rousseau": dict(trottoirs=[7.2, -13.4], lignes=[(3.8, .12, 1.5, 5), (.3, .2, 1., .6)], teintes=[(.1, -3.4, (150, 138, 118))], tram=[-9., -12.1], plateforme=(-4., -13.4), periode=13),
    "Pont du boulevard du Général-de-Gaulle": dict(trottoirs=[8.9, 1.2, -.8, -8.4], ilot=(1.2, -.8), lignes=[(7.4, .2, 3, 1.5), (4.6, .2, 3, 1.5), (-3.2, .2, 3, 1.5), (-6.4, .15, 1.5, 1.5)], periode=13.5),
    "Pont de la Morinière": dict(trottoirs=[3.35, -3.4], lignes=[(0, .12, 1.6, 4.9)], periode=13),
    "Pont de l'avenue André-Malraux": dict(trottoirs=[4.65, -4.2], lignes=[(3.6, .2, 3., 1.5), (.35, .15, 3., 1.5), (-2.8, .2, 3., 1.5)], periode=13.5, ht=.11),
    "Pont de la rue Julien-Marchais": dict(trottoirs=[1.65, -1.45], lignes=[], periode=8, ht=.1),
    # anneau du centre : bordures et bandes lues sur la hauteur et l'écho du nuage (intensité), faute de photo aérienne fine
    "Pont du Général-de-la-Motte-Rouge": dict(trottoirs=[.15, -5.8], lignes=[(1.5, .12, 0, 0), (-7.1, .12, 0, 0)], periode=13, ht=.15),
    "Pont du quai de Versailles": dict(trottoirs=[8., -7.6], lignes=[], tram=[-.3, -3.4], plateforme=(1.4, -5.), periode=8, ht=.17),
    "Pont de la Tortière": dict(trottoirs=[12.1, -9.1], lignes=[(7.8, .2, 3, 1.5), (2.8, .2, 0, 0), (-1.7, .2, 3, 1.5), (-7.5, .2, 3, 1.5)], periode=13.5, ht=.2),
    "Pont du boulevard du Petit-Port": dict(trottoirs=[10., .7, -.6, -9.], ilot=(.7, -.6), lignes=[(5.7, .15, 3, 3.5)], tram=[-3.2, -6.4], plateforme=(-.6, -9.), periode=13, ht=.08),
    "Pont du boulevard Amiral-Courbet": dict(trottoirs=[8.6, -4.1], lignes=[], tram=[4.15, .65], plateforme=(6., -1.2), periode=10, ht=.05),
    "Pont de la Roche": dict(trottoirs=[1.1, -2.7], lignes=[], periode=8, ht=.22),
    "Pont de l'avenue du Parc-de-Procé": dict(trottoirs=[3.2, -2.7], lignes=[], periode=8, ht=.04),
    "Pont du boulevard des Anglais": dict(trottoirs=[4.1, -2.8], lignes=[(3.2, .2, 0, 0), (.9, .12, 3, 3.5), (-1.7, .2, 3, 1.5)], periode=13, ht=.09),
    "Pont de la rue Bouchaud": dict(trottoirs=[4.8, -1.7], lignes=[(2.7, .12, 2, 1.5)], periode=10.5, ht=.08),
    "Pont de Tbilissi": dict(trottoirs=[4.4, -5.2], lignes=[(2.2, .12, 0, 0), (-.5, .12, 0, 0), (-3.6, .2, 1.8, 1.45)], periode=13),
}
WMS = "https://data.geopf.fr/wms-r?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=HR.ORTHOIMAGERY.ORTHOPHOTOS&FORMAT=image/jpeg&STYLES=&CRS=EPSG:2154"
_g = np.random.default_rng(4)


def bruit(h, w, my, mx):                                             # bruit lisse qui se raccorde dans les deux sens, my × mx mailles
    a = _g.random((my, mx)); y, x = np.arange(h) * my / h, np.arange(w) * mx / w; i, j = y.astype(int), x.astype(int); f, e = (y - i)[:, None], (x - j)[None]; f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e); k, l = (i + 1) % my, (j + 1) % mx
    return a[i][:, j] * (1 - f) * (1 - e) + a[i][:, l] * (1 - f) * e + a[k][:, j] * f * (1 - e) + a[k][:, l] * f * e


def ecrit_image(nom, c, q=74): im = Image.fromarray(np.clip(c, 0, 255).astype("u1")); f = SORTIE.replace("ponts.json", "ponts_images/") + nom; os.makedirs(os.path.dirname(f), exist_ok=True); im.save(f, **({} if nom.endswith("png") else {"quality": q, "optimize": True})); print("  ", nom, im.size, os.path.getsize(f) // 1024, "Ko")


def dalles_sol(c, v, s, a, b, pas, ton, joint):                      # calepinage : pavage ou dalles de trottoir entre v = a et v = b
    k = (v <= a) & (v > b); q = c[:, k]; y = s[:, None] / pas; x = (v[k] - b)[None] / pas; t = np.sin(np.floor(y) * 12.9898 + np.floor(x) * 78.233) * 43758.5453; q = q * 0 + np.array(ton, float) * (1 + .10 * (t - np.floor(t))[..., None] - .05); jo = (np.minimum(y % 1, 1 - y % 1) * pas < joint) | (np.minimum(x % 1, 1 - x % 1) * pas < joint); q[jo] *= .84; c[:, k] = q


def chaussee(cle, k, g, d, w=512, h=256):                            # une travée type vue de dessus : colonnes = travers du pont (gauche à gauche), lignes = le long
    p = k["periode"]; v = g - (np.arange(w) + .5) / w * (g - d); s = (np.arange(h) + .5) / h * p; c = np.tile(np.array([102., 101, 100]), (h, w, 1)); T = sorted(k["trottoirs"], reverse=True); route = np.zeros(w, bool)
    zones = [(T[0], T[-1])] if not k.get("ilot") else [(T[0], k["ilot"][0]), (k["ilot"][1], T[-1])]
    if k.get("plateforme") and len(T) == 2 and T[0] <= k["plateforme"][1]: zones = [T]                          # la plate-forme du tram tient le côté gauche
    for a, b in zones: route |= (v < a) & (v > b)
    c[:, ~route] = (142, 139, 132); dalles_sol(c, v, s, g, T[0], .5, (146, 142, 134), .02); dalles_sol(c, v, s, T[-1], d, .5, (146, 142, 134), .02)
    if k.get("ilot"): dalles_sol(c, v, s, *k["ilot"], .5, (138, 134, 126), .02)
    for a, b, t in k.get("teintes", []): c[:, (v < a) & (v > b)] = t
    if k.get("plateforme"): dalles_sol(c, v, s, *k["plateforme"], .22, (118, 112, 104), .012)
    for a in np.arange(T[-1], T[0], 3.3):                            # traces de roulement
        for e in (.85, 2.45): c *= 1 - .07 * np.exp(-((v - a - e) / .28) ** 2)[None, :, None] * route[None, :, None]
    gr = .5 * bruit(h, w, h // 3, w // 3) + .5 * bruit(h, w, h // 7, w // 7); c *= (.88 + .24 * gr)[..., None]; c *= (.90 + .2 * bruit(h, w, 4, 9))[..., None]; ta = np.clip((bruit(h, w, 9, 17) - .74) * 8, 0, 1); c *= (1 - .08 * ta)[..., None]
    for t in T: c *= 1 - .30 * np.exp(-((v - t) / .22) ** 2)[None, :, None]; c[:, np.abs(v - t) < .1] = (168, 163, 152)                 # bordure de granite, poussière dans le fil d'eau
    for y, l, tr, vi in k["lignes"]: q = np.abs(v - y) < max(l, .12) / 2 + .02; m = np.ones(h, bool) if not tr else ((s % (tr + vi)) < tr); u = .80 + .2 * bruit(h, w, 40, 60); c[np.ix_(m, q)] = (np.array([222., 222, 216]) * u[..., None])[np.ix_(m, q)]
    if k.get("zebra"): a, b = k["zebra"]; q = ((s[:, None] + (v[None] - b) * 1.1) % (p / 3) < .55) & (v < a) & (v > b); c[q] = (212, 212, 206)
    for y in k.get("tram", []):
        for e in (-.7175, .7175): r = np.abs(v - y - e); c[:, r < .11] *= .72; c[:, r < .045] = (150, 146, 140); c[:, np.abs(v - y - e + np.sign(e) * .06) < .022] = (44, 42, 40)
    ecrit_image(f"chaussee_{cle}.jpg", c, 72)


def fresque(t, cle, k):                                              # la piste peinte, reprise de la photo aérienne redressée le long du pont
    a, b, s0, s1 = k["fresque"]; A = np.array(t["axe"]) + O; e = (A[-1] - A[0]) / np.hypot(*(A[-1] - A[0])); n = np.array([-e[1], e[0]]); s = np.linspace(s0, s1, 2048); v = np.linspace(a - .15, b + .15, 32)
    P = A[0] + e * (s[None, :, None] - t["s_axe"]) + n * v[:, None, None]; B = [*(np.floor(P.reshape(-1, 2).min(0)) - 5), *(np.ceil(P.reshape(-1, 2).max(0)) + 5)]; W, H = int((B[2] - B[0]) * 8), int((B[3] - B[1]) * 8)
    r = urllib.request.urlopen(urllib.request.Request(f"{WMS}&BBOX={','.join(map(str, B))}&WIDTH={W}&HEIGHT={H}", headers={"User-Agent": "python"}), timeout=120).read(); im = np.asarray(Image.open(io.BytesIO(r)).convert("RGB"), float)
    c = np.stack([map_coordinates(im[..., q], [(B[3] - P[..., 1]) * 8 - .5, (P[..., 0] - B[0]) * 8 - .5], order=1) for q in range(3)], -1); c = c.mean() + (c - c.mean()) * 1.12; ecrit_image(f"fresque_{cle}.jpg", c, 80)


def voie(nom, axes, w, h, larg, bords_beton=True, p=3.6):            # ballast et traverses, six par période de 3,6 m
    v = larg / 2 - (np.arange(w) + .5) / w * larg; s = (np.arange(h) + .5) / h * p; g = .6 * bruit(h, w, h // 3, w // 3) + .4 * _g.random((h, w)); c = np.array([116., 104, 94]) * (.55 + .85 * g)[..., None]; c *= (.88 + .2 * bruit(h, w, 3, 7))[..., None]
    for y in axes: k = (np.abs(v - y) < 1.28)[None] & ((s % .6) < .25)[:, None]; c[k] = (np.array([134., 128, 118]) * (.86 + .22 * bruit(h, w, 40, 50))[..., None])[k]; c *= 1 - np.array([.06, .12, .17]) * np.exp(-((np.abs(v - y) - .75) / .25) ** 2)[None, :, None]
    if bords_beton: k = np.abs(v) > larg / 2 - .85; c[:, k] = (np.array([150., 146, 138]) * (.8 + .3 * bruit(h, w, 60, 90))[..., None])[:, k]; c[:, np.abs(np.abs(v) - larg / 2 + .85) < .04] *= .5
    ecrit_image(nom, c, 72)


def matieres():                                                      # béton coffré, pierre de taille, platelage de bois, et garde-corps découpés (canal alpha)
    n = 512; cou = .5 * bruit(n, n, 3, 40) + .3 * bruit(n, n, 5, 90) + .2 * bruit(n, n, 9, 170); ta = .5 * bruit(n, n, 6, 6) + .3 * bruit(n, n, 14, 14) + .2 * bruit(n, n, 40, 40); fin = bruit(n, n, 170, 170)
    c = np.ones((n, n, 3)) * 236. * (1 - .20 * np.clip((cou - .5) * 3, 0, 1) - .16 * np.clip((ta - .5) * 3, 0, 1) - .10 * fin)[..., None] * [1, .99, .97]                      # 8 m de côté : banches de 2 m × 1 m, trous de banche
    for y in range(0, n, 64): c[y:y + 2] *= .80
    for x in range(0, n, 128): c[:, x:x + 2] *= .84
    for y in range(32, n, 64):
        for x in range(32, n, 64): c[y:y + 3, x:x + 3] *= .55
    ecrit_image("beton.jpg", c, 54)
    ra = 12; y = np.arange(n) * ra / n; k = y.astype(int); w = y - k; L_ = 5; x = np.arange(n) * L_ / n; xx = (x[None] + (k % 2)[:, None] * .5) % L_; j = xx.astype(int); ton = _g.uniform(.74, 1.08, (ra, L_))[k[:, None], j]; te = _g.uniform(-1, 1, (ra, L_))[k[:, None], j]                            # 4,8 m de côté : assises de 40 cm
    c = 232. * (ton * (.80 + .22 * fin + .1 * ta))[..., None] * np.stack([1 + .03 * te, 1 + 0 * te, 1 - .06 * te - .03], -1); jo = (np.minimum(w, 1 - w)[:, None] < .035) | (np.minimum(xx % 1, 1 - xx % 1) < .014); c[jo] *= .62; c *= (1 - .28 * np.clip((cou - .5) * 3.5, 0, 1))[..., None]; ecrit_image("pierre.jpg", c, 58)
    m = 256; y = np.arange(m) * 16 / m; k = y.astype(int); c = np.ones((m, m, 3)) * (_g.uniform(.82, 1.05, 16)[k][:, None] * (.78 + .3 * bruit(m, m, 100, 8)))[..., None] * 226; c[(y - k) < .13] *= .5; ecrit_image("planches.jpg", c, 76)
    h, w = 64, 128                                                    # 2 m de long, 1 m de haut ; blanc : la couleur vient des sommets
    def grille(nom, traits, ton=1.):
        a = np.zeros((h * 4, w * 4)); [a.__setitem__((slice(int(y0 * h * 4), max(int(y1 * h * 4), int(y0 * h * 4) + 1)), slice(int(x0 * w * 4), int(x1 * w * 4))), 1) for x0, x1, y0, y1 in traits]; a = a.reshape(h, 4, w, 4).mean((1, 3)); ecrit_image(nom, np.dstack([np.full((h, w), 238.)] * 3 + [a * 255]))
    b = lambda n_, l, y0=.1, y1=.93: [(i / n_ + .5 / n_ - l / 4, i / n_ + .5 / n_ + l / 4, y0, y1) for i in range(n_)]                      # n_ barreaux de l mètres sur 2 m ; y = 0 en haut
    grille("barreaux.png", b(16, .055) + [(0, 1, 0, .07), (0, 1, .90, .96), (0, .035, 0, 1)]); grille("lisses.png", [(0, 1, y, y + .045) for y in (.02, .26, .48, .70, .90)] + [(0, .035, 0, 1), (.5, .535, 0, 1)]); grille("ornes.png", b(12, .085, .2, .84) + [(0, 1, 0, .16), (0, 1, .82, .94), (0, .08, 0, 1)])


def habille(T, tout=True):                                           # images et bandes de chaque tablier, ajoutées à ponts.json
    global _g
    ile = [t for t in T if "bouts" not in t and t["nom"] != BRETELLE[0]]
    if tout: habille_(ile); voie("voie_double.jpg", (1.95, -1.95), 512, 256, 10.4); voie("voie_simple.jpg", (0.,), 256, 256, 5., False); matieres()
    _g = np.random.default_rng(17); habille_([t for t in T if not any(t is q for q in ile)])      # les autres quartiers après, pour que les images de l'île ne changent pas


def habille_(T):
    for t in T:
        cle = next((q for q in (t["nom"], f"{t['nom']}/{t['tablier']}") if q in COUPES), None); t["cle"] = None
        if not cle: continue
        k = COUPES[cle]; C = np.array(t["coupes"]); g, d = float(np.median(C[:, 1])) + .4, float(np.median(C[:, 2])) - .4; t["cle"] = "".join(q for q in unicodedata.normalize("NFD", cle.lower()) if q.isalnum()).replace("pont", ""); t["profil"] = dict(k, g=round(g, 2), d=round(d, 2))
        chaussee(t["cle"], k, g, d)
        if "fresque" in k: fresque(t, t["cle"], k)


def routes(b, f="data/jumeau/brut/routes.geojson"):                  # axes des rues de la BD TOPO : le fichier local s'il est là, sinon le service de l'IGN par pages de 1 000
    if os.path.exists(f):
        z = shapely.box(*b); return [k for k in json.load(open(f))["features"] if k["geometry"] and ("chaussée" in (k["properties"]["nature"] or "") or "Rond" in (k["properties"]["nature"] or "")) and shape(k["geometry"]).intersects(z)]
    u = "https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=BDTOPO_V3:troncon_de_route&SRSNAME=EPSG:2154&OUTPUTFORMAT=application/json&COUNT=1000&BBOX=" + ",".join(map(str, b)) + ",EPSG:2154&STARTINDEX="; o = []
    while len(o) % 1000 == 0: time.sleep(1); q = json.load(urllib.request.urlopen(urllib.request.Request(u + str(len(o)), headers={"User-Agent": "python"}), timeout=120))["features"]; o += q; assert q or o
    return [k for k in o if "chaussée" in (k["properties"]["nature"] or "") or "Rond" in (k["properties"]["nature"] or "")]


DESSOUS = ("Pont du boulevard du Général-de-Gaulle",)                 # ses deux mâts de l'inventaire (5 m) tombent en pleine chaussée, à 3,5 et 5,4 m de l'axe : ils éclairent sans doute le dessous, on les laisse de côté


def luminaires(T, ajout=False, inventaire=None):                                                   # l'éclairage public de Nantes Métropole (Licence Ouverte) : un mât par support, avec sa hauteur, sa saillie et sa couleur ; ceux des ponts vont dans ponts.json
    f = SORTIE.replace("ponts.json", "luminaires.json"); b = (-1760, -2760, 4260, 4260); lo, la = (np.sort(q)[[0, -1]] for q in pyproj.Transformer.from_crs(2154, 4326, always_xy=True).transform(*(np.array([[b[0], b[2], b[0], b[2]], [b[1], b[3], b[3], b[1]]], float) + O[:, None]))); u = "https://data.nantesmetropole.fr/api/explore/v2.1/catalog/datasets/244400404_luminaires-eclairage-public-nantes-metropole/exports/geojson?where="
    q = urllib.request.Request(u + urllib.parse.quote(f"in_bbox(geo_point_2d, {la[0]:.5f}, {lo[0]:.5f}, {la[1]:.5f}, {lo[1]:.5f})"), headers={"User-Agent": "python"}); F = json.load(open(inventaire) if inventaire else urllib.request.urlopen(q, timeout=300))["features"]; X = np.c_[pyproj.Transformer.from_crs(4326, 2154, always_xy=True).transform(*np.array([k["geometry"]["coordinates"] for k in F]).T)] - O
    S = {}; [S.setdefault(k["properties"]["id_support"] or k["properties"]["identifiant"], []).append((x, k["properties"])) for x, k in zip(X, F)]; mnt = relief("MNT", (*(np.array(b[:2]) + O), *(np.array(b[2:]) + O))); L = []; n0 = 0
    for l in S.values():
        x = np.mean([a for a, _ in l], 0); p = l[0][1]; h = max(q["hauteur_support"] or 0 for _, q in l); sa = max(q["saillie"] or 0 for _, q in l)
        if h < 2.5 or h > 40: n0 += 1; continue                     # hauteur inconnue ou luminaire au sol : on ne l'invente pas
        L.append(dict(x=round(float(x[0]), 2), y=round(float(x[1]), 2), z=round(float(mnt(*(x + O)[:, None])[0]), 2), h=h, tetes=len(l), saillie=sa if sa < 5 else 0, forme=p["forme_support"], couleur=p["couleur_support"], nature=p["nature_support"], foyer=p["type_foyer"]))
    P = np.array([[l["x"], l["y"]] for l in L]); libre = np.ones(len(L), bool)
    vers = pyproj.Transformer.from_crs(2154, 4326, always_xy=True).transform; nord = np.array(vers(*(P + O).T)[1]) >= round(float(vers(*(O - 760))[1]), 5)
    for t in T:
        A = np.array(t["axe"]); C = np.array(t["coupes"]); lus = ajout or bool(t.get("mats"))      # lus : mâts déjà rangés, ou relevés sur le nuage
        if not lus: t["mats"] = []
        if t["tablier"] not in ("route", "tram"): continue
        e = (A[1] - A[0]) / np.hypot(*(A[1] - A[0])); s = (P - A[0]) @ e + t["s_axe"]; v = (P - A[0]) @ np.array([-e[1], e[0]])
        if len(A) > 2: s, v = Axe(A).sv(P); s += t["s_axe"]
        k = libre & (s > t["s0"]) & (s < t["s1"]) & (v < np.interp(s, C[:, 0], C[:, 1]) + .8) & (v > np.interp(s, C[:, 0], C[:, 2]) - .8); libre &= ~k
        if k.any() and ajout and not t["mats"]: print(f"   {t['nom']} / {t['tablier']} : {int(k.sum())} mâts de l'inventaire sur le tablier, pas encore modelés")
        if lus or t["nom"] in DESSOUS: continue
        if "bouts" not in t and t["nom"] != BRETELLE[0]: k &= nord      # ponts de l'île : l'inventaire tel qu'il a été pris pour eux ; leurs mâts plus au sud (Trois Continents) sont déjà modelés d'après les premiers
        t["mats"] = sorted([round(float(s[i]), 1), round(float(np.clip(v[i], np.interp(s[i], C[:, 0], C[:, 2]) + .35, np.interp(s[i], C[:, 0], C[:, 1]) - .35)), 1), L[i]["h"], L[i]["saillie"], L[i]["tetes"], L[i]["couleur"]] for i in np.nonzero(k)[0]); print(f"   {t['nom']} / {t['tablier']} : {len(t['mats'])} mâts d'éclairage")
    for i, l in enumerate(L):                                        # on garde les carrés de la maquette, sauf celui des Nefs qui a déjà les siens
        c = [n for n, q in CADRES.items() if q[0] <= l["x"] + O[0] < q[2] and q[1] <= l["y"] + O[1] < q[3]]; libre[i] &= bool(c) and "essai" not in c
    bat = shapely.STRtree([shapely.Polygon(g[0]) for _, g in json.load(open(D + "batiments_nantes.json"))]); murs = np.zeros(len(L), bool); murs[bat.query(shapely.points(P + O), predicate="dwithin", distance=.8)[0]] = True; libre &= ~murs
    eau = shapely.STRtree([g for z, g in plans()] + [q.buffer(-.4) for k in json.load(open("data/nm/surfaces_hydro.geojson"))["features"] if k["properties"]["persistance"] == "Permanent" for q in [shapely.make_valid(shapely.force_2d(shape(k["geometry"])))]]); noye = np.zeros(len(L), bool); noye[eau.query(shapely.points(P + O), predicate="intersects")[0]] = True; noye &= libre; libre &= ~noye      # aucun mât dans l'eau : Loire, Sèvre, Erdre, canal, douves
    R = [shapely.force_2d(shape(k["geometry"])) for k in routes((b[0] + O[0], b[1] + O[1], b[2] + O[0], b[3] + O[1]))]; ar = shapely.STRtree(R)                              # la crosse regarde la chaussée la plus proche
    for l, i in zip(L, ar.nearest(shapely.points(P + O))): q = shapely.Point(l["x"] + O[0], l["y"] + O[1]); e = shapely.shortest_line(q, R[i]).coords; l["az"] = round(float(np.degrees(np.arctan2(e[-1][1] - e[0][1], e[-1][0] - e[0][0]))), 1)
    V = json.load(open(f)) if ajout else []                         # en ajout : la liste rangée reste telle quelle, on n'y joint que les mâts des carrés de l'anneau qui n'y sont pas
    if ajout: an = [CADRES[n] for n in ZONES["anneau"]]; libre &= np.array([any(q[0] <= x < q[2] and q[1] <= y < q[3] for q in an) for x, y in P + O]) & (cKDTree([[l["x"], l["y"]] for l in V]).query(P)[0] > .5); print(f"   {len(V)} mâts gardés, {int(libre.sum())} ajoutés ; inventaire de y = {P[:, 1].min():.0f} à {P[:, 1].max():.0f} m")
    json.dump(V + [l for l, k in zip(L, libre) if k], open(f, "w"), ensure_ascii=False, separators=(",", ":")); print("  ", os.path.basename(f), len(V) + int(libre.sum()), "mâts dans la maquette, hors des ponts et du carré des Nefs ;", n0, "supports sans hauteur et", int(murs.sum()), "luminaires de façade laissés de côté,", int(noye.sum()), "dans l'eau")


def tout(voulu):
    os.makedirs(D + "ile", exist_ok=True); J = json.load(open(SORTIE)) if voulu and os.path.exists(SORTIE) else {"tabliers": []}; T = []; faits = [(p[:2], lambda p=p: mesure(*p)) for p in PONTS] + [(BRETELLE[:2], bretelle)] + [((p["nom"], p["tab"]), lambda p=p: dalle(**p)) for p in OUVRAGES] + [((p["nom"], p["tab"]), lambda p=p: escalier(**p)) for p in ESCALIERS] + [((RAMPE["nom"], RAMPE["tab"]), lambda: rampe(**RAMPE))] + [((p["nom"], p["tab"]), lambda p=p: brisee(**p)) for p in BRISEES]
    for cle, f in faits:
        a = [t for t in J["tabliers"] if (t["nom"], t["tablier"]) == cle]; T += a if voulu and a and not any(q in cle[0] for q in voulu) else [f()]
    raccorde_rotonde(T)
    if voulu: habille_([t for t in T if any(q in t["nom"] for q in voulu)]); [t.setdefault("mats", []) for t in T]      # les autres tabliers gardent leurs images et leurs mâts ; luminaires.json se refait à part (« luminaires »)
    else: habille(T); luminaires(T)
    json.dump({"origine": O.tolist(), "tabliers": T, "couverts": [couvert(**q) for q in COUVERTS]}, open(SORTIE, "w"), ensure_ascii=False, separators=(",", ":")); print(SORTIE, os.path.getsize(SORTIE) // 1024, "Ko")


if __name__ == "__main__":
    if sys.argv[1:2] == ["luminaires"]: luminaires(json.load(open(SORTIE))["tabliers"], True, *sys.argv[2:3])
    else: tout(sys.argv[1:])
