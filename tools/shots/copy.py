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
head='== Intro captions (launch cinematic) ==\n'+'\n'.join(c['en'] for c in cj['captions'])+'\n\n== Key lines changed in v5r5 ==\nHome launch button: Launch, cost chip: bolt −4\nHome side button: Daily shower\nHome under the stop name: Vault cold. 4.2 light years to go. (computed per level; 3,680 kinds cold. when the vault is hit)\nVictory vault line, every win: 4,000 kinds cold. / 3,680 kinds made it.\nVictory chest: Tap to open\nDrive card between levels: <stop> <n> / Stop <k> of 10\nRelight scene: Core rebooted. −50 stargold.\nStargold tooltip: removed\nTwo players: One screen, two skiffs. Face each other and steer from your own strip.\nSettings: Auto-continue to the next level\nWorkshop: <stat> then absolute before -> after (e.g. Width / 100% -> 100.6%), or Next milestone / <milestone>\nShop weekly cache: New every Monday + chip Ends in <time>\nTasks: Play the daily shower\nStation materials (metal, stone, salvage) hidden until the station opens\n\n'
out.insert(0,head)
open('/tmp/r5/txt/copy.txt','w').write('RIFT BREAKER v5r5: UI COPY (static markup and every user-facing string literal; story lines are in story.txt)\n\n'+'\n'.join(out))
