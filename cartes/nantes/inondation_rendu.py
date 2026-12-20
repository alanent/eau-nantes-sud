"""Rendu des scénarios d'inondation dans le style des affiches (fond relief LiDAR, eau en éclair).

    python cartes/nantes/inondation_rendu.py <scenario> [carte|film|tout]
      carte : out/inondation_<sc>.png/.pdf/_apercu.jpg — hauteurs d'eau maximales + courbes des forçages
      film  : out/inondation_<sc>.mp4                 — l'eau heure par heure sur 5 jours
"""
import sys, os, subprocess, json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from PIL import Image
from scipy import ndimage
sys.path.insert(0, "cartes/nantes")
from minicarte import minicarte

Image.MAX_IMAGE_PIXELS = None
fm.fontManager.addfont("/System/Library/Fonts/Avenir Next.ttc")
plt.rcParams["font.family"] = "Avenir Next"
INK = "#070d18"
WATER = np.array([0.00, 1.00, 0.84]); WATER_CORE = np.array([0.82, 1.00, 0.96])
ALERT = np.array([1.00, 0.62, 0.25])               # bâti les pieds dans l'eau
SC = sys.argv[1] if len(sys.argv) > 1 else "s2"
MODE = sys.argv[2] if len(sys.argv) > 2 else "tout"
SUF = os.environ.get("SUF", "")
d = np.load(f"data/crues/sim_{SC}{SUF}.npz")
g = np.load("data/crues/grille.npz")
DX = float(d["dx"]); GX0, GY0, GX1, GY1 = d["bbox"]
frames = d["frames"]; ser = d["series"]; titre = str(d["titre"])
BX0, BY0, BX1, BY1 = 346000, 6678400, 362000, 6689600          # emprise de l'affiche Sud-Loire
r0, r1 = int((GY1 - BY1) / DX), int((GY1 - BY0) / DX); c0, c1 = int((BX0 - GX0) / DX), int((BX1 - GX0) / DX)
def crop(a): return a[r0:r1, c0:c1]
loire = crop(d["loire"]); zc = crop(d["z"])
bati = g["bati"]
if DX != float(g["dx"]):
    f = int(DX / float(g["dx"])); bati = bati[:bati.shape[0] // f * f, :bati.shape[1] // f * f].reshape(bati.shape[0] // f, f, -1, f).mean((1, 3))
bati = crop(bati)
# eau permanente (CoSIA) : on ne la compte pas comme « inondée »
e = np.load("data/cosia/sud_loire_eau.npy").astype("f4")
perm = np.asarray(Image.fromarray(e).resize((c1 - c0, r1 - r0), Image.BILINEAR)) > 0.3
perm |= loire
perm_d = ndimage.binary_dilation(perm, iterations=1)                 # berges : on ne double pas le trait de rive

def eau_rgb(base, hh, W_, H_, glow=1.0):
    """compose la lame d'eau (m) sur le fond, en surbrillance : bord lumineux, cœur clair, profondeur plus dense"""
    hh = np.where(perm_d, 0, hh)
    lab, n = ndimage.label(hh > 0.05)                                   # flaques isolées de moins de ~2 cellules : bruit du relief
    if n:
        sz = ndimage.sum(np.ones_like(hh), lab, np.arange(1, n + 1))
        hh = np.where(np.isin(lab, np.nonzero(sz < 3)[0] + 1), 0, hh)
    hu = np.asarray(Image.fromarray(hh.astype("f4")).resize((W_, H_), Image.BICUBIC))
    hu = ndimage.gaussian_filter(np.clip(hu, 0, None), max(1.2, 0.45 * W_ / hh.shape[1]))   # adoucit les mailles
    m = np.clip((hu - 0.05) / 0.10, 0, 1)                                 # > 5 cm : inondé
    dep = np.clip(hu / 2.0, 0, 1)                                       # 0 -> 2 m
    halo = ndimage.gaussian_filter(m, 6) * (1 - m)
    edge = np.clip(ndimage.gaussian_filter(m, 1.5) * (1 - ndimage.gaussian_filter(m, 1.5)) * 4, 0, 1)
    col = WATER * (0.55 + 0.45 * (1 - dep[..., None])) * (1 - dep[..., None] * 0.35) + WATER_CORE * (0.25 * (1 - dep[..., None]))
    out = base * (1 - 0.88 * m[..., None]) + col * 0.88 * m[..., None]
    out += WATER * 0.45 * glow * halo[..., None]
    out = out * (1 - 0.7 * edge[..., None]) + WATER_CORE * 0.7 * edge[..., None]
    # bâti touché (> 20 cm) en ambre
    bu = np.asarray(Image.fromarray((crop_b > 0.25).astype("f4")).resize((W_, H_), Image.NEAREST)) > 0.5
    hit = bu & (hu > 0.2)
    out[hit] = out[hit] * 0.35 + ALERT * 0.65
    return np.clip(out, 0, 1), m

crop_b = bati
base_full = Image.open("out/_base_sud_loire.jpg")

def fond(W_):
    H_ = int(round(W_ * (BY1 - BY0) / (BX1 - BX0)))
    b = np.asarray(base_full.resize((W_, H_), Image.LANCZOS)).astype("f4") / 255
    # eau permanente en turquoise uni (comme les affiches)
    pe = np.asarray(Image.fromarray(perm.astype("f4")).resize((W_, H_), Image.BILINEAR))
    pe = ndimage.gaussian_filter(pe, 1.0)
    b = b * (1 - pe[..., None]) + (WATER * 0.45 + 0.2 * b) * pe[..., None]
    return b, H_

def courbes(ax, t_now=None, col="white"):
    t, lo, ve, qs, pl, ai = ser.T
    ax.set_facecolor("none")
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(colors=col, labelsize=9, length=0)
    ax2 = ax.twinx(); ax2.set_facecolor("none")
    for s in ax2.spines.values(): s.set_visible(False)
    ax2.bar(t, pl, width=1.0, color=(0.55, 0.65, 0.85), alpha=0.45, label="pluie (mm/h)")
    ax2.set_ylim(0, max(pl.max() * 3.2, 1)); ax2.invert_yaxis(); ax2.set_yticks([])
    ax.plot(t, lo, color=WATER_CORE, lw=1.6)
    ax.plot(t, ve, color=WATER, lw=1.3, alpha=0.9)
    ax.set_xlim(0, t.max()); ax.set_ylim(min(lo.min(), ve.min()) - 0.5, max(lo.max(), ve.max()) + 1.2)
    ax.set_xticks(np.arange(0, t.max() + 1, 24)); ax.set_xticklabels([f"J{int(x // 24) + 1}" if x < t.max() else "" for x in np.arange(0, t.max() + 1, 24)])
    ax.grid(axis="x", color=col, alpha=0.12, lw=0.6)
    ax.text(0.005, 0.97, "niveaux en m NGF", transform=ax.transAxes, fontsize=8.5, color=col, alpha=0.55, va="top")
    ax.text(t[np.argmax(lo)], lo.max() + 0.15, f"Loire à Nantes  {lo.max():.1f} m", color=WATER_CORE, fontsize=9, ha="center")
    ax.text(t[np.argmax(ve)], ve.max() + 0.15 if abs(ve.max() - lo.max()) > 0.5 else ve.max() - 0.6,
            f"Sèvre à Vertou  {ve.max():.1f} m", color=WATER, fontsize=9, ha="center")
    ax.text(0.995, 0.03, f"pluie : {d['pluie'].sum():.0f} mm en 5 jours", transform=ax.transAxes, ha="right", fontsize=8.5, color=col, alpha=0.6)
    if t_now is not None:
        ax.axvline(t_now, color="white", lw=1.0, alpha=0.8)
    return ax

# =============== carte des hauteurs maximales
if MODE in ("carte", "tout"):
    W_CM, H_CM, DPI = 100, 70, 200
    W_ = int(W_CM / 2.54 * DPI); base, H_ = fond(W_)
    hm = crop(d["hmax"])
    img, m = eau_rgb(base, hm, W_, H_)
    fig = plt.figure(figsize=(W_CM / 2.54, H_CM / 2.54), dpi=DPI, facecolor=INK)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off(); ax.imshow(img, extent=(0, 1, 0, 1), aspect="auto"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    # bandeau bas
    yy = np.linspace(0, 1, 400)[:, None]; fade = np.clip((0.30 - yy) / 0.30, 0, 1) ** 1.4
    ax.imshow(np.dstack([np.full((400, 2, 3), [7 / 255, 13 / 255, 24 / 255]), (fade * 0.92)[:, :, None].repeat(2, 1)]), extent=(0, 1, 0, 1), aspect="auto", origin="lower")
    u, ux = 1 / H_CM, 1 / W_CM
    ax.text(3.2 * ux, 9.6 * u, "N A N T E S   S U D - L O I R E", fontsize=40, color="white", fontweight="bold")
    ax.text(3.2 * ux, 7.2 * u, titre.upper(), fontsize=62 if len(titre) < 34 else 50, color=tuple(WATER_CORE), fontweight="bold")
    surf = (hm > 0.05) & ~perm
    a_km2 = surf.sum() * DX * DX / 1e6
    bt = ((bati > 0.25) & (hm > 0.2)).sum() * DX * DX / 1e4
    ax.text(3.2 * ux, 5.4 * u, f"S C É N A R I O   S I M U L É   ·   5   J O U R S   ·   {a_km2:.1f} km² sous l'eau au plus fort   ·   {bt:.0f} ha de quartiers bâtis touchés",
            fontsize=17, color="white", alpha=0.8)
    cax = fig.add_axes([3.2 * ux, 1.0 * u, 0.42, 3.6 * u]); courbes(cax)
    # légende
    lx = 0.62; ly = 4.6 * u
    for i, (lab, dd) in enumerate([("10 cm", 0.1), ("50 cm", 0.5), ("1 m", 1.0), ("2 m et +", 2.0)]):
        dep = min(dd / 2, 1); col = WATER * (0.55 + 0.45 * (1 - dep)) * (1 - dep * 0.35) + WATER_CORE * 0.25 * (1 - dep)
        ax.add_patch(plt.Rectangle((lx + i * 0.045, ly), 0.04, 0.9 * u, fc=tuple(np.clip(col, 0, 1)), ec="none"))
        ax.text(lx + i * 0.045 + 0.02, ly - 0.6 * u, lab, fontsize=11, color="white", alpha=0.8, ha="center")
    ax.text(lx, ly + 1.4 * u, "Hauteur d'eau maximale", fontsize=14, color="white")
    ax.add_patch(plt.Rectangle((lx + 0.20, ly), 0.02, 0.9 * u, fc=tuple(ALERT), ec="none"))
    ax.text(lx + 0.225, ly + 0.45 * u, "bâti les pieds dans l'eau (> 20 cm)", fontsize=11, color="white", alpha=0.8, va="center")
    ax.text(0.968, 1.2 * u, "Modèle 2D inertiel (type LISFLOOD-FP) sur LiDAR HD IGN à 10 m · marée observée Vigicrues/Hub'Eau (Nantes, pont Anne de Bretagne) · "
            "occupation du sol CoSIA IGN · scénario illustratif, ne remplace pas les PPRI ni les cartes Vigicrues", fontsize=8, color="white", alpha=0.45, ha="right")
    mw = 15 * ux
    minicarte(fig, [1 - 3.2 * ux - mw, 1 - 2.2 * u - mw * W_CM / H_CM * 0.8, mw, mw * W_CM / H_CM * 0.8], (BX0, BY0, BX1, BY1), tuple(WATER), ink=INK, label_fs=10)
    OUT = f"out/inondation_{SC}{SUF}"
    fig.savefig(OUT + ".png", dpi=DPI, facecolor=INK); fig.savefig(OUT + ".pdf", dpi=DPI, facecolor=INK)
    im = Image.open(OUT + ".png").convert("RGB"); im.resize((1600, int(1600 * im.size[1] / im.size[0])), Image.LANCZOS).save(OUT + "_apercu.jpg", quality=88)
    print("carte", OUT, f"{a_km2:.1f} km2, bâti {bt:.0f} ha")
    plt.close(fig)

# =============== film heure par heure
if MODE in ("film", "tout"):
    W_ = 1920; base, H_ = fond(W_)
    FH = 1080; tmp = f"out/_film_{SC}"; os.makedirs(tmp, exist_ok=True)
    for f_ in os.listdir(tmp): os.remove(os.path.join(tmp, f_))
    t_all = ser[:, 0]
    nsub = 3                                                       # interpolation : 3 images par heure simulée
    k = 0
    for i in range(len(frames) - 1):
        for s in range(nsub):
            a = s / nsub
            hh = crop(frames[i].astype("f4") * (1 - a) + frames[i + 1].astype("f4") * a) / 100
            img, m = eau_rgb(base, hh, W_, H_)
            fig = plt.figure(figsize=(W_ / 100, FH / 100), dpi=100, facecolor=INK)
            ax = fig.add_axes([0, (FH - H_) / FH, 1, H_ / FH]); ax.set_axis_off(); ax.imshow(img, aspect="auto")
            th = t_all[i] + a
            ax.text(0.012, 0.955, titre, transform=ax.transAxes, fontsize=22, color="white", fontweight="bold", va="top")
            jj, hh_ = int(th // 24) + 1, int(th % 24)
            ax.text(0.012, 0.90, f"jour {jj}  ·  {hh_:02d} h", transform=ax.transAxes, fontsize=16, color=tuple(WATER_CORE), va="top")
            ai = ((hh > 0.05) & ~perm).sum() * DX * DX / 1e6
            ax.text(0.012, 0.855, f"{ai:.1f} km² sous l'eau", transform=ax.transAxes, fontsize=13, color="white", alpha=0.8, va="top")
            cax = fig.add_axes([0.03, 0.012, 0.94, (FH - H_) / FH - 0.03]); courbes(cax, th)
            fig.savefig(f"{tmp}/{k:05d}.png", dpi=100, facecolor=INK); plt.close(fig); k += 1
        if i % 12 == 0: print("film", i, "/", len(frames), flush=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", f"{tmp}/%05d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "20", f"out/inondation_{SC}{SUF}.mp4"], check=True)
    print("film", f"out/inondation_{SC}{SUF}.mp4", k, "images")
