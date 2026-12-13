# v5r19: the phone cockpit's console row had five screens (radar, two gauges, the graph, the route map) and crowded the Launch
# slot under it. It keeps three: the radar, the graph and the route map, spread evenly with the console's own surface between
# them (the two round gauges are gone). python3 tools/art/console_three.py <in> <out>
import sys
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGBA'); W, H = im.size
y0, y1 = 1632, 1796                      # the row (panel tops ~1640, bottoms ~1790)
radar, graph, rmap = im.crop((38, y0, 243, y1)), im.crop((404, y0, 677, y1)), im.crop((838, y0, 1042, y1))
gap = im.crop((243, y0, 249, y1))         # the console between two panels, tiled across the row
for x in range(0, W, gap.width): im.paste(gap, (x, y0))
tot = radar.width + graph.width + rmap.width; m = 40; g = (W - 2 * m - tot) // 2
x = m
for p in (radar, graph, rmap): im.alpha_composite(p, (x, y0)); x += p.width + g
im.save(out, quality=88, method=6)
