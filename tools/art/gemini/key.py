"""v5r22: chroma key for the Gemini crate sheets (flat green): alpha from green dominance on the region joined to the border,
unmix and despill near the edge, then split into the four crates (connected components; the crystal and sparkles join the nearest crate,
anything below the crates, such as a stray cursor, is dropped)."""
import os
SRC=os.environ.get('SRC',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','art-src','gemini'))
WK=os.environ.get('WK','/tmp/wk')
from PIL import Image;import numpy as np
from scipy import ndimage as nd
def key(path):
  I=np.array(Image.open(path).convert('RGB')).astype(float);r,g,b=I[:,:,0],I[:,:,1],I[:,:,2]
  d=g-np.maximum(r,b)
  bgish=d>70
  lab,_=nd.label(bgish);H,W=d.shape
  border=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))-{0}
  ext=np.isin(lab,list(border))
  near=nd.binary_dilation(ext,iterations=3)
  a=1-np.clip((d-35)/(150-35),0,1)
  a=np.where(near,a,1.0); a=np.where(ext&(d>150),0,a)
  K=np.array([18,240,14.])
  aa=np.maximum(a,1e-3)[:,:,None]
  C=np.clip((I-(1-aa)*K)/aa,0,255)
  C=np.where((a<0.999)[:,:,None],C,I)
  # despill near the exterior
  sp=nd.binary_dilation(ext,iterations=6)
  gC=C[:,:,1];mrb=np.maximum(C[:,:,0],C[:,:,2])
  C[:,:,1]=np.where(sp,np.minimum(gC,mrb+8),gC)
  return np.dstack([C,a*255]).astype(np.uint8)
def split(rgba):
  a=rgba[:,:,3]>60;lab,n=nd.label(a,structure=np.ones((3,3)))
  sl=nd.find_objects(lab);areas=nd.sum(a,lab,range(1,n+1))
  big=sorted(np.argsort(areas)[-4:],key=lambda i:sl[i][1].start)
  crates=[]
  for bi in big:
    ys,xs=sl[bi];crates.append([bi+1])
  out=[]
  for j,bi in enumerate(big):
    ys,xs=sl[bi];h=ys.stop-ys.start
    m=np.zeros(a.shape,bool)
    for i in range(n):
      if areas[i]<6:continue
      cy=(sl[i][0].start+sl[i][0].stop)/2;cx=(sl[i][1].start+sl[i][1].stop)/2
      if not(ys.start-0.45*h<cy<ys.stop and xs.start-10<cx<xs.stop+10):continue
      # nearest big by x
      k=min(range(4),key=lambda q:abs(cx-(sl[big[q]][1].start+sl[big[q]][1].stop)/2))
      if k==j:m|=lab==(i+1)
    m=nd.binary_dilation(m,iterations=4)
    im=rgba.copy();im[:,:,3]=np.where(m,im[:,:,3],0)
    ys2,xs2=np.where(im[:,:,3]>8)
    im=im[ys2.min():ys2.max()+1,xs2.min():xs2.max()+1]
    out.append((Image.fromarray(im,'RGBA'),(xs.start,ys.start,xs.stop,ys.stop),(xs2.min(),ys2.min())))
  return out
if __name__=='__main__':
  T=['common','rare','epic','legendary']
  for nm in ['closed','open']:
    for t,(im,bb,o) in zip(T,split(key(f'{SRC}/crates-{nm}.png'))):
      im.save(f'{WK}/cr_{nm}_{t}.png');print(nm,t,im.size,bb,o)
