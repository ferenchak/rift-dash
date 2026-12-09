"""Rift Breaker v4: the Ark, the mothership we live on. It carries the colony's cargo from Earth to a far world;
the breaker platform launches from the hangar bay under its bridge.

  Blender -b -P art-src/ark/build_ark.py -- <glb_out_dir> <art_out_dir> [--scene]

Units are metres, +y forward, +z up; about 190 m long. Without --scene it writes ark.glb and three renders.
The module also exposes build() so the launch clips can import the same model.
"""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

VAULT = lambda: M("vault", "#7affd8", 0.0, 0.2, "#4affc8", 4)
CRG = [lambda: M("crate-w", "#dfe4ea", 0.1, 0.5), lambda: M("crate-o", "#ff8a30", 0.1, 0.5), lambda: M("crate-t", "#2a9a9a", 0.2, 0.45)]
BAY = (0.0, 38.2, -9.6)     # hangar mouth: centre of the opening, the platform leaves along +y
ORNG = lambda: M("trim", "#ff8a3a", 0.3, 0.35, coat=0.5)          # the fleet's warm trim
JETD = lambda: M("nozzle", "#7ff8ee", 0.0, 0.3, "#4fd6c8", 6)       # teal engine discs (the clips key "nozzle*")


def plume_mat(name="nozzle-plume", col="#4fd6c8", strength=3.0):
    """Additive exhaust: emission added over what is behind, bright at the nozzle, fading to the tip and at the edges.
    Its strength is the input of the node named "S", so clips can key it."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    try: m.surface_render_method = "BLENDED"
    except AttributeError: pass
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sp.inputs[0])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; L.new(sp.outputs["Z"], inv.inputs[1])
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; L.new(inv.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 1.8
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5
    ed = N.new("ShaderNodeMath"); ed.operation = "SUBTRACT"; ed.inputs[0].default_value = 1; L.new(lw.outputs["Facing"], ed.inputs[1])
    ep = N.new("ShaderNodeMath"); ep.operation = "POWER"; L.new(ed.outputs[0], ep.inputs[0]); ep.inputs[1].default_value = 1.5
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L.new(pw.outputs[0], mu.inputs[0]); L.new(ep.outputs[0], mu.inputs[1])
    S = N.new("ShaderNodeMath"); S.name = "S"; S.operation = "MULTIPLY"; L.new(mu.outputs[0], S.inputs[0]); S.inputs[1].default_value = strength
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*lin(col), 1); L.new(S.outputs[0], em.inputs["Strength"])
    tr = N.new("ShaderNodeBsdfTransparent")
    ad = N.new("ShaderNodeAddShader"); L.new(tr.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1])
    lp = N.new("ShaderNodeLightPath")
    mx = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
    L.new(ad.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs[0])
    return m


def plume(x, y, z, r, length, m):
    """A cone trailing -y from a nozzle exit at y."""
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r, radius2=0, depth=length, location=(x, y - length / 2, z), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.active_object
    o.data.materials.append(m)
    o.data.shade_smooth()
    PART.append(o)


def build(plumes=True):
    # ---- command section: a long wedge nose with the bridge window band
    prism([(-22, 18), (22, 18), (14, 44), (0, 52), (-14, 44)], -8, 6, GRA(), bevel=1.5)
    prism([(-20, 20), (20, 20), (12.5, 42), (0, 49), (-12.5, 42)], 5, 10, CER(), bevel=1.2)
    prism([(-21, 19.5), (21, 19.5), (13.2, 42.6), (0, 50), (-13.2, 42.6)], 4.4, 5.6, ORNG(), bevel=0.3)   # orange band round the deck
    prism([(-13, 24), (13, 24), (10, 41), (-10, 41)], 9.5, 17, CER(), bevel=1.0)           # bridge tower
    prism([(-10.5, 39), (10.5, 39), (8, 43.5), (-8, 43.5)], 11, 15.5, GLS(), bevel=0.4)   # bridge glass
    for i in range(7):                                                                    # bridge windows
        x = -7.5 + i * 2.5
        box(0.35, 1.2, 4.8, x, 42.2 - abs(x) * 0.25, 13.2, GRA(), bevel=0.08)   # window mullions
    box(17, 0.8, 0.5, 0, 43.0, 10.8, CYA(), bevel=0.1)
    for sx in (-1, 1):
        for k in range(4):
            box(1.2, 5.5, 5.0, sx * (21.5 - k * 1.9), 21 + k * 6, 0.5, CER(), bevel=0.3, rot=(0, 0, sx * math.radians(-17)))
        box(0.5, 24, 0.6, sx * 17.5, 32, 6.2, CYA(), bevel=0.1, rot=(0, 0, sx * math.radians(-17)))
    # hangar bay: a dark mouth with amber lights under the nose
    prism([(-15, 18), (15, 18), (13, 38), (-13, 38)], -12.5, -7, GRA(), bevel=0.8)      # bay housing under the nose
    box(22, 1.2, 4.4, *BAY, BLK(), bevel=0.2)                                             # the mouth
    for sx in (-1, 1):
        box(0.5, 0.6, 4.8, sx * 11.4, BAY[1] + 0.4, BAY[2], AMB(), bevel=0.08)
    box(23, 0.6, 0.45, 0, BAY[1] + 0.4, BAY[2] + 2.4, AMB(), bevel=0.08)
    for i in range(7):                                                                    # hazard chevrons on the lip
        box(1.4, 0.7, 0.3, -9 + i * 3, BAY[1] + 0.2, BAY[2] - 2.6, HAZ() if i % 2 == 0 else BLK(), bevel=0.05)
    for i in range(6):                                                                    # landing lights inside
        cyl(0.4, 0.4, -9 + i * 3.6, 30, -12.6, CYA(), axis="Z", v=10)
    # ---- spine and ribs
    box(10, 150, 10, 0, -55, 0, GRA(), bevel=0.8)
    for k in range(14):
        cyl(7.5, 1.6, 0, 12 - k * 10.5, 0, ORNG() if k % 3 == 0 else MET(), axis="Y", v=8, smooth=False)
    box(1.4, 150, 0.4, 0, -55, 5.15, ORNG(), bevel=0.15)                                # orange stripe down the spine
    box(0.5, 150, 0.3, 0, -55, -5.1, CYA(), bevel=0.1)
    # ---- cargo: three stacks of containers around the spine, and the colony vault
    for blk in range(3):
        y0 = 8 - blk * 22
        for ring in range(6):
            ang = ring * math.pi / 3 + math.pi / 6
            for j in range(2):
                c = CRG[(blk + ring + j) % 3]()
                box(6.2, 8.4, 4.6, math.cos(ang) * 10.5, y0 - j * 9.2, math.sin(ang) * 10.5, c, bevel=0.35,
                    rot=(0, -ang + math.pi / 2, 0))
    cyl(9, 18, 0, -74, 0, CER(), axis="Y", v=48, bevel=0.5)                              # vault housing
    for y in (-67, -74, -81):
        cyl(9.6, 1.2, 0, y, 0, ORNG() if y == -74 else GRA(), axis="Y", v=48)
    for i in range(8):                                                                    # vault windows: the glowing seed bank
        ang = i * math.pi / 4
        box(2.2, 12, 2.2, math.cos(ang) * 9.0, -74, math.sin(ang) * 9.0, VAULT(), bevel=0.3, rot=(0, -ang, 0))
    # ---- habitat ring with spokes
    bpy.ops.mesh.primitive_torus_add(major_radius=34, minor_radius=3.2, major_segments=96, minor_segments=16,
                                     location=(0, -100, 0), rotation=(math.pi / 2, 0, 0))
    r = bpy.context.active_object
    track(r, CER(), smooth=True)
    r.data.shade_smooth()
    bpy.ops.mesh.primitive_torus_add(major_radius=34, minor_radius=0.8, major_segments=96, minor_segments=8,
                                     location=(0, -97, 0), rotation=(math.pi / 2, 0, 0))
    track(bpy.context.active_object, CYA())
    for i in range(6):
        ang = i * math.pi / 3
        box(1.6, 2.2, 30, math.cos(ang) * 17, -100, math.sin(ang) * 17, GRA(), bevel=0.2, rot=(0, -ang + math.pi / 2, 0))
    # ---- radiators: long thin fins either side
    for sx in (-1, 1):
        box(36, 26, 0.5, sx * 26, -128, 0, MET(), bevel=0.15)
        for k in range(8):
            box(36, 0.5, 0.9, sx * 26, -117 - k * 3, 0, GRA(), bevel=0.1)
    # ---- reactor and three engines
    cyl(12, 20, 0, -150, 0, GRA(), axis="Y", v=32, bevel=0.6)
    for y in (-143, -157):
        cyl(12.6, 1.4, 0, y, 0, HAZ(), axis="Y", v=32)
    for ang in (90, 210, 330):
        a = math.radians(ang)
        x, z = math.cos(a) * 11, math.sin(a) * 11
        cyl(6.8, 14, x, -166, z, CER(), axis="Y", v=32, bevel=0.4)
        cyl(7.1, 1.8, x, -160.5, z, ORNG(), axis="Y", v=32)
        cyl(7.0, 7, x, -175.5, z, MET(), axis="Y", v=32, r2=8.4, bevel=0.2)
        cyl(7.4, 0.5, x, -179.2, z, JETD(), axis="Y", v=32)
        if plumes:
            plume(x, -179.4, z, 7.4, 46, plume_mat())
            plume(x, -179.5, z, 3.8, 26, plume_mat("nozzle-core", "#c8fff8", 5.0))
    # ---- antenna dish on top of the bridge
    bpy.ops.mesh.primitive_uv_sphere_add(radius=5, location=(0, 22, 19), segments=32, ring_count=16)
    d = bpy.context.active_object
    d.scale = (1, 1, 0.3)
    track(d, CER(), smooth=True)
    cyl(0.4, 6, 0, 22, 15, MET(), axis="Z", v=8)
    return finish("ark")


if __name__ == "__main__" and "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]
    GLB_OUT, ART_OUT = a[0], a[1]
    os.makedirs(GLB_OUT, exist_ok=True)
    os.makedirs(ART_OUT, exist_ok=True)
    reset()
    ark = build(plumes=False)
    for x in bpy.context.view_layer.objects:
        x.select_set(x is ark)
    bpy.ops.export_scene.gltf(filepath=os.path.join(GLB_OUT, "ark.glb"), export_format="GLB", use_selection=True)
    lights(scale=5)
    cam = camera(50)
    eevee((1600, 900))
    for nm, d, dist in (("ark-hero", (0.9, 0.75, 0.45), 360), ("ark-side", (1, 0, 0.12), 380), ("ark-front", (0.25, 1, -0.15), 260)):
        aim(cam, (0, -60 if nm != "ark-front" else 0, 0), d, dist)
        bpy.context.scene.render.filepath = os.path.join(ART_OUT, nm + ".webp")
        bpy.ops.render.render(write_still=True)
    print("ARK", len(ark.data.polygons))
