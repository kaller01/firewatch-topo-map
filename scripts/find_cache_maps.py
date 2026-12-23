"""Rough search for where each cache map sits on the full map.
args: SOURCE_JPG WORK   prints scale and offset; align_cache_maps.py refines them"""
import sys,numpy as np
from PIL import Image
from scipy import ndimage as nd
S=sys.argv[2]
src=np.asarray(Image.open(sys.argv[1]).convert('RGB').resize((1024,1024),Image.BOX)).astype(float)
def feat(a):
    # local-normalised "warm minus green-ness" + brightness: robust to paper tint
    g=nd.gaussian_filter(np.log(a+8),(1.2,1.2,0)); f=g-nd.gaussian_filter(g,(40,40,0)); return f/ (f.std((0,1))+1e-6)
W=feat(src)
def corr(t):
    F=np.zeros((1024,1024));E=np.zeros((1024,1024))
    for c in range(3):
        k=t[...,c]-t[...,c].mean(); p=np.zeros((1024,1024)); p[:k.shape[0],:k.shape[1]]=k
        o=np.zeros_like(p); o[:k.shape[0],:k.shape[1]]=1
        w=np.fft.rfft2(W[...,c]); n=k.size
        F+=np.fft.irfft2(w*np.conj(np.fft.rfft2(p)),(1024,1024))
        O=np.conj(np.fft.rfft2(o)); m=np.fft.irfft2(w*O,(1024,1024)); q=np.fft.irfft2(np.fft.rfft2(W[...,c]**2)*O,(1024,1024))
        E+=(q-m*m/n)*(k**2).sum()/3
    r=F/np.sqrt(np.maximum(E*3,1e-3)); h,w=t.shape[:2]; r[1024-h:]=0; r[:,1024-w:]=0; return r
for n in 'lakecreek rubyriver snobros'.split():
    im=Image.open(f'{S}/game/map_cache_{n}.png').crop((150,220,1600,1900)); best=(-1,)
    for s in np.arange(.08,.36,.01):     # world-1024 px per cache px
        t=feat(np.asarray(im.resize((round(1450*s),round(1680*s)),Image.BOX)).astype(float)); r=corr(t); i=r.argmax()
        if r.flat[i]>best[0]: best=(r.flat[i],s,*np.unravel_index(i,r.shape))
    c,s,y,x=best; print(n,'corr %.2f  cachepx->fullpx scale %.3f  frame origin full x %.0f y %.0f'%(c,s*4,(x-150*s)*4,(y-220*s)*4),flush=True)
