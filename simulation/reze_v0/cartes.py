"""Cartes 2D : relief ombré + crue + pluie."""
import json, sys
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
X0,Y0,X1,Y1 = json.load(open("data/meta.json"))["bbox_l93"]
ext=[X0,X1,Y0,Y1]
m=np.load("data/mnt_2m.npy")[::2,::2]
lim=json.load(open("data/reze_l93.geojson"))["geometry"]["coordinates"][0]
lx,ly=zip(*lim)
ls=LightSource(315,45); hs=ls.hillshade(m,vert_exag=4,dx=4,dy=4)
def base(ax,title):
    ax.imshow(hs,cmap="gray",extent=ext,vmin=0,vmax=1)
    ax.plot(lx,ly,color="#f59e0b",lw=1.5); ax.set_title(title,fontsize=11); ax.set_xticks([]); ax.set_yticks([])
# 1. topo
fig,ax=plt.subplots(figsize=(7,7)); base(ax,"MNT LiDAR HD (m NGF) – relief ombré")
im=ax.imshow(np.clip(m,-2,50),cmap="terrain",alpha=0.55,extent=ext,vmin=-5,vmax=50)
plt.colorbar(im,ax=ax,shrink=0.7,label="altitude (m NGF)"); fig.savefig("out/carte_mnt.png",dpi=130,bbox_inches="tight")
# 2. crues
fl=np.load("data/crue_bathtub_2m.npz")
fig,axs=plt.subplots(2,2,figsize=(11,11))
for ax,k in zip(axs.ravel(),["L40","L50","L60","L70"]):
    d=fl[k][::2,::2]; base(ax,f"Loire / Sèvre à {int(k[1:])/10:.0f} m NGF")
    im=ax.imshow(np.ma.masked_less_equal(d,0.02),cmap="Blues",vmin=0,vmax=5,extent=ext)
fig.colorbar(im,ax=axs,shrink=0.5,label="hauteur d'eau (m)"); fig.savefig("out/carte_crues.png",dpi=110,bbox_inches="tight")
# 3. pluie
if len(sys.argv)>1:
    p=np.load(sys.argv[1])
    fig,ax=plt.subplots(figsize=(7,7)); base(ax,"Pluie 50 mm/1 h – hauteur d'eau maximale")
    im=ax.imshow(np.ma.masked_less(p["hmax"],0.05),cmap="turbo",vmin=0.05,vmax=1.0,extent=ext)
    plt.colorbar(im,ax=ax,shrink=0.7,label="h max (m)"); fig.savefig("out/carte_pluie_hmax.png",dpi=130,bbox_inches="tight")
print("ok")
