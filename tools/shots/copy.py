import re,html
out=[]
def add(sec,items):
    seen=set();res=[]
    for t in items:
        t=html.unescape(t).strip()
        if len(t)<2 or t in seen: continue
        if not re.search('[A-Za-z]{2}',t): continue
        if re.search(r'[{};=<>]|\b(px|rgba?|var\(|webp|\.js|#[0-9a-f]{3})|^[a-z\-]+$|^[a-z]+[A-Z]\w*$',t): continue
        seen.add(t);res.append(t)
    out.append('== '+sec+' ==');out.extend(res);out.append('')
R='/home/user/rift-dash/public/'
src=open(R+'index.html').read()
body=src[src.find('<body'):src.find('<script',src.find('<body'))]
add('index.html static markup',re.findall(r'>([^<>]+)<',body)+re.findall(r'aria-label="([^"]+)"',body))
# v5r15: store build only: web3.js is never requested without ?web3, so its strings are not part of this dump
for f in ['index.html','liveops.js','base.js','voyage.js']:
    s=open(R+f).read()
    if f=='index.html': s=s[s.find('<script'):]
    web=[l for l in s.split('\n') if '/*web-only*/' in l]
    s='\n'.join(l for l in s.split('\n') if '/*web-only*/' not in l)
    if web: add(f+' web build only (no RB_IAP bridge; never shown in the store build)',[p for l in web for p in re.findall(r"'((?:[^'\\\n]|\\.){2,})'",l)])
    lits=re.findall(r"'((?:[^'\\\n]|\\.){2,})'",s)
    items=[]
    for l in lits:
        for part in re.split(r'<[^>]+>',l):
            if ' ' in part.strip() or re.match(r'^[A-Z][a-z]+$',part.strip()): items.append(part)
    add(f+' strings',items)
import json
cj=json.load(open(R+'intro/captions.json'))
head='== Intro captions (launch cinematic) ==\n'+'\n'.join(c['en'] for c in cj['captions'])+'\n\n== Key lines changed in v5r15 ==\nThe ring: The ring at Proxima c (stage name); Fly to the ring (button); The ring at Proxima c folds the distance. Build the long-range ship in the station hangar to fly through it.\nWorkshop: Lv 5 → 6 on its own row, the gain under it\nMore: the gear sheet (Sound, Reduced effects, Steering speed, Skiff follows your finger, Auto-continue, Watch the launch, Reset controls)'
out.insert(0,head)
import os
open(os.environ.get('TXT','/tmp/r9/txt/')+'copy.txt','w').write('RIFT BREAKER v5r28: UI COPY, STORE BUILD (static markup and every user-facing string literal the store build can show; web3.js is left out because the store build never loads it; story lines are in story.txt)\n\n'+'\n'.join(out))
