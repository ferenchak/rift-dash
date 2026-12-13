"""v5r26: the bottom nav badges (art-src/gemini/nav.png: five round gunmetal badges on flat green, left to right Workshop, Map,
Play, Station, Collection) -> public/art/ui/nav-<id>.webp 160 px. Found like badges.py (key.py's chroma key, the five largest
components left to right) and cut on a clean circle just inside the rim. Play's component carries its orange glow, so every
badge takes the same radius (the median of the four plain badges' boxes) round its own centre; the glow comes back in CSS.
  python3 -I tools/art/gemini/nav.py
"""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from key import key
from PIL import Image;import numpy as np
from scipy import ndimage as nd
SRC=os.environ.get('SRC',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','art-src','gemini'))
PUB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','public')
IDS=['workshop','map','play','station','collection']
src=np.array(Image.open(f'{SRC}/nav.png').convert('RGB'));rgba=key(f'{SRC}/nav.png');a=rgba[:,:,3]>200
lab,m=nd.label(a,structure=np.ones((3,3)));sl=nd.find_objects(lab);ar=nd.sum(a,lab,range(1,m+1))
big=sorted(np.argsort(ar)[-5:],key=lambda i:sl[i][1].start);H,W=a.shape;yy,xx=np.mgrid[0:H,0:W]
box=[(sl[i][0],sl[i][1]) for i in big]
rs=[min(ys.stop-ys.start,xs.stop-xs.start)/2 for ys,xs in box]
R=float(np.median([r for j,r in enumerate(rs) if j!=2]))-2.2
for (ys,xs),k in zip(box,IDS):
  # the centre from the solid core (alpha well inside), so the glow does not shift it
  cy=(ys.start+ys.stop-1)/2;cx=(xs.start+xs.stop-1)/2
  al=np.clip(R-np.hypot(yy-cy,xx-cx)+.5,0,1)
  im=Image.fromarray(np.dstack([src,(al*255).astype(np.uint8)]),'RGBA');s=R+3
  im=im.crop((int(cx-s),int(cy-s),int(cx+s)+1,int(cy+s)+1)).resize((160,160),Image.LANCZOS)
  f=f'{PUB}/art/ui/nav-{k}.webp';im.save(f,'WEBP',quality=88,method=6,alpha_quality=92);print(k,round(cx),round(cy),rs,f,os.path.getsize(f))
