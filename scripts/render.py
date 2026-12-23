"""Stage 2: compose the topographic map from the separated layers."""
import sys, numpy as np
from PIL import ImageCms
ICC=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
from PIL import Image
from scipy import ndimage as ni
from scipy.spatial import cKDTree
from PIL import ImageDraw
from concurrent.futures import ThreadPoolExecutor
pool=ThreadPoolExecutor(6)
SRC, T, OUT = sys.argv[1:4]
hx=lambda h: np.array([int(h[i:i+2],16) for i in (1,3,5)],np.float32)
# ---- palette -------------------------------------------------------------
MEADOW,FOREST,ROCK=hx('#F8EDC0'),hx('#CBDFB4'),hx('#F4F3EF')
WATER,SHORE=hx('#CDE6F1'),hx('#5E9DBD')
CONT,INDEX,WCONT=hx('#A5805F'),hx('#8A6244'),hx('#7FB3CC')
EDGE,TRAIL,PAPER=hx('#77736A'),hx('#8E3B1F'),hx('#FEFDFA')
CONT_W,INDEX_W,TRAIL_W=1.35,2.3,3.0
# --------------------------------------------------------------------------
Y0,Y1,X0,X1=321,3938,172,3330
full=np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
a=full[Y0:Y1,X0:X1];H,Wd=a.shape[:2]
z=np.load(T+'/sep.npz');sb,st,lw,water,v=[z[k] for k in('sb','st','lw','water','v')]
G=ni.gaussian_filter
WAO=np.array([212,229,219],np.float32)
R_,G_,B_=a[...,0],a[...,1],a[...,2]
# water fill, also where a contour crosses it
wlike=(B_>165)&(G_-B_<30)&(G_>197)&(R_<G_+3)&(R_<226)&(B_<234)
flat=ni.binary_opening(np.abs(a-WAO).max(-1)<9,np.ones((3,3)))   # genuine water fill
water=ni.binary_opening(wlike,np.ones((3,3)))
lab,n=ni.label(water);sz=np.bincount(lab.ravel());sz[0]=0;fl=np.bincount(lab.ravel(),weights=flat.ravel());water=((sz>=30)&(fl>=3))[lab]
def mix(b,c,al): return b+(c-b)*al[...,None]
signs=np.zeros((H,Wd),bool)
for x0,y0,x1,y1 in((2342,382,2685,480),(2842,3050,3293,3148)): signs[y0-Y0:y1-Y0,x0-X0:x1-X0]=1

# contour ridges -> sub-pixel centre lines
def points(name,lo,hi,minlen):
    d=np.load(T+f'/ridge_{name}.npz');R,th=d['R'],d['th']
    nx,ny=-np.sin(th),np.cos(th);yy,xx=np.mgrid[:H,:Wd].astype(np.float32)
    s=lambda k: ni.map_coordinates(R,[yy+k*ny,xx+k*nx],order=1,mode='nearest')
    p,m=s(1),s(-1);den=m-2*R+p;off=np.where(den<0,.5*(m-p)/np.minimum(den,-1e-6),9)
    k=(R>lo)&(np.abs(off)<=.75)&(R>=p*.999)&(R>=m*.999)
    lab,n=ni.label(k,np.ones((3,3)));idx=np.arange(n+1)
    sz=np.bincount(lab.ravel(),minlength=n+1);mx=ni.maximum(R,lab,idx)
    good=(sz>=minlen)&(mx>hi);good[0]=0;k=good[lab]
    y,x=np.nonzero(k);o=off[k]
    return np.c_[x+o*nx[k],y+o*ny[k]],th[k],R[k],k
def draw(P,th,width):
    """anti-aliased line of constant width through the centre points"""
    out=np.zeros((H,Wd),np.float32)
    if not len(P): return out
    seed=np.zeros((H,Wd),bool);i=np.clip(P.round().astype(int),0,[Wd-1,H-1]);seed[i[:,1],i[:,0]]=1
    y,x=np.nonzero(ni.binary_dilation(seed,iterations=4))
    q=np.c_[x,y].astype(np.float32);dist,j=cKDTree(P).query(q,k=3,workers=-1)
    dx=q[:,None]-P[j];t=th[j]
    along=np.abs(dx[...,0]*np.cos(t)+dx[...,1]*np.sin(t));ac=np.abs(-dx[...,0]*np.sin(t)+dx[...,1]*np.cos(t))
    dd=np.where(along<1.1,ac,np.hypot(ac,along-.6)).min(1)
    out[y,x]=np.clip(width/2+.5-dd,0,1);return out

def fill(c,ok,sg):
    r=c.copy();need=~ok
    for s in sg:
        d=G(ok.astype(np.float32),s);n=G(c*ok,s);m=need&(d>.02);r[m]=n[m]/d[m];need&=~m
    r[need]=c[need];return r
near_w=ni.binary_dilation(water,iterations=9)
OW=np.array([[254,253,248],[237,235,186],[193,199,129]],np.float32)
def landfill(bad,c):
    return np.stack(list(pool.map(lambda i:fill(c[...,i],~bad,(1.2,2.5,6,14)),range(3))),-1)
# ---- non-contour ink: labels, symbols, phone line, marsh, falls, cave -------
minc=a.min(-1)
lb=np.log(np.maximum(a[...,2],1)/248)
core=(v>.17)|(st>2.2)|(lb<-1.15)|(a.max(-1)<150)
core&=~signs
w0=np.clip(lw,0,1);w0/=w0.sum(-1,keepdims=True)
kl=np.load(T+'/ridge_t.npz')['R']>.4
b0=landfill(ni.binary_dilation(core,iterations=2)|ni.binary_dilation(water,iterations=8)|kl,w0)@OW
rat=a/np.maximum(b0,1)
lbl=ni.binary_dilation(ni.binary_opening((v>.17)|(lb<-1.3),iterations=1),iterations=2)
bankc=near_w&~water&~lbl&(G_-R_<44)&(G_-R_>10)&(R_<188)&(R_>85)&(B_>70)
core=(core|((rat[...,0]<.68)&~water&~near_w&~signs))&~bankc
lab,n=ni.label(core,np.ones((3,3)));sz=np.bincount(lab.ravel());sz[0]=0;core=(sz>=4)[lab]
# lettering in the same brown as the trails, traced by hand (full-map pixels)
pm=Image.new('1',(4096,4096));pd=ImageDraw.Draw(pm)
def poly(ox,oy,pts): pd.polygon([(ox+x/2.5,oy+y/2.5) for x,y in pts],fill=1)
poly(2420,1820,[(55,335),(470,45),(500,72),(500,88),(400,146),(310,209),(200,286),(80,374)])
poly(1610,2760,[(62,178),(368,78),(380,118),(194,178),(74,214)])
poly(2890,2860,[(76,102),(585,54),(592,97),(450,110),(300,126),(84,144)])
poly(2320,2270,[(88,52),(424,52),(424,116),(88,116)])
tun=[(14,79),(74,48),(84,129),(154,159),(240,145),(286,209),(154,229),(74,276),(14,270)]
poly(2320,2270,tun);pd.rectangle((2292,2350,2350,2384),fill=1);pd.rectangle((2531,2406,2549,2421),fill=1)
bm=Image.new('1',(4096,4096));ImageDraw.Draw(bm).polygon([(2120+(x-842)/2.2,300+(y-666)/2.2) for x,y in((1183,700),(1220,700),(1178,1022),(1138,1022),(1141,981),(1149,979))],fill=1)
bridge=np.asarray(bm)[Y0:Y1,X0:X1]                    # supply bridge
polys=np.asarray(pm)[Y0:Y1,X0:X1]
br=np.zeros((H,Wd),bool);br[2400-Y0:2427-Y0,2525-X0:2555-X0]=1
core|=(polys&(sb>1.0))|(bridge&(v>.12))
# narrow creek arm too thin for the water test, traced by hand
cm=Image.new('1',(4096,4096));ImageDraw.Draw(cm).line([(3000+x/3,3150+y/3) for x,y in((650,508),(605,542),(537,580),(500,640),(466,690),(428,745))],fill=1,width=7,joint='curve')
arm=np.asarray(cm)[Y0:Y1,X0:X1];core&=~ni.binary_dilation(arm,iterations=6)
import os
cache=T+'/points.npz'
if not os.path.exists(cache):
    q1,q2=pool.map(lambda q:points(*q),(('b',.24,.42,14),('t',.38,.6,14)))
    np.savez(cache,*q1,*q2)
_z=np.load(cache);Pb,tb,Rb,kb,Pt,tt,Rt,kt=[_z[f'arr_{i}'] for i in range(8)]
np.savez(T+'/pts.npz',Rb=Rb,Pb=Pb)
# trails are the same kind of line but much stronger than any contour
Rbm=np.load(T+'/ridge_b.npz')['R'];
tr=kb&(Rbm>.95);lab,n=ni.label(ni.binary_dilation(kb&(Rbm>.8),iterations=2));
hit=ni.sum(tr,lab,np.arange(n+1))>=18;hit[0]=0;istrail=hit[lab]&kb&~signs&~bridge&(~polys|br)&(Rbm>.8)
thick=ni.binary_opening(core,iterations=2)          # letters, dots, cave = solid blobs
trail_zone=ni.binary_dilation(istrail,iterations=3)
Image.fromarray((np.stack([istrail,core,kt|kb],-1)*255).astype(np.uint8)).save(T+'/dbg.png')
ink=core&~(trail_zone&~ni.binary_dilation(thick,iterations=3)&(v>0)&~polys&~bridge)
ink_d=ni.binary_dilation(ink,iterations=2)

# ---- water -----------------------------------------------------------------
halo=ni.binary_dilation(ink&thick,iterations=2)
W_=water|(near_w&wlike&~ink&~halo)
bank=near_w&~W_&~ink&~halo&(bankc|((st>.55)&(G_<206)))
L_=~W_&~bank&~ink_d&((G_-B_>38)|(R_>240)|~near_w)
idx=ni.distance_transform_edt(~(W_|bank|L_),return_distances=False,return_indices=True)
wat=W_[idx[0],idx[1]]
wat=ni.median_filter(wat.astype(np.uint8),3)>0
yy_,xx_=np.mgrid[:H,:Wd];wat[2010-Y0:2020-Y0,2770-X0:2784-X0]=0       # tuft touching a marsh pond
pond=(((xx_+X0-2763.5)/8.2)**2+((yy_+Y0-2036.8)/6)**2)<1;wat|=pond     # smallest pond, hidden by its tuft
lab,n=ni.label(wat);sz=np.bincount(lab.ravel());sz[0]=0;fl=np.bincount(lab.ravel(),weights=flat.ravel());wat=((fl>=3)&(sz>40))[lab]|pond|arm
lab,n=ni.label(~wat);sz=np.bincount(lab.ravel());wat|=(sz<5)[lab]&~wat
wa=np.clip((G(wat.astype(np.float32),.9)-.5)*1.6+.5,0,1)
dout=ni.distance_transform_edt(~wat)
shore=np.clip(4.2-dout,0,1)*(1-wa)

# ---- land cover ------------------------------------------------------------
line=ni.binary_dilation(kb|kt,iterations=2)
grid=np.zeros((H,Wd),bool);gl=np.zeros((H,Wd),np.float32)
for k in range(10):
    for o,n_,ax in((305.5+349.5*k-X0,Wd,1),(551.5+349.5*k-Y0,H,0)):
        c=int(round(o+2))
        if c<n_-3:
            sl=[slice(None)]*2;sl[ax]=slice(c-3,c+3);grid[tuple(sl)]=1;sl[ax]=slice(c-1,c+1);gl[tuple(sl)]=1
bad=line|ink_d|(dout<6.5)|signs|grid
wts=np.clip(lw,0,1);wts/=wts.sum(-1,keepdims=True)
shade=np.clip((np.log(a[...,1]/199))/.05,-1.3,1.3)*(wts[...,2]>.9)
wts=landfill(bad,wts);wts/=np.maximum(wts.sum(-1,keepdims=True),1e-4)
shade=fill(shade,(~bad)&(wts[...,2]>.9),(2,6));shade=G(shade,1.2)
smooth=np.stack([G(wts[...,i],3) for i in range(3)],-1)
g=G(wts[...,2],1.9);rock=g>.5
lab,n=ni.label(rock);sz=np.bincount(lab.ravel());sz[0]=0;rock=(sz>=14)[lab]
lab,n=ni.label(~rock);sz=np.bincount(lab.ravel());rock|=(sz<30)[lab]&~rock
# calm the halftone inside each side separately, so the rock edge stays crisp
rf=rock.astype(np.float32);rs=np.clip((G(rf,.8)-.5)*1.5+.5,0,1)[...,None]
def side(m):
    d=np.maximum(G(m,3),1e-3);sm=np.stack([G(wts[...,i]*m,3)/d for i in range(3)],-1)
    return sm
A,B=side(rf),side(1-rf)
A[...,2]=np.maximum(A[...,2],.9);A/=A.sum(-1,keepdims=True)
B[...,2]*=.25;B/=np.maximum(B.sum(-1,keepdims=True),1e-3)
inr=(ni.distance_transform_edt(rock)>3)|(ni.distance_transform_edt(~rock)>3)
kp=G(inr.astype(np.float32),1)[...,None]*.38
A=A+(wts-A)*kp;B=B+(wts-B)*kp
soft=A*rs+B*(1-rs)
old_soft=.5*wts+.5*smooth                                # keep the halftone, calmer
sharp=np.abs(wts-smooth).max(-1)
land=soft@np.stack([MEADOW,FOREST,ROCK])
hard=ni.median_filter(wts[...,2],3)
land+=(shade*np.clip(wts[...,2],0,1)*4.5)[...,None]
# bold edge around impassable ground; the smoothing ignores halftone dots
sd=G(rock.astype(np.float32),1.1);gy,gx=np.gradient(sd);gm=np.hypot(gx,gy)
near=ni.binary_dilation(rock)&ni.binary_dilation(~rock)
de=np.abs(sd-.5)/np.maximum(gm,.05)
edge=np.clip(1.15+.5-de,0,1)*(1-np.clip(5-dout,0,1))
edge*=ni.binary_dilation(near,iterations=2)

out=mix(land,hx('#7F95A0'),gl*.22);out=mix(out,EDGE,edge*.8)
out=mix(out,WATER,wa);
def lines(sel_b,sel_t):
    cb=draw(Pb[sel_b],tb[sel_b],CONT_W);ct=draw(Pt[sel_t],tt[sel_t],INDEX_W);return cb,ct
yb,xb=np.nonzero(kb);yt,xt=np.nonzero(kt)
okb=~istrail[yb,xb]&~ink_d[yb,xb]&~signs[yb,xb]&~trail_zone[yb,xb];okt=~ink_d[yt,xt]&~signs[yt,xt]
bank=(dout>0)&(dout<5)
if True:
    far=ni.distance_transform_edt(~ink)
    okb&=far[yb,xb]>4.2;okt&=far[yt,xt]>4.2
sg3=ni.binary_dilation(signs,iterations=4)|ni.binary_dilation(bridge,iterations=1);okb&=~sg3[yb,xb];okt&=~sg3[yt,xt]
okb&=~bank[yb,xb];okt&=~bank[yt,xt]
def prune(ok,y,x,m):                                  # drop crumbs left by the masks
    g_=np.zeros((H,Wd),bool);g_[y[ok],x[ok]]=1;l,n=ni.label(ni.binary_dilation(g_),np.ones((3,3)))
    c=np.bincount(l[y[ok],x[ok]],minlength=n+1);return ok&(c[l[y,x]]>=m)&g_[y,x]
cyan=ink&(B_-R_>-5)&(G_-R_>35)
zone=ni.uniform_filter(cyan.astype(np.float32),41)>.035
def crumbs(ok,y,x,m):
    g_=np.zeros((H,Wd),bool);g_[y[ok],x[ok]]=1;l,n=ni.label(ni.binary_dilation(g_),np.ones((3,3)))
    li=l[y[ok],x[ok]];c=np.bincount(li,minlength=n+1);i_=np.bincount(li,weights=zone[y[ok],x[ok]],minlength=n+1)
    return ok&~((c<m)&(i_>.6*c))[l[y,x]]
for x0,y0,x1,y1 in((2908,1990,2940,2006),(706,2302,724,2320)):   # stray marks beside symbols
    for ok,y_,x_ in((okb,yb,xb),(okt,yt,xt)): ok&=~((x_>x0-X0)&(x_<x1-X0)&(y_>y0-Y0)&(y_<y1-Y0))
okb=prune(okb,yb,xb,14);okt=prune(okt,yt,xt,22);okb=crumbs(okb,yb,xb,24);okt=crumbs(okt,yt,xt,60)
cb,ct=lines(okb,okt)
for c,col,al in((cb,CONT,.85),(ct,INDEX,.95)):
    out=mix(out,col,c*al*(1-wa));out=mix(out,WCONT,c*.55*wa)
out=mix(out,SHORE,shore)
s=istrail[yb,xb]&(~ink_d|polys)[yb,xb];trl=draw(Pb[s],tb[s],TRAIL_W);out=mix(out,TRAIL,trl)

# ---- labels and symbols: original pixels, moved onto the new background -----
ow=np.stack([W for W in ([254,253,248],[237,235,186],[193,199,129])]).astype(np.float32)
obase=wts@ow;obase=mix(obase,np.array([212,229,219],np.float32),wa)
ratio=np.clip(a/np.maximum(obase,1),0,1)**np.where(polys,1.6,1.)[...,None]
al=np.clip(G(ink.astype(np.float32),.8)*2.2,0,1)*ni.binary_dilation(ink,iterations=2)
# place-name orange and cache green are opaque inks: keep one even colour on any background
lab,n=ni.label(ink,np.ones((3,3)));ix=np.arange(1,n+1)
mv,ml,sz=ni.median(v,lab,ix),ni.median(lb,lab,ix),ni.sum(ink,lab,ix)
opaque=np.zeros((H,Wd),bool)
for col,sel in(((203,80,0),(mv>.45)&(sz>25)),((104,150,30),(ml<-1.3)&(mv<0)&(mv>-.6)&(sz>25))):
    k=np.r_[False,sel][lab]&((v>.3) if col[0]>150 else (lb<-.95));z_=ni.binary_dilation(k,iterations=2)&~(ink&~k);O=np.array(col,np.float32)
    t_=((obase-a)*(obase-O)).sum(-1)/np.maximum(((obase-O)**2).sum(-1),1)
    t_=np.clip((t_-.12)/.78,0,1)*z_;out=mix(out,O,t_);opaque|=z_
out=out*(1+(ratio-1)*(al*~opaque)[...,None])
m=signs;out[m]=a[m]
res=np.minimum(full,255)*(PAPER/255)
# collar: recolour the land-cover keys to match
def swatch(x0,y0,x1,y1,new):
    c=full[y0:y1,x0:x1];old=np.median(c.reshape(-1,3),0)
    res[y0:y1,x0:x1]=np.clip(c/old,0,1)*new
swatch(3446,2723,3488,2752,MEADOW);swatch(3446,2773,3488,2801,FOREST);swatch(3446,2823,3488,2851,ROCK)
for y0,y1 in((2723,2752),(2773,2801),(2823,2851)): swatch(3746,y0,3788,y1,WATER)
swatch(3525,1982,3609,2093,FOREST)
c=full[2905:2933,3438:3495];al=np.clip((255-c[...,2])/110,0,1)[...,None];res[2905:2933,3438:3495]=PAPER+(TRAIL-PAPER)*al
yy,xx=np.mgrid[340:950,3410:4030];c=full[340:950,3410:4030];rr=np.hypot(xx-3718,yy-643)
ringc=np.median(c[(rr>240)&(c[...,0]-c[...,2]>40)&(c[...,0]-c[...,1]<12)],0)
al=np.clip((c[...,0]-c[...,2])/(ringc[0]-ringc[2]),0,1)*((c[...,0]-c[...,1])<14)*(rr>240)
res[340:950,3410:4030]+=al[...,None]*(FOREST-ringc)
res[Y0:Y1,X0:X1]=out
Image.fromarray(np.clip(res+.5,0,255).astype(np.uint8)).save(OUT,dpi=(300,300),icc_profile=ICC)
np.savez(T+'/check.npz',cb=cb,ct=ct,trl=trl,wat=wat,rock=rock,ink=ink_d)
# layers reused by cache_maps.py
np.savez(T+'/layers.npz',soft=soft.astype(np.float32),wts=wts.astype(np.float32),rock=rock,wat=wat,Pb=Pb[okb],tb=tb[okb],Pt=Pt[okt],tt=tt[okt])
