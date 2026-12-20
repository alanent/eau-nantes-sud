"""Film d'un scénario d'inondation sur toute la vue Nantes Sud-Loire, 1920×1080 : carton d'explication,
légende, noms de lieux, échelle, échelle de crue de la Loire et frise des forçages (niveaux + pluie).

    python cartes/nantes/inondation_film.py <scenario>          (lit data/crues/sim_<scenario>_20.npz)
      s3 -> out/film_scenario_maximal.mp4          s4 -> out/film_scenario_catastrophe.mp4
      s5 -> out/film_40_jours_de_pluie.mp4         s6 -> out/film_mousson_record.mp4
      s7 -> out/film_2100_mer_plus_1m_mousson.mp4
    TEST=1 python cartes/nantes/inondation_film.py <scenario>  ->  3 images de contrôle dans out/_film_max/
Les scénarios de 40 jours (s5-s7) sont montrés à 2 images par pas de 3 h (frise en jours, pluie en mm/jour).
"""
import sys, os, json, subprocess, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from PIL import Image, ImageFilter
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
fm.fontManager.addfont("/System/Library/Fonts/Avenir Next.ttc")
plt.rcParams["font.family"] = "Avenir Next"
INK = "#070d18"; INKA = np.array([7, 13, 24]) / 255
WATER = np.array([0.00, 1.00, 0.84]); WATER_CORE = np.array([0.82, 1.00, 0.96]); ALERT = np.array([1.00, 0.62, 0.25])
SC = sys.argv[1] if len(sys.argv) > 1 else "s3"
d = np.load(f"data/crues/sim_{SC}_20.npz"); g = np.load("data/crues/grille.npz")
DX = float(d["dx"]); GX0, GY0, GX1, GY1 = d["bbox"]; frames = d["frames"]; ser = d["series"]
BX0, BY0, BX1, BY1 = 346000, 6678400, 362000, 6689600
r0, r1 = int((GY1 - BY1) / DX), int((GY1 - BY0) / DX); c0, c1 = int((BX0 - GX0) / DX), int((BX1 - GX0) / DX)
crop = lambda a: a[r0:r1, c0:c1]
loire = crop(d["loire"])
bati = g["bati"]; bati = crop(bati[:bati.shape[0] // 2 * 2, :bati.shape[1] // 2 * 2].reshape(bati.shape[0] // 2, 2, -1, 2).mean((1, 3)))
e = np.load("data/cosia/sud_loire_eau.npy").astype("f4")
perm = (np.asarray(Image.fromarray(e).resize((c1 - c0, r1 - r0), Image.BILINEAR)) > 0.3) | loire
perm_d = ndimage.binary_dilation(perm, iterations=1)

FW, FH = 1920, 1080
MW = FW; MH = int(round(MW * (BY1 - BY0) / (BX1 - BX0)))          # 1920 × 1344 : on montre le haut (Loire), le bas passe sous le bandeau
MTOP = 0
base = np.asarray(Image.open("out/_base_sud_loire.jpg").resize((MW, MH), Image.LANCZOS)).astype("f4") / 255
pe = ndimage.gaussian_filter(np.asarray(Image.fromarray(perm.astype("f4")).resize((MW, MH), Image.BILINEAR)), 1.0)
base = base * (1 - pe[..., None]) + (WATER * 0.45 + 0.2 * base) * pe[..., None]
PL = ndimage.gaussian_filter(np.asarray(Image.fromarray(loire.astype("f4")).resize((MW, MH), Image.BILINEAR)), 1.0)[..., None]   # lit de la Loire
bu = np.asarray(Image.fromarray((bati > 0.25).astype("f4")).resize((MW, MH), Image.NEAREST)) > 0.5
SIG = max(1.2, 0.45 * MW / (c1 - c0))

def eau(hh, lev=None):
    hh = np.where(perm_d, 0, hh)
    lab, n = ndimage.label(hh > 0.05)
    if n:
        sz = ndimage.sum(np.ones_like(hh), lab, np.arange(1, n + 1))
        pk = ndimage.maximum(hh, lab, np.arange(1, n + 1))
        drop = np.nonzero((sz < 8) | (pk < 0.15))[0] + 1                 # flaques de pluie dans les micro-creux du relief
        hh = np.where(np.isin(lab, drop), 0, hh)
    hu = ndimage.gaussian_filter(np.clip(np.asarray(Image.fromarray(hh.astype("f4")).resize((MW, MH), Image.BICUBIC)), 0, None), SIG)
    m = np.clip((hu - 0.05) / 0.10, 0, 1); dep = np.clip(hu / 2.0, 0, 1)[..., None]
    halo = ndimage.gaussian_filter(m, 6) * (1 - m)
    edge = np.clip(ndimage.gaussian_filter(m, 1.5) * (1 - ndimage.gaussian_filter(m, 1.5)) * 4, 0, 1)
    col = WATER * (0.55 + 0.45 * (1 - dep)) * (1 - dep * 0.35) + WATER_CORE * 0.25 * (1 - dep)
    out = base * (1 - 0.88 * m[..., None]) + col * 0.88 * m[..., None] + WATER * 0.45 * halo[..., None]
    out = out * (1 - 0.7 * edge[..., None]) + WATER_CORE * 0.7 * edge[..., None]
    hit = bu & (hu > 0.2); out[hit] = out[hit] * 0.35 + ALERT * 0.65
    if lev is not None:                                   # la Loire s'éclaire quand son niveau monte
        k = float(np.clip((lev - 2.0) / 7.0, 0, 1))
        out = out * (1 - PL * 0.55 * k) + (WATER * (0.55 + 0.25 * k) + WATER_CORE * 0.35 * k) * PL * 0.55 * k
    return np.clip(out, 0, 1)

meta = json.load(open("app/site/meta.json"))
def sxy(x, y): return (x - BX0) / (BX1 - BX0) * MW, MTOP + (BY1 - y) / (BY1 - BY0) * MH
LABS = [l for l in meta["labels"] if 6680400 < l["y"] < 6689500 and BX0 + 300 < l["x"] < BX1 - 300]

t_all, lo_all, ve_all, qs_all, pl_all, ai_all = ser.T
PLUIE = d["pluie"]
DUR = float(round(t_all.max() / 24) * 24); LONG = DUR > 200
YT = float(np.ceil(max(lo_all.max(), ve_all.max()) + 2.3))
def mil(v):
    """Entier avec espace fine insécable pour les milliers (5 405)."""
    return f"{v:,.0f}".replace(",", "\u202f")


def fmtfr(x, n=1): return f"{x:.{n}f}".replace(".", ",")

def habillage(fig, img, th, hh, show_ui=True, lev_max=False):
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off(); ax.set_xlim(0, FW); ax.set_ylim(FH, 0)
    ax.imshow(img, extent=(0, MW, MTOP + MH, MTOP), interpolation="bilinear")
    # bandeaux sombres haut-gauche et bas
    if show_ui:
        for j_ in range(14):                                            # fondu vers le bandeau bas
            ax.add_patch(plt.Rectangle((0, FH - 250 - (j_ + 1) * 5), FW, 5, fc=INK, ec="none", alpha=0.86 * (1 - (j_ + 1) / 15)))
        ax.add_patch(plt.Rectangle((0, FH - 250), FW, 250, fc=INK, ec="none", alpha=0.86))
        from matplotlib.patches import FancyBboxPatch
        ax.add_patch(FancyBboxPatch((18, 14), 690, 192, boxstyle="round,pad=0,rounding_size=14", fc=INK, ec=(0.82, 1, 0.96, 0.18), alpha=0.82))
    for l in (LABS if show_ui else []):
        x, y = sxy(l["x"], l["y"])
        if y > FH - 260 or (x < 730 and y < 225) or (x > FW - 260 and 180 < y < 780): continue
        kw = dict(color="white", alpha=0.85, fontsize=13, ha="center", va="center")
        txt = l["n"].upper() if l["k"] == "commune" else l["n"]
        if l["k"] == "commune": kw.update(fontsize=14, fontweight="bold")
        if l["k"] == "eau": kw.update(color=tuple(WATER_CORE), style="italic", fontsize=14)
        if l["k"] == "lieu": kw.update(alpha=0.7, fontsize=12)
        t_ = ax.text(x, y, txt, **kw)
        import matplotlib.patheffects as pe_
        t_.set_path_effects([pe_.withStroke(linewidth=3.5, foreground=INK, alpha=0.9)])
    if not show_ui: return ax
    jj, hh_ = int(th // 24) + 1, int(round(th % 24)) % 24
    ax.text(36, 52, ENTETE, fontsize=15, color=tuple(WATER_CORE), fontweight="bold")
    ax.text(36, 108, f"Jour {jj}  ·  {hh_:02d} h", fontsize=38, color="white", fontweight="bold")
    ai = ((hh > 0.05) & ~perm).sum() * DX * DX / 1e6
    bt = ((bati > 0.25) & (hh > 0.2)).sum() * DX * DX / 1e4
    ax.text(36, 150, f"{fmtfr(ai)} km² sous l'eau", fontsize=19, color="white", alpha=0.92)
    ax.text(36, 182, f"{bt:.0f} ha de quartiers bâtis les pieds dans l'eau", fontsize=17, color=tuple(ALERT))
    # frise
    cax = fig.add_axes([36 / FW, 26 / FH, 1060 / FW, 190 / FH]); cax.set_facecolor("none")
    for s_ in cax.spines.values(): s_.set_visible(False)
    cax.tick_params(colors="white", labelsize=11, length=0)
    c2 = cax.twinx(); c2.set_facecolor("none"); [s_.set_visible(False) for s_ in c2.spines.values()]
    if LONG: c2.bar(np.arange(len(PLUIE)) * 24 + 12, PLUIE, width=20, color=(0.55, 0.65, 0.85), alpha=0.45); c2.set_ylim(0, PLUIE.max() * 4.5)
    else: c2.bar(t_all, pl_all, width=1.0, color=(0.55, 0.65, 0.85), alpha=0.45); c2.set_ylim(0, pl_all.max() * 3.2)
    c2.invert_yaxis(); c2.set_yticks([])
    k = t_all <= th + 1e-6
    cax.plot(t_all, lo_all, color=WATER_CORE, lw=1.0, alpha=0.25); cax.plot(t_all, ve_all, color=WATER, lw=1.0, alpha=0.2)
    cax.plot(t_all[k], lo_all[k], color=WATER_CORE, lw=2.0); cax.plot(t_all[k], ve_all[k], color=WATER, lw=2.0)
    cax.axvline(th, color="white", lw=1.2, alpha=0.85)
    cax.set_xlim(0, DUR); cax.set_ylim(-2.5, YT); cax.set_yticks(list(range(-2, int(YT), 2)))
    if LONG:
        cax.set_xticks([d_ * 24 + 12 for d_ in range(0, int(DUR / 24), 5)]); cax.set_xticklabels([f"jour {d_ + 1}" for d_ in range(0, int(DUR / 24), 5)])
        for x in range(120, int(DUR), 120): cax.axvline(x, color="white", alpha=0.08, lw=0.8)
    else:
        cax.set_xticks([12, 36, 60, 84, 108]); cax.set_xticklabels([f"jour {i}" for i in range(1, 6)])
        for x in (24, 48, 72, 96): cax.axvline(x, color="white", alpha=0.08, lw=0.8)
    cax.text(0, YT - 0.3, "m NGF", fontsize=10.5, color="white", alpha=0.55, va="top")
    cax.text(DUR * (0.07 if LONG else 0.083), YT - 0.3, "— Loire à Nantes", fontsize=12, color=tuple(WATER_CORE), va="top")
    cax.text(DUR * (0.22 if LONG else 0.283), YT - 0.3, "— Sèvre à Vertou", fontsize=12, color=tuple(WATER), va="top")
    cax.text(DUR * (0.37 if LONG else 0.483), YT - 0.3, "barres : pluie (mm/jour)" if LONG else "barres : pluie (mm/h)", fontsize=12, color=(0.65, 0.73, 0.92), va="top")
    lo_i, ve_i = np.interp(th, t_all, lo_all), np.interp(th, t_all, ve_all)
    pl_i = PLUIE[min(int(th // 24), len(PLUIE) - 1)] if LONG else np.interp(th, t_all, pl_all)
    cax.text(DUR * 0.992, YT - 0.3, f"Loire {fmtfr(lo_i, 2)} m  ·  Sèvre {fmtfr(ve_i, 2)} m  ·  pluie {fmtfr(pl_i, 0 if LONG else 1)} {'mm ce jour' if LONG else 'mm/h'}",
             fontsize=12, color="white", alpha=0.85, ha="right", va="top")
    # légende
    lx, ly = 1180, FH - 196
    ax.text(lx, ly, "Hauteur d'eau", fontsize=15, color="white")
    for j_, (lab, dd) in enumerate([("10 cm", 0.1), ("50 cm", 0.5), ("1 m", 1.0), ("2 m et +", 2.0)]):
        dep = min(dd / 2, 1); col = WATER * (0.55 + 0.45 * (1 - dep)) * (1 - dep * 0.35) + WATER_CORE * 0.25 * (1 - dep)
        ax.add_patch(plt.Rectangle((lx + j_ * 86, ly + 14), 80, 20, fc=tuple(np.clip(col, 0, 1)), ec="none"))
        ax.text(lx + j_ * 86 + 40, ly + 52, lab, fontsize=12, color="white", alpha=0.8, ha="center")
    yy = ly + 86
    ax.add_patch(plt.Rectangle((lx, yy), 36, 18, fc=tuple(WATER * 0.5), ec="none"))
    ax.text(lx + 46, yy + 9, "Loire et cours d'eau en temps normal", fontsize=12.5, color="white", alpha=0.85, va="center")
    ax.add_patch(plt.Rectangle((lx, yy + 30), 36, 18, fc=tuple(ALERT), ec="none"))
    ax.text(lx + 46, yy + 39, "bâti avec plus de 20 cm d'eau", fontsize=12.5, color="white", alpha=0.85, va="center")
    # échelle de crue de la Loire à Nantes
    gx, gy0, gy1 = FW - 190, 290, 720                      # graduée de -2 m à YT m NGF
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((gx - 50, gy0 - 96), 196, gy1 - gy0 + 142, boxstyle="round,pad=0,rounding_size=12", fc=INK, ec=(0.82, 1, 0.96, 0.18), alpha=0.82))
    Yg = lambda v: gy1 - (v + 2) / (YT + 2) * (gy1 - gy0)
    lev = float(lo_all.max()) if lev_max else float(np.interp(th, t_all, lo_all))
    ax.text(gx + 48, gy0 - 72, "LOIRE À NANTES", fontsize=11, color="white", ha="center", fontweight="bold")
    ax.text(gx + 48, gy0 - 30, f"{fmtfr(lev, 1)} m NGF", fontsize=22, color=tuple(WATER_CORE), ha="center", fontweight="bold")
    ax.add_patch(plt.Rectangle((gx, Yg(YT)), 24, Yg(-2) - Yg(YT), fc=(1, 1, 1, 0.06), ec=(1, 1, 1, 0.35), lw=1))
    ax.add_patch(plt.Rectangle((gx, Yg(lev)), 24, Yg(-2) - Yg(lev), fc=tuple(WATER), ec="none", alpha=0.9))
    for v in range(-2, int(YT) + 1, 2):
        ax.plot([gx - 8, gx], [Yg(v)] * 2, color="white", lw=1, alpha=0.6); ax.text(gx - 12, Yg(v), f"{v}", fontsize=10, color="white", alpha=0.6, ha="right", va="center")
    for v, lab, col in [(3.7, "grande marée", (0.8, 0.85, 0.9)), (7.3, "record 1910", ALERT)]:
        ax.plot([gx - 2, gx + 32], [Yg(v)] * 2, color=col, lw=1.6); ax.text(gx + 36, Yg(v), lab, fontsize=10, color=col, va="center")
    # échelle et nord
    km = MW / ((BX1 - BX0) / 1000)
    sx0 = FW - 60 - 2 * km; sy = FH - 60
    ax.plot([sx0, sx0 + 2 * km], [sy, sy], color="white", lw=2); ax.plot([sx0, sx0], [sy - 6, sy + 6], color="white", lw=2); ax.plot([sx0 + 2 * km] * 2, [sy - 6, sy + 6], color="white", lw=2)
    ax.text(sx0 + km, sy - 12, "2 km", fontsize=12, color="white", ha="center")
    ax.annotate("", xy=(FW - 60, sy - 98), xytext=(FW - 60, sy - 52), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.6))
    ax.text(FW - 60, sy - 104, "N", fontsize=12, color="white", ha="center", va="bottom")
    ax.text(FW - 36, FH - 16, "Simulation 2D (inertiel local) sur LiDAR HD IGN · marée Vigicrues/Hub'Eau · scénario illustratif, ne remplace pas les PPRI",
            fontsize=9.5, color="white", alpha=0.5, ha="right")
    return ax

OUT = "out/_film_max"
FPS = 24; NS = 2 if SC in ("s5", "s6", "s7") else 4
TEST = bool(os.environ.get("TEST"))
COM = [("", 10, "white", "normal"),
       ("Modèle hydraulique 2D sur le relief LiDAR HD de l'IGN (20 m), marée observée par Vigicrues. Scénario illustratif :", 15, "white", "normal"),
       ("pas de digues, de buses ni de réseau pluvial détaillés. Il ne remplace pas les plans de prévention (PPRI).", 15, "white", "normal")]
if SC == "s7":
    ENTETE = "2100  ·  MER +1 M  ·  MOUSSON RECORD"
    OUTMP4 = "out/film_2100_mer_plus_1m_mousson.mp4"
    FIN = "Tous les fonds de vallée, Rezé-bas, Trentemoult, île de Nantes, Bouguenais, Saint-Sébastien"
    TXT = [
        ("2100  ·  LA MER EST MONTÉE DE 1 M  ·  SCÉNARIO HORS NORMES", 22, ALERT, "bold"),
        ("La mousson record, avec la mer de la fin du siècle", 44, "white", "bold"),
        ("", 12, "white", "normal"),
        (f"Même pluie que le scénario mousson : {mil(PLUIE.sum())} mm en 40 jours, jour record à {mil(PLUIE.max())} mm (Mawsynram, 2022).", 22, "white", "normal"),
        ("La mer est 1 m plus haute à Saint-Nazaire (haut de la fourchette du GIEC pour 2100).", 22, "white", "normal"),
        ("Un modèle 1D de l'estuaire, calé sur les marées mesurées à Nantes et Mauves, transmet cette hausse :", 22, "white", "normal"),
        ("≈ +0,9 m à pleine mer en temps normal, mais seulement +0,5 m quand la Loire est en grosse crue.", 22, "white", "normal"),
        (f"La Loire atteint {fmtfr(lo_all.max(), 1)} m NGF à Nantes ; la Sèvre {fmtfr(ve_all.max(), 1)} m NGF à Vertou.", 22, "white", "normal"),
        ("", 12, "white", "normal"),
        ("40 jours en accéléré  ·  jour record : le 24e  ·  pic de la Loire vers le 30e jour", 20, WATER, "normal"),
    ] + COM
elif SC == "s6":
    ENTETE = "MOUSSON RECORD  ·  TYPE CHERRAPUNJI"
    OUTMP4 = "out/film_mousson_record.mp4"
    FIN = "Tous les fonds de vallée, Rezé-bas, Trentemoult, île de Nantes, Bouguenais, Saint-Sébastien"
    TXT = [
        ("SCÉNARIO HORS NORMES  ·  UNE MOUSSON DU BANGLADESH SUR NANTES", 22, ALERT, "bold"),
        ("La pluie de l'endroit le plus arrosé du monde, sur Nantes", 44, "white", "bold"),
        ("", 12, "white", "normal"),
        (f"Pendant 40 jours, il pleut comme à Cherrapunji et Mawsynram (Meghalaya, au-dessus de Sylhet) en juin 2022 :", 22, "white", "normal"),
        (f"{mil(PLUIE.sum())} mm en 40 jours, près de 7 ans de pluie nantaise (Cherrapunji : 4 081 mm en juin 2022).", 22, "white", "normal"),
        (f"Le jour le plus fort, {mil(PLUIE.max())} mm en 24 h : le record de Mawsynram du 17 juin 2022.", 22, "white", "normal"),
        ("À Nantes, 50 mm en un jour est déjà exceptionnel.", 22, "white", "normal"),
        (f"La Sèvre Nantaise passe à {mil(qs_all.max())} m³/s, plusieurs fois ses plus fortes crues connues ({fmtfr(ve_all.max(), 1)} m NGF à Vertou).", 22, "white", "normal"),
        (f"La Loire, gonflée par une partie de son bassin, monte à {fmtfr(lo_all.max(), 1)} m NGF à Nantes, bien au-dessus de 1910 (7,3 m).", 22, "white", "normal"),
        ("", 12, "white", "normal"),
        ("40 jours en accéléré  ·  jour record : le 24e  ·  pic de la Loire vers le 30e jour", 20, WATER, "normal"),
    ] + COM
elif SC == "s5":
    ENTETE = "40 JOURS DE PLUIE  ·  HIVER EXTRÊME"
    OUTMP4 = "out/film_40_jours_de_pluie.mp4"
    FIN = "Vallées de la Sèvre et des rus, bas de Rezé, Trentemoult, île de Nantes"
    TXT = [
        ("40 JOURS DE PLUIE", 22, WATER_CORE, "bold"),
        ("Nantes Sud-Loire sous un hiver extrême", 44, "white", "bold"),
        ("", 12, "white", "normal"),
        (f"Les perturbations atlantiques s'enchaînent pendant 40 jours : {PLUIE.sum():.0f} mm de pluie,", 22, "white", "normal"),
        ("soit plus de 4 fois la normale et plus de la moitié d'une année de pluie à Nantes.", 22, "white", "normal"),
        (f"Les plus gros jours dépassent 40 mm (jusqu'à {PLUIE.max():.0f} mm). Les sols se saturent dès la première semaine.", 22, "white", "normal"),
        (f"La Sèvre Nantaise réagit à chaque épisode (jusqu'à {qs_all.max():.0f} m³/s, {fmtfr(ve_all.max(), 1)} m NGF à Vertou).", 22, "white", "normal"),
        (f"Tout le bassin de la Loire est arrosé : elle monte lentement jusqu'à {fmtfr(lo_all.max(), 1)} m NGF à Nantes,", 22, "white", "normal"),
        ("le niveau de la crue de 1910, avec les marées de vives-eaux et une tempête au 27e jour.", 22, "white", "normal"),
        ("", 12, "white", "normal"),
        ("40 jours en accéléré  ·  le pic de la Loire arrive au 31e jour", 20, WATER, "normal"),
    ] + COM
elif SC == "s4":
    ENTETE = "CATASTROPHE  ·  CRUE 1910  ·  MER +1 M  ·  TEMPÊTE"
    OUTMP4 = "out/film_scenario_catastrophe.mp4"
    FIN = "Quartiers bas de Nantes, Rezé, Bouguenais et Saint-Sébastien, vallées de la Sèvre et des rus"
    TXT = [
        ("SCÉNARIO CATASTROPHE, À LA LIMITE DU PLAUSIBLE", 22, ALERT, "bold"),
        ("Nantes Sud-Loire : tout arrive en même temps", 44, "white", "bold"),
        ("", 12, "white", "normal"),
        ("Une crue de la Loire comme en décembre 1910, le record connu (6,9 à 7,3 m NGF à Nantes),", 22, "white", "normal"),
        ("sur un estuaire où la mer est montée de 1 m (haut de la fourchette du GIEC pour 2100),", 22, "white", "normal"),
        ("au moment d'une grande marée et d'une tempête qui pousse la mer de 1,5 m (ordre de Xynthia sur la côte).", 22, "white", "normal"),
        (f"La Loire atteint {fmtfr(lo_all.max(), 1)} m NGF à Nantes, 2 m au-dessus du record de 1910.", 22, "white", "bold"),
        (f"La Sèvre Nantaise est en forte crue (jusqu'à {qs_all.max():.0f} m³/s) : {fmtfr(ve_all.max(), 1)} m NGF à Vertou.", 22, "white", "normal"),
        (f"Il tombe {PLUIE.sum():.0f} mm de pluie en 5 jours, dont {PLUIE.max():.0f} mm le troisième jour.", 22, "white", "normal"),
        ("", 12, "white", "normal"),
        ("5 jours, heure par heure  ·  le pic arrive au 3e jour", 20, WATER, "normal"),
    ] + COM
else:
    ENTETE = "CRUE TYPE 1910  ·  PLUIES  ·  VIVES-EAUX"
    OUTMP4 = "out/film_scenario_maximal.mp4"
    FIN = "Île de Nantes, Trentemoult, bas de Rezé, vallées de la Sèvre et des rus"
    TXT = [
        ("SCÉNARIO MAXIMAL", 22, WATER_CORE, "bold"),
        ("Nantes Sud-Loire sous une crue type 1910", 44, "white", "bold"),
        ("", 12, "white", "normal"),
        (f"La Loire en crue monte jusqu'à {fmtfr(lo_all.max(), 1)} m NGF à Nantes (pont Anne de Bretagne),", 22, "white", "normal"),
        ("le niveau des plus hautes eaux connues, en décembre 1910 (6,9 à 7,3 m selon les repères).", 22, "white", "normal"),
        ("Une grande marée de vives-eaux et une surcote de tempête de 40 cm s'y ajoutent.", 22, "white", "normal"),
        (f"La Sèvre Nantaise est en crue (jusqu'à {qs_all.max():.0f} m³/s) : {fmtfr(ve_all.max(), 1)} m NGF à Vertou.", 22, "white", "normal"),
        (f"Il tombe {PLUIE.sum():.0f} mm de pluie en 5 jours, dont {PLUIE.max():.0f} mm le troisième jour.", 22, "white", "normal"),
        ("", 12, "white", "normal"),
        ("5 jours, heure par heure  ·  le pic arrive au 3e jour", 20, WATER, "normal"),
    ] + COM
fond0 = np.asarray(Image.fromarray((eau(np.zeros((r1 - r0, c1 - c0), "f4")) * 255).astype("u1")).filter(ImageFilter.GaussianBlur(3))).astype("f4") / 255 * 0.35
hm = crop(d["hmax"])
am = ((hm > 0.05) & ~perm).sum() * DX * DX / 1e6; bm = ((bati > 0.25) & (hm > 0.2)).sum() * DX * DX / 1e4
NI = 1 if TEST else int(7.5 * FPS)
jobs = [("intro", i) for i in range(NI)]
eps = [(int(np.argmax(lo_all)), 0)] if TEST else [(i, s_) for i in range(len(frames) - 1) for s_ in range(NS)]
jobs += [("ep", i, s_, n) for n, (i, s_) in enumerate(eps)]
jobs += [("fin", i) for i in range(1 if TEST else 4 * FPS)]

def render(arg):
    k, job = arg
    fig = plt.figure(figsize=(FW / 100, FH / 100), dpi=100, facecolor=INK)
    if job[0] == "intro":
        i = job[1]; a = 1 if TEST else min(1, i / 12) * min(1, (NI - i) / 10)
        ax = habillage(fig, fond0, 0, np.zeros((r1 - r0, c1 - c0)), show_ui=False)
        y = 200
        for t_, fs, col, wgt in TXT:
            ax.text(150, y, t_, fontsize=fs, color=col, fontweight=wgt, va="top", alpha=a * (0.75 if fs <= 15 else 1)); y += fs * 1.75 + 10
    elif job[0] == "ep":
        _, i, s_, n = job; al = s_ / NS; th = t_all[i] + al * (t_all[i + 1] - t_all[i])
        hh = crop(frames[i].astype("f4") * (1 - al) + frames[i + 1].astype("f4") * al) / 100
        img = eau(hh, np.interp(th, t_all, lo_all))
        if n < 12 and not TEST: img = img * (n / 12) + fond0 * (1 - n / 12)
        habillage(fig, img, th, hh)
    else:
        img = eau(hm, lo_all.max()); ax = habillage(fig, img, DUR, hm, lev_max=True)
        for t_ in list(ax.texts):
            if t_.get_position()[1] < 200 and t_.get_position()[0] < 700: t_.remove()
        ax.text(36, 52, "AU PLUS FORT DE L'ÉPISODE", fontsize=15, color=tuple(WATER_CORE), fontweight="bold")
        ax.text(36, 108, f"{fmtfr(am)} km² sous l'eau", fontsize=38, color="white", fontweight="bold")
        ax.text(36, 150, f"{bm:.0f} ha de quartiers bâtis les pieds dans l'eau", fontsize=19, color=tuple(ALERT))
        ax.text(36, 182, FIN, fontsize=15, color="white", alpha=0.8)
    fig.savefig(f"{OUT}/{k:05d}.png", dpi=100, facecolor=INK); plt.close(fig)
    return k

if __name__ == "__main__":
    import multiprocessing as mp, warnings
    warnings.filterwarnings("ignore")
    os.makedirs(OUT, exist_ok=True)
    for f_ in os.listdir(OUT): os.remove(os.path.join(OUT, f_))
    with mp.get_context("fork").Pool(9) as pool:
        for n, _ in enumerate(pool.imap_unordered(render, list(enumerate(jobs)), chunksize=4)):
            if n % 60 == 0: print(n, "/", len(jobs), flush=True)
    if TEST: sys.exit()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{OUT}/%05d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "19", "-movflags", "+faststart", OUTMP4], check=True)
    print("ok", len(jobs), "images", len(jobs) / FPS, "s")
