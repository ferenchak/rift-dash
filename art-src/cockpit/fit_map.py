"""The phone cockpit in the game was edited after the render (tools/art/console_fit.py, then console_three.py in the game repo):
the console row scaled 8 % about its centre, the two round gauges taken out and the three screens spread evenly. This applies the
same moves to cockpit-phone.json, so the screen quads match the shipped picture.   python3 art-src/cockpit/fit_map.py <json>"""
import json, sys
p = sys.argv[1]; d = json.load(open(p)); W, H = d["w"], d["h"]
y0, y1, k = 1626, 1800, .92; cy = (y0 + y1) / 2
row = [s for s in d["screens"] if all(y0 <= q[1] * H <= y1 for q in s["quad"])]
d["screens"] = [s for s in d["screens"] if s not in row or s["pic"] in ("radar", "wave", "route")]
crop = {"radar": 38, "wave": 404, "route": 838}; wd = {"radar": 205, "wave": 273, "route": 204}
g = (W - 80 - sum(wd.values())) // 2; x = 40; dest = {}
for n in ("radar", "wave", "route"): dest[n] = x; x += wd[n] + g
for s in d["screens"]:
    if s["pic"] in crop and s in row:
        s["quad"] = [[round(((W / 2 + (q[0] * W - W / 2) * k) + dest[s["pic"]] - crop[s["pic"]]) / W, 5), round((cy + (q[1] * H - cy) * k) / H, 5)] for q in s["quad"]]
d["note"] = "screen quads (bl, br, tr, tl) and key lights [x, y, colour] as fractions of the picture; phone row fitted by fit_map.py"
json.dump(d, open(p, "w"), separators=(",", ":"))
print([(s["pic"], s["quad"][0]) for s in d["screens"]])
