"""Percorso ad anello in Val d'Orcia (Toscana) per FitClaude.
Uso: python3 route.py [workdir]   -> scarica DEM Copernicus GLO-30, salva z.npy, tr.pkl, routeXY.npy, route_toscana.json
"""
import os, sys, urllib.request, pickle
import numpy as np, json
import rasterio
from rasterio.merge import merge
from skimage.graph import route_through_array
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.interpolate import splprep, splev, RegularGridInterpolator
W = sys.argv[1] if len(sys.argv) > 1 else 'work'
os.makedirs(W, exist_ok=True)
tiles = []
for t in ('N43_00_E011_00', 'N42_00_E011_00'):
    p = f'{W}/cop_{t}.tif'
    if not os.path.exists(p):
        urllib.request.urlretrieve(f'https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{t}_DEM/Copernicus_DSM_COG_10_{t}_DEM.tif', p)
    tiles.append(rasterio.open(p))
arr, tr = merge(tiles, bounds=(11.42, 42.93, 11.78, 43.16))
z = arr[0].astype(float)
np.save(f'{W}/z.npy', z); pickle.dump(tr, open(f'{W}/tr.pkl', 'wb'))

lat0=43.05; px=tr.a*111320*np.cos(np.radians(lat0)); py=-tr.e*110950
zs=gaussian_filter(z,1.5)
gy,gx=np.gradient(zs,py,px); s=np.hypot(gx,gy)
rng=np.random.default_rng(7); nz=gaussian_filter(rng.random(z.shape),12); nz=(nz-nz.min())/(nz.max()-nz.min())
curv=gaussian_filter(zs,3)-gaussian_filter(zs,12)   # <0 fondovalle, >0 crinale
cost=1+400*s**2+1.5*nz+np.clip(-curv,0,None)*0.25
# v2: percorso panoramico che passa vicino ai borghi (Vitaleta, sotto Pienza, Monticchiello, Orcia, dentro Bagno Vignoni)
wps=[(11.612,43.060),(11.628,43.0635),(11.655,43.072),(11.679,43.0725),(11.716,43.064),(11.712,43.040),(11.690,43.020),(11.655,43.018),(11.636,43.007),(11.6186,43.0283),(11.606,43.045),(11.612,43.060)]
def rc(lo,la):
    c,r=~tr*(lo,la); return int(r),int(c)
path=[]
for a,b in zip(wps[:-1],wps[1:]):
    p,_=route_through_array(cost,rc(*a),rc(*b),fully_connected=True,geometric=True)
    path+=p if not path else p[1:]
    for (r,c) in p[5:-5]: cost[max(r-12,0):r+13,max(c-12,0):c+13]+=50
P=np.array(path,float)
x=P[:,1]*px; y=-P[:,0]*py
tck,u=splprep([x,y],s=len(x)*900,per=1)
L=np.sum(np.hypot(*np.diff(np.array(splev(np.linspace(0,1,20000),tck)),axis=1)))
n=int(L/5); uu=np.linspace(0,1,n,endpoint=False)
X,Y=splev(uu,tck)
interp=RegularGridInterpolator((np.arange(z.shape[0])*py,np.arange(z.shape[1])*px),zs)
Zg=interp(np.c_[-Y,X])
Zr=gaussian_filter1d(Zg,40,mode='wrap')  # 200 m smoothing
# niente trincee/rilevati profondi: la strada segue le colline, scostamento max ~3 m dal terreno
for _ in range(4):
    Zr=Zg+np.clip(Zr-Zg,-3.0,3.0)
    Zr=gaussian_filter1d(Zr,6,mode='wrap')   # 30 m
gr=np.diff(np.r_[Zr,Zr[0]])/5
print('length km',n*5/1000,'grade max %',np.abs(gr).max()*100,'p95',np.percentile(np.abs(gr),95)*100,'cut/fill max',np.abs(Zr-Zg).max())
json.dump({'step_m':5,'origin_lonlat':[tr.c,tr.f],'px':px,'py':py,'x':X.round(2).tolist(),'y':Y.round(2).tolist(),'z_road':Zr.round(2).tolist(),'z_ground':Zg.round(2).tolist()},open(f'{W}/route_toscana.json','w'))
np.save(f'{W}/routeXY.npy',np.c_[X,Y,Zr])
