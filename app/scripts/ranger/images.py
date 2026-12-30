"""Les images enfouies dans les glb, en webp. Les petites images à trous (garde-corps) restent sans perte ; l'atlas des arbres garde sa transparence exacte."""
import functools, io
from PIL import Image
@functools.lru_cache(None)
def image(nom, d, mt, q=82):
    I = Image.open(io.BytesIO(d)); o = io.BytesIO()
    if mt == "image/png" and nom != "arbres_atlas": I.save(o, "WEBP", lossless=True, quality=100, method=6, exact=True)
    elif nom == "arbres_atlas": I.save(o, "WEBP", quality=92, alpha_quality=100, method=6, exact=True)
    else: I.save(o, "WEBP", quality=q, method=6)
    w = o.getvalue(); return (w, "image/webp") if len(w) < len(d) else (d, mt)
