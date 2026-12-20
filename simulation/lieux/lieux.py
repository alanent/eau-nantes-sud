"""Les lieux du modèle générique (simulation/lieux/eau.py) : le cadre, les stations Hub'Eau, la mer, les rivières, les scénarios.

Chaque lieu : son cadre en Lambert-93 au pas de 5 m (dans celui de telechargement/donnees_lf.py, ZONE=<lieu> : Brest y est rogné à 20 km,
la largeur d'une texture que tous les téléphones savent lire) ; ses stations
(code Hub'Eau, nom) ; la station qui donne le niveau de la mer et le zéro de son échelle en m NGF (IGN69), s'il y a une mer ;
les noms BD TOPO des rivières principales, celles qui ont une station (la montée mesurée ne vaut que le long d'elles, et la marée
n'entre que par elles) ; la crue de référence.
Les zéros des échelles viennent du référentiel des stations de Hub'Eau ; à Brest, le marégraphe de la Penfeld mesure depuis le
zéro hydrographique, à 3,635 m sous le zéro IGN69 (Références Altimétriques Maritimes du Shom).
"""

LIEUX = {
    "quimperle": dict(
        cadre=(204000, 6764000, 218000, 6777000),
        stations={"arzano": ("J474201001", "L'Ellé à Arzano"),
                  "isole": ("J481301001", "L'Isole à Quimperlé"),
                  "laita": ("J490201002", "La Laïta à Quimperlé")},
        maree=dict(station="laita"),                                   # la Laïta est soumise à la marée jusqu'à Quimperlé
        rivieres=("l'Ellé", "l'Isole", "la Laïta", "la Laïta/l'Ellé"),
        crue=("2014-02-01", "2014-02-12"), crue_nom="Février 2014"),
    "rennes": dict(
        cadre=(343000, 6779000, 362000, 6798000),
        stations={"cesson": ("J709063002", "La Vilaine à Cesson-Sévigné"),
                  "ille": ("J712301001", "L'Ille à Saint-Grégoire"),
                  "flume": ("J721401001", "La Flume à Pacé"),
                  "seiche": ("J748301001", "La Seiche à Bruz")},
        maree=None,
        rivieres=("la Vilaine", "l'Ille", "l'Ille/Canal d'Ille et Rance", "la Flume", "la Seiche"),
        crue=("2025-01-24", "2025-01-29"), crue_nom="Janvier 2025"),
    "brest": dict(
        cadre=(139000, 6829000, 159000, 6844000),
        stations={"maregraphe": ("J334000101", "Le marégraphe de Brest (la Penfeld)")},
        maree=dict(station="maregraphe", zero=-3.635),                 # le zéro hydrographique de Brest en IGN69 (Shom, RAM)
        rivieres=("la Penfeld", "l'Élorn", "Fleuve l'Élorn"),
        crue=("2024-02-11", "2024-02-13"), crue_nom="Février 2024",
        tsunami=15.0),                                                 # un nœud de plus au curseur : la pleine mer ordinaire + 15 m
}
