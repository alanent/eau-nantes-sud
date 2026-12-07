import json
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform
t=Transformer.from_crs(4326,2154,always_xy=True)
g=transform(t.transform, shape(json.load(open('data/raw/reze_contour.geojson'))['geometry']))
print(g.bounds, g.area/1e6)
json.dump({"type":"Feature","properties":{},"geometry":g.__geo_interface__}, open('data/reze_l93.geojson','w'))
