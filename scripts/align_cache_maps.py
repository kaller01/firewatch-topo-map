"""Refine the position of the three redrawn cache maps on the full map, from the rough values in I.
args: SOURCE_JPG WORK   writes alignment.json beside this script (only needed if you change the maps)"""
import os,sys,json,numpy as np
from PIL import Image
from scipy import ndimage as nd, optimize as op
S=sys.argv[2]
def feat(a,s):
    g=nd.gaussian_filter(np.log(a+8),(s,s,0)); return g-nd.gaussian_filter(g,(s*20,s*20,0))
src=np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.float32)
F={'lakecreek':(85,158,1668,1972),'rubyriver':(85,158,1668,1972),'snobros':(118,339,1933,1921)}
I={'lakecreek':(.84,170,1359),'rubyriver':(.52,1430,2922),'snobros':(.64,2024,2675)}
out={}
for n,(s,x,y) in I.items():
    c=np.asarray(Image.open(f'{S}/game/map_cache_{n}.png').convert('RGB')).astype(np.float32)
    p=np.array([s,s,x,y],float)
    for sig,st in((6,6),(3,4)):
        W=feat(src,sig*s); C=feat(c,sig); x0,y0,x1,y1=F[n]
        yy,xx=np.mgrid[y0+12:y1-12:st,x0+12:x1-12:st].astype(float); t=C[y0+12:y1-12:st,x0+12:x1-12:st].reshape(-1,3); t=np.clip(t,-.3,.3); t=t-t.mean(0)
        def cost(q):
            q=p+q*np.array([.004,.004,5,5]); v=np.stack([nd.map_coordinates(W[...,k],[q[1]*yy+q[3],q[0]*xx+q[2]],order=1,mode='nearest').ravel() for k in range(3)],-1); v=v-v.mean(0)
            return -(v*t).sum()/np.sqrt((v*v).sum()*(t*t).sum())
        r=op.minimize(cost,np.zeros(4),method='Nelder-Mead',options=dict(maxiter=160,initial_simplex=np.vstack([np.zeros(4),np.eye(4)*1.2])))
        p=p+r.x*np.array([.004,.004,5,5]); print(n,sig,'corr %.3f'%-r.fun,p.round(4),flush=True)
    out[n]=dict(p=list(p),frame=F[n])
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'alignment.json'),'w'))
