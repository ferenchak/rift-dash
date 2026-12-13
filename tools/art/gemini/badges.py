"""v5r23: the three Gemini badge sheets (flat chroma green) into game icons. Found with key.py's key, split by connected
components (the N largest, left to right), cut on a clean circle inside the rim, crop each to a square and save WebP with alpha.
  powerups.png  -> public/art/cosmic/<id>.webp 192 (neutron spectro flare moonlets magneto beacon slag): the one power-up icon set
  workshop.png  -> public/art/icons/up-<id>.webp 256 (hull engine strike reactor magnet = Hull, Thrusters, Core, Power-ups, Salvage)
  home-side.png -> public/art/ui/side-<id>.webp 192 (tasks shop rows shower): the four home side medallions
  python3 -I tools/art/gemini/badges.py
"""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from key import key
from PIL import Image;import numpy as np
from scipy import ndimage as nd
SRC=os.environ.get('SRC',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','art-src','gemini'))
PUB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','public')
def badges(path,n):
  # the badges are round with a dark ink rim: the key finds each one (connected components, the N largest, left to right), then
  # the alpha is a clean anti-aliased circle just inside the rim's outer edge, and the colour is the untouched source (a despill
  # would grey the green rims of beacon and salvage)
  src=np.array(Image.open(path).convert('RGB'));rgba=key(path);a=rgba[:,:,3]>60
  lab,m=nd.label(a,structure=np.ones((3,3)));sl=nd.find_objects(lab);ar=nd.sum(a,lab,range(1,m+1))
  big=sorted(np.argsort(ar)[-n:],key=lambda i:sl[i][1].start);out=[];H,W=a.shape;yy,xx=np.mgrid[0:H,0:W]
  for bi in big:
    ys,xs=sl[bi];cy=(ys.start+ys.stop-1)/2;cx=(xs.start+xs.stop-1)/2
    r=min(ys.stop-ys.start,xs.stop-xs.start)/2-2.2
    al=np.clip(r-np.hypot(yy-cy,xx-cx)+.5,0,1)
    im=np.dstack([src,(al*255).astype(np.uint8)])
    s=r+3;box=(int(cx-s),int(cy-s),int(cx+s)+1,int(cy+s)+1)
    out.append(Image.fromarray(im,'RGBA').crop(box))
  return out
def save(im,f,sz,q=88):
  im.resize((sz,sz),Image.LANCZOS).save(f,'WEBP',quality=q,method=6,alpha_quality=92);print(f,os.path.getsize(f))
if __name__=='__main__':
  for im,k in zip(badges(f'{SRC}/powerups.png',7),['neutron','spectro','flare','moonlets','magneto','beacon','slag']):save(im,f'{PUB}/art/cosmic/{k}.webp',192)
  for im,k in zip(badges(f'{SRC}/workshop.png',5),['hull','engine','strike','reactor','magnet']):save(im,f'{PUB}/art/icons/up-{k}.webp',256)
  for im,k in zip(badges(f'{SRC}/home-side.png',4),['tasks','shop','rows','shower']):save(im,f'{PUB}/art/ui/side-{k}.webp',192)
