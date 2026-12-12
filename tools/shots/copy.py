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
head='== Intro captions (launch cinematic) ==\n'+'\n'.join(c['en'] for c in cj['captions'])+'\n\n== Key lines changed in v5r8 ==\nHome side buttons: Tasks, Meteor shower, Shop, Creeping rows; Star map page: Station tasks, Raids, Duo\nTab: Station (was Base); station screen title: Station\nVictory vault line: Not one tray lost. (no loss) / 3,680 of 4,000 kinds safe. (after a loss), with a vault icon and meter\nAuto-continue: Fly on with a countdown number\nChest toasts: A chest is waiting under Tasks.\nRelics: Keepsakes from the route.\nSettings: Reset controls (was Recalibrate Spark); backup restore: Start (was Wake up)\nWorkshop: Next level +4.8% width (effect as a number) and filled level segments\nTasks: 3 chests; reward chip on the title row\nLeaderboard: one Season soon tag\nChoice chip: +1 log for Bo\nModes: Meteor shower (daily), Creeping rows (endless, was Survival), Depths (endless levels after the story)\n\n'
out.insert(0,head)
open('/tmp/r8/txt/copy.txt','w').write('RIFT BREAKER v5r8: UI COPY (static markup and every user-facing string literal; story lines are in story.txt)\n\n'+'\n'.join(out))
