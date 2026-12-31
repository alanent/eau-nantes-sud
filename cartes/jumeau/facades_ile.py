"""Façades de toute l'île : le dessin des murs qu'aucune photo ne montre bien, et la chaîne qui passe les carrés l'un après l'autre.
    .venv/bin/python -I cartes/jumeau/facades_ile.py [carrés]      deux carrés à la fois, reprend où elle en était ; journal : data/jumeau/ile/<carré>_facades/journal.txt
Un mur dessiné n'est pas une vue du vrai mur. Ce qui vient des données : longueur, hauteur, pente du haut, usage, date, nombre d'étages et matériau
quand la BD TOPO les donne. Ce qui est supposé : le type de bâtiment quand la date manque (déduit de la hauteur, de l'emprise, du toit et des voisins),
les couleurs, les fenêtres, les balcons, les rez-de-chaussée."""
import json, os, subprocess, sys, time, zlib
import numpy as np, scipy.ndimage as nd
from PIL import Image

P = .025                                                           # 2,5 cm par pixel au dessin, réduit de moitié ensuite


# ---------- la toile : x depuis la gauche, y depuis le haut, en mètres ----------
class Toile:
    def __init__(s, L, H, c, rg, haut=None):
        s.L, s.H, s.rg = L, H, rg; s.w, s.h = max(2, round(L / P)), max(2, round(H / P)); s.a = np.ones((s.h, s.w, 3), "f4") * np.array(c, "f4"); s.v = np.zeros((s.h, s.w), "f4")
        s.haut = np.zeros(s.w) if haut is None else np.interp((np.arange(s.w) + .5) / s.w, *haut)      # descente du haut du mur sous le point le plus haut (pignons)

    def z(s, x0, y0, x1, y1):
        c = lambda v, m: min(max(int(round(v / P)), 0), m); return np.s_[c(y0, s.h):c(y1, s.h), c(x0, s.w):c(x1, s.w)]

    def rect(s, x0, y0, x1, y1, c, al=1.):
        t = s.z(x0, y0, x1, y1); s.a[t] = s.a[t] * (1 - al) + np.array(c, "f4") * al

    def ombre(s, x0, y0, x1, y1, k0, k1=1.):                       # assombrit, de k0 en haut à k1 en bas
        t = s.z(x0, y0, x1, y1); q = s.a[t]; n = q.shape[0]
        if n and q.shape[1]: q *= np.linspace(k0, k1, n)[:, None, None]

    def libre(s, x0, y0, x1, marge=.3): t = s.haut[max(0, int((x0 - .15) / P)):int((x1 + .15) / P) + 1]; return x0 > .1 and x1 < s.L - .1 and (not len(t) or y0 > t.max() + marge)

    def bruit(s, e, k):                                            # irrégularités du mur ; e = étendue en mètres (y, x)
        n = [max(2, int(np.ceil(m / max(v, P * 2) * 2)) + 3) for m, v in zip((s.H, s.L), e)]; x = s.rg.normal(size=n).astype("f4"); q = nd.gaussian_filter(x, .8); q /= q.std() + 1e-6
        y = Image.fromarray(q).resize((s.w, s.h), Image.BICUBIC); s.a *= 1 + k * np.asarray(y)[..., None]

    def fini(s):
        s.a *= 1 + s.rg.normal(size=(s.h, s.w, 1)).astype("f4") * .018; r = (max(1, s.w // 2), max(1, s.h // 2))
        return np.asarray(Image.fromarray(np.clip(s.a, 0, 255).astype("u1")).resize(r, Image.BOX)), np.asarray(Image.fromarray(np.clip(s.v, 0, 255).astype("u1")).resize(r, Image.BOX))


# ---------- morceaux de façade ----------
BLANC, ANTHRA, TUFFEAU = (222, 221, 216), (62, 65, 69), (206, 196, 174)


def vitre(T, x0, y0, x1, y1, rideau=.45, allume=.4, teinte=(1., 1., 1.)):
    rg = T.rg; t = T.z(x0, y0, x1, y1); q = T.a[t]; n, m = q.shape[:2]
    if n < 2 or m < 2: return
    k = rg.uniform(.72, 1.25); g = np.linspace(0, 1, n)[:, None]; x = np.linspace(0, 1, m)[None]; pli = .5 + .5 * np.tanh((g * 1.6 + x * rg.uniform(-.3, .3) - rg.uniform(.2, 1.2)) * 4.5)       # le ciel se reflète en haut, la rue en bas
    c = (np.array([104, 118, 130.]) * (1 - pli[..., None]) + np.array([46, 51, 54.]) * pli[..., None]) * k * np.array(teinte); r = rg.random()
    if r < rideau:
        b = np.array([176, 172, 162.]) * rg.uniform(.6, .92); f = rg.uniform(.15, .5); a = (x < f) | (x > 1 - f) if r < rideau * .6 else np.ones_like(x, bool); a = np.broadcast_to(a, (n, m)); pl = 1 + .06 * np.sin(np.arange(m) * P / .11 * 2 * np.pi); c = np.where(a[..., None], c * .42 + b * .58 * pl[None, :, None], c)
    q[:] = c; T.v[t] = rg.uniform(120, 250) if rg.random() < allume else 0


def volet(T, x0, y0, x1, y1, c):                                   # volet roulant baissé : lames horizontales
    t = T.z(x0, y0, x1, y1); q = T.a[t]
    if q.size: q[:] = np.array(c, "f4") * (1 + .05 * np.sign(np.sin(np.arange(q.shape[0]) * P / .1 * 2 * np.pi)))[:, None, None]; T.v[t] = 0


def fenetre(T, x0, y0, x1, y1, men, vantaux=2, bois=0, roulant=0., appui=None, fond=None, rideau=.45, marge=.3):
    """Une baie dans son tableau : ombre du linteau, cadre, vitres, volet roulant plus ou moins baissé, appui et son ombre."""
    if not T.libre(x0, y0, x1, marge) or y1 > T.H + .02: return False
    T.rect(x0, y0, x1, y1, np.array(fond if fond is not None else men) * .8); e = .055; T.rect(x0 + .03, y0 + .05, x1 - .02, y1, men); L = (x1 - x0 - .05 - e) / vantaux; allume = .42 * (T.rg.random() < .75)
    for k in range(vantaux):
        a = x0 + .03 + e + k * L; vitre(T, a, y0 + .05 + e, a + L - e, y1 - e, rideau, allume)
        for i in range(1, bois + 1): y = y0 + .05 + (y1 - y0 - .05) * i / (bois + 1); T.rect(a, y - .018, a + L - e, y + .018, men)
    if roulant and T.rg.random() < roulant: f = T.rg.choice([.18, .35, .6, 1.], p=[.35, .25, .15, .25]); volet(T, x0 + .03, y0 + .04, x1 - .02, y0 + .04 + (y1 - y0 - .04) * f, np.array(men) * .5 + 95)
    T.ombre(x0, y0, x1, y0 + .16, .45, .95); T.ombre(x0, y0, x0 + .05, y1, .72, .72)
    if appui is not None: T.rect(x0 - .06, y1, x1 + .06, y1 + .065, np.array(appui) * 1.06); T.ombre(x0 - .04, y1 + .065, x1 + .04, y1 + .22, .74); T.ombre(x0 - .05, y1 + .1, x0 + .04, y1 + .1 + T.rg.uniform(.2, .8), .93)
    return True


def garde(T, x0, y0, x1, y1, genre, c):                            # garde-corps : barreaux, verre, tôle pleine
    if x1 - x0 < .2: return
    if genre == "verre": T.rect(x0, y0, x1, y1, (150, 166, 172), .5); [T.rect(x, y0, x + .035, y1, np.array(c) * .9) for x in np.arange(x0, x1, 1.25)]
    elif genre == "plein": T.rect(x0, y0, x1, y1, c); T.ombre(x0, y0, x1, y1, 1.03, .93)
    else:
        t = T.z(x0, y0, x1, y1); q = T.a[t]; b = (np.arange(q.shape[1]) * P % .115 < .036)[None, :, None] if genre == "barreaux" else np.ones((1, 1, 1)) * .72; q[:] = q * (1 - b * .85) + np.array(c, "f4") * b * .85; T.rect(x0, y1 - .05, x1, y1, c)
    T.rect(x0, y0 - .02, x1, y0 + .04, np.array(c) * .95)


def balcon(T, x0, x1, y, genre, c, dalle, ombre=1.1):              # dalle en saillie au niveau y, son ombre dessous, garde-corps dessus
    T.rect(x0, y, x1, y + .2, np.array(dalle) * 1.03); T.rect(x0, y + .17, x1, y + .2, np.array(dalle) * .6); T.ombre(x0, y + .2, x1, y + .2 + ombre, .55, 1.); garde(T, x0, y - 1.02, x1, y, genre, c)


def loggia(T, x0, y0, x1, y1, mur, men, genre, c):                 # balcon en creux : plafond sombre, fond, porte-fenêtre, garde-corps
    if not T.libre(x0, y0, x1, .2): return False
    T.rect(x0, y0, x1, y1, np.array(mur) * .62); T.rect(x0, y0, x0 + .22, y1, np.array(mur) * .42); T.rect(x0 + .22, y1 - .12, x1, y1, np.array(mur) * .5); w = min(x1 - x0 - .5, 2.3); a = x0 + .3 + T.rg.uniform(0, 1) * max(0, x1 - x0 - .4 - w)
    if w > .6: T.rect(a, y0 + .35, a + w, y1 - .1, men); vitre(T, a + .05, y0 + .4, a + w / 2 - .025, y1 - .14); vitre(T, a + w / 2 + .025, y0 + .4, a + w - .05, y1 - .14)
    T.ombre(x0, y0, x1, y0 + (y1 - y0) * .55, .42, 1.)
    if T.rg.random() < .35: o = T.rg.uniform(x0 + .3, max(x0 + .31, x1 - .8)); T.rect(o, y1 - T.rg.uniform(.5, 1.2), o + T.rg.uniform(.3, .7), y1, T.rg.uniform(50, 170, 3) * .6 + 25, .8)
    garde(T, x0, y1 - 1.02, x1, y1, genre, c); T.rect(x0 - .02, y0 - .03, x1 + .02, y0, np.array(mur) * .85); return True


def volets_battants(T, x0, y0, x1, y1, c):
    w = min(.52, (x1 - x0) / 2)
    for a in (x0 - w - .03, x1 + .03):
        t = T.z(a, y0 + .03, a + w, y1 - .02); q = T.a[t]
        if not q.size: continue
        q[:] = np.array(c, "f4") * (1 + .1 * np.sign(np.sin(np.arange(q.shape[0]) * P / .11 * 2 * np.pi)))[:, None, None]; T.rect(a, y0 + .03, a + .05, y1 - .02, c); T.rect(a + w - .05, y0 + .03, a + w, y1 - .02, c); T.ombre(a, y1 - .02, a + w, y1 + .07, .8)


def porte(T, x0, y1, w, h, c, genre="bois"):
    if not T.libre(x0, y1 - h, x0 + w, .2): return
    T.rect(x0 - .06, y1 - h - .06, x0 + w + .06, y1, np.array(c) * .5 + 80); T.rect(x0, y1 - h, x0 + w, y1, c)
    if genre == "garage": q = T.a[T.z(x0, y1 - h, x0 + w, y1)]; q *= (1 - .13 * (np.arange(q.shape[0]) * P % .5 < .04))[:, None, None]
    elif genre == "hall": vitre(T, x0 + .06, y1 - h + .06, x0 + w / 2 - .03, y1 - .1, 0, .9); vitre(T, x0 + w / 2 + .03, y1 - h + .06, x0 + w - .06, y1 - .1, 0, .9)
    elif genre == "plein": T.rect(x0 + .03, y1 - h + .03, x0 + w - .03, y1, np.array(c) * 1.06)
    else: vitre(T, x0 + .1, y1 - h + .06, x0 + w - .1, y1 - h + .38, 0, .3); T.rect(x0 + .12, y1 - h + .55, x0 + w - .12, y1 - 1., np.array(c) * .85); T.rect(x0 + .12, y1 - .85, x0 + w - .12, y1 - .2, np.array(c) * .85)
    T.ombre(x0, y1 - h, x0 + w, y1 - h + .2, .5, 1.)


def vitrine(T, x0, x1, y0, y1, c, bandeau=.55):                    # devanture sans enseigne lisible : bandeau, glaces, soubassement
    T.rect(x0, y0, x1, y1, c); T.rect(x0, y0, x1, y0 + bandeau, np.array(c) * 1.08); T.ombre(x0, y0 + bandeau, x1, y0 + bandeau + .12, .6); n = max(1, round((x1 - x0 - .2) / T.rg.uniform(1.5, 2.3))); L = (x1 - x0 - .2) / n; p = T.rg.integers(n)
    for k in range(n): a = x0 + .1 + k * L; vitre(T, a + .04, y0 + bandeau + .06, a + L - .04, y1 - (.06 if k == p else .38), .25, .8, (1.02, 1., .96)); T.ombre(a + .04, y0 + bandeau + .06, a + L - .04, y0 + bandeau + .5, .6, 1.)


def corniche(T, c, h=.28):                                         # suit le haut du mur, y compris sur un pignon
    y = (np.arange(T.h) * P)[:, None] - T.haut[None]
    for a, b, k in ((-9, h * .4, 1.1), (h * .4, h * .55, .7), (h * .55, h, 1.04)): m = (y >= a) & (y < b); T.a[m] = np.array(c, "f4") * k
    m = (y >= h) & (y < h + .35); T.a[m] *= (.68 + .32 * (y[m] - h) / .35 if y.shape[1] == T.w else 1)[:, None]


def pied(T, h, c, sale=.14):                                       # soubassement et salissures du bas
    if h: T.rect(0, T.H - h, T.L, T.H, c); T.rect(0, T.H - h - .03, T.L, T.H - h, np.array(c) * 1.1)
    T.ombre(0, T.H - .7, T.L, T.H, 1., 1 - sale)


def travees(T, w, pas, bord=.75):                                  # centres des baies, réparties entre les deux coins
    u = T.L - 2 * bord; n = int((u - w) / pas + 1.25) if u >= w else 0
    return [] if n < 1 else [T.L / 2] if n == 1 else list(bord + w / 2 + (u - w) * np.arange(n) / (n - 1) if n > 2 else T.L / 2 + np.array([-.5, .5]) * min(u - w, pas * 1.15))


def niveaux(T, st, f):                                             # (y du plancher, hauteur, numéro) de chaque étage présent sur ce mur ; le niveau 0 est le rez-de-chaussée
    o = []; z = st["zs"]
    if st.get("niv"):                                              # hauteurs lues sur une photo de rue (murs_styles.json) ; le rez-de-chaussée part du sol devant ce mur
        n = [min(f["sol"] - z, st["niv"][0] - 2.4), *st["niv"]]; return [(f["z1"] - z - v, (n[k + 1] if k + 1 < len(n) else v + 3.2) - v, k) for k, v in enumerate(n) if 1.5 <= f["z1"] - z - v <= T.H + (.6 if k else 1.2)]
    he = st["he"]
    if st.get("cale"): z = f["sol"]; q = max(1, f["z1"] - z - st["hr"]); he = q / max(1, round(q / min(he, 3.4)))      # immeuble sur une pente : les étages de ce mur partent du trottoir devant lui (supposé, sauf photo)
    for k in range(40):
        h = st["hr"] if k == 0 else he; y = f["z1"] - z
        if y < 1.5: break
        if y <= T.H + .6: o.append((y, h, k))
        z += h
    return o


# ---------- les genres ----------
def maison(T, st, f, role):
    st0 = st["i"]; c = np.array(st["mur"]); T.bruit((.5, .5), .012); T.bruit((3, 1), .015); st["peau"] == "brique" and bardage(T, "brique", c); enc = TUFFEAU if st0 % 3 else np.array(c) * 1.1
    if st["pierre"]: [T.rect(a, y, a + (.45 if i % 2 else .3), y + .29, TUFFEAU, .8) if a < 1 else T.rect(T.L - (.45 if i % 2 else .3), y, T.L, y + .29, TUFFEAU, .8) for a in (0, T.L) for i, y in enumerate(np.arange(0, T.H, .3))]
    for y, h, k in niveaux(T, st, f):
        if role == "pignon":
            if T.rg.random() < .35 and k: x = T.L * T.rg.uniform(.3, .7); fenetre(T, x - .35, y - 2.0, x + .35, y - 1.0, st["men"], 1, 0, .1, enc, marge=.7)
            continue
        X = travees(T, st["fw"], st["pas"]); d = st0 % max(1, len(X))
        if k and st["pierre"]: T.rect(0, y - .06, T.L, y + .08, TUFFEAU, .85); T.ombre(0, y + .08, T.L, y + .16, .85)
        for i, x in enumerate(X):
            if k == 0 and i == d and role == "rue":
                if st["garage"] and T.L > 6: porte(T, x - 1.2, y, 2.4, 2.1, st["porte"] if st0 % 2 else BLANC, "garage")
                else: porte(T, x - .47, y, .94, 2.35, st["porte"])
                continue
            a, e, y0, y1 = x - st["fw"] / 2, x + st["fw"] / 2, y - .95 - st["fh"], y - .95 if not (k and st["pierre"]) else y - .45
            if not T.libre(a, y0, e, .35): continue
            if st["pierre"]: T.rect(a - .17, y0 - .2, e + .17, y1 + .12, enc)
            if st["battants"] and X and st["pas"] > 2.1: volets_battants(T, a, y0, e, y1, st["volet"])
            fenetre(T, a, y0, e, y1, st["men"], 2, 2 if st["pierre"] else 0, 0 if st["battants"] else .35, enc)
    pied(T, .4 if f["z0"] < st["zs"] + 1 else 0, c * .72 if st0 % 2 else (128, 126, 122)); corniche(T, enc, .24)


def arcade(T, x, w, y0, y1, c, men):                                # baie en plein cintre : claveaux, porte vitrée, imposte
    r = w / 2; t = T.z(x - r - .25, y0 - .25, x + r + .25, y1); n, m = T.a[t].shape[:2]
    if n < 4 or m < 4: return
    Y, X = np.mgrid[:n, :m]; X = X * P + max(0, x - r - .25) - x; Y = Y * P + max(0, y0 - .25) - (y0 + r); d = np.where(Y < 0, np.hypot(X, Y), np.abs(X)); a = T.a[t]; a[d < r + .2] = c * 1.1; a[(d >= r + .2) & (d < r + .24)] = c * .82; a[d < r] = np.array(men) * .55; v = (d < r - .1) & (np.abs(X) > .04) & (np.abs(Y - .05) > .05)
    g = np.clip((Y + r) / max(y1 - y0, .1), 0, 1)[..., None]; a[v] = ((1 - g) * np.array([92, 104, 114.]) + g * np.array([42, 45, 47.]))[v]; a[(d < r) & (d > r - .3) & (Y < 0)] *= .72
    if T.rg.random() < .75: T.v[t][v] = T.rg.uniform(130, 240)


def ancien(T, st, f, role):
    c = np.array(st["mur"]); T.bruit((.4, .6), .014); T.bruit((4, 1.2), .02); st0 = st["i"]
    if role == "pignon": T.a *= .95; T.bruit((5, .35), .012); T.bruit((3, 6), .012); pied(T, 0, c); corniche(T, c * .9, .15); return
    q = T.a; q *= (1 - .06 * ((np.arange(T.h) * P) % .33 < .036))[:, None, None]
    filant = st.get("filant", ()); N_ = niveaux(T, st, f)
    for y, h, k in N_:
        X = travees(T, st["fw"], st["pas"], st.get("bord", .75)); T.rect(0, y - .1 + (0 if k else 99), T.L, y + .1, c * 1.09); T.ombre(0, y + .1, T.L, y + .2, .8)
        if k == 0 and (st.get("arcades") or st.get("refends")):
            for a in np.arange(y - h + .5, T.H, .42): T.rect(0, a, T.L, a + .05, c * .8)      # refends de la pierre
        if k == 0 and st.get("arcades"):
            e = min(st.get("baie", 2.1), T.L - .8); X = travees(T, e, st["pas"], .5); [arcade(T, x, e, y - min(h - .55, 5.6), T.H, c, (74, 70, 64)) for x in X]; continue
        if k == 0 and st["boutique"] and role == "rue" and T.L > (1.4 if "niv" in st else 4):
            m = max(1, round(T.L / 7)); L = T.L / m; [vitrine(T, .25 + i * L, (i + 1) * L - (.25 if i < m - 1 or T.L < 3 else 1.7), y - min(h - .35, st.get("hb", 99)), y, st["devantures"][i % 3]) for i in range(m)]; T.L >= 3 and porte(T, T.L - 1.35, y, 1., 2.6, st["porte"]); continue
        for i, x in enumerate(X):
            a, e = x - st["fw"] / 2, x + st["fw"] / 2; fh = min(st["fh"], h - .75) * (.86 if k > 3 else 1); y1 = y - (.28 if k else .95); y0 = y1 - fh
            if k == 0 and i == st0 % max(1, len(X)) and role == "rue": porte(T, x - .55, y, 1.1, 2.7, st["porte"]); continue
            if not T.libre(a, y0, e, .35): continue
            T.rect(a - .16, y0 - .22, e + .16, y1, c * 1.1); T.rect(a - .2, y0 - .3, e + .2, y0 - .2, c * 1.14); T.ombre(a - .2, y0 - .2, e + .2, y0 - .1, .85)
            if fenetre(T, a, y0, e, y1, st["men"], 2, 3, 0, c * 1.08) and k and k not in filant and st.get("garde"): garde(T, a - .05, y1 - .9, e + .05, y1, "barreaux", (44, 44, 46))
            if st["battants"] and st["pas"] > 2.2: volets_battants(T, a, y0, e, y1, st["volet"])
    for y, h, k in N_:
        if k in filant and T.libre(.2, y - 1.1, T.L - .2, 0): T.rect(0, y + .2, T.L, y + .5, c * 1.08); balcon(T, 0, T.L, y, "barreaux", (44, 48, 46), c * 1.05, .8)      # balcon filant sur sa corniche
    pied(T, 0 if st.get("arcades") else .7 if f["z0"] < st["zs"] + 1 else 0, (134, 131, 126)); corniche(T, c * 1.05, .45)


def hlm(T, st, f, role):                                           # barres des années 60-70 : panneaux de béton, bandes de fenêtres, piles de loggias
    c = np.array(st["mur"]); T.bruit((.5, .5), .01); T.bruit((5, .7), .018); N_ = niveaux(T, st, f); p = st["pas"] * 1.
    if role == "pignon":
        for y, h, k in N_: T.rect(0, y - .02, T.L, y + .03, c * .74)
        for x in np.arange(T.L / 2 % 3.6, T.L, 3.6): T.rect(x, 0, x + .035, T.H, c * .8)
        if T.L > 7: [fenetre(T, T.L / 2 - .45, y - 2.1, T.L / 2 + .45, y - .95, st["men"], 1, 0, .2, c) for y, h, k in N_ if k]
        if st["fresque"] and T.L > 5: T.rect(T.L * .3, 0, T.L * .3 + 1.6, T.H, st["accent"], .75) if T.L <= 7 else T.rect(.6, 0, 2.2, T.H, st["accent"], .75)
        pied(T, 0, c, .2); T.rect(0, 0, T.L, .12, c * .7); return
    n = max(1, round(T.L / p)); L = T.L / n; motif = st["motif"]
    for y, h, k in N_:
        T.rect(0, y - .02, T.L, y + .035, c * .74)
        if k == 0:
            T.rect(0, y - h, T.L, y, np.array(st["bas"])); T.ombre(0, y - h, T.L, y - h + .4, .6)
            for i in range(n):
                a = i * L
                if (i + st["i"]) % 6 == 2: porte(T, a + .5, y, min(2.2, L - .9), 2.25, st["men"], "hall"); T.rect(a + .1, y - 2.55, a + L - .1, y - 2.4, BLANC)
                elif st["i"] % 3 == 0: porte(T, a + .35, y, min(2.5, L - .6), 2.1, np.array(st["accent"]) * .5 + 90, "garage")
                else: fenetre(T, a + .6, y - 2.1, a + L - .6, y - 1.35, st["men"], 2, 0, 0, c, rideau=.1)
            continue
        for i in range(n):
            a = i * L; m = motif[i % len(motif)]
            if m == "L": T.rect(a + .12, y - h + .18, a + L - .12, y, c * .8); loggia(T, a + .15, y - h + .2, a + L - .15, y, c, st["men"], st["garde"], st["accent"] if st["garde"] == "plein" else c * .95)
            elif m == "B": T.rect(a, y - 1., a + L, y - .04, st["allege"]); fenetre(T, a + .08, y - 1. - 1.4, a + L - .08, y - 1., st["men"], 3, 0, .4, c)
            else: w = 1.5 if m == "F" else .75; fenetre(T, a + L / 2 - w / 2, y - .95 - 1.4, a + L / 2 + w / 2, y - .95, st["men"], 2 if m == "F" else 1, 0, .4, c)
    for i in range(1, n): T.rect(i * L - .015, 0, i * L + .02, T.H, c * .82)
    T.rect(0, 0, T.L, .25, c * 1.05); T.rect(0, .25, T.L, .3, c * .6); pied(T, 0, c, .15)


def bardage(T, genre, c):
    x = np.arange(T.w) * P; y = np.arange(T.h) * P; c = np.array(c)
    if genre == "metal": T.a *= (1 + .07 * np.sign(np.sin(x * 2 * np.pi / .25)))[None, :, None]
    elif genre == "cassette": T.a *= (1 - .28 * (x % 1.2 < .036))[None, :, None]; T.a *= (1 - .28 * (y % .9 < .036))[:, None, None]; g = 1 + .035 * T.rg.normal(size=(int(T.H / .9) + 1, int(T.L / 1.2) + 1)); T.a *= g[(y // .9).astype(int)][:, (x // 1.2).astype(int)][..., None]
    elif genre == "bois": l = (x // .14).astype(int); T.a *= (1 + .09 * T.rg.normal(size=l.max() + 1))[l][None, :, None]; T.a *= (1 - .3 * (x % .14 < .03))[None, :, None]; T.bruit((2.5, .15), .05)
    elif genre == "brique": l = (y // .07).astype(int); T.a *= (1 - .1 * (l % 2))[:, None, None]; T.bruit((.08, .22), .07); T.bruit((2, 2), .03)
    else: T.bruit((.5, .5), .01); T.bruit((4, 1), .02)


def recent(T, st, f, role):                                        # immeubles d'habitation d'après 2000
    c = np.array(st["mur"]); bardage(T, st["peau"], c); N_ = niveaux(T, st, f); n = max(1, round(T.L / st["pas"])); L = T.L / n; v = st["variante"]; g = np.random.default_rng(st["i"] + 5); M = g.random((60, 40))
    for y, h, k in N_:
        if k == 0:
            T.rect(0, y - h, T.L, y, st["bas"]); T.ombre(0, y - h, T.L, y - h + .5, .6)
            for i in range(n):
                a = i * L; q = M[i % 60, 0]
                if st.get("rdc") == "logement":
                    if i % 5 == st["i"] % 5: porte(T, a + (L - 1.3) / 2, y, 1.3, 2.35, st["porte"])
                    elif q < .3 and L > 2.9: porte(T, a + (L - 2.4) / 2, y, 2.4, 2.1, BLANC, "garage")
                    else: fenetre(T, a + L / 2 - .6, y - 2.25, a + L / 2 + .6, y - .95, st["men"], 2, 0, .4, st["bas"])
                    continue
                if st["boutique"] or q < .3: vitrine(T, a + .12, a + L - .12, y - h + .25, y, ANTHRA, .3)
                elif q < .45: porte(T, a + .4, y, min(2., L - .7), 2.4, st["men"], "hall")
                elif q < .6: t = T.z(a + .3, y - 2.5, a + L - .3, y); r = T.a[t]; r[:] = np.where((np.arange(r.shape[1]) * P % .18 < .08)[None, :, None], np.array(st["bas"]) * .9 + 25, np.array([28, 29, 30.]))
                else: fenetre(T, a + .5, y - 2.7, a + L - .5, y - .6, st["men"], 2, 0, .3, st["bas"])
            continue
        if v == "cadre" or v == "filant" and role != "pignon": T.rect(0, y - .1, T.L, y + .16, c * 1.05 if v == "cadre" else BLANC); T.ombre(0, y + .16, T.L, y + .28, .75)
        for i in range(n):
            a = i * L; q = M[i % 60, k if v == "libre" else 1 + k % 2 if v == "alterne" else 1]; bas = y - .12
            if v == "cadre":
                if q < .62: loggia(T, a + .18, y - h + .2, a + L - .18, bas, c, st["men"], st["garde"], st["accent"])
                else: fenetre(T, a + .3, y - 2.35, a + L - .3, bas, st["men"], 2, 0, .3, None, marge=.15)
            elif v == "filant": fenetre(T, a + .25, y - 2.35, a + .25 + (L - .5) * (.55 + .45 * (q > .5)), bas, st["men"], 3 if q > .5 else 2, 0, .35, None, marge=.15)
            else:
                w = (.8 if q < .4 else 1.5 if q < .75 else min(2.4, L - .5)); x = a + (L - w) * (.2 + .6 * M[i % 60, 20 + k % 2]); plein = q >= .4 or M[i % 60, 22 + k % 3] < .5
                if fenetre(T, x, y - 2.3, x + w, bas if plein else y - .9, st["men"], 1 if w < 1 else 2, 0, .35, None if plein else c) and plein:
                    if q > .7 and role != "pignon": balcon(T, max(.05, x - .5), min(T.L - .05, x + w + .5), y - .08, st["garde"], st["accent"], c * .92 + 10)
                    else: garde(T, x, y - 1.02, x + w, bas, "barreaux" if st["garde"] == "plein" else st["garde"], st["accent"])
        if v == "filant" and role != "pignon": T.ombre(0, y - h + .16, T.L, y - h + 1.5, .5, 1.); garde(T, 0, y - 1.1, T.L, y - .1, st["garde"], st["accent"])
    if v == "cadre": [T.rect(max(0, i * L - .16), 0, i * L + .16, T.H if T.H < 5 else T.H - 3, c * 1.03) for i in range(n + 1)]
    T.rect(0, 0, T.L, .1, c * .7); pied(T, 0, c, .1)


def residence(T, st, f, role):                                     # résidences des années 80-90 : enduit, bandeaux, balcons
    c = np.array(st["mur"]); T.bruit((.5, .5), .012); T.bruit((4, 1), .014); N_ = niveaux(T, st, f); n = max(1, round(T.L / st["pas"])); L = T.L / n; g = np.random.default_rng(st["i"]); B = g.random(60) < .45
    for y, h, k in N_:
        if k: T.rect(0, y - .1, T.L, y + .1, st["accent"]); T.ombre(0, y + .1, T.L, y + .18, .85)
        for i in range(n):
            a = i * L; b = B[i % 60] and role != "pignon"
            if role == "pignon" and (i != n // 2 or T.L < 5): continue
            if k == 0 and role == "rue" and i % 5 == st["i"] % 5: porte(T, a + .4, y, min(1.9, L - .7), 2.3, st["men"], "hall"); continue
            if k == 0 and st["garage"]: porte(T, a + .35, y, min(2.5, L - .6), 2.1, BLANC, "garage"); continue
            if b: fenetre(T, a + .45, y - 2.25, a + L - .45, y - .08, st["men"], 2, 0, .4)
            else: fenetre(T, a + L / 2 - .65, y - 2.25, a + L / 2 + .65, y - .95, st["men"], 2, 0, .4, c * 1.05)
            if b and k: balcon(T, a + .1, a + L - .1, y, st["garde"], st["accent"] if st["garde"] == "plein" else BLANC, c * 1.02)
    pied(T, .45 if f["z0"] < st["zs"] + 1 else 0, c * .75); corniche(T, np.array(st["accent"]), .2)


def bureaux(T, st, f, role):
    c = np.array(st["mur"]); v = st["variante"]; bardage(T, st["peau"], c); N_ = niveaux(T, st, f); m = st["module"]; n = max(1, round(T.L / m)); L = T.L / n; te = st["teinte"]
    for y, h, k in N_:
        ht = h - (.35 if v == "rideau" else 1.8 if st.get("plein") else 1.25); y1 = y - (.1 if v == "rideau" else .85); y0 = y1 - ht; lum = T.rg.random() < .8
        if k == 0: y0, y1 = y - h + .5, y - .08
        if y0 < T.haut.min() + .12: continue
        droit = T.haut.max() < y0 - .1; reflet = nd.gaussian_filter1d(T.rg.normal(size=n + 8), 2)[4:]
        for i in range(n):
            a = .12 + i * (T.L - .24) / n; b = .12 + (i + 1) * (T.L - .24) / n
            if not droit and not T.libre(max(a, .11), y0, min(b, T.L - .11), .2): continue
            T.rect(a, y0, b, y1, st["men"])
            if v == "vertical" and (i * 7 + k * 3 + st["i"]) % 5 < 2: T.rect(a, y0, b, y1, c * (.92 + .1 * (i % 2))); continue
            vitre(T, a + .035, y0 + .05, b - .035, y1 - .05, .25, .5 * lum, np.array(te) * (1 + .25 * reflet[i]))
            if T.rg.random() < .22: volet(T, a + .035, y0 + .05, b - .035, y0 + .05 + ht * T.rg.uniform(.2, .8), (188, 188, 184))
        if v == "rideau" and droit: T.rect(0, y - .1, T.L, y + .25, np.array(st["men"]) * .8 + np.array([12, 16, 20])); T.rect(0, y - .1, T.L, y - .05, np.array(st["men"]) * 1.3)
        elif droit: T.ombre(0, y0, T.L, y0 + .3, .55, 1.); T.rect(0, y1, T.L, y1 + .06, c * 1.08)
        if k == 0: T.ombre(0, y - h + .5, T.L, y - h + 1.3, .55, 1.); X = T.L * (.2 + .6 * (st["i"] % 7) / 7); role == "rue" and porte(T, X, y, 2.2, 2.5, st["men"], "hall")
    T.rect(0, 0, T.L, .15, c * .75); pied(T, 0, c, .08)


def hangar(T, st, f, role):                                        # bardage nervuré, bandeau translucide, portes sectionnelles, soubassement
    c = np.array(st["mur"]); T.a *= (1 + .055 * np.sign(np.sin(np.arange(T.w) * P * 2 * np.pi / .3)))[None, :, None]; T.a *= (1 + .025 * T.rg.normal(size=int(T.L) + 2))[(np.arange(T.w) * P).astype(int)][None, :, None]; T.bruit((4, .3), .02); T.bruit((2, 5), .015); H = T.H
    y = (np.arange(T.h) * P)[:, None] - T.haut[None]
    if H > 5: m = (y > .75) & (y < 1.75); q = np.arange(T.w) * P % 1.05 < .04; T.a[m] = (np.array([150, 158, 158]) * (1 - .22 * q)[None, :, None] * np.ones((T.h, 1, 1)))[m]; T.v[m] = 40
    if f["z0"] < st["zs"] + 1.2:
        s = min(1., H * .2); T.rect(0, H - s, T.L, H, np.array([148, 145, 139]) * T.rg.uniform(.85, 1.08)); q = T.a[T.z(0, H - s, T.L, H)]; q *= (1 - .15 * (np.arange(q.shape[1]) * P % .5 < .036))[None, :, None]; x = T.rg.uniform(1.5, 5)
        while x < T.L - 5 and H > 3.6 and role != "pignon" or x < min(6, T.L - 4.5) and H > 3.6:
            r = T.rg.random(); w = T.rg.uniform(3.2, 4.2)
            if r < .55: t = min(H - .9, T.rg.uniform(3.2, 4.4)); T.rect(x - .12, H - t - .12, x + w + .12, H, c * .55); T.rect(x, H - t, x + w, H, np.array(st["porte"])); q = T.a[T.z(x, H - t, x + w, H)]; q *= (1 - .12 * (np.arange(q.shape[0]) * P % .6 < .05))[:, None, None]; T.ombre(x, H - t, x + w, H - t + .3, .55, 1.)
            elif r < .8: fenetre(T, x, H - 2.3, x + 2.4, H - 1.1, st["men"], 2, 0, .2, c)
            else: porte(T, x, H, .95, 2.15, np.array(st["porte"]) * .8)
            x += w + T.rg.uniform(3, 10)
    for x in np.arange(T.rg.uniform(3, 6), T.L, T.rg.uniform(9, 13)): T.rect(x, .3, x + .1, H, c * 1.12); T.rect(x + .1, .3, x + .13, H, c * .6)
    m = (y >= 0) & (y < .22); T.a[m] = c * .62; m = (y >= .22) & (y < .3); T.a[m] = c * .45; T.ombre(0, H - .5, T.L, H, 1., .85)


def commerce(T, st, f, role):                                      # boîte commerciale : bandeau coloré, vitrage bas
    bardage(T, "metal", st["mur"]); c = np.array(st["mur"]); T.bruit((3, 1), .02); H = T.H; sol = f["z0"] < st["zs"] + 1.2
    if sol and (role != "pignon" or T.L > 25) and H > 3.2:
        b = min(1.2, H * .22); T.rect(0, .15, T.L, .15 + b, st["accent"]); T.ombre(0, .15 + b, T.L, .5 + b, .6); t = min(3., H - b - .5); k = max(1, round(T.L / 40)); D = T.L / k
        for s in range(k):                                         # un vitrage par quarantaine de mètres
            m = D * T.rg.uniform(.35, .7); a = s * D + (D - m) * T.rg.random(); T.rect(a - .1, H - t - .1, a + m + .1, H, ANTHRA); n = max(1, round(m / 1.8))
            for i in range(n): vitre(T, a + i * m / n + .04, H - t, a + (i + 1) * m / n - .04, H - .1, .1, .8)
            T.ombre(a, H - t, a + m, H - t + .5, .55, 1.); T.rect(max(0, a - .6), H - t - .3, min(T.L, a + m + .6), H - t - .12, BLANC)
        if H > 7: [T.rect(0, y, T.L, y + .03, c * .82) for y in np.arange(b + 1.6, H - t - .5, 1.5)]
    elif sol: porte(T, min(1.5, T.L * .3), H, 1., 2.1, c * .6)
    T.rect(0, 0, T.L, .15, c * .6); pied(T, .3 if sol else 0, (130, 128, 124))


def entrepot(T, st, f, role):                                      # vieux bâtiment d'activité : piles et remplissage, châssis à petits carreaux
    c = np.array(st["mur"]); T.a[:] = c; bardage(T, st["peau"], c); T.bruit((3, 1.5), .05); n = max(1, round(T.L / st["pas"])); L = T.L / n; pi = np.array(st["accent"])
    for y, h, k in niveaux(T, st, f):
        if k: T.rect(0, y - .15, T.L, y + .15, pi)
        for i in range(n):
            a, e = i * L + .55, (i + 1) * L - .55; y1 = y - (1.1 if k or role != "rue" or i % 4 != st["i"] % 4 else .02); y0 = y - h + .75
            if e - a < .8 or y1 - y0 < .6 or role == "pignon" and i % 2: continue
            if y1 > y - .5: porte(T, a, y, e - a, min(3.4, h - .8), st["porte"], "garage"); continue
            if not T.libre(a, y0, e, .3): continue
            T.rect(a - .15, y0 - .22, e + .15, y0, pi); T.rect(a, y0, e, y1, st["men"]); u, w = max(1, round((e - a) / .55)), max(1, round((y1 - y0) / .5)); lum = .3 * (T.rg.random() < .4)
            for p in range(u):
                for q in range(w): vitre(T, a + p * (e - a) / u + .02, y0 + q * (y1 - y0) / w + .02, a + (p + 1) * (e - a) / u - .02, y0 + (q + 1) * (y1 - y0) / w - .02, .12, lum, (.95, 1., .97))
            T.ombre(a, y0, e, y0 + .25, .5, 1.); T.rect(a - .1, y1, e + .1, y1 + .1, pi * 1.05); T.ombre(a - .1, y1 + .1, e + .1, y1 + .3, .75)
    for i in range(n + 1): T.rect(max(0, i * L - .22), 0, i * L + .22, T.H, pi); T.rect(i * L + .22, 0, i * L + .26, T.H, pi * .6)
    pied(T, .5, c * .7, .2); corniche(T, pi, .3)


def eglise(T, st, f, role):
    T.a[:] = TUFFEAU; T.bruit((.33, .8), .03); T.bruit((3, 1.2), .03); T.a *= (1 - .09 * ((np.arange(T.h) * P) % .33 < .036))[:, None, None]
    for x in travees(T, 1.3, 4.5, 1.6):
        y1 = T.H - 2.5; y0 = max(T.haut.max() + 1.2, y1 - 6)
        if y1 - y0 > 2: T.rect(x - .8, y0 - .2, x + .8, y1 + .1, np.array(TUFFEAU) * 1.08); T.rect(x - .55, y0 + .4, x + .55, y1, (52, 56, 66)); T.bruit((9, 9), .001); [T.rect(x - .55 + d, y0 + .4, x - .5 + d, y1, (110, 105, 96)) for d in (.35, .7)]
    pied(T, .8, (138, 134, 126)); corniche(T, np.array(TUFFEAU), .4)


def annexe(T, st, f, role):
    T.bruit((.5, .5), .014); T.bruit((2, 1), .03); c = np.array(st["mur"])
    if f["z0"] < st["zs"] + 1 and role != "pignon" and T.L > 2.8 and T.H > 2.3: porte(T, (T.L - 2.4) / 2, T.H, 2.4, 2.05, st["porte"], "garage")
    elif T.L > 2 and T.H > 2.4 and T.rg.random() < .5: fenetre(T, T.L / 2 - .4, T.H - 1.9, T.L / 2 + .4, T.H - 1.2, st["men"], 1, 0, 0, c)
    pied(T, 0, c, .18); corniche(T, c * .9, .12)


def nu(T, st, f, role): c = np.array(st["mur"]); T.bruit((.4, .4), .012); T.bruit((2, .6), .018); T.rect(0, 0, T.L, .08, c * .7); T.ombre(0, T.H - .3, T.L, T.H, 1., .88)


GENRES = {g.__name__: g for g in (maison, ancien, hlm, recent, residence, bureaux, hangar, commerce, entrepot, eglise, annexe, nu)}


# ---------- le bas d'un mur photographié, redessiné sur la matière même de ce mur ----------
def genre_pied(st, L, H, aveugle):
    """Le rez-de-chaussée d'après l'usage, la longueur et la hauteur du mur : « activite », « hall », « aveugle », « ancien », « maison » ou « logement »."""
    g = st["genre"]
    if g in ("hangar", "commerce", "entrepot") and (L > 14 or aveugle and L > 6) or aveugle and L > 28: return "activite"
    if aveugle: return "aveugle"
    if st.get("commerce") and g in ("ancien", "maison", "recent", "residence", "hlm"): return "ancien"
    if g == "ancien" and H < 30: return g
    if g in ("bureaux", "hlm") or H > 21: return "hall"
    return g if g == "maison" and H < 19 else "logement"


def rez(T, st, f, genre, baies, y1):
    """T : la toile, déjà couverte de la matière du mur ; baies : [début, fin] en mètres des fenêtres vues juste au-dessus ; y1 : le sol."""
    rg = T.rg; c = np.array(st["mur"], "f4"); L = T.L; h = y1; i0 = st["i"]; sombre = c.mean() < 105; men = np.array(st["men"], "f4"); clair = np.clip(c * 1.12 + 8, 0, 235); tole = np.clip(c * (.82 if not sombre else 1.3), 30, 215)
    def socle(k, hs):                                              # soubassement : la même matière, plus sombre ou plus claire
        T.ombre(0, h - hs, L, T.H, k, k); T.rect(0, h - hs - .03, L, h - hs, c * (1.1 if k < 1 else .8), .6)
    def ouverture(x, w, p0, p1, n=None, **k): fenetre(T, x - w / 2, h - p1, x + w / 2, h - p0, men, n or max(1, round(w / .8)), **{"fond": c, "marge": .12, **k})
    if genre in ("activite", "aveugle"):
        socle(.78 if not sombre else 1.25, min(.9, h * .22)); lourd = genre == "activite"; pas = rg.uniform(11, 17) if lourd else rg.uniform(18, 26); n = int(L / pas + .4) if L > 7 else 0
        for i in range(n):
            x = (i + .5) * L / n + rg.uniform(-1.5, 1.5); w = min(rg.uniform(3.2, 4.2), L * .4)
            if lourd: porte(T, x - w / 2, h, w, min(h - .35, rg.uniform(3., 3.6)), tole, "garage"); (i + i0) % 2 or porte(T, x + w / 2 + .7, h, .95, 2.1, tole * .85, "plein")
            else: porte(T, x - .5, h, 1., 2.1, tole * .85, "plein")
        if lourd and n == 0 and L > 4: porte(T, L * .35, h, min(2.6, L * .5), min(h - .3, 2.6), tole, "garage")
    elif genre == "hall":
        socle(.8 if not sombre else 1.25, .5); T.ombre(0, 0, L, .45, .62, 1.); bur = st["genre"] == "bureaux"; cadre = np.array(ANTHRA if men.mean() > 120 else men, "f4"); t = min(h - .3, 2.95); m = max(1, round(L / 34)); D = L / m; pris = []
        for i in range(m):                                         # un hall vitré par trentaine de mètres
            w = min(rg.uniform(5.5, 8.5) if bur else rg.uniform(3.8, 5.6), D * .55); a = i * D + (D - w) * (.25 + .5 * ((i0 + 3 * i) % 7) / 6); T.rect(a - .1, h - t - .1, a + w + .1, h, cadre * .8); n = max(2, round(w / 1.45)); e = w / n; p = n // 2; pris.append((a - .5, a + w + .5))
            for k in range(n): vitre(T, a + k * e + .035, h - t + (.62 if k == p else 0), a + (k + 1) * e - .035, h - .06, .12, .85); k == p and vitre(T, a + k * e + .035, h - t, a + (k + 1) * e - .035, h - t + .56, 0, .85)
            T.rect(a + (p + .5) * e - .02, h - t + .62, a + (p + .5) * e + .02, h, cadre * .8); T.ombre(a, h - t, a + w, h - t + .7, .45, 1.); T.rect(a - .4, h - t - .24, a + w + .4, h - t - .1, clair if not sombre else c * 1.3)
        libre = lambda u, v: u > .35 and v < L - .35 and all(v < p or u > q for p, q in pris)
        if bur:
            B = baies if baies and .25 < sum(v - u for u, v in baies) / L < .8 else [(x, x + 2.5) for x in np.arange(.8, L - 2.8, 3.6)]
            for u, v in B: libre(u, v) and ouverture((u + v) / 2, max(.8, v - u), min(.85, h - 1.9), min(h - .35, 2.75), max(1, round((v - u) / 1.25)), rideau=.25)
        else:                                                      # pied de tour : locaux communs, quelques fenêtres hautes, un local à vélos
            B = baies if len(baies) > L / 8 else [(x, x + 1.4) for x in np.arange(1.2, L - 1.6, 3.6)]
            for k, (u, v) in enumerate(B):
                x, w = (u + v) / 2, np.clip(v - u, .9, 1.8)
                if not libre(x - w / 2, x + w / 2): continue
                if (k + i0) % 7 == 3 and libre(x - 1.1, x + 1.1): porte(T, x - 1., h, 2., 2.15, tole * .8, "garage")
                elif (k + i0) % 3: ouverture(x, w, min(1.65, h - .9), min(2.25, h - .3), rideau=0)
    else:
        neuf = genre == "logement"; socle(.82 if not sombre else 1.22, .35 if neuf else .55); haut_ = {"ancien": 2.15, "maison": 1.35}.get(genre, 1.35); p0 = min(.95, h - haut_ - .25) if h > 2.2 else .8; p1 = min(p0 + haut_, h - .2); B = list(baies) if len(baies) > L / 9 else []
        if B:                                                      # un long trou entre deux fenêtres vues : la photo était cachée ou claire, pas le mur aveugle
            B.sort(); q = float(np.clip(np.median(np.diff([(u + v) / 2 for u, v in B])), 2.4, 4.5)) if len(B) > 2 else 3.; bords = [-q * .35, *[(u + v) / 2 for u, v in B], L + q * .35]
            for a, b in zip(bords, bords[1:]):
                if b - a > 2.3 * q: k = max(1, round((b - a) / q) - 1); B += [(a + (i + 1) * (b - a) / (k + 1) - .55, a + (i + 1) * (b - a) / (k + 1) + .55) for i in range(k)]
            B.sort()
        if not B: q = 3. if neuf else 2.6; n = max(1, int((L - .8) / q)); B = [((i + .5) * L / n - .6, (i + .5) * L / n + .6) for i in range(n)]
        B = [((u + v) / 2, float(np.clip(v - u, .75, 1.9 if neuf else 1.25))) for u, v in B if v - u < 6 or not neuf]; B = [b for b in B if b[0] - b[1] / 2 > .2 and b[0] + b[1] / 2 < L - .2] or [(L / 2, min(1.2, L * .4))]; m = max(1, round(L / 17)); pp = {int(((i + .25 + .5 * (i0 % 5) / 4) / m) * len(B)) for i in range(m)}; pg = {p + 2 for p in pp} if st["garage"] and len(B) > 4 else set()
        if genre == "ancien" and st["boutique"] and L > 4.5: k = max(1, round(L / 7)); e = L / k; [vitrine(T, .3 + i * e, (i + 1) * e - (.3 if i < k - 1 else 1.8), max(.15, h - 3.4), h, np.array(st["devantures"][i % 3]) * .6 + c * .3) for i in range(k)]; porte(T, L - 1.4, h, 1., min(2.5, h - .2), st["porte"]); B = []
        for k, (x, w) in enumerate(B):
            if k in pp:
                w_ = 1.5 if neuf else 1.05
                if neuf: porte(T, x - w_ / 2, h, w_, min(2.35, h - .2), men, "hall"); T.rect(x - w_ / 2 - .35, h - min(2.35, h - .2) - .2, x + w_ / 2 + .35, h - min(2.35, h - .2) - .08, clair)
                else: porte(T, x - w_ / 2, h, w_, min(2.5 if genre == "ancien" else 2.25, h - .2), st["porte"])
            elif k in pg and (k + 1 >= len(B) or B[k + 1][0] - x > 2.) and x - B[k - 1][0] > 2. and 1.3 < x < L - 1.3: porte(T, x - 1.2, h, 2.4, min(2.1, h - .2), tole, "garage")
            else:
                y0, yb = h - p1, h - p0
                if not neuf: T.rect(x - w / 2 - .14, y0 - .16, x + w / 2 + .14, yb, clair, .75)
                if st["battants"] and genre == "maison" and w < 1.3 and all(abs(b[0] - x) > 2.2 for b in B if b[0] != x): volets_battants(T, x - w / 2, y0, x + w / 2, yb, st["volet"])
                fenetre(T, x - w / 2, y0, x + w / 2, yb, men, 1 if w < .9 else 2, 2 if genre == "ancien" else 0, 0. if st["battants"] and genre == "maison" else .35, clair, c, marge=.1)
    T.ombre(0, h - .55, L, h, 1., .87); T.H > h and T.ombre(0, h, L, T.H, .75, .7)


# ---------- le style d'un bâtiment : le même sur tous ses murs, tiré au sort d'après son identifiant ----------
def genre_de(u, h, aire, an, plat, mur):
    """Type de façade d'après l'usage, la hauteur (m), l'emprise (m²), l'année (0 si inconnue), le toit plat ou non et le code de matériau de la BD TOPO."""
    us = u["usage"] or ""; g = zlib.crc32(u["id"].encode()) % 100
    if us == "Religieux": return "eglise"
    if us == "Annexe" and h < 5 or aire < 32 and h < 4.5: return "annexe"
    if us in ("Industriel", "Agricole"): return "entrepot" if an and an < 1960 and h > 5 or not an and not plat and g < 30 and h > 5 else "hangar" if h < 14 else "bureaux"
    if us == "Commercial et services" and h < 8.5 and aire > 450: return "commerce" if g < 45 else "hangar" if g < 75 else "bureaux"
    if us == "Commercial et services" and aire > 6000 and h < 18: return "commerce"      # centre commercial
    if us == "Sportif": return "hangar" if g < 40 or h < 6 else "bureaux"
    if us == "Commercial et services" and 8.5 < h < 27 and (0 < an < 1945 or not plat and an < 1960 and u["id"] in COMMERCES): return "ancien"      # immeubles à boutiques du centre, reconstruits à l'identique après 1943 compris
    if us == "Commercial et services" and (h > 8.5 and aire > 250 or an >= 1960): return "bureaux"
    if us == "Indifférencié" and h < 9 and aire > 500: return "hangar" if g < 65 else "entrepot"
    if us == "Indifférencié" and aire > 900: return "bureaux" if g < 70 or h > 25 else "recent"
    if h > 13 and (1945 <= an < 1980 or not an and plat and aire > 350 and g < 45): return "hlm"
    if an >= 2000 or not an and plat and h > 10: return "recent" if h > 8.5 or plat and g < 60 else "maison"
    if an >= 1980: return "residence" if h > 8 else "maison"
    if h > 17 and not an: return "hlm" if g < 60 else "recent"      # trop haut pour un immeuble ancien : neuf sur dix d'avant 1945 font moins de 20,6 m au total
    if h > 10.2: return "ancien" if (an < 1950 if an else not plat) else "residence"
    return "annexe" if h < 3.2 and aire < 60 else "maison"


COMMERCES = set(json.load(open("data/jumeau/ile/commerces.json"))) if os.path.exists("data/jumeau/ile/commerces.json") else set()      # centre, Pirmil, butte : bâtiments dont la BD TOPO donne « Commercial et services » en premier ou second usage


ENDUITS = [(214, 207, 192), (204, 194, 174), (196, 190, 180), (220, 216, 206), (206, 188, 164), (186, 176, 162), (212, 196, 178), (198, 184, 158)]


def style(u, h, aire, an, plat, zs, zh, genre=None, mur=""):
    """mur : code de la BD TOPO (1x pierre, 4x brique ; le reste, parpaing ou béton, se cache sous un enduit) ; zs : sol au pied du bâtiment ; zh : haut courant de ses murs ; h = zh - zs."""
    i = zlib.crc32(u["id"].encode()); g = np.random.default_rng(i); ch = lambda *o: o[int(g.integers(len(o)))]; k = genre or genre_de(u, h, aire, an, plat, ""); s = dict(genre=k, i=i % 9973, zs=zs, porte=ch((58, 74, 66), (92, 50, 46), (64, 78, 98), (104, 84, 62), (70, 70, 72), (150, 148, 142)), men=ch(BLANC, BLANC, ANTHRA), battants=False, volet=ch((226, 225, 220), (136, 152, 164), (118, 134, 122), (124, 76, 66), (150, 124, 96), (172, 178, 180)), boutique=False, garage=g.random() < .35, pierre=False, fw=1., fh=1.35, pas=3., garde=ch("barreaux", "verre", "plein", "tole"), accent=ch((198, 196, 190), (92, 96, 100), (142, 146, 148), (176, 140, 92), (104, 122, 138)), peau="enduit", variante="libre", bas=(120, 118, 114), mur=ch(*ENDUITS))
    he, hr = 2.75, 2.8
    if k == "maison": s.update(pierre=an < 1945 and g.random() < .6 or not an and g.random() < .4, battants=g.random() < .6, pas=ch(2.5, 2.8, 3.1), fw=ch(1., 1.05, 1.2), fh=1.35, men=ch(BLANC, BLANC, (120, 116, 110))); s["fh"] = 1.65 if s["pierre"] else 1.3
    elif k == "ancien": he, hr = 3.05, 3.5; s.update(mur=ch(TUFFEAU, (198, 186, 162), (212, 204, 188), (188, 178, 158), (204, 190, 168)), men=ch(BLANC, BLANC, (214, 208, 194)), fw=ch(1., 1.08, 1.15), fh=ch(2.05, 2.2), pas=ch(2.3, 2.6, 2.9), battants=g.random() < .3, boutique=u["usage"] != "Résidentiel" or g.random() < .25, devantures=[ch((58, 62, 66), (62, 78, 92), (112, 58, 50), (74, 92, 80), (196, 190, 178), (128, 98, 66)) for _ in range(3)])
    elif k == "hlm": s.update(mur=ch((206, 203, 194), (214, 212, 206), (194, 186, 172), (202, 192, 176), (186, 186, 184)), pas=ch(3.1, 3.4, 3.7), motif=ch("FFLFFL", "BBBLBBBL", "FLLF", "BBB", "FfFL", "BBLL"), allege=ch((214, 212, 206), (150, 164, 176), (188, 160, 118), (160, 150, 138), (176, 178, 176)), accent=ch((132, 150, 166), (184, 150, 104), (170, 108, 84), (120, 140, 128), (200, 198, 192)), bas=ch((150, 147, 141), (168, 162, 150), (128, 128, 128)), men=BLANC, garde=ch("barreaux", "plein", "plein"), fresque=g.random() < .3)
    elif k == "recent": hr = 3.6; s.update(pas=ch(3., 3.4, 4., 4.6), variante=ch("libre", "alterne", "cadre", "filant"), peau=ch("enduit", "enduit", "metal", "cassette", "bois", "brique"), men=ch(ANTHRA, ANTHRA, (150, 152, 152), BLANC), bas=ch((92, 94, 97), (150, 148, 144), (120, 112, 104))); s["mur"] = {"enduit": ch((224, 222, 216), (214, 212, 206), (200, 196, 188), (178, 176, 172)), "metal": ch((196, 198, 198), (108, 112, 116), (188, 168, 132), (150, 154, 156)), "cassette": ch((206, 208, 208), (128, 132, 136), (176, 148, 116)), "bois": ch((164, 134, 104), (142, 130, 118), (120, 98, 80)), "brique": ch((168, 118, 96), (196, 182, 164), (112, 96, 90))}[s["peau"]]
    elif k == "residence": s.update(mur=ch((216, 202, 184), (222, 212, 198), (206, 186, 168), (214, 206, 190)), pas=ch(3., 3.3, 3.6), accent=ch((228, 226, 220), (190, 164, 140), (172, 178, 182)), men=BLANC)
    elif k == "bureaux": he, hr = 3.4, 3.8; s.update(variante=ch("bandeau", "bandeau", "rideau", "vertical"), peau=ch("cassette", "enduit", "metal"), module=ch(1.2, 1.35, 1.5), mur=ch((206, 206, 202), (178, 180, 180), (150, 152, 152), (196, 188, 174), (108, 112, 116)), men=ch(ANTHRA, (138, 142, 146), (190, 192, 192)), teinte=ch((1., 1., 1.), (.9, 1.02, 1.05), (.92, 1.04, .98), (.86, .92, 1.)))
    elif k in ("hangar", "commerce"): s.update(mur=ch((198, 200, 198), (176, 180, 182), (206, 200, 186), (140, 154, 166), (150, 160, 148), (120, 124, 128), (186, 178, 164)), porte=ch((206, 206, 202), (150, 158, 164), (88, 104, 122), (176, 172, 162)), accent=ch((70, 84, 104), (128, 62, 54), (84, 88, 90), (196, 196, 192), (96, 116, 98)))
    elif k == "entrepot": he, hr = 4.2, 4.6; s.update(peau=ch("brique", "enduit", "brique"), pas=ch(3.8, 4.5, 5.2), men=ch((92, 100, 96), (130, 128, 122), (70, 74, 78)), accent=ch((186, 178, 162), (172, 168, 160), (150, 124, 104))); s["mur"] = ch((160, 112, 90), (150, 106, 88), (172, 128, 104)) if s["peau"] == "brique" else ch((188, 182, 170), (176, 170, 158), (198, 190, 174))
    if mur[:1] == "1" and k == "maison" and an < 1950: s["pierre"] = True
    if mur[:1] == "4" and k in ("maison", "recent", "entrepot"): s.update(peau="brique", mur=ch((168, 118, 96), (158, 108, 88), (176, 130, 108)))
    n = u.get("etages") or 0; n = n if n and 2.45 <= (h - .5) / n <= 5.2 else max(1, round((h - .5 - hr) / he) + 1); hr = min(hr, max(2.5, h - .4)) if n > 1 else max(2.4, h - .4); s.update(n=n, hr=hr, he=(h - .45 - hr) / (n - 1) if n > 1 else he); s["he"] = max(2.5, s["he"]); s["fh"] = min(s["fh"], s["he"] - 1.1 if k != "ancien" else s["he"] - .7)
    if u["id"] in COMMERCES: s.update(boutique=True, commerce=True); s.setdefault("devantures", [ch((58, 62, 66), (62, 78, 92), (112, 58, 50), (74, 92, 80), (196, 190, 178), (128, 98, 66)) for _ in range(3)])
    return s


def dessine(f, L, st, role, haut=None, graine=0):
    """Façade f de longueur L -> image du jour et vitres éclairées de la nuit, 5 cm par pixel."""
    T = Toile(L, max(.3, f["z1"] - f["z0"]), st["mur"], np.random.default_rng(graine + st["i"]), haut); GENRES[st["genre"]](T, st, f, role)
    if st.get("commerce") and st["genre"] in ("maison", "residence", "hlm") and role == "rue" and L > 3.5 and T.H > 3.4 and (bas := [q for q in niveaux(T, st, f) if q[2] == 0]):      # boutique au pied d'un immeuble dont le genre n'en prévoit pas
        y, h, _ = bas[0]; h = max(2.6, min(h, y)); m = max(1, round(L / 7)); e = L / m; T.rect(0, y - h, L, y, st["mur"]); [vitrine(T, .25 + i * e, (i + 1) * e - (.25 if i < m - 1 else 1.6), y - h + .3, y, st["devantures"][i % 3]) for i in range(m)]; porte(T, L - 1.3, y, 1., 2.3, st["porte"])
    return T.fini()


# ---------- la chaîne ----------
# photos écartées à l'oeil après les filtres (passant, floues, ciel au milieu, panneau ou grille devant, numéro lisible, enseigne coupée) : milieu du pied et altitude du haut, qui survivent à un changement de numéros
REFUS = {
    "c50": [(-242.3, -6.2, 23.5), (173.9, 191.3, 45.1), (-114.3, -53.0, 23.5)],
    "c60": [(-140.5, 220.7, 37.9)],
    "c01": [(-152.8, -103.2, 13.3), (-200.4, 93.3, 19.7), (-70.9, 60.4, 24.8), (-117.7, 147.1, 28.0), (56.5, 276.7, 18.8), (-85.7, 43.6, 19.8)],
    "c10": [(114.4, -62.1, 11.4), (115.4, -44.4, 12.8), (-175.7, 18.6, 12.1)],
    "c20": [(-2.9, 123.0, 15.6)],
    "c21": [(-221.7, 84.5, 12.3), (-147.8, 243.1, 25.0), (252.2, 76.7, 22.9), (15.3, 154.2, 24.1), (104.5, 162.5, 29.6), (142.8, -38.0, 23.5), (211.1, -84.6, 15.1)],
    "c22": [(251.4, -60.5, 33.1), (-176.9, -218.7, 15.3), (-211.5, 104.5, 27.1), (-24.3, 178.4, 27.7), (210.3, 67.6, 21.2), (150.6, 41.8, 35.4), (-158.6, 50.6, 24.5)],
    "c30": [(232.2, 239.1, 11.4), (-77.4, 230.6, 33.3), (-48.8, 172.3, 26.0), (-11.7, 197.7, 29.1)],
    "c31": [(-31.6, 74.0, 14.8), (-85.5, 45.3, 13.9), (-36.7, -196.8, 15.1), (-218.6, 20.6, 15.9), (-235.3, 162.3, 13.7)],
    "c40": [(-47.5, 167.3, 13.0), (0.6, -64.8, 15.3), (-104.0, -35.1, 14.1), (12.9, -75.3, 15.2), (-55.7, 7.2, 15.8), (-92.6, -199.7, 14.0), (167.1, 28.4, 14.4), (127.7, 147.4, 16.0), (6.6, 128.0, 15.7)],
    "c41": [(169.3, -205.9, 13.9), (-108.8, -121.8, 19.9), (134.2, -110.8, 29.9), (221.4, 169.2, 20.5)],
    "c51": [(8.1, 259.3, 17.0), (-150.0, 140.8, 23.4), (-217.9, -16.0, 25.6)],
    "c52": [(-108.6, -235.6, 38.2), (-13.8, 64.5, 26.6), (167.6, 130.2, 19.5), (140.7, -153.5, 12.8), (95.9, -160.9, 12.8), (190.3, 235.5, 19.7), (-251.9, 53.0, 28.0), (-266.4, 46.0, 27.3)],
    "c61": [(-113.0, -244.9, 20.1)],
    "c62": [(-74.2, -184.8, 13.2), (-167.9, 232.6, 40.7), (-78.7, -245.6, 38.8)],
    "c71": [(-216.9, 148.2, 19.4), (112.5, 125.0, 20.2), (-193.7, 124.0, 19.2), (-48.4, 220.4, 19.7), (-96.8, 221.3, 13.0)],
    "c72": [(-2.7, -12.1, 20.4), (-79.7, -231.4, 22.7), (122.8, -47.5, 21.1), (-128.3, -205.9, 37.4), (213.8, -71.1, 14.3), (164.8, -229.3, 20.9), (223.1, -71.1, 14.4)],
    "c81": [(-42.0, -187.2, 24.3)],
    "v43": [(-51.8, -91.7, 23.5), (-20.4, -70.1, 18.9), (28.9, -59.0, 25.1), (110.6, -181.4, 20.2), (119.4, -97.9, 25.5), (159.0, -70.7, 29.0), (203.3, -145.6, 26.1), (147.9, 23.5, 20.9)],
}


# murs qui portent un texte (enseigne, tag, panneau) ou, au pied, une silhouette ou une voiture : jamais recopiés sur un autre mur ; le 4e nombre, s'il n'est pas nul, est la hauteur au-dessus du sol
# sous laquelle le mur est redessiné : l'enseigne coupée ou dédoublée, le tramway, les voitures, les silhouettes aux portes et derrière les vitres disparaissent dessous
TEXTES = {
    "c01": [(-133.5, 151.8, 28.0, 9.2), (-128.4, 151.9, 28.0, 8.65), (-146.8, 143.4, 28.0, 9.0), (-146.1, -63.8, 24.1, 0), (144.5, -233.2, 20.1, 0), (-145.0, -89.7, 21.4, 0)],
    "c21": [(76.9, 226.5, 19.1, 5.9), (-152.2, 80.0, 28.4, 7.2), (-33.7, -180.5, 24.5, 2.95), (135.0, 5.2, 21.3, 0), (-43.6, -54.9, 26.1, 4.5), (-131.4, 74.8, 23.2, 0), (3.7, 140.7, 30.6, 0), (107.3, -169.4, 15.8, 0), (-7.6, 210.2, 30.3, 4.15), (-221.7, 222.9, 26.5, 3.4), (84.2, 24.1, 19.9, 4.0), (86.6, 136.3, 18.0, 7.3)],
    "c22": [(35.8, 147.3, 24.2, 8.2), (-39.2, 186.6, 28.7, 4.3), (-223.0, 18.5, 29.2, 3.95), (189.6, 300.5, 21.3, 0), (223.6, 73.0, 23.9, 0)],
    "c30": [(-62.4, -3.0, 25.1, 0), (-54.4, 222.9, 26.8, 0), (109.1, 249.6, 19.7, 0), (-87.5, 257.1, 29.6, 4.7), (148.4, 222.2, 25.6, 4.0)],
    "c31": [(-109.0, 68.3, 17.1, 0), (-132.5, -152.8, 15.7, 0), (171.1, -61.1, 16.7, 3.0)],
    "c40": [(-38.6, -189.7, 23.2, 2.5), (201.7, 39.2, 20.4, 4.5), (226.5, 13.2, 18.3, 0), (10.9, -31.9, 23.6, 4.6), (89.3, -56.2, 41.2, 4.2), (91.8, 129.5, 18.8, 0), (-24.4, -44.2, 16.4, 0), (236.9, 23.6, 17.7, 0), (139.5, -25.2, 42.3, 0), (-108.5, 147.1, 12.9, 3.35)],
    "c41": [(-36.0, -58.4, 38.6, 8.0), (-14.6, -92.4, 38.6, 5.2)],
    "c50": [(-36.5, 128.2, 55.5, 4.6)],
    "c51": [(-254.3, -19.4, 36.1, 0), (-119.6, 67.5, 34.5, 0), (-125.2, 38.9, 34.5, 0)],
    "c60": [(-24.8, 181.2, 17.7, 0)],
    "c61": [(93.1, 9.3, 25.1, 5.2), (-170.2, 145.7, 29.2, 0)],
    "c71": [(-97.8, 212.1, 13.0, 0)],
    "c72": [(-40.6, -228.8, 22.6, 3.95), (-127.0, -48.2, 17.8, 0), (-121.8, -177.4, 18.2, 0), (-75.4, -193.6, 35.9, 3.1)],
    "v43": [(-208.6, 48.7, 18.0, 3.86), (188.9, -221.4, 24.3, 4.48), (153.4, 187.3, 29.3, 5.14), (-43.0, -142.5, 20.7, 4.71), (91.4, -169.0, 25.2, 4.83)],
}

AVEUGLES = json.load(open("cartes/jumeau/murs_aveugles.json")) if os.path.exists("cartes/jumeau/murs_aveugles.json") else {}      # {carré: [[x et y du milieu du pied, altitude du haut], …]} : jamais de fenêtre dessinée ici, quoi qu'en dise cote_rue
A_FENETRES = json.load(open("cartes/jumeau/murs_a_fenetres.json")) if os.path.exists("cartes/jumeau/murs_a_fenetres.json") else {}      # même clé : des fenêtres se voient sur une photo de rue, alors que la mesure en ferait un pignon


STYLES = json.load(open("cartes/jumeau/murs_styles.json")) if os.path.exists("cartes/jumeau/murs_styles.json") else {}      # {carré: {batiments: {cleabs: habit}, genres: {cleabs: genre gardé d'une version à l'autre}, prete: [clé, …], rue: [clé d'un mur qui garde ses fenêtres, …], modeles: [[clé, clé du mur imité], …], murs: [[même clé, habit], …]}} : étages (m au-dessus du sol de l'immeuble), travées, arcades, balcons filants, volets et boutiques, relevés à l'oeil sur les photos de rue redressées


if os.path.exists("cartes/jumeau/facades_relues.json"):            # relecture des quartiers ajoutés ensuite (relecture.py)
    for T_, c_ in ((REFUS, "refus"), (TEXTES, "textes")):
        for k_, v_ in json.load(open("cartes/jumeau/facades_relues.json"))[c_].items(): T_[k_] = T_.get(k_, []) + v_


def note_de(T, nom, f): return next((k for k in T.get(nom, []) if abs((f["a"][0] + f["b"][0]) / 2 - k[0]) < .6 and abs((f["a"][1] + f["b"][1]) / 2 - k[1]) < .6 and abs(f["z1"] - k[2]) < .6), None)
def aveugle(nom, f): return note_de(AVEUGLES, nom, f) is not None      # mur vraiment sans fenêtre, vu sur une photo de rue
def a_fenetres(nom, f): return note_de(A_FENETRES, nom, f) is not None
def habit(nom, f, id, st):                                          # le style d'un mur, corrigé d'après photo ; et vrai si ce mur a un habit à lui
    S_ = STYLES.get(nom)
    if not S_: return st, False
    m = note_de({nom: S_["murs"]}, nom, f); o = {**S_["batiments"].get(id, {}), **(m[3] if m else {})}
    if not o: return st, False
    s = {**st, **o}; s["garde"] = o.get("garde", st["garde"])
    if np.hypot(f["b"][0] - f["a"][0], f["b"][1] - f["a"][1]) < 2.7: s["bord"] = .2      # un pan d'une façade courbe
    if s["boutique"] and "devantures" not in s: s["devantures"] = [(58, 62, 66), (74, 92, 80), (112, 58, 50)]
    return s, m is not None
def prete(nom, f): return nom in STYLES and note_de({nom: STYLES[nom].get("prete", [])}, nom, f) is not None      # mur mal vu de la rue, qui portait déjà la vraie photo d'un autre mur du même immeuble : assembler.py la lui laisse
def modele_fixe(nom, f, cle=None):                                 # le mur dont un petit pan emprunte la façade, quand le plus ressemblant serait un pignon nu ; avec cle : ce mur est-il ce modèle ?
    if cle: return note_de({nom: [cle]}, nom, f) is not None
    m = note_de({nom: STYLES.get(nom, {}).get("modeles", [])}, nom, f); return m and m[3]
def refuse(nom, f): return note_de(REFUS, nom, f) is not None
def texte(nom, f): k = note_de(TEXTES, nom, f); return None if k is None else k[3]        # None : pas de texte ; sinon la hauteur à redessiner, 0 pour ne rien couper


AVAL = ["choix", "fusion", "habille", "atlas"]


def propre(W, nom, D):                                             # si les toits ont été refaits depuis, les façades ont changé de numéro : on ne garde que les poses des photos
    import hashlib
    s = hashlib.md5(open(f"{D}{nom}/facades.json", "rb").read()).hexdigest(); p = W + "signature.txt"
    if not os.path.exists(p) or open(p).read() != s:
        for e in AVAL:
            for f in (W + e + ".fait", W + e + ".json"):
                if os.path.exists(f): os.remove(f)
        open(p, "w").write(s)


def lance(nom):
    from preparer import CADRES, D, LEGERS
    W = f"{D}{nom}_facades/"; os.makedirs(W, exist_ok=True); env = {**os.environ, "PROCS": "1", "LIMITE": "1e9", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1"}
    pres = [n for n, c in CADRES.items() if max(abs(c[0] - CADRES[nom][0]), abs(c[1] - CADRES[nom][1])) <= 500 and (n in N or os.path.exists(f"{D}{n}/bati.npz"))]      # un voisin d'une commune pas encore calculée ne se fait pas attendre
    while not all(os.path.exists(f"{D}{n}/bati.npz") for n in pres): time.sleep(15)
    propre(W, nom, D)
    if nom in LEGERS:                                              # sans photos de rue : tous les murs sont dessinés
        for e in ("liste", "poses", "choix", "fusion"):
            open(W + e + ".fait", "w").close()
            if e in ("choix", "fusion"): open(W + e + ".json", "w").write("{}")
    for e in ("liste", "poses", *AVAL):
        if os.path.exists(W + e + ".fait"): continue
        t = time.time()
        with open(W + "journal.txt", "a") as j: r = subprocess.run([".venv/bin/python", "-I", "cartes/jumeau/facades.py", nom, e], stdout=j, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env).returncode
        print(nom, e, "ok" if r == 0 else "ÉCHEC", round(time.time() - t), "s", flush=True)
        if r: return False
        open(W + e + ".fait", "w").close()
    return True


if __name__ == "__main__":
    import concurrent.futures as cf
    sys.path.insert(0, "cartes/jumeau"); from preparer import CADRES
    N = sys.argv[1:] or [n for n in CADRES if n != "essai"]
    with cf.ThreadPoolExecutor(int(os.environ.get("OUVRIERS", 2))) as x: r = list(x.map(lance, N))
    print("terminé :", sum(r), "/", len(N), "· à revoir :", [n for n, k in zip(N, r) if not k]); sys.exit(0 if all(r) else 1)
