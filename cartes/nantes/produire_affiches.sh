#!/bin/zsh
# Produit les 8 affiches : 2D (relief_<zone>) et 3D (relief3d_<zone>) pour chaque zone.
# usage : cartes/nantes/produire_affiches.sh [zones…]   (par défaut : blordiere reze sud_loire grand)
BLENDER=${BLENDER:-/Volumes/Blender/Blender.app/Contents/MacOS/Blender}
PY=.venv/bin/python
ZONES=(${@:-blordiere reze sud_loire grand}); [ $# -eq 0 ] && ZONES=(blordiere reze sud_loire grand)
for z in $ZONES; do
  echo "== $z"
  $PY cartes/nantes/affiche_relief.py $z 2>&1 | grep -v "Warn\|findfont" | grep "étiquettes\|ok"
  TEXTURE=1 $PY cartes/nantes/affiche_relief.py $z 2>&1 | grep -v "Warn\|findfont" | grep -i "error" 
  $BLENDER -b --factory-startup -P cartes/nantes/vue_3d.py -- $z 2>&1 | grep -i "error\|Traceback"
  $PY cartes/nantes/affiche_3d.py $z 2>&1 | grep -v "Warn\|findfont" | grep "ok"
done
