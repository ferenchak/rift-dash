"""Fetch CC0 Poly Haven textures/models used by build_chunk.py (official API)."""
import json, os, urllib.request
ROOT = os.path.dirname(os.path.abspath(__file__))
H = {'User-Agent': 'rift-dash-asset-script'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=H))
def dl(u, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 0: return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with get(u) as r, open(dst, 'wb') as f: f.write(r.read())
TEX = {  # id: diffuse res (normal/rough at 1k)
 'cobblestone_floor_03':'2k','gravel_stones':'2k','rusty_metal_02':'2k','medieval_blocks_02':'2k','weathered_planks':'1k','fabric_pattern_07':'1k',
 'granite_tile_02':'2k','rocky_gravel':'2k','metal_plate_02':'2k','castle_brick_02_white':'2k','brushed_concrete':'1k','marble_01':'1k',
 'red_brick_floor':'2k','gravel_floor_03':'2k','rusty_metal_05':'2k','medieval_red_brick':'2k','rusty_metal_sheet':'1k','dark_brick_wall':'1k','green_metal_rust':'1k','leather_red_03':'1k',
 'slate_floor_02':'2k','dark_rock':'2k','rusty_metal_03':'2k','castle_wall_slates':'2k','dark_wooden_planks':'1k','castle_brick_07':'1k','velour_velvet':'1k',
}
MODELS = ['wooden_crate_01','wooden_crate_02','wine_barrel_01','barrel_03','painted_wooden_bench','wooden_lantern_01',
          'hanging_industrial_lamp','metal_toolbox','industrial_storage_cart','moon_rock_01','moon_rock_03','boulder_01','old_military_crate']
for tid, dres in TEX.items():
    f = json.load(get(f'https://api.polyhaven.com/files/{tid}'))
    for key, name, res in (('Diffuse','diff',dres),('nor_gl','nor','1k'),('Rough','rough','1k')):
        if key not in f: print('missing', tid, key); continue
        ent = f[key][res]; fmt = 'jpg' if 'jpg' in ent else 'png'
        dl(ent[fmt]['url'], os.path.join(ROOT,'polyhaven',tid,f'{name}.{fmt}'))
    print('tex', tid)
for mid in MODELS:
    f = json.load(get(f'https://api.polyhaven.com/files/{mid}'))
    g = f['gltf']['1k']['gltf']; base = os.path.join(ROOT,'polyhaven_models',mid)
    dl(g['url'], os.path.join(base, os.path.basename(g['url'])))
    for rel, v in g['include'].items(): dl(v['url'], os.path.join(base, rel))
    print('model', mid)
