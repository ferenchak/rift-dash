# v5r17: the phone cockpit's console row (radar, two gauges, the graph, the route map) ran to the very edges of the art, so on
# phones the radar and the route map were cut by the screen edge. The row is scaled down 8% about its centre and the strip
# behind it is rebuilt from the console's own surface, so every panel has a margin. python3 tools/art/console_fit.py <in> <out>
import sys
from PIL import Image, ImageFilter
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGBA'); W, H = im.size
y0, y1 = 1626, 1800                      # the panels' row (tops ~1638, bottoms ~1790)
band = im.crop((0, y0, W, y1)); k = .92
nb = band.resize((round(W * k), round((y1 - y0) * k)), Image.LANCZOS)
# the surface behind the row: the console between two panels (the gap left of the first gauge), tiled across
gap = im.crop((219, y0, 225, y1))
for x in range(0, W, gap.width): im.paste(gap, (x, y0))
im.alpha_composite(nb, ((W - nb.width) // 2, y0 + (y1 - y0 - nb.height) // 2))
im.save(out, quality=88, method=6)
