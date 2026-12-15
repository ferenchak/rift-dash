# v5r14: one tier language on every stop (bare / banded / banded + a crystal cluster); special kinds carry one marker, a lit gem in a
# steel bezel, coloured by kind (ore gold, power-up green, volatile red); warm rim lights on every rock. Jobs: tools/art/rock_jobs.py.
# v5r13: pre-rendered play rocks. blender python: python rocks.py <out_dir> <jobs.json>
import bpy, bmesh, math, random, sys, json, os
from mathutils import Vector, Matrix, noise
OUT=sys.argv[1]; JOBS=json.load(open(sys.argv[2])); SAMPLES=int(os.environ.get('SAMPLES','48'))
RW,RH=640,544
def hexc(h,a=1):
    h=h.lstrip('#');c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return [ (x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4) for x in c]+[a]
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SAMPLES;sc.cycles.use_denoising=True
    sc.render.resolution_x=RW;sc.render.resolution_y=RH;sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.cycles.max_bounces=4
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=hexc('#1a2030');bg.inputs[1].default_value=0.35
    return sc
def rock_mesh(seed,name='rock'):
    rnd=random.Random(seed);bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=5,radius=1.0)
    planes=[]
    for i in range(13):
        n=Vector((rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-1,1))).normalized();planes.append((n,rnd.uniform(.66,.86)))
    off=Vector((seed*1.7,seed*.3,seed*2.1))
    for v in bm.verts:
        p=v.co.copy();r=1+.16*noise.fractal(p*1.1+off,.6,2.0,3)
        p=p*r
        for n,d in planes:
            t=p.dot(n)
            if t>d: p-= (t-d)*.85*n
        p+= p.normalized()*0.035*noise.noise(p*5+off)
        v.co=p
    for v in bm.verts: v.co=Vector((v.co.x*1.32,v.co.y*1.0,v.co.z*.98))
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
    for p in me.polygons:p.use_smooth=True
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob
ICE=0
GOLD=0
def mat_rock(body,spec):
    m=bpy.data.materials.new('rock');m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links;P=N['Principled BSDF']
    P.inputs['Roughness'].default_value=.82
    if ICE: P.inputs['Roughness'].default_value=.38;P.inputs['Coat Weight'].default_value=.5;P.inputs['Subsurface Weight'].default_value=.15
    tc=N.new('ShaderNodeTexCoord');ns=N.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=3.5;ns.inputs['Detail'].default_value=8
    L.new(tc.outputs['Object'],ns.inputs['Vector'])
    ramp=N.new('ShaderNodeValToRGB');cr=ramp.color_ramp;b=hexc(body);cr.elements[0].color=[b[0]*.55,b[1]*.55,b[2]*.55,1];cr.elements[1].color=[min(1,b[0]*1.1),min(1,b[1]*1.1),min(1,b[2]*1.1),1];cr.elements[0].position=.35;cr.elements[1].position=.7
    L.new(ns.outputs['Fac'],ramp.inputs['Fac'])
    geo=N.new('ShaderNodeNewGeometry');pr=N.new('ShaderNodeValToRGB');pr.color_ramp.elements[0].position=.46;pr.color_ramp.elements[1].position=.56;pr.color_ramp.elements[0].color=(.45,.45,.45,1);pr.color_ramp.elements[1].color=(1.25,1.25,1.25,1)
    L.new(geo.outputs['Pointiness'],pr.inputs['Fac'])
    mul=N.new('ShaderNodeMix');mul.data_type='RGBA';mul.blend_type='MULTIPLY';mul.inputs['Factor'].default_value=1
    L.new(ramp.outputs['Color'],mul.inputs[6]);L.new(pr.outputs['Color'],mul.inputs[7])
    # fine speckle
    vo=N.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=14;L.new(tc.outputs['Object'],vo.inputs['Vector'])
    sp=N.new('ShaderNodeValToRGB');sp.color_ramp.elements[0].position=.0;sp.color_ramp.elements[1].position=.12;sp.color_ramp.elements[0].color=(.55,.55,.55,1);sp.color_ramp.elements[1].color=(1,1,1,1)
    L.new(vo.outputs['Distance'],sp.inputs['Fac'])
    mul2=N.new('ShaderNodeMix');mul2.data_type='RGBA';mul2.blend_type='MULTIPLY';mul2.inputs['Factor'].default_value=1;L.new(mul.outputs[2],mul2.inputs[6]);L.new(sp.outputs['Color'],mul2.inputs[7])
    L.new(mul2.outputs[2],P.inputs['Base Color'])
    if GOLD:   # v5r32: the jackpot rock: matte dark stone split by thin gold veins (a ridged noise band), the veins metal and faintly lit
        vn=N.new('ShaderNodeTexNoise');vn.inputs['Scale'].default_value=1.5;vn.inputs['Detail'].default_value=2;vn.inputs['Distortion'].default_value=.3;L.new(tc.outputs['Object'],vn.inputs['Vector'])
        sub=N.new('ShaderNodeMath');sub.operation='SUBTRACT';sub.inputs[1].default_value=.5;L.new(vn.outputs['Fac'],sub.inputs[0])
        ab=N.new('ShaderNodeMath');ab.operation='ABSOLUTE';L.new(sub.outputs['Value'],ab.inputs[0])
        vr=N.new('ShaderNodeMapRange');vr.inputs['From Min'].default_value=.012;vr.inputs['From Max'].default_value=.03;vr.inputs['To Min'].default_value=1;vr.inputs['To Max'].default_value=0;L.new(ab.outputs['Value'],vr.inputs['Value'])
        G2=N.new('ShaderNodeBsdfPrincipled');k=hexc('#ffc23a');G2.inputs['Base Color'].default_value=k;G2.inputs['Metallic'].default_value=.55;G2.inputs['Roughness'].default_value=.55;G2.inputs['Emission Color'].default_value=k;G2.inputs['Emission Strength'].default_value=.35   # v5r33: satin, not glossy (the game animates the shimmer)
        ms=N.new('ShaderNodeMixShader');L.new(vr.outputs['Result'],ms.inputs['Fac']);L.new(P.outputs['BSDF'],ms.inputs[1]);L.new(G2.outputs['BSDF'],ms.inputs[2]);L.new(ms.outputs['Shader'],N['Material Output'].inputs['Surface'])
    bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.45;bp.inputs['Distance'].default_value=.05
    ns2=N.new('ShaderNodeTexNoise');ns2.inputs['Scale'].default_value=9;ns2.inputs['Detail'].default_value=10;L.new(tc.outputs['Object'],ns2.inputs['Vector'])
    L.new(ns2.outputs['Fac'],bp.inputs['Height']);L.new(bp.outputs['Normal'],P.inputs['Normal'])
    m.metallic=0;return m
def _dark(m,k):
    # scales the rock's colour ramp (v5r20: damage stages)
    for n in m.node_tree.nodes:
        if n.type=='VALTORGB' and len(n.color_ramp.elements)==2 and abs(n.color_ramp.elements[0].position-.35)<1e-3:
            for e in n.color_ramp.elements:e.color=[e.color[0]*k,e.color[1]*k,e.color[2]*k,1]
def mat_metal(col,rough=.3):
    m=bpy.data.materials.new('metal');m.use_nodes=True;P=m.node_tree.nodes['Principled BSDF'];P.inputs['Base Color'].default_value=hexc(col);P.inputs['Metallic'].default_value=1;P.inputs['Roughness'].default_value=rough;return m
# v5r21: the strap is bright polished steel with a raised ridge down its middle that catches the key light (a highlight line),
# so a t2 rock reads apart from a t1 at 40 px (the old dark strap was a thin line)
def mat_steel(col):
    m=mat_metal(col,.3);P=m.node_tree.nodes['Principled BSDF'];P.inputs['Metallic'].default_value=.6;P.inputs['Coat Weight'].default_value=.8;P.inputs['Coat Roughness'].default_value=.06;return m   # half metal: a pure metal mirrored the dark sky and read as a black strap
# v5r25: gunmetal: a dark, low-value metal tinted by the stop, with a satin coat; mul lifts it (the ridge)
def mat_gun(col,mul=1.0):
    m=mat_metal(col,.38);P=m.node_tree.nodes['Principled BSDF'];c=hexc(col);P.inputs['Base Color'].default_value=[min(1,c[0]*mul),min(1,c[1]*mul),min(1,c[2]*mul),1]
    P.inputs['Metallic'].default_value=.5;P.inputs['Coat Weight'].default_value=.45;P.inputs['Coat Roughness'].default_value=.18;return m
def mat_crys(col):
    m=bpy.data.materials.new('crys');m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links;P=N['Principled BSDF']
    # v5r17: faceted and rim-lit: a darker body so the flat facets read, the glow strongest on the edges (layer weight facing) and
    # towards the tips, so each crystal is a lit point at 40 px, not one cyan blob
    c=hexc(col);P.inputs['Base Color'].default_value=[c[0]*.6,c[1]*.6,c[2]*.6,1]   # v5r24: a saturated body (was .3)
    P.inputs['Roughness'].default_value=.06;P.inputs['Coat Weight'].default_value=1;P.inputs['Emission Color'].default_value=c
    tc=N.new('ShaderNodeTexCoord');sep=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sep.inputs[0])
    mr=N.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=0;mr.inputs['From Max'].default_value=1;mr.inputs['To Min'].default_value=.05;mr.inputs['To Max'].default_value=.6
    L.new(sep.outputs['Z'],mr.inputs['Value'])
    lw=N.new('ShaderNodeLayerWeight');lw.inputs['Blend'].default_value=.3
    mr2=N.new('ShaderNodeMapRange');mr2.inputs['To Min'].default_value=0;mr2.inputs['To Max'].default_value=1.6;   # v5r24: rims a step down so the facets stay saturated, not white; v5r23: 3.4
    L.new(lw.outputs['Facing'],mr2.inputs['Value'])
    ad=N.new('ShaderNodeMath');ad.operation='ADD';L.new(mr.outputs['Result'],ad.inputs[0]);L.new(mr2.outputs['Result'],ad.inputs[1])
    L.new(ad.outputs['Value'],P.inputs['Emission Strength']);return m
def mat_emit(col,s=1):
    m=bpy.data.materials.new('em');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;o=N['Material Output'];[N.remove(n) for n in list(N) if n.type!='OUTPUT_MATERIAL']
    e=N.new('ShaderNodeEmission');e.inputs[0].default_value=hexc(col);e.inputs[1].default_value=s;L.new(e.outputs[0],o.inputs[0]);return m
def mat_hold():
    m=bpy.data.materials.new('hold');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;o=N['Material Output'];[N.remove(n) for n in list(N) if n.type!='OUTPUT_MATERIAL']
    h=N.new('ShaderNodeHoldout');L.new(h.outputs[0],o.inputs[0]);return m
def raycast(ob,origin,d):
    inv=ob.matrix_world.inverted();ok,loc,nor,i=ob.ray_cast(inv@origin,(inv.to_3x3()@d).normalized())
    if not ok:return None,None
    return ob.matrix_world@loc,(ob.matrix_world.to_3x3()@nor).normalized()
def band(rock,ang,tilt,width,sc_out):
    # a strap: the rock's own skin scaled out, cut by a slab (slab normal: local x turned by tilt about y, then ang about z)
    me=rock.data.copy();me.materials.clear();b=bpy.data.objects.new('band',me);bpy.context.scene.collection.objects.link(b);b.scale=(sc_out,sc_out,sc_out)
    bpy.ops.mesh.primitive_cube_add(size=1);cut=bpy.context.active_object;cut.scale=(width,6,6);cut.rotation_euler=(0,tilt,ang);cut.hide_render=True
    sm=b.modifiers.new('sm','SMOOTH');sm.factor=1.0;sm.iterations=25
    bpy.context.view_layer.objects.active=b;bpy.ops.object.modifier_apply(modifier='sm')
    md=b.modifiers.new('cut','BOOLEAN');md.operation='INTERSECT';md.object=cut;md.solver='EXACT'
    bv=b.modifiers.new('bev','BEVEL');bv.width=.035;bv.segments=3;bv.limit_method='ANGLE';bv.angle_limit=math.radians(40)
    bpy.context.view_layer.objects.active=b;bpy.ops.object.modifier_apply(modifier='cut');bpy.ops.object.modifier_apply(modifier='bev')
    for p in b.data.polygons:p.use_smooth=True
    bpy.data.objects.remove(cut);return b
def rivets(band_ob,ang,tilt,n,mat,r=.075):
    R=Matrix.Rotation(ang,4,'Z')@Matrix.Rotation(tilt,4,'Y');out=[]
    for i in range(n):
        a=-1.2+2.4*i/(n-1)   # front arc of the strap
        d=(R@Vector((0,-math.cos(a),math.sin(a))).to_4d()).to_3d()
        d=Vector((d.x,d.y,d.z))
        p,nm=raycast(band_ob,d*5,-d)
        if p is None:continue
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=16,ring_count=8,location=p+nm*0.0);s=bpy.context.active_object;s.scale=(1,1,.6);s.rotation_euler=nm.to_track_quat('Z','Y').to_euler();s.data.materials.append(mat)
        for f in s.data.polygons:f.use_smooth=True
        out.append(s)
    return out
def crystal(rock,d,length,rad,mat,rnd):
    p,nm=raycast(rock,d*6,-d)
    if p is None:return None
    ax=(nm*.5+d*.5).normalized()
    bm=bmesh.new();k=5;h0=length*.62   # v5r24: five facets and a longer point: flat faces that catch the light apart
    ring0=[bm.verts.new((math.cos(i/k*6.283)*rad,math.sin(i/k*6.283)*rad,-.25)) for i in range(k)]
    ring1=[bm.verts.new((math.cos(i/k*6.283)*rad*.92,math.sin(i/k*6.283)*rad*.92,h0)) for i in range(k)]
    tip=bm.verts.new((0,0,length))
    for i in range(k):
        j=(i+1)%k;bm.faces.new((ring0[i],ring0[j],ring1[j],ring1[i]));bm.faces.new((ring1[i],ring1[j],tip))
    bm.faces.new(list(reversed(ring0)))
    me=bpy.data.meshes.new('cry');bm.to_mesh(me);bm.free();o=bpy.data.objects.new('cry',me);bpy.context.scene.collection.objects.link(o)
    o.location=p;o.rotation_euler=ax.to_track_quat('Z','Y').to_euler();o.rotation_euler.rotate_axis('Z',rnd.uniform(0,1));o.data.materials.append(mat);return o
def nugget(rock,d,s,mat):
    p,nm=raycast(rock,d*6,-d)
    if p is None:return None
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=s,location=p);o=bpy.context.active_object;o.scale=(1,.8,.7);o.rotation_euler=nm.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat);return o
SPEC={'v':'#ffc14a','p':'#4cf0a6','c':'#ff3b30'}
def mat_gem(col):
    m=bpy.data.materials.new('gem');m.use_nodes=True;P=m.node_tree.nodes['Principled BSDF'];c=hexc(col);P.inputs['Base Color'].default_value=c;P.inputs['Roughness'].default_value=.06;P.inputs['Coat Weight'].default_value=1;P.inputs['Emission Color'].default_value=c;P.inputs['Emission Strength'].default_value=2.0;P.inputs['Coat Roughness'].default_value=.03;return m
def mat_socket():
    m=bpy.data.materials.new('socket');m.use_nodes=True;P=m.node_tree.nodes['Principled BSDF'];P.inputs['Base Color'].default_value=hexc('#17110d');P.inputs['Roughness'].default_value=.7;return m
# v5r18: the marker is a glowing gem cut in the kind's own glyph (ore a diamond, power-up a plus, volatile a cross), set into a dark
# socket sunk in the rock's face, 1.5x the old gem; the shape carries the kind, so nothing is painted on top
def glyph(kind):
    if kind=='v':return [(0,1),(.74,0),(0,-1),(-.74,0)]
    a=.34;P=[(a,a),(a,1),(-a,1),(-a,a),(-1,a),(-1,-a),(-a,-a),(-a,-1),(a,-1),(a,-a),(1,-a),(1,a)]
    if kind=='c':ca=math.cos(math.pi/4);P=[((x-y)*ca,(x+y)*ca) for x,y in P]
    return P
def prism(name,pts,r,h,top):
    bm=bmesh.new();lo=[bm.verts.new((x*r,y*r,0)) for x,y in pts];hi=[bm.verts.new((x*r*top,y*r*top,h)) for x,y in pts]
    bm.faces.new(lo[::-1]);bm.faces.new(hi)
    n=len(pts)
    for i in range(n):bm.faces.new((lo[i],lo[(i+1)%n],hi[(i+1)%n],hi[i]))
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    bv=o.modifiers.new('bv','BEVEL');bv.width=r*.07;bv.segments=2;bv.limit_method='ANGLE'
    return o
def gem(rock,d,r,kind,mgem):
    p,nm=raycast(rock,d*6,-d)
    if p is None:return []
    q=nm.to_track_quat('Z','Y').to_euler()
    pts=glyph(kind)
    so=prism('socket',[(x*1.16,y*1.16) for x,y in pts],r,.16,1.0);so.location=p-nm*.12;so.rotation_euler=q;so.data.materials.append(mat_socket())
    g=prism('gem',pts,r,.3,.62);g.location=p-nm*.08;g.rotation_euler=q;g.data.materials.append(mgem)
    return [so,g]
# v5r19: the volatile rock is no longer a gem cut in a cross (it read as a disabled-UI stamp): a red-hot core breaks out of the rock's
# face in a scorched vent, with a crown of short glowing red spikes round it, so the hazard is part of the rock itself
def hotcore(rock,d,r,rnd):
    p,nm=raycast(rock,d*6,-d)
    if p is None:return []
    q=nm.to_track_quat('Z','Y');out=[]
    def rough(o,st):
        tx=bpy.data.textures.new('n','CLOUDS');tx.noise_scale=.25;m=o.modifiers.new('d','DISPLACE');m.texture=tx;m.strength=st
    # a scorched, uneven vent sunk in the face
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=r*.95,location=p-nm*.06);v=bpy.context.active_object;v.scale=(1.1,.9,.28);v.rotation_euler=q.to_euler();rough(v,.12);v.data.materials.append(mat_socket());out.append(v)
    # the molten core inside it: lit, lumpy, hot orange in the middle (emission over a dark red body, so its shape still reads)
    mc=bpy.data.materials.new('core');mc.use_nodes=True;P=mc.node_tree.nodes['Principled BSDF'];k=hexc('#ff4418');P.inputs['Base Color'].default_value=[.35,.05,.02,1];P.inputs['Roughness'].default_value=.35;P.inputs['Emission Color'].default_value=k;P.inputs['Emission Strength'].default_value=2.4
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=r*.58,location=p-nm*.04);c=bpy.context.active_object;c.scale=(1.05,.9,.7);c.rotation_euler=q.to_euler();rough(c,.14);c.data.materials.append(mc);out.append(c)
    # jagged red spikes breaking out round the vent, each its own angle and length
    ms=bpy.data.materials.new('spike');ms.use_nodes=True;P=ms.node_tree.nodes['Principled BSDF'];k=hexc('#ff2a1e');P.inputs['Base Color'].default_value=[k[0]*.45,k[1]*.45,k[2]*.45,1];P.inputs['Roughness'].default_value=.12;P.inputs['Coat Weight'].default_value=1;P.inputs['Emission Color'].default_value=k;P.inputs['Emission Strength'].default_value=1.6
    t1=nm.orthogonal().normalized();t2=nm.cross(t1).normalized()
    for i,a in enumerate([.3,1.4,2.3,3.5,4.4,5.5]):
        a+=rnd.uniform(-.3,.3);rad=r*rnd.uniform(.7,.95);dv=(t1*math.cos(a)+t2*math.sin(a));base=p+dv*rad
        ax=(nm*1.0+dv*rnd.uniform(.5,1.1)).normalized();L=r*rnd.uniform(.6,1.25)
        bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=r*rnd.uniform(.16,.24),radius2=0,depth=L,location=base+ax*L*.38);o=bpy.context.active_object
        o.rotation_euler=ax.to_track_quat('Z','Y').to_euler();o.rotation_euler.rotate_axis('Z',rnd.uniform(0,6.28));o.data.materials.append(ms);out.append(o)
    return out
# v5r20: the special marker is a small 3D object on the rock's face instead of a flat lit gem (it read as a sticker): a power-up rock
# carries a charge canister (glass in the kind's colour between steel caps and rings, a hot core inside), a volatile rock a red
# canister with amber hazard caps, an ore rock a cluster of cut stargold crystals. Each sits half sunk, along the face.
def _cyl(r,d,loc,q,mat,v=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=loc);o=bpy.context.active_object;o.rotation_euler=q.to_euler();o.data.materials.append(mat)
    bv=o.modifiers.new('bv','BEVEL');bv.width=min(r,d)*.18;bv.segments=3;bv.limit_method='ANGLE'
    for f in o.data.polygons:f.use_smooth=True
    return o
def canister(rock,d,r,kind):
    p,nm=raycast(rock,d*6,-d)
    if p is None:return []
    up=Vector((0,0,1));t1=nm.cross(up);t1=t1.normalized() if t1.length>1e-3 else Vector((1,0,0))
    t1=(t1*math.cos(.35)+up*math.sin(.35)).normalized()   # a slight tilt, so it reads as a 3D object, not a badge
    q=t1.to_track_quat('Z','Y');rc=r*.5;L=r*2.1;c=p+nm*rc*.35;out=[]
    col={'p':'#5ae8b0','c':'#ff3b30'}[kind];capc={'p':'#c9d2e0','c':'#ffb020'}[kind]
    gl=bpy.data.materials.new('glass');gl.use_nodes=True;P=gl.node_tree.nodes['Principled BSDF'];k=hexc(col);P.inputs['Base Color'].default_value=[k[0]*.5,k[1]*.5,k[2]*.5,1];P.inputs['Roughness'].default_value=.1;P.inputs['Coat Weight'].default_value=1;P.inputs['Emission Color'].default_value=k;P.inputs['Emission Strength'].default_value=1.1
    hot=mat_emit(mix_hex(col,'#ffffff',.55),5.0);cap=mat_metal(capc);dark=mat_metal('#2a2f3a')
    out.append(_cyl(rc,L*.72,c,q,gl))
    out.append(_cyl(rc*.42,L*.6,c,q,hot,12))
    for s in (-1,1):
        out.append(_cyl(rc*1.14,L*.17,c+t1*s*L*.42,q,cap))
        out.append(_cyl(rc*.6,L*.08,c+t1*s*L*.54,q,dark,12))
        out.append(_cyl(rc*1.06,L*.05,c+t1*s*L*.2,q,cap if kind=='p' else dark))
    return out
def mix_hex(a,b,t):
    A=[int(a.lstrip('#')[i:i+2],16) for i in (0,2,4)];B=[int(b.lstrip('#')[i:i+2],16) for i in (0,2,4)];return '#%02x%02x%02x'%tuple(round(A[i]*(1-t)+B[i]*t) for i in range(3))
def nuggets(rock,d,r):
    p,nm=raycast(rock,d*6,-d)
    if p is None:return []
    g=bpy.data.materials.new('gold');g.use_nodes=True;P=g.node_tree.nodes['Principled BSDF'];k=hexc('#ffc14a');P.inputs['Base Color'].default_value=k;P.inputs['Metallic'].default_value=.6;P.inputs['Roughness'].default_value=.14;P.inputs['Coat Weight'].default_value=1;P.inputs['Emission Color'].default_value=k;P.inputs['Emission Strength'].default_value=.55
    t1=nm.orthogonal().normalized();t2=nm.cross(t1).normalized();out=[]
    for (a,b,s,tl) in [(0,0,1.0,.15),(.62,-.25,.72,-.5),(-.55,-.2,.66,.55),(.1,.55,.58,-.2)]:
        loc=p+t1*a*r+t2*b*r+nm*r*.12;ax=(nm+t1*tl+t2*tl*.4).normalized()
        bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r*.34*s,radius2=r*.2*s,depth=r*.55*s,location=loc+ax*r*.28*s);o=bpy.context.active_object;o.rotation_euler=ax.to_track_quat('Z','Y').to_euler();o.data.materials.append(g);out.append(o)
        bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r*.2*s,radius2=0,depth=r*.3*s,location=loc+ax*r*.7*s);o=bpy.context.active_object;o.rotation_euler=ax.to_track_quat('Z','Y').to_euler();o.data.materials.append(g);out.append(o)
    return out
def lights(rimc,keyc='#ffe2bc'):
    def area(name,loc,col,en,size):
        L=bpy.data.lights.new(name,'AREA');L.color=hexc(col)[:3];L.energy=en;L.size=size;o=bpy.data.objects.new(name,L);o.location=loc;bpy.context.scene.collection.objects.link(o)
        d=Vector((0,0,0))-Vector(loc);o.rotation_euler=d.to_track_quat('-Z','Y').to_euler();return o
    area('key',(-4,-5,5),keyc,950,3)
    area('fill',(5,-4,-1),'#8fa6d0',220,4)
    area('rimL',(-4.5,5,2.5),'#ffc27a',2100,2.5)   # v5r14: a warm rim on every rock
    area('rimR',(4.8,4,1),rimc,1100,2.5)
    area('top',(0,2,6),'#ffffff',260,3)
    area('cryrim',(1.5,6,4.5),'#e8fbff',2000,1.5)   # v5r23: twice the crystal rim light   # v5r17: a high back light that rims the crystal facets
def camera():
    c=bpy.data.cameras.new('cam');c.type='ORTHO';c.ortho_scale=4.6;o=bpy.data.objects.new('cam',c);bpy.context.scene.collection.objects.link(o)
    el=math.radians(18);o.location=(0,-10*math.cos(el),10*math.sin(el)+.25);o.rotation_euler=(math.pi/2-el,0,0);bpy.context.scene.camera=o
def build(job,mask=None):
    sc=reset();rnd=random.Random(job['seed']*13+7)
    rock=rock_mesh(job['seed']);rock.rotation_euler=(0,0,job.get('rz',0))
    pal=job['pal'];t=job['tier'];spec=job.get('spec','')
    objs={'rock':[rock],'band':[],'cry':[],'mark':[]}
    global ICE,GOLD;ICE=pal.get('ice',0);GOLD=pal.get('gold',0)
    mr=mat_rock(pal['body'],spec);rock.data.materials.append(mr)
    bpy.context.view_layer.update()
    if t>=2:
        mm=mat_gun(pal['band'])   # v5r25: a dark gunmetal strap with the stop's tint (the bright steel strap outshone the core)
        for ang,tilt in [(math.radians(-24),math.radians(-28))]:   # v5r17: one strap, running one way round the rock on a slant (two read as a parcel's cross)
            b=band(rock,ang,tilt,.86,1.12);   # v5r24: a broad strap so t2 reads at 40 px; v5r23: .76
            b.data.materials.clear();b.data.materials.append(mm);objs['band'].append(b)
            r2=band(rock,ang,tilt,.22,1.155);r2.name='band-ridge';r2.data.materials.clear();r2.data.materials.append(mat_gun(pal['band'],1.55));objs['band'].append(r2)   # v5r25: the ridge a step lighter than the strap (a soft highlight line, not white)
            bpy.context.view_layer.update()
            objs['band']+=rivets(b,ang,tilt,5,mat_steel('#b8c2d0'),.16)   # v5r25: light steel rivets on the dark strap   # v5r24: big dark gunmetal rivets on the bright strap (contrast at 40 px)
    if t>=3:
        cm=mat_crys(pal['crys'])
        for d,l,r in [((-.06,-.55,1),.9,.27),((.4,-.6,.8),.66,.23),((-.48,-.5,.75),.62,.21)]:   # v5r24: three big faceted crystals (four small ones blurred into one cyan patch)   # v5r21: shorter and leaning toward the camera, so the cluster stays inside the tile   # v5r14: a short cluster on the crown, not a ring of spikes
            o=crystal(rock,Vector(d).normalized(),l,r,cm,rnd)
            if o:objs['cry'].append(o)
    if GOLD:   # v5r32: two small gold nuggets breaking out of the face
        objs['mark']=nuggets(rock,Vector((.35,-1,.25)).normalized(),.42)+nuggets(rock,Vector((-.55,-1,-.2)).normalized(),.3)
    if spec in SPEC:   # v5r14: the special marker, the same for every special kind: a lit gem in a steel bezel on the rock's face
        dm=Vector((-.2,-1,.12)).normalized()
        objs['mark']=nuggets(rock,dm,.78) if spec=='v' else canister(rock,dm,.5,spec)   # v5r20 (was the glyph gem / hot core)
    dmg=job.get('dmg',0)
    if dmg:   # v5r20: a hit knocks a chunk out of the silhouette (upper right; a second one lower left on the second hit) and darkens the rock ~15% per hit
        crnd=random.Random(job['seed']*31+dmg);mi=mat_rock(pal['body'],spec);_dark(mi,.22)
        cuts=[((1.2,-.35,.42),.6+.08*(dmg-1))]+([((-1.25,-.4,.28),.5)] if dmg>=2 else [])
        for (x,y,z),r in cuts:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=r,location=(x,y,z));cut=bpy.context.active_object
            for v in cut.data.vertices:v.co*=crnd.uniform(.78,1.18)
            cut.scale=(1,1.6,.85);cut.data.materials.append(mi);cut.hide_render=True
            for o in objs['rock']+[b for b in objs['band'] if b.name.startswith('band')]:
                md=o.modifiers.new('chunk','BOOLEAN');md.operation='DIFFERENCE';md.object=cut;md.solver='EXACT'
                try:md.material_mode='TRANSFER'
                except Exception:pass
                bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='chunk')
            # rivets and crystals inside a chunk go with it
            for k in ('band','cry'):
                keep=[]
                for o in objs[k]:
                    if (o.location-Vector((x,y,z))).length<r*1.05 and not o.name.startswith('band'):bpy.data.objects.remove(o)
                    else:keep.append(o)
                objs[k]=keep
            bpy.data.objects.remove(cut)
        _dark(mr,.7**dmg)   # ~15% darker on screen per hit (linear .7 ~ sRGB .85)
    camera();lights(pal['rim'])
    if mask:
        H=mat_hold();W=mat_emit('#ffffff',1)
        for k,L in objs.items():
            for o in L:
                o.data.materials.clear();o.data.materials.append(W if k==mask else H)
        sc.cycles.samples=8;sc.cycles.use_denoising=False
        for o in bpy.data.objects:
            if o.type=='LIGHT':o.hide_render=True
    return sc
for job in JOBS:
    for mask in ([] if job.get('only') else [None])+job.get('masks',[]):
        fn=os.path.join(OUT,job['name']+('' if not mask else '-m'+mask)+'.png')
        if os.path.exists(fn):continue
        sc=build(job,mask);sc.render.filepath=fn;bpy.ops.render.render(write_still=True);print('done',fn,flush=True)
