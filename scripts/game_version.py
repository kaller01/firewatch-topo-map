"""Our topographic map with the in-game map's paper wear, stamp and handwriting on it.
args: SOURCE_JPG GAME_MAP_PNG OUR_PNG OUT_PNG"""
import sys,numpy as np
from PIL import Image
from scipy import ndimage as nd
src,game,ours=[np.asarray(Image.open(p).convert('RGB')).astype(np.float32) for p in sys.argv[1:4]]
def off(a,b):
    a=a[600:3600,600:3000].mean(2);b=b[600:3600,600:3000].mean(2);a=a-a.mean();b=b-b.mean()
    c=np.fft.irfft2(np.fft.rfft2(a)*np.conj(np.fft.rfft2(b)),a.shape); return np.unravel_index(c.argmax(),a.shape),a.shape
print('offset game vs source',off(game,src))
g,s=(nd.gaussian_filter(x,(.7,.7,0)) for x in(game,src))
R=(g+6)/(s+6)
small=R[::4,::4]; low=np.stack([nd.zoom(nd.median_filter(small[...,c],15),4,order=1) for c in range(3)],-1)
tint=np.median(low.reshape(-1,3),0); print('paper tint',tint)
# broad ageing: brightness mostly kept, colour cast mostly removed
lum=low.mean(2,keepdims=True)/tint.mean()
age=np.clip(lum,.5,1.08)**1.15*(tint/tint.max())**1.0*.97
# fine wear (creases, scuffs): brightness only, ignored beside inked lines where the two scans differ
fine=np.clip((R/low).mean(2),.6,1.5); e=nd.gaussian_gradient_magnitude(s.mean(2),1.2); fine=1+(fine-1)*np.clip(1-e/14,0,1)
out=ours*age*fine[...,None]
# margin stamp and handwriting: exist only in the game's map
y0,y1,x0,x1=3600,4070,3480,4000
k=np.clip(R[y0:y1,x0:x1]/low[y0:y1,x0:x1],0,1); out[y0:y1,x0:x1]=(ours*age)[y0:y1,x0:x1]*k
Image.fromarray(np.clip(out+.5,0,255).astype(np.uint8)).save(sys.argv[4])
