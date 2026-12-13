"""v5r22: the crates into public/art/chests: vic-<tier>[-open] 384 (closed width and bottom centre of the old files, open uses the same
transform so closed -> open lines up), chest-<tier> 256 (fit to the old box), shop-starter = legendary, shop-weekly = epic + rare,
cache-weekly = epic + common.
  python3 -I tools/art/gemini/crates.py
"""
import os
SRC=os.environ.get('SRC',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','art-src','gemini'))
WK=os.environ.get('WK','/tmp/wk')
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from key import key,split
from PIL import Image;import numpy as np
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','public','art','chests')+'/'
T=['common','rare','epic','legendary']
C={nm:dict(zip(T,split(key(f'{SRC}/crates-{nm}.png')))) for nm in ['closed','open']}
def bbox(f):
  a=np.array(Image.open(D+f).convert('RGBA'))[:,:,3]>40;ys,xs=np.where(a);return xs.min(),ys.min(),xs.max()+1,ys.max()+1
def save(im,f,q=86):im.save(D+f,'WEBP',quality=q,method=6,alpha_quality=90)
cur={f:bbox(f) for f in [f'vic-{t}.webp' for t in T]+[f'chest-{t}.webp' for t in T]+['shop-starter.webp']}
def place(canvas,im,off,s,anchor_sheet,anchor_out):
  # im located at sheet offset off; place such that sheet point anchor_sheet maps to anchor_out with scale s
  w,h=im.size;im2=im.resize((max(1,round(w*s)),max(1,round(h*s))),Image.LANCZOS)
  x=anchor_out[0]+(off[0]-anchor_sheet[0])*s;y=anchor_out[1]+(off[1]-anchor_sheet[1])*s
  canvas.alpha_composite(im2,(int(round(x)),int(round(y))))
for t in T:
  im,bb,off=C['closed'][t]
  # sheet bbox of closed incl. extras
  sx0,sy0=off;sx1,sy1=sx0+im.size[0],sy0+im.size[1]
  # vic: match width of current closed, align bottom and centre x
  x0,y0,x1,y1=cur[f'vic-{t}.webp']
  s=(x1-x0)/(sx1-sx0)
  for nm in ['closed','open']:
    i2,_,o2=C[nm][t];cv=Image.new('RGBA',(384,384),(0,0,0,0))
    place(cv,i2,o2,s,((sx0+sx1)/2,sy1),((x0+x1)/2,y1));save(cv,f'vic-{t}{"-open" if nm=="open" else ""}.webp')
  if t=='legendary':
    cv=Image.new('RGBA',(384,384),(0,0,0,0));place(cv,im,off,s,((sx0+sx1)/2,sy1),((x0+x1)/2,y1));save(cv,'shop-starter.webp')
  # chest-<t> 256: fit into current bbox, centred
  x0,y0,x1,y1=cur[f'chest-{t}.webp'];s=min((x1-x0)/(sx1-sx0),(y1-y0)/(sy1-sy0))
  cv=Image.new('RGBA',(256,256),(0,0,0,0));place(cv,im,off,s,((sx0+sx1)/2,(sy0+sy1)/2),(128,128));save(cv,f'chest-{t}.webp',88)
def pair(big,small,f):
  cv=Image.new('RGBA',(430,360),(0,0,0,0))
  ib,_,ob=C['closed'][big];isn,_,osn=C['closed'][small]
  s=300/ib.size[0];place(cv,ib,(0,0),s,(0,ib.size[1]),(12,318))
  s2=165/isn.size[0];
  sh=isn.resize((165,round(isn.size[1]*s2)),Image.LANCZOS)
  # soft contact shadow under the small crate
  a=np.array(sh)[:,:,3].astype(float);from scipy.ndimage import gaussian_filter
  shadow=np.zeros((sh.size[1]+40,sh.size[0]+40,4),np.uint8);shadow[20:-20,20:-20,3]=(a*0.55).astype(np.uint8)
  shadow[:,:,3]=gaussian_filter(shadow[:,:,3].astype(float),8).astype(np.uint8)
  cv.alpha_composite(Image.fromarray(shadow,'RGBA'),(250-20-8,354-sh.size[1]-20+6))
  cv.alpha_composite(sh,(250,354-sh.size[1]))
  save(cv,f)
pair('epic','rare','shop-weekly.webp')
pair('epic','common','cache-weekly.webp')
