"""Stage 1: split the original map into land cover, contours, water and other ink."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ni
from scipy.signal import fftconvolve
SRC, OUT = sys.argv[1], sys.argv[2]
Y0,Y1,X0,X1 = 321,3938,172,3330            # inside of the black neat line
a=np.asarray(Image.open(SRC).convert('RGB'))[Y0:Y1,X0:X1].astype(np.float32)
paper=np.array([254,253,248],np.float32)
x=np.log(np.maximum(a,1)/paper)
v=x[...,0]-x[...,1]
w=np.array([-.01752,.03031,-.00359]);w/=np.linalg.norm(w)
sb=-(x@w).astype(np.float32)/.052           # brown ink, 1 = a contour line
W=np.array([254,253,248.]);YE=np.array([237,235,186.]);G=np.array([193,199,129.]);WA=np.array([212,229,219.])
# land weights (white,yellow,green) from the R and B channels
M=np.array([[W[0],YE[0],G[0]],[W[2],YE[2],G[2]],[1,1,1]]);Mi=np.linalg.inv(M)
lw=np.stack([Mi[i,0]*a[...,0]+Mi[i,1]*a[...,2]+Mi[i,2] for i in range(3)],-1).astype(np.float32)
wgm=ni.median_filter(np.clip(lw[...,2],0,1),7)
st=((.004-.038*wgm)-v)/.10                  # teal ink, 1 = an index contour
# water: flat pale blue fill
wd=np.abs(a-WA).max(-1)
water=ni.binary_opening(wd<9,iterations=2)
lab,n=ni.label(water);sz=np.bincount(lab.ravel());sz[0]=0
water=(sz>150)[lab]
np.savez(OUT+'/sep.npz',sb=sb,st=st,lw=lw,water=water,v=v)
def ridge(s,su=3.0,sv=1.0,nth=24):
    r=12;yy,xx=np.mgrid[-r:r+1,-r:r+1].astype(np.float32)
    best=np.full(s.shape,-9,np.float32);th=np.zeros(s.shape,np.float32)
    for k in range(nth):
        t=np.pi*k/nth;u=xx*np.cos(t)+yy*np.sin(t);q=-xx*np.sin(t)+yy*np.cos(t)
        g=np.exp(-u*u/2/su**2)*(1-q*q/sv**2)*np.exp(-q*q/2/sv**2)
        g-=g.mean();
        prof=np.exp(-q*q/2/.8**2);g/=(g*prof).sum()
        R=fftconvolve(s,g[::-1,::-1],mode='same').astype(np.float32)
        m=R>best;best[m]=R[m];th[m]=t
    return best,th
for nme,s in (('b',np.clip(sb,-.5,1.6)),('t',np.clip(st,-.5,1.6))):
    R,th=ridge(s);np.savez(OUT+f'/ridge_{nme}.npz',R=R,th=th)
    print(nme,np.percentile(R,[50,80,90,95,99]))
def save(z,f): Image.fromarray(np.clip(z*255,0,255).astype(np.uint8)).save(OUT+'/'+f)
save(sb/1.5,'sb.png');save(st/1.5,'st.png');save(water*1.,'water.png');save(np.clip(lw,0,1),'lw.png')
save(np.load(OUT+'/ridge_b.npz')['R'],'rb.png');save(np.load(OUT+'/ridge_t.npz')['R'],'rt.png')
