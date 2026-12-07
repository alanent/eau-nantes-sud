"""Mini-carte de localisation : communes de Nantes Métropole et emprise de l'affiche (en haut à droite)."""
import json
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform as stransform, unary_union

_T = Transformer.from_crs(4326, 2154, always_xy=True)
_COMMUNES = None

def communes():
    global _COMMUNES
    if _COMMUNES is None:
        fs = json.load(open("data/nm_communes.geojson"))["features"]
        _COMMUNES = [(f["properties"]["nom"], stransform(_T.transform, shape(f["geometry"]))) for f in fs]
    return _COMMUNES

def minicarte(fig, rect, bbox, color, ink="#070d18", label_fs=7.5):
    """rect = [x, y, w, h] en fraction de figure ; bbox = emprise L93 de la carte (x0, y0, x1, y1)."""
    cs = communes()
    nm = unary_union([g for _, g in cs])
    x0, y0, x1, y1 = nm.bounds
    pad = 0.06 * (x1 - x0)
    # cartouche sombre derrière la mini-carte, pour qu'elle se lise sur la photo
    px_, py_ = 0.012, 0.012 * fig.get_figwidth() / fig.get_figheight()
    bg = fig.add_axes([rect[0] - px_, rect[1] - py_, rect[2] + 2 * px_, rect[3] + 2 * py_ + 0.022], facecolor=ink)
    bg.set_xticks([]); bg.set_yticks([]); bg.patch.set_alpha(0.82); bg.set_zorder(39)
    for sp in bg.spines.values(): sp.set_color(color); sp.set_alpha(0.35); sp.set_linewidth(0.8)
    ax = fig.add_axes(rect, facecolor="none"); ax.set_axis_off(); ax.set_zorder(40)
    ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - pad, y1 + pad); ax.set_aspect("equal", adjustable="datalim")
    for n, g in cs:
        for p in getattr(g, "geoms", [g]):
            x, y = p.exterior.xy
            ax.fill(x, y, color="#0f1a2e", alpha=0.85, lw=0)
            ax.plot(x, y, color="white", lw=0.5, alpha=0.35)
    for p in getattr(nm, "geoms", [nm]):
        x, y = p.exterior.xy
        ax.plot(x, y, color="white", lw=1.1, alpha=0.8)
    bx0, by0, bx1, by1 = bbox
    ax.add_patch(plt.Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fc=color, alpha=0.25, ec="none"))
    ax.add_patch(plt.Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fc="none", ec=color, lw=1.6))
    halo = [pe.withStroke(linewidth=2.2, foreground=ink, alpha=0.9)]
    for n, g in cs:
        if n in ("Nantes", "Rezé", "Saint-Herblain", "Vertou", "Bouguenais", "Carquefou", "Orvault", "Couëron", "Bouaye"):
            c = g.representative_point()
            ax.text(c.x, c.y, n.replace("Saint-Sébastien-sur-Loire", "St-Sébastien").replace("La Chapelle-sur-Erdre", "La Chapelle"),
                    fontsize=label_fs, color="white", alpha=0.75, ha="center", va="center", path_effects=halo)
    ax.text(0.0, 1.02, "N A N T E S   M É T R O P O L E", transform=ax.transAxes, fontsize=label_fs * 1.25, color="white",
            alpha=0.8, ha="left", va="bottom", fontweight="demibold")
    return ax
