"""Les cadres des vues 3D de Redon (cartes/redon/redon_3d.py, redon_3d_blender.py, redon_3d_affiche.py, redon_3d_film.py, redon_3d_crue.py) ;
le choix : CADRE3D=bandes (par défaut) ou CADRE3D=grand."""
import os

CADRES3D = {
    # les Bandes d'en Haut, 8,4 × 5,94 km, en A3 : le modèle de redon_zoom.py ZOOM=large au pas de 2 m, maillé à 2 m, texture à 1 m
    "bandes": dict(vd="data/redon_3d", cadre=(312300, 6737400, 320700, 6743340), zoom="large", maille=1, K=2, trait25=7,
                   feuille="A3", px=(4961, 3508), px_essai=(1240, 877), sortie="redon_bandes_3d_A3"),
    # le grand Redon, 14,4 × 10,18 km centré sur la ville, en A1 (200 dpi) : ZOOM=grand au pas de 2 m, maillé à 4 m, texture à 2 m
    "grand": dict(vd="data/redon_grand_3d", cadre=(311400, 6735000, 325800, 6745180), zoom="grand", maille=2, K=1, trait25=4,
                  feuille="A1", px=(6623, 4677), px_essai=(1656, 1169), sortie="redon_grand_3d_A1"),
}
NOM3D = os.environ.get("CADRE3D", "bandes"); C3 = CADRES3D[NOM3D]
