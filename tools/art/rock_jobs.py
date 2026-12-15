# v5r21: every strap is bright steel (the dark #6c7890 straps vanished on the pale stops); Saturn pale ice blue, apart from Jupiter;
# the masks add the strap ('band', for rock_post.py's highlight and edge)
# v5r16: t3 crystals contrast with the rock on every stop (teal/cyan on the tan Earth, Jupiter and Saturn rocks, readable at 40 px)
# v5r14: the render jobs for rock_sprites.py and the palette for rock_post.py (one tone per stop, tinted harder than v5r13:
# Mars rust, Jupiter cream and amber, Saturn pale gold, Neptune blue, Kuiper ice; straps and crystals chosen to stand off the body).
# python3 rock_jobs.py <out dir>  ->  <out dir>/jobs.json, <out dir>/../pal.json
import json, sys, os
O = sys.argv[1]
#           body       band       crystal    rim(stop)  ice
PAL = {'earth':     ['#a48262', '#aab4c4', '#4ff0d0', '#ffb24a', 0],
       'moon':      ['#8e8274', '#d4a050', '#5fe0ff', '#5fe0ff', 0],
       'mars':      ['#a4593a', '#b8c2d0', '#5ce8ff', '#ff9a6a', 0],
       'belt':      ['#957650', '#aab4c4', '#6fe8ff', '#6fe8ff', 0],
       'jupiter':   ['#dcb886', '#b4bfd0', '#2fe6e0', '#ffb060', 1],
       'saturn':    ['#7a8ea8', '#e4ecf8', '#2f9cff', '#bfe4ff', 1],   # v5r24: a bright strap (the slate one vanished on the grey rock at 40 px); v5r23: darker (t1 read nearly white); v5r21: Saturn's ring ice: pale blue-white, its own stop (it read as Jupiter's cream)
       'neptune':   ['#5f86b8', '#d4a050', '#ffd36a', '#8ad0ff', 0],
       'kuiper':    ['#a6c2d8', '#b4bfd0', '#4ff0d8', '#9fe8ff', 1],
       'blackhole': ['#7c6aa0', '#d4a050', '#ffc84a', '#b89aff', 0],
       'colony':    ['#7e9068', '#d4a050', '#6ff0ff', '#ffb070', 0]}
# v5r33: the jackpot rock, one look on every stop: matte warm tan stone with gold veins and nuggets (rock_sprites.py GOLD), gold
# crystals at t3 (v5r32's dark stone read as a burnt rock next to the tan play rocks)
PAL['gold'] = ['#c49a64', '#d4a050', '#ffcf4a', '#ffc04a', 0]
# v5r25: the strap is dark gunmetal with a tint of the stop's rim colour (the bright strap was the brightest thing on screen and
# competed with the core); it sits under the ball and the rock body in value, so t2 reads by its dark band and light rivets
def _mix(a, b, t): a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]; return '#%02x%02x%02x' % tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))
GUN = {k: _mix('#353c4a', v[3], .28) for k, v in PAL.items()}
GUN['saturn'] = _mix('#262c3a', PAL['saturn'][3], .18)   # Saturn: darker still, so t1 (pale grey-blue rock) and t2 split clearly
GUN['gold'] = _mix('#3a3430', PAL['gold'][3], .22)   # v5r33: a warm dark strap on the tan stone; v5r32: a dark strap, so the gold is only in the veins, nuggets and crystals
for k in PAL: PAL[k][1] = GUN[k]
# v5r34: one jackpot-rock rule on every stop: the stop's own stone with the same gold veins, nuggets, warm strap and gold crystals
# ('gold<stop>', e.g. goldmars); the tan 'gold' atlas stays as the fallback (the glossy pale look on Mars came from the tan body + sweep)
for k in [k for k in PAL if k != 'gold']: PAL['gold' + k] = [PAL[k][0], GUN['gold'], PAL['gold'][2], PAL['gold'][3], 0]
def pal(k): b, bd, c, r, i = PAL[k]; return {'body': b, 'band': bd, 'crys': c, 'rim': r, 'ice': i, 'gold': int(k.startswith('gold'))}
J = []
for v, seed in ((0, 1), (1, 4)):
    for t in (1, 2, 3): J.append({'name': 'mask-v%d-t%d' % (v, t), 'seed': seed, 'tier': t, 'pal': pal('earth'), 'masks': ['rock', 'cry', 'band'], 'only': 1})
for sp in 'vpc':
    for t in (1, 2, 3): J.append({'name': 'mask-v0-t%d-%s' % (t, sp), 'seed': 1, 'tier': t, 'pal': pal('earth'), 'spec': sp, 'masks': ['rock', 'cry', 'mark', 'band'], 'only': 1})
for k in PAL:
    for v, seed in ((0, 1), (1, 4)):
        for t in (1, 2, 3): J.append({'name': '%s-v%d-t%d' % (k, v, t), 'seed': seed, 'tier': t, 'pal': pal(k)})
    for sp in ('' if k.startswith('gold') else 'vpc'):   # the gold rock is only ever a plain kind
        for t in (1, 2, 3): J.append({'name': '%s-v0-t%d-%s' % (k, t, sp), 'seed': 1, 'tier': t, 'pal': pal(k), 'spec': sp})
# v5r20: damage renders: each hit stage of a 2- or 3-hit rock is its own Cycles render (a chunk knocked out, ~15% darker per hit)
J += [dict(j, name=j['name'] + '-d%d' % d, dmg=d) for j in list(J) if not j.get('only') for d in range(1, j['tier'])]
os.makedirs(O, exist_ok=True)
json.dump(J, open(os.path.join(O, 'jobs.json'), 'w')); json.dump(PAL, open(os.path.join(O, '..', 'pal.json'), 'w'))
if len(sys.argv) > 2:   # a short test set
    T = [j for j in J if j['name'].split('-')[0] in sys.argv[2].split(',')]; json.dump(T, open(os.path.join(O, 'test.json'), 'w')); print(len(T))
print(len(J))
