"""v5r22 step 2: the cuts into public/art/<id>.webp framing: 768 px with alpha, top of the head at 9 %, face on the centre line;
the soft edge is eroded a pixel and its colour taken from the opaque figure (no navy fringe). Crop 780 px of the 1092 source.
  python3 -I tools/art/gemini/por.py 780 [ids...]   (writes $WK/out/<id>.png; save as WebP q80)
"""
import os
SRC=os.environ.get('SRC',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','art-src','gemini'))
WK=os.environ.get('WK','/tmp/wk')
from PIL import Image, ImageFilter;import numpy as np,sys
ids=sys.argv[2:] or ['ama','spark','bo','rook','nyx','quill','gully']   # v5r23: earth (Earth control) -> public/art/forge.webp
S=int(sys.argv[1]) if len(sys.argv)>1 else 780
for n in ids:
  src=np.array(Image.open(f'{SRC}/{n}.png').convert('RGB')).astype(float)
  cut=np.array(Image.open(f'{WK}/cut_isnet-general-use_{n}.png')).astype(float)
  a=cut[:,:,3]/255.
  bgm=a<0.02
  # local background estimate: blur background pixels
  B=np.zeros_like(src)
  for c in range(3):
    ch=Image.fromarray(np.where(bgm,src[:,:,c],0).astype(np.float32))
    m=Image.fromarray(bgm.astype(np.float32))
    num=np.array(ch.resize((64,64),Image.BOX)); den=np.array(m.resize((64,64),Image.BOX))
    med=np.median(src[bgm][:,c])
    v=np.where(den>0.05,num/np.maximum(den,1e-3),med)
    B[:,:,c]=np.array(Image.fromarray(v.astype(np.float32)).resize((1092,1092),Image.BILINEAR))
  # slightly tighten soft alpha, then decontaminate colour
  from scipy.ndimage import grey_erosion,gaussian_filter as gf
  a=gf(grey_erosion(a,size=(3,3)),0.8)
  a2=np.clip((a-0.08)/0.88,0,1)
  aa=np.maximum(a2,1e-3)[:,:,None]
  F=np.clip((src-(1-aa)*B)/aa,0,255)
  from scipy.ndimage import gaussian_filter
  op=(a2>0.92).astype(float)
  inner=np.dstack([gaussian_filter(src[:,:,c]*op,2.5) for c in range(3)])/np.maximum(gaussian_filter(op,2.5),1e-4)[:,:,None]
  t=np.clip((a2-0.5)/0.45,0,1)[:,:,None]
  F=np.where(gaussian_filter(op,2.5)[:,:,None]>1e-3,inner*(1-t)+np.minimum(F,np.maximum(src,inner))*t,F)
  F=np.where(a2[:,:,None]>0.95,src,F)
  rgba=np.dstack([F,a2*255]).astype(np.uint8)
  al=a2>0.5;H,W=al.shape;w=al.sum(1);top=int(np.argmax(w>0.08*W))
  rows=al[top:top+int(.25*H)];cx=int(np.where(rows)[1].mean())
  y0=int(top-0.09*S);x0=int(cx-S/2)
  y0=max(0,min(y0,H-S));x0=max(0,min(x0,W-S))
  im=Image.fromarray(rgba,'RGBA').crop((x0,y0,x0+S,y0+S)).resize((768,768),Image.LANCZOS)
  im.save(f'{WK}/out/{n}.png');print(n,top,cx,y0,x0)
