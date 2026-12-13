# v5r12: the tier crops from thumbs.js scaled to 40 px, each next to a 3x view, on one sheet per stop (tiers40-<stop>.png)
import sys,glob,os
from PIL import Image
O=sys.argv[1]
for stop in ['mars','jupiter','saturn']:
    fs=sorted(glob.glob(O+'tier_'+stop+'_*.png'))
    if not fs: continue
    sheet=Image.new('RGB',(len(fs)*130+10,190),(10,12,20))
    for i,f in enumerate(fs):
        im=Image.open(f).convert('RGB');t=im.resize((40,40),Image.LANCZOS);t.save(f.replace('tier_','tier40_'))
        sheet.paste(t,(10+i*130,10));sheet.paste(t.resize((120,120),Image.NEAREST),(10+i*130,60))
    sheet.save(O+'tiers40-'+stop+'.png');print(stop,len(fs))
