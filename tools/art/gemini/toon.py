import numpy as np
from PIL import Image
from scipy import ndimage as nd
def box(x,r): return nd.uniform_filter(x,2*r+1,mode='reflect')
def guided(I,p,r,eps):
    mI=box(I,r);mp=box(p,r);cIp=box(I*p,r)-mI*mp;vI=box(I*I,r)-mI*mI;a=cIp/(vI+eps);b=mp-a*mI;return box(a,r)*I+box(b,r)
def toon(a,r=7,eps=.004,levels=7,soft=.35,mix=.8):
    """a: HxWx3 float 0-255 -> painted: edge-preserving flats, luminance in soft bands, chroma smoothed"""
    x=a/255.;L=x.mean(2)
    Ls=guided(L,L,r,eps)
    q=Ls*levels;f=q-np.floor(q);t=np.clip((f-.5)/soft+.5,0,1);t=t*t*(3-2*t);Lq=(np.floor(q)+t)/levels
    Lo=Ls*(1-mix)+Lq*mix
    ch=np.stack([guided(L,x[...,c],r,eps) for c in range(3)],-1);chL=ch.mean(2,keepdims=True)+1e-4
    out=ch/chL*Lo[...,None]
    return np.clip(out*255,0,255)
if __name__=='__main__':
    import sys
    for k in sys.argv[1:]:
        im=np.asarray(Image.open('/home/user/rift-dash/art-src/gemini/bg/%s.webp'%k).convert('RGB')).astype(np.float32)
        c=im[900:1500,100:700];t=toon(c)
        sh=np.concatenate([c,t],1);Image.fromarray(sh.astype(np.uint8)).save('/tmp/r25/sty_%s.png'%k)
