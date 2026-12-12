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
for f in ['index.html','liveops.js','base.js','voyage.js','web3.js']:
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
head='== Intro captions (launch cinematic) ==\n'+'\n'.join(c['en'] for c in cj['captions'])+'\n\n== Key lines changed in v5r11 ==\nHome side button: Rows (was Rising rows); the vault chip reads "4,000 seeds safe" to screen readers (icon + % on screen)\nVictory: the margin chip shows the steady state (12 mo); a red −1 or green +1 badge only when it moved since the last card\nTasks: Supply drop and the chests waiting are one row (N chests to open; Claim, then Open)\nRising rows hero: No energy needed.\nWorkshop: out of reach keeps the orange button; only the price turns red-orange\nShop: the Weekly cache has its own chest stack (blue) and card colour\nTwo players: One screen, two skiffs. Steer from your own side.\nLevel 1, first lost core: Tray 212 shifted. Hold the lane.\nChoice: Tray 212 went to Proxima c. (was: went to the moon)\nWeb build only (never in the store build, where the native wrapper sets RB_IAP): the lines marked web-only below\n\n'
out.insert(0,head)
import os
open(os.environ.get('TXT','/tmp/r9/txt/')+'copy.txt','w').write('RIFT BREAKER v5r11: UI COPY (static markup and every user-facing string literal; story lines are in story.txt)\n\n'+'\n'.join(out))
