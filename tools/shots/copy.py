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
head='== Intro captions (launch cinematic) ==\n'+'\n'.join(c['en'] for c in cj['captions'])+'\n\n== Key lines changed in v5r10 ==\nHome side buttons: Meteors, Rising rows (the mode is Rising rows everywhere); a vault chip under the level pips (icon + %)\nIn play: an icon + name chip only (no description; the line stays for screen readers); lives in a compact pill (skiff x3)\nVictory: two icon chips (vault tick or -N%, Landfall +N mo; full sentences for screen readers)\nChoice chips: +N energy; Bo reads it later (Bo\'s face); Landfall: +1 month (Last push)\nWorkshop: no next-milestone caption, a reward mark on the milestone pip\nLeaderboard: Resets in Nd (weekly reset, Monday 00:00)\nTasks: Clear, no core lost; Get 3 stars; Last N s in rows; Fly a meteor shower\nTips: Catch ore to fill the rings up top. A full ring fires its power-up.\nFail: You keep all the stargold you caught\nRefit: Not enough parts. Chests drop them.\nRotate: Paused\nDiagnostics: console only in #test or ?debug (no 3D field off / Live ops off strings)\nWeb build only (never in the store build, where the native wrapper sets RB_IAP): the lines marked web-only below\n\n'
out.insert(0,head)
import os
open(os.environ.get('TXT','/tmp/r9/txt/')+'copy.txt','w').write('RIFT BREAKER v5r10: UI COPY (static markup and every user-facing string literal; story lines are in story.txt)\n\n'+'\n'.join(out))
