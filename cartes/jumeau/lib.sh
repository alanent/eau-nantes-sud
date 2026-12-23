#!/bin/sh
# Copie dans le site les seuls morceaux de three.js dont la page a besoin (paquet npm « three », licence MIT), avec leurs dépendances.
# Usage : sh cartes/jumeau/lib.sh   (après « npm pack three » déplié dans data/outils/three/)
S=data/outils/three/package; D=app/site/jumeau/lib; mkdir -p $D; cp $S/build/three.module.js $S/build/three.core.js $S/LICENSE $D/
f="loaders/GLTFLoader.js objects/Sky.js lights/SunLight.js objects/Water.js postprocessing/EffectComposer.js postprocessing/RenderPass.js postprocessing/UnrealBloomPass.js postprocessing/OutputPass.js"
while [ -n "$f" ]; do n=""; for x in $f; do [ -f "$D/$x" ] && continue; mkdir -p "$D/$(dirname $x)"; cp "$S/examples/jsm/$x" "$D/$x"
  for r in $(grep -oE "from '\.[^']+'" "$D/$x" | sed "s/from '//;s/'//"); do n="$n $(cd "$S/examples/jsm/$(dirname $x)" && cd "$(dirname $r)" && pwd | sed "s|.*/examples/jsm||;s|^/||")/$(basename $r)"; done; done; f=$(echo $n | sed 's|^/||;s| /| |g'); done
du -sh $D; find $D -type f | wc -l
