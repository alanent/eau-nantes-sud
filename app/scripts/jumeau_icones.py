"""Dessine l'icône du jumeau : des toits de Nantes et leur reflet dans la Loire (le « jumeau »).

    python3 app/scripts/jumeau_icones.py    ->  app/site/jumeau/icones/ (icone.svg, icone-32.png, icone-180.png, icone-192.png, icone-512.png, masque-512.png)

Le masque a ses formes plus petites : Android le découpe en rond, en carré ou en goutte, et n'en garde à coup sûr que le disque central (80 % de la largeur).
Les icônes sont citées dans app/site/jumeau/index.html et app/site/jumeau/jumeau.webmanifest.
"""
import os
from PIL import Image, ImageDraw

SORTIE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site", "jumeau", "icones")
LOIRE, EAU, PAPIER, REFLET = "#1f6f8b", "#185a72", "#fbfaf6", "#6fa6b8"
# Un carré de 100 ; la ligne d'eau est à y = 58. Une maison, une tour à lanterne, un immeuble.
LIGNE = 58
FORMES = [[(17, 58), (17, 42), (27, 32), (37, 42), (37, 58)],
          [(41, 58), (41, 27), (45, 23), (45, 18), (50, 11), (55, 18), (55, 23), (59, 27), (59, 58)],
          [(63, 58), (63, 38), (67, 32), (79, 32), (83, 38), (83, 58)]]
REFLETS = [[(x, LIGNE + 3 + (LIGNE - y) * .62) for x, y in f] for f in FORMES]


def place(p, k): return [(50 + (x - 50) * k, 50 + (y - 50) * k) for x, y in p]


def png(nom, cote, k=1., rond=0):
    e = 8 if cote < 256 else 4; n = cote * e; im = Image.new("RGBA", (n, n), LOIRE); d = ImageDraw.Draw(im); u = n / 100
    d.rectangle([0, place([(0, LIGNE)], k)[0][1] * u, n, n], fill=EAU)
    for l, c in ((FORMES, PAPIER), (REFLETS, REFLET)):
        for f in l: d.polygon([(x * u, y * u) for x, y in place(f, k)], fill=c)
    if rond:
        m = Image.new("L", (n, n), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, n - 1, n - 1], rond * u, fill=255); im.putalpha(m)
    else: im = im.convert("RGB")                                      # Apple et le masque d'Android : carré plein, sans transparence
    im.resize((cote, cote), Image.LANCZOS).save(os.path.join(SORTIE, nom), optimize=True)


def svg():
    t = lambda l, c: "".join(f'<path fill="{c}" d="M' + "L".join(f"{x:g} {round(y, 1):g}" for x, y in f) + 'Z"/>' for f in l)
    with open(os.path.join(SORTIE, "icone.svg"), "w") as s:
        s.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><clipPath id="c"><rect width="100" height="100" rx="20"/></clipPath><g clip-path="url(#c)"><path fill="{LOIRE}" d="M0 0h100v100H0z"/><path fill="{EAU}" d="M0 {LIGNE}h100v{100 - LIGNE}H0z"/>{t(FORMES, PAPIER)}{t(REFLETS, REFLET)}</g></svg>\n')


if __name__ == "__main__":
    os.makedirs(SORTIE, exist_ok=True); svg()
    png("icone-32.png", 32, 1.1, 20); png("icone-192.png", 192, 1, 20); png("icone-512.png", 512, 1, 20)
    png("icone-180.png", 180, .95); png("masque-512.png", 512, .9)
    print("\n".join(f"{n} {os.path.getsize(os.path.join(SORTIE, n))} o" for n in sorted(os.listdir(SORTIE))))
