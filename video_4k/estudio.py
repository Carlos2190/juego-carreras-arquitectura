"""Video 4K del Camaro en estudio. Lo usa hacer_video.cmd: MOTOR ESCALA MUESTRAS SALIDA cuadros."""
import bpy, math, sys, time, os
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]
ENG,PCT,SPP,OUT=A[0],int(A[1]),int(A[2]),A[3]
FR=[]
for a in A[4:]:
    if '-' in a: x,y=a.split('-'); FR+=range(int(x),int(y)+1)
    else: FR.append(int(a))
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'camaro.blend'))
D,S=bpy.data,bpy.context.scene
for o in [o for o in D.objects if o.type in('LIGHT','CAMERA') or o.name=='Suelo']: D.objects.remove(o)
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def setm(name,**k):
    b=bsdf(D.materials[name])
    for a,v in k.items():
        s=b.inputs[a.replace('_',' ')]
        s.default_value=v
    return b
for m in ('material',):
    setm(m,Metallic=.0,Roughness=.28,Coat_Weight=1,Coat_Roughness=.045,Coat_IOR=1.6,Specular_IOR_Level=.5)
setm('black_glass',Metallic=0,Roughness=.03,Coat_Weight=1,Coat_Roughness=.02)
tb=setm('tyre',Metallic=0,Roughness=.6)
for l in list(tb.inputs['Base Color'].links): D.materials['tyre'].node_tree.links.remove(l)
tb.inputs['Base Color'].default_value=(.011,.011,.012,1)
setm('wheel',Metallic=.75,Roughness=.24)
setm('misc',Metallic=0,Roughness=.42)
setm('badges',Metallic=.9,Roughness=.18)
for m in ('int1','mat01','mat02','mat03','mat04','mat05','mat06','material_18','phong9'): setm(m,Metallic=0,Roughness=.7,Specular_IOR_Level=.2)
g=setm('glass',Transmission_Weight=0,Alpha=.30,Roughness=.02,Metallic=0)
g.inputs['Base Color'].default_value=(.004,.005,.006,1)
for l in list(D.materials['material'].node_tree.links):
    if l.to_socket.name=='Emission Color': D.materials['material'].node_tree.links.remove(l)
setm('material',Emission_Strength=0)
nt=D.materials['material'].node_tree; g=nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value=1.3
s=bsdf(D.materials['material']).inputs['Base Color']; src=s.links[0].from_socket; nt.links.new(src,g.inputs[0]); nt.links.new(g.outputs[0],s)
LB=bsdf(D.materials['lights'])
def key(o,p,vals,interp='BEZIER'):
    for f,v in vals:
        setattr(o,p,v); o.keyframe_insert(p,frame=f)
for f,v in ((1,.0),(30,.0),(36,2.4),(40,.7),(46,2.8),(360,2.8)):
    LB.inputs['Emission Strength'].default_value=v; LB.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
# suavizar: el modelo es de juego y a 4K se le notan los lados
def smooth(o):
    import bmesh
    me=o.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4)
    mid=[v for v in bm.verts if abs((o.matrix_world@v.co).x)<.009]
    if 'material' in [m.name for m in me.materials if m]: bmesh.ops.remove_doubles(bm,verts=mid,dist=.013)
    bmesh.ops.join_triangles(bm,faces=[f for f in bm.faces if len(f.verts)==3],angle_face_threshold=.45,angle_shape_threshold=.9,cmp_uvs=True)
    cr=bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for e in bm.edges:
        hard=len(e.link_faces)!=2 or e.calc_face_angle(3)>math.radians(32)
        e[cr]=1. if hard else 0.; e.smooth=not hard
    for f in bm.faces: f.smooth=True
    bm.to_mesh(me); bm.free()
    a=me.attributes.get('custom_normal')
    if a: me.attributes.remove(a)
    s=o.modifiers.new('S','SUBSURF'); s.levels=s.render_levels=2; s.boundary_smooth='ALL'
if os.environ.get('SUAVE','1')=='1':
    done=set()
    for o in list(D.objects):
        if o.type=='MESH' and o.data not in done and any(m and m.name in('tyre','wheel','material') for m in o.data.materials): done.add(o.data); smooth(o)
# piso pulido oscuro
bpy.ops.mesh.primitive_plane_add(size=120); fl=bpy.context.object
m=D.materials.new('Piso'); m.use_nodes=True; fl.data.materials.append(m); b=bsdf(m); n=m.node_tree.nodes; L=m.node_tree.links
b.inputs['Base Color'].default_value=(.012,.013,.016,1); b.inputs['Specular IOR Level'].default_value=.6
tx=n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value=1.3; tx.inputs['Detail'].default_value=8
co=n.new('ShaderNodeTexCoord'); L.new(co.outputs['Object'],tx.inputs['Vector'])
mr=n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value,mr.inputs['From Max'].default_value=.35,.7
mr.inputs['To Min'].default_value,mr.inputs['To Max'].default_value=.10,.17
L.new(tx.outputs[0],mr.inputs['Value']); L.new(mr.outputs[0],b.inputs['Roughness'])
W=S.world=D.worlds.new('N'); W.use_nodes=True
bg=next(x for x in W.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.02,.03,.05,1); bg.inputs[1].default_value=.18
def area(name,loc,target,sx,sy,e,col=(1,1,1)):
    o=D.objects.new(name,D.lights.new(name,'AREA')); d=o.data; d.shape,d.size,d.size_y,d.energy,d.color='RECTANGLE',sx,sy,e,col
    o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(o); return o
top=area('Techo',(0,0,3.6),(0,0,0),1.5,6.0,120)
l1=area('TiraIzq',(-3.6,0,2.0),(0,0,.6),6.5,.35,150,(.80,.89,1))
l2=area('TiraDer',(3.6,0,2.0),(0,0,.6),6.5,.35,150,(1,.90,.80))
back=area('Contra',(0,8,3.4),(0,0,.9),7,1.6,300,(.65,.80,1))
front=area('Frente',(0,-7.0,2.7),(0,-1,.6),10,.9,260)
# barrido de luz del comienzo
sw=area('Barrido',(0,-6,3),(0,0,.4),4,.35,420); key(sw,'location',((1,(0,-6.5,2.6)),(72,(0,5,3.2))))
for o,v in ((top,120),(l1,150),(l2,150),(back,300),(front,260)):
    key(o.data,'energy',((1,v*.02),(24,v*.06),(66,v)))
# estas luces iluminan solo el carro: asi no se ven reflejadas en el piso
rc=D.collections.new('Carro')
for o in D.objects:
    if o.type=='MESH' and o is not fl: rc.objects.link(o)
# el techo no se refleja en los vidrios: quemaba el parabrisas
rv=D.collections.new('SinVidrio'); rv.objects.link(fl)
for o in rc.objects:
    if not any(m and 'glass' in m.name for m in o.data.materials): rv.objects.link(o)
top.light_linking.receiver_collection=rv
for o in (l1,l2,front,sw,back): o.light_linking.receiver_collection=rc
# camaras: (inicio, fin, pos0, pos1, mira0, mira1, lente0, lente1, diafragma)
P=[(1,78,(-2.9,-5.2,.62),(-2.1,-4.9,.55),(-.25,-2.0,.62),(-.15,-2.0,.60),62,62),
   (79,150,(-7.4,-2.2,.75),(-7.4,1.5,.85),(0,-.7,.62),(0,.5,.66),43,43),
   (151,210,(-2.55,-3.3,.48),(-3.0,-2.55,.55),(-.85,-1.5,.46),(-.9,-1.35,.46),70,70),
   (211,276,(2.6,5.4,1.05),(1.0,5.8,.85),(.35,2.0,.72),(.0,2.0,.72),60,60),
   (277,360,(4.6,-6.4,1.25),(1.5,-8.3,1.9),(0,-.35,.58),(0,-.2,.55),56,52)]
for i,(a,z,p0,p1,t0,t1,f0,f1) in enumerate(P):
    c=D.objects.new(f'Cam{i}',D.cameras.new(f'Cam{i}')); S.collection.objects.link(c)
    t=D.objects.new(f'Mira{i}',None); S.collection.objects.link(t)
    key(c,'location',((a,p0),(z,p1))); key(t,'location',((a,t0),(z,t1)))
    for o in (c,t):
        for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            for kp in fc.keyframe_points: kp.interpolation='LINEAR'
    k=c.constraints.new('TRACK_TO'); k.target=t; k.track_axis,k.up_axis='TRACK_NEGATIVE_Z','UP_Y'
    c.data.lens=f0; c.data.dof.use_dof=True; c.data.dof.focus_object=t; c.data.dof.aperture_fstop=(5.6,8,5.6,6.3,9)[i]
    S.timeline_markers.new(f'c{i}',frame=a).camera=c
S.camera=D.objects['Cam0']
S.frame_start,S.frame_end,S.render.fps=1,360,24
R=S.render; R.resolution_x,R.resolution_y,R.resolution_percentage=3840,2160,PCT
R.image_settings.file_format='JPEG' if OUT.endswith('j') else 'PNG'; R.image_settings.quality=97
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.6
if ENG=='E':
    R.engine='BLENDER_EEVEE'; e=S.eevee; e.taa_render_samples=SPP; e.use_raytracing=True
    e.ray_tracing_options.resolution_scale='1'
    o=D.objects.new('Prb',D.lightprobes.new('Prb','PLANE')); o.location=(0,0,.002); o.scale=(9,9,1); S.collection.objects.link(o)
else:
    R.engine='CYCLES'; c=S.cycles; c.samples=SPP; c.use_denoising=True; c.use_adaptive_sampling=True; c.adaptive_threshold=.03
    # tarjeta grafica si la hay; si no, el procesador
    pref=bpy.context.preferences.addons['cycles'].preferences; gpu=None
    for kind in ('OPTIX','CUDA','HIP','ONEAPI'):
        try: pref.compute_device_type=kind
        except TypeError: continue
        pref.refresh_devices(); found=[d for d in pref.devices if d.type==kind]
        if found:
            for d in pref.devices: d.use=d.type==kind
            gpu=kind; c.device='GPU'; c.denoising_use_gpu=True; break
    print('MOTOR',gpu or 'CPU',[d.name for d in pref.devices if d.use] if gpu else '',flush=True)
    c.max_bounces,c.diffuse_bounces,c.glossy_bounces,c.transmission_bounces,c.transparent_max_bounces=5,1,3,2,6
    c.sample_clamp_indirect=3; c.caustics_reflective=c.caustics_refractive=False; c.denoising_prefilter='FAST'
    c.denoising_quality='BALANCED' if 'BALANCED' in c.bl_rna.properties['denoising_quality'].enum_items else 'HIGH'
    R.use_persistent_data=False; c.use_auto_tile=True; c.tile_size=1024
if os.environ.get('BORDE'):
    R.use_border=R.use_crop_to_border=True; R.border_min_x,R.border_max_x,R.border_min_y,R.border_max_y=map(float,os.environ['BORDE'].split(','))
for f in FR:
    p=f"{OUT}/{f:04d}"
    ext='.jpg' if R.image_settings.file_format=='JPEG' else '.png'
    if os.path.exists(p+ext) and len(FR)>8: continue
    S.frame_set(f); R.filepath=OUT+'/_tmp'; t0=time.time(); bpy.ops.render.render(write_still=True); os.replace(OUT+'/_tmp'+ext,p+ext); print('CUADRO',f,round(time.time()-t0,1),'s',flush=True)
