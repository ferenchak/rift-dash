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
head='== Intro captions (launch cinematic) ==\n'+'\n'.join(c['en'] for c in cj['captions'])+'\n\n== Key lines changed in v5r14 ==\nCharges: a flare drains a charge; slag drains your fullest charge; Every charge I fill is a trick I keep\nVault: Vault holding (was cold); Seed vault: N kinds safe; Lose a core, lose trays. Clear clean to keep them.\nVictory chips: 4,000 kinds and 12 months to spare; Fly on counts down with the seconds in a ring\nChoices: both meters on every option (months and vault, the untouched one ±0), No cost when neither moves; rewards as chips of one weight\nWorkshop: Lv 8 → 9 +4.8% width (no Next level)\nTip: Catch ore to fill the charges in the tray.'
out.insert(0,head)
import os
open(os.environ.get('TXT','/tmp/r9/txt/')+'copy.txt','w').write('RIFT BREAKER v5r14: UI COPY (static markup and every user-facing string literal; story lines are in story.txt)\n\n'+'\n'.join(out))
