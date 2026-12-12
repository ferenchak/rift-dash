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
    lits=re.findall(r"'((?:[^'\\\n]|\\.){2,})'",s)
    items=[]
    for l in lits:
        for part in re.split(r'<[^>]+>',l):
            if ' ' in part.strip() or re.match(r'^[A-Z][a-z]+$',part.strip()): items.append(part)
    add(f+' strings',items)
import json
cj=json.load(open(R+'intro/captions.json'))
head='== Intro captions (launch cinematic) ==\n'+'\n'.join(c['en'] for c in cj['captions'])+'\n\n== Key lines changed in v5r7 ==\nHome: no line under the stop name (text-free home)\nHome side buttons: Tasks, Meteor shower, Shop, Deep route\nVictory card ribbon: Field cleared / under it: <stop> <n> (boss: <stop>, <boss name>)\nVictory vault line, every win: 4,000 of 4,000 kinds safe. / 3,680 of 4,000 kinds safe.\nVictory chest: Tap to open\nAuto-continue (screen reader): The next level starts in 5 seconds. Tap to stay. (touch) / Press any key to stay. (desktop)\nServe on touch: no text, a tap ripple on the ship and rising chevrons\nChoice chip for a later reward: scroll icon (tooltip and screen reader: Bo reads it later)\nWorkshop: <stat> and a stat bar with the next level lit (exact values in its label)\nLeaderboard: Practice rivals until the season opens; before your first run: ghost rank #<n>, One run puts you on the board, Play\nShop: Nebula paint with a paint-tin icon\nModes: Meteor shower (daily), Deep route (the endless creeping rows, was Survival), Depths (endless levels after the story, was the deep route)\n\n'
out.insert(0,head)
open('/tmp/r7/txt/copy.txt','w').write('RIFT BREAKER v5r7: UI COPY (static markup and every user-facing string literal; story lines are in story.txt)\n\n'+'\n'.join(out))
