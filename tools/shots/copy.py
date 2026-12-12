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
head='== Intro captions (launch cinematic) ==\n'+'\n'.join(c['en'] for c in cj['captions'])+'\n\n== Key lines changed in v5r9 ==\nHome side buttons: Tasks, Showers, Shop, Rows (aria-labels keep the full names)\nIn play: one message at a time in a pill at the top of the field (banners, rock names, crew lines); facts only on the pause screen\nPause: Paused, then up to two field notes (gravity body and rocks met: name and real fact)\nVictory: Not one tray lost. / N of 4,000 kinds safe.; Landfall: 12 months to spare (food margin, slow choices spend months)\nChoice chips: Landfall waits: -1 month (time-cost options); +1 log for Bo with Bo\'s face\nWorkshop: the price on the button (grey when out of reach); Next level +2 s power-ups / 20% double hit; pips captioned next milestone\nLeaderboard: Season starts in N days (ECON.seasonStart 2027-01-09); every practice rival marked bot\nTasks: Last 60/90 s in creeping rows (round); Go secondary, orange only for Claim\nShop: starter pack rewards in one row; Paint shown as a swatch of the painted skiff\nStation open (was Base open); Build the raid dock at your station. It opens at player level N.\nNot enough stargold (was Not enough ore); Free, picked for how you fly; Pick two power-ups. They show up more.\nHarvest skiff: a story unlock (Clear the Belt), no sign-in; the store build never loads web3.js\n\n'
out.insert(0,head)
import os
open(os.environ.get('TXT','/tmp/r9/txt/')+'copy.txt','w').write('RIFT BREAKER v5r9: UI COPY (static markup and every user-facing string literal; story lines are in story.txt)\n\n'+'\n'.join(out))
