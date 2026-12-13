"""v5r22 step 1: cut the cast from the dark navy background with rembg (isnet-general-use).
  python3 -I tools/art/gemini/rb.py isnet-general-use ama spark bo rook nyx quill gully   (writes $WK/cut_<model>_<id>.png)
"""
import os
SRC=os.environ.get('SRC',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','art-src','gemini'))
WK=os.environ.get('WK','/tmp/wk')
import sys
from rembg import remove, new_session
from PIL import Image
s=new_session(sys.argv[1])
for n in sys.argv[2:]:
  im=Image.open(f'{SRC}/{n}.png').convert('RGB')
  out=remove(im,session=s,post_process_mask=True)
  out.save(f'{WK}/cut_{sys.argv[1]}_{n}.png');print(n)
