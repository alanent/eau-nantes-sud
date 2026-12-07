"""Paramètres hydrologiques par poste OCS 2022 niveau 3 (Nantes Métropole). Valeurs de littérature, à calibrer.

imp : part imperméabilisée ; n : Manning ; inf : infiltration des surfaces perméables (mm/h).
Les surfaces imperméables des postes urbains (1xx) sont drainées par le réseau à RESEAU mm/h.
"""
RESEAU = 10.0
P = {  # c_niveau: (imp, n, inf)
    111: (.90, .015, 20), 112: (.40, .040, 20), 113: (.75, .020, 20), 114: (.50, .030, 20),
    115: (.65, .025, 20), 121: (.85, .020, 15), 122: (.90, .015, 15), 123: (.60, .025, 20),
    124: (.90, .015, 10), 131: (.50, .030, 20), 132: (.85, .016, 15), 133: (.40, .030, 25),
    141: (.20, .030, 10), 142: (.30, .030, 10), 143: (.30, .030, 10), 144: (.20, .040, 20),
    151: (.10, .050, 30), 152: (.30, .035, 25),
    211: (0, .040, 15), 221: (0, .045, 20), 222: (.10, .040, 15), 223: (0, .050, 25), 224: (0, .080, 35),
    231: (0, .050, 25), 311: (0, .100, 40), 321: (0, .060, 30), 322: (0, .070, 30),
    331: (0, .030, 50), 332: (.50, .040, 5), 411: (0, .060, 2), 511: (0, .030, 0), 512: (0, .030, 0),
}


def loss_mmh(c):
    imp, _, inf = P[c]
    return imp * (RESEAU if c < 200 else 0) + (1 - imp) * inf
