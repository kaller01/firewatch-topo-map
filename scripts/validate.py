"""Compare the finished map with the original, layer by layer."""
import sys,numpy as np
from PIL import Image
from scipy import ndimage as ni
SRC,NEW,T=sys.argv[1:4];sl=np.s_[321:3938,172:3330]
a=np.asarray(Image.open(SRC).convert('RGB')).astype(int);im=Image.open(NEW);b=np.asarray(im.convert('RGB')).astype(int)
print('size',im.size,'dpi',im.info.get('dpi'),'icc','icc_profile' in im.info)
a=a[sl];b=b[sl];c=np.load(T+'/check.npz')
def near(x,cols,tol):
    d=np.stack([np.abs(x-np.array(k)).max(-1) for k in cols]);i=d.argmin(0);i[d.min(0)>tol]=-1;return i
A=near(a,[(254,253,248),(237,235,186),(193,199,129),(212,229,219)],14)
B=near(b,[(248,237,192),(203,223,180),(244,243,239),(205,230,241)],14)
sg=np.zeros(A.shape,bool);sg[61:159,2170:2513]=1;sg[2729:2827,2670:3121]=1;A[sg]=-1
core=np.zeros(A.shape,bool)
for k in range(4): core|=ni.binary_erosion(A==k,iterations=2)
for k,n in enumerate(('meadow','forest','impassable','water')):
    m=core&(A==k);q=B[m];print(n,'px',m.sum(),'same %.2f%%  under a drawn line/label/blend %.2f%%  other class %.3f%%'%(100*(q==k).mean(),100*(q<0).mean(),100*((q>=0)&(q!=k)).mean()))
P=np.load(T+'/points.npz')
for nm,k,sig,lo in(('contours','cb','b',.45),('index contours','ct','t',.7)):
    R=np.load(T+f'/ridge_{sig}.npz')['R'];pts=P['arr_3' if sig=='b' else 'arr_7']&(R>lo)&~ni.binary_dilation(c['ink'],iterations=4)&~sg
    drawn=ni.binary_dilation((c[k]>.3)|(c['trl']>.3),iterations=3)|(ni.distance_transform_edt(~c['wat'])<6)&~c['wat']
    print(nm,'source centre-line px',pts.sum(),'drawn: %.2f%%'%(100*drawn[pts].mean()))
l,n=ni.label(c['wat']);sz=np.bincount(l.ravel())[1:];co=ni.center_of_mass(c['wat'],l,range(1,n+1))
print('water bodies',[(int(x+172),int(y+321),int(z)) for (y,x),z in zip(co,sz)])
