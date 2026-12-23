"""Minimal reader for the Unity 5.2 asset files Firewatch ships with: object table, textures, DXT and Crunch."""
import io, os, struct, sys, numpy as np
from PIL import Image

GUESSES = ('C:/Games/Firewatch', 'C:/Program Files (x86)/Steam/steamapps/common/Firewatch', 'C:/GOG Games/Firewatch')

def game_folder(given=None):
    """the folder holding firewatch_Data: --game, else FIREWATCH_DIR, else a few usual places"""
    for d in (given, os.environ.get('FIREWATCH_DIR')) if (given or os.environ.get('FIREWATCH_DIR')) else GUESSES:
        if d and os.path.isdir(os.path.join(d, 'firewatch_Data')): return d.replace('\\', '/').rstrip('/')
    sys.exit('Firewatch not found. Pass its folder with --game "C:/path/to/Firewatch"')

def objects(b):
    """(table position, path id, start, size, class) for every object"""
    ms, fs, ver, off = struct.unpack('>4I', b[:16])
    if ver != 15 or fs != len(b): sys.exit(f'This Firewatch version stores its files differently (format {ver}); only the Unity 5.2 release is supported.')
    p = b.index(b'\0', 20) + 1; plat, tt, n = struct.unpack('<iBi', b[p:p+9]); p += 9; assert not tt
    for _ in range(n):
        c, = struct.unpack('<i', b[p:p+4]); p += 4 + (32 if c < 0 else 16)
    n, = struct.unpack('<i', b[p:p+4]); p += 4
    for _ in range(n):
        p = (p + 3) & ~3
        pid, st, sz, tid, cid = struct.unpack('<qIIiH', b[p:p+22]); yield p, pid, off + st, sz, cid; p += 25

def find_texture(b, name):
    """(table position, start, size) of the texture called name"""
    k = struct.pack('<i', len(name)) + name.encode()
    r = [(p, o, s) for p, _, o, s, c in objects(b) if c == 28 and b[o:o+len(k)] == k]; assert len(r) == 1, name
    return r[0]

def undxt(raw, w):
    """largest level of a square DXT1 texture as an image"""
    H = struct.pack('<4s7I44x2I4s5I5I', b'DDS ', 124, 0x81007, w, w, w*w//2, 0, 0, 32, 4, b'DXT1', 0, 0, 0, 0, 0, 0x1000, 0, 0, 0, 0)
    return Image.open(io.BytesIO(H + raw[:w*w//2])).convert('RGB').transpose(Image.FLIP_TOP_BOTTOM)

def texture(b, name):
    _, o, s = find_texture(b, name); q = o + 4 + (len(name) + 3 & ~3)
    w, h, cs, fmt = struct.unpack('<4i', b[q:q+16]); assert w == h
    i = b.rfind(struct.pack('<i', cs), o, o + s - cs) + 4; raw = bytes(b[i:i+cs])
    if fmt == 28: raw = decode(raw)[0]                     # DXT1 packed with Crunch
    else: assert fmt == 10, fmt
    return undxt(raw, w)

# --- Crunch (.crn) DXT1 decoder ------------------------------------------------
class B:
    def __init__(s,b): s.b=b+b'\0'*8; s.p=0; s.v=0; s.n=0
    def fill(s): s.v=((s.v&((1<<s.n)-1))<<32)|int.from_bytes(s.b[s.p:s.p+4].ljust(4,b'\0'),'big'); s.p+=4; s.n+=32
    def bits(s,k):
        if s.n<k: s.fill()
        s.n-=k; return (s.v>>s.n)&((1<<k)-1)
    def sym(s,t):
        if s.n<16: s.fill()
        y,l=t[(s.v>>(s.n-16))&65535]; s.n-=l; return y
def table(sz):
    t=[(0,0)]*65536; c=0
    for l in range(1,17):
        for y,z in enumerate(sz):
            if z==l:
                k=1<<(16-l); t[c:c+k]=[(y,l)]*k; c+=k
    assert c in(65536,32768) or sum(1 for z in sz if z)<=1,c
    return t
MP=[17,18,19,20,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15,16]
def model(r):
    n=r.bits(14)
    if not n: return None
    k=r.bits(5); s=[0]*21
    for i in range(k): s[MP[i]]=r.bits(3)
    t=table(s); o=[]
    while len(o)<n:
        c=r.sym(t)
        if c<=16:o.append(c)
        elif c==17:o+=[0]*(r.bits(3)+3)
        elif c==18:o+=[0]*(r.bits(7)+11)
        elif c==19:o+=[o[-1]]*(r.bits(2)+3)
        else:o+=[o[-1]]*(r.bits(6)+7)
    assert len(o)==n; return table(o)
def u24(d,p): return int.from_bytes(d[p:p+3],'big')
def decode(d):
    w,h=struct.unpack('>HH',d[12:16]); lv,fc,fm=d[16:19]; assert d[:2]==b'Hx' and fm==0,(d[:2],fm)
    pal=lambda p:(u24(d,p),u24(d,p+3),struct.unpack('>H',d[p+6:p+8])[0])
    ce,cs=pal(33),pal(41); ts=struct.unpack('>H',d[65:67])[0]; to=u24(d,67)
    lo=list(struct.unpack('>%dI'%lv,d[70:70+4*lv]))+[len(d)]
    r=B(d[to:to+ts]); ch=model(r); ed=model(r); sd=model(r)
    r=B(d[ce[0]:ce[0]+ce[1]]); m0=model(r);m1=model(r); a=b=c=e=f=g=0; E=[]
    for _ in range(ce[2]):
        a=(a+r.sym(m0))&31;b=(b+r.sym(m1))&63;c=(c+r.sym(m0))&31;e=(e+r.sym(m0))&31;f=(f+r.sym(m1))&63;g=(g+r.sym(m0))&31
        E.append(c|b<<5|a<<11|g<<16|f<<21|e<<27)
    r=B(d[cs[0]:cs[0]+cs[1]]); m=model(r); cur=[0]*16; Q=[]; L=[0,2,3,1]
    for _ in range(cs[2]):
        for j in range(8):
            y=r.sym(m); cur[2*j]=(cur[2*j]+y%7-3)&3; cur[2*j+1]=(cur[2*j+1]+y//7-3)&3
        Q.append(sum(L[v]<<(2*i) for i,v in enumerate(cur)))
    r=B(d[lo[0]:lo[1]]); bw,bh=(w+3)//4,(h+3)//4; out=np.zeros((bh+1,bw+1,2),np.uint32)
    NT=[1,2,2,3,3,3,3,4]; TI=[(0,0,0,0),(0,0,1,1),(0,1,0,1),(0,0,1,2),(1,2,0,0),(0,1,0,2),(1,0,2,0),(0,1,2,3)]
    enc=1;pe=ps=0; cx,cy=(bw+1)//2,(bh+1)//2
    for y in range(cy):
        for x in (range(cx) if y%2==0 else range(cx-1,-1,-1)):
            if enc==1: enc=r.sym(ch)|512
            k=enc&7; enc>>=3; ep=[]
            for _ in range(NT[k]):
                pe+=r.sym(ed); pe-=ce[2]*(pe>=ce[2]); ep.append(E[pe])
            for i,t in enumerate(TI[k]):
                ps+=r.sym(sd); ps-=cs[2]*(ps>=cs[2]); out[2*y+i//2,2*x+i%2]=(ep[t],Q[ps])
    return out[:bh,:bw].astype('<u4').tobytes(),w,h,lv
