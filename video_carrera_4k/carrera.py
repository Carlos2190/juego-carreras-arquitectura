"""Video 4K de la carrera en Japon. Lo usa hacer_video.cmd: ESCALA MUESTRAS SALIDA cuadros."""
import bpy, math, sys, time, os, random
import numpy as np
from mathutils import Vector, Matrix, noise
A=sys.argv[sys.argv.index('--')+1:]
PCT,SPP,OUT=int(A[0]),int(A[1]),A[2]
FR=[]
for a in A[3:]:
    x,_,y=a.partition('-'); FR+=range(int(x),int(y or x)+1)
HERE=os.path.dirname(os.path.abspath(__file__)); BASE=os.path.dirname(HERE)
# el Camaro sale igual que en camaro_4k.mp4: se usa la misma preparacion de estudio.py
src=os.path.join(BASE,'video_4k','estudio.py'); keep=sys.argv; sys.argv=['x','--','C','100','16','x','1']
exec(compile(open(src,encoding='utf-8').read().split('# piso pulido oscuro')[0],src,'exec'),{'__name__':'camaro','__file__':src}); sys.argv=keep
D,S=bpy.data,bpy.context.scene
rnd=random.Random(7); rng=np.random.default_rng(7); N=480
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
lm=D.materials['lights']; lm.node_tree.animation_data_clear(); bsdf(lm).inputs['Emission Strength'].default_value=2.8
bpy.context.view_layer.update()

# ---------- materiales ----------
def mat(name,col=(.5,.5,.5),rough=.6,metal=0,emit=0,coat=0,alpha=1):
    m=D.materials.new(name); m.use_nodes=True; b=bsdf(m)
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Alpha'].default_value=alpha
    if emit: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    return m
class G:
    """Atajo para armar nodos."""
    def __init__(s,m): s.t=m.node_tree; s.b=bsdf(m)
    def n(s,kind,ins={},**props):
        x=s.t.nodes.new('ShaderNode'+kind)
        for k,v in props.items(): setattr(x,k,v)
        for k,v in ins.items():
            if hasattr(v,'is_output'): s.t.links.new(v,x.inputs[k])
            else: x.inputs[k].default_value=v
        return x
    def math(s,op,a,b=0.): return s.n('Math',{0:a,1:b},operation=op).outputs[0]
    def noise(s,vec,scale,detail=4): return s.n('TexNoise',{'Vector':vec,'Scale':scale,'Detail':detail}).outputs[0]
    def ramp(s,fac,stops,interp='LINEAR'):
        r=s.n('ValToRGB',{0:fac}); c=r.color_ramp; c.interpolation=interp
        while len(c.elements)<len(stops): c.elements.new(.5)
        for i,(p,_) in enumerate(stops): c.elements[i].position=p
        for i,(p,col) in enumerate(stops): c.elements[i].color=(*col,1)
        return r.outputs[0]
    def set(s,name,sock): s.t.links.new(sock,s.b.inputs[name])
    def bump(s,h,strength,dist): s.set('Normal',s.n('Bump',{'Height':h,'Strength':strength,'Distance':dist}).outputs[0])
    def uv(s,sx=1,sy=1):
        return s.n('Mapping',{0:s.n('TexCoord').outputs['UV'],'Scale':(sx,sy,1)}).outputs[0]
    def pos(s): return s.n('NewGeometry').outputs['Position']
def haze(m,far=5200,col=(.50,.63,.82)):
    g=G(m); out=next(n for n in g.t.nodes if n.type=='OUTPUT_MATERIAL'); s0=out.inputs[0].links[0].from_socket
    d=g.n('CameraData').outputs['View Distance']; f=g.math('SUBTRACT',1.,g.math('EXPONENT',g.math('DIVIDE',d,-far)))
    e=g.n('Emission',{0:(*col,1),1:.85}).outputs[0]; g.t.links.new(g.n('MixShader',{0:f,1:s0,2:e}).outputs[0],out.inputs[0])

asph=mat('Asfalto',rough=.8); g=G(asph)
v=g.uv(); f=g.math('ADD',g.math('MULTIPLY',g.noise(g.uv(1.1,.012),1,5),.7),g.math('MULTIPLY',g.noise(v,.35,6),.3))
c=g.ramp(f,[(.32,(.026,.027,.029)),(.5,(.058,.058,.06)),(.7,(.088,.086,.084))]); sp=g.ramp(g.noise(v,55,3),[(.35,(.6,.6,.6)),(.7,(1.35,1.35,1.35))])
g.set('Base Color',g.n('VectorMath',{0:c,1:sp},operation='MULTIPLY').outputs[0]); g.bump(g.noise(v,70,4),.45,.006)
g.set('Roughness',g.ramp(f,[(.3,(.55,)*3),(.7,(.85,)*3)]))
run=mat('Escape',rough=.85); g=G(run); g.set('Base Color',g.ramp(g.noise(g.uv(),.5,8),[(.3,(.10,.105,.11)),(.7,(.17,.17,.17))])); g.bump(g.noise(g.uv(),60,3),.35,.005)
grass=mat('Pasto',rough=.9); g=G(grass); p=g.pos()
g.set('Base Color',g.ramp(g.math('ADD',g.math('MULTIPLY',g.noise(p,.08,5),.5),g.math('MULTIPLY',g.noise(p,9,6),.5)),[(.3,(.018,.045,.008)),(.52,(.05,.105,.018)),(.7,(.11,.15,.035))])); g.bump(g.noise(p,30,5),.9,.05)
white=mat('Linea',(.78,.78,.76),.55); steel=mat('Acero',(.45,.46,.48),.35,.9); dark=mat('Oscuro',(.02,.021,.024),.4); conc=mat('Concreto',(.38,.37,.35),.85)
g=G(conc); g.set('Base Color',g.ramp(g.noise(g.pos(),.8,8),[(.3,(.29,.285,.27)),(.7,(.45,.44,.42))]))
redm=mat('Rojo',(.55,.012,.012),.4,coat=.4); blue=mat('Azul',(.01,.05,.30),.4,coat=.4); verm=mat('Bermellon',(.62,.07,.015),.45,coat=.3)
lead=mat('Led',(1,.78,.25),emit=5); ledw=mat('LedB',(1,1,1),emit=3.2); black=mat('Negro',(.008,.008,.009),.5)
kerb=mat('Piano',rough=.5); g=G(kerb); y=g.n('SeparateXYZ',{0:g.uv(1,.5)}).outputs[1]
g.set('Base Color',g.ramp(g.math('FRACT',y),[(0,(.55,.012,.012)),(.5,(.75,.75,.73))],'CONSTANT'))
chk=mat('Cuadros',rough=.55); g=G(chk); g.set('Base Color',g.n('TexChecker',{'Vector':g.uv(),'Color1':(.8,.8,.8,1),'Color2':(.01,.01,.01,1),'Scale':2.}).outputs[0])

# ---------- mallas ----------
def obj(name,v,f,mats,mi=None,uv=None,smooth=False,link=True):
    me=D.meshes.new(name); me.from_pydata([tuple(p) for p in v],[],f)
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if uv is not None:
        l=me.uv_layers.new(name='UV'); idx=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',idx); l.data.foreach_set('uv',np.asarray(uv,np.float32)[idx].ravel())
    if smooth: me.shade_smooth()
    me.update(); o=D.objects.new(name,me)
    if link: S.collection.objects.link(o)
    return o
class B:
    """Junta cajas, tubos y esferas en una sola malla."""
    def __init__(s): s.v=[]; s.f=[]; s.m=[]
    def add(s,v,f,m): n=len(s.v); s.v+=[tuple(p) for p in v]; s.f+=[tuple(i+n for i in q) for q in f]; s.m+=[m]*len(f)
    def box(s,c,h,m=0,rot=None):
        v=[Vector((x*h[0],y*h[1],z*h[2])) for x in(-1,1) for y in(-1,1) for z in(-1,1)]
        if rot is not None: v=[rot@p for p in v]
        s.add([p+Vector(c) for p in v],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m)
    def tube(s,path,rad,m=0,k=10):
        path=[Vector(p) for p in path]; v=[]; f=[]; n=len(path)
        for i,p in enumerate(path):
            d=(path[min(i+1,n-1)]-path[max(i-1,0)]).normalized(); r=rad[i] if isinstance(rad[i],tuple) else (rad[i],)*2
            x=Vector((1,0,0)); x=(x-d*x.dot(d)); x=x.normalized() if x.length>.2 else (Vector((0,1,0))-d*d.y).normalized(); y=d.cross(x)
            v+=[p+x*math.cos(t)*r[0]+y*math.sin(t)*r[1] for t in (2*math.pi*j/k for j in range(k))]
        for i in range(n-1): f+=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for j in range(k)]
        f+=[tuple(range(k-1,-1,-1)),tuple(range((n-1)*k,n*k))]; s.add(v,f,m)
    def ball(s,c,r,m=0,k=12,h=8,fn=None):
        v=[]; f=[]
        for i in range(h+1):
            a=math.pi*(i+.02*(i==0)-.02*(i==h))/h
            for j in range(k):
                t=2*math.pi*j/k; p=Vector((math.sin(a)*math.cos(t)*r[0],math.sin(a)*math.sin(t)*r[1],math.cos(a)*r[2]))
                v.append((fn(p) if fn else p)+Vector(c))
        for i in range(h): f+=[(i*k+j,(i+1)*k+j,(i+1)*k+(j+1)%k,i*k+(j+1)%k) for j in range(k)]
        f+=[tuple(range(k)),tuple(range((h+1)*k-1,h*k-1,-1))]; s.add(v,f,m)
    def make(s,name,mats,smooth=False,link=True): return obj(name,s.v,s.f,mats,s.m,smooth=smooth,link=link)
def cloud(name,pts,child):
    """Repite child en cada punto (instancias: casi no gasta memoria)."""
    o=obj(name,pts,[],white); o.instance_type='VERTS'; o.show_instancer_for_render=False
    if child.name not in S.collection.objects: S.collection.objects.link(child)
    child.parent=o; return o

# ---------- trazado: s = metros respecto a la meta, u = metros a la izquierda del piloto ----------
SS=np.arange(-900,601,1.); ang=np.radians(72)*(lambda t:t*t*(3-2*t))(np.clip((-215-SS)/215,0,1))
dx,dy=-np.sin(ang),-np.cos(ang); X=np.concatenate([[0],np.cumsum((dx[1:]+dx[:-1])/2)]); Y=np.concatenate([[0],np.cumsum((dy[1:]+dy[:-1])/2)]); X-=X[900]; Y-=Y[900]
def P(s,u=0,z=0):
    a=np.interp(s,SS,ang); return Vector((np.interp(s,SS,X)+math.cos(a)*u,np.interp(s,SS,Y)-math.sin(a)*u,z))
def yaw(s): return -float(np.interp(s,SS,ang))
def strip(name,s0,s1,prof,m,ds=2.):
    ss=np.linspace(s0,s1,max(2,int((s1-s0)/ds)+1)); k=len(prof); v=[]; uv=[]
    for s in ss:
        for u,z in prof: v.append(P(s,u,z)); uv.append((u,s))
    return obj(name,v,[(i*k+j,i*k+j+1,(i+1)*k+j+1,(i+1)*k+j) for i in range(len(ss)-1) for j in range(k-1)],m,uv=uv)
strip('Pista',-880,560,[(-7.3,0),(7.3,0)],asph)
for a in (-1,1):
    strip('Borde',-880,560,sorted([(a*6.95,.004),(a*7.12,.004)]),white)
    strip('Escape',-222,560,sorted([(a*7.3,-.002),(a*(10.7 if a<0 else 13),-.002)]),run)
    strip('Piano',-450,-222,sorted([(a*7.15,.005),(a*7.5,.03),(a*8.2,.045),(a*8.3,-.03)]),kerb,1)
strip('Meta',-.75,.75,[(-7,.006),(7,.006)],chk)
for i in range(1,14):
    for a in (-3.2,3.2): strip('Cajon',-8*i-(4 if a>0 else 0)-.1,-8*i-(4 if a>0 else 0)+.1,[(a-1.3,.005),(a+1.3,.005)],white)
FUJI=Vector((math.sin(math.radians(25))*2700,math.cos(math.radians(25))*2700,0))
def ground(x,y):
    c=[(X[i],Y[i]) for i in range(0,1501,60)]; d=min(math.hypot(x-a,y-b) for a,b in c)
    k=min(max((d-110)/500,0),1); r=noise.fractal(Vector((x,y,0))*.0032,1,2,6)
    gap=1-.75*math.exp(-((math.atan2(x,y)-math.radians(25))/.22)**2)      # valle por donde se ve el Fuji
    return -.06+k*k*(3-2*k)*(62+75*r)*gap
hill=mat('Bosque',rough=.95); g=G(hill); p=g.pos()
g.set('Base Color',g.ramp(g.math('ADD',g.math('MULTIPLY',g.noise(p,.02,6),.45),g.math('MULTIPLY',g.noise(p,.22,6),.55)),[(.33,(.010,.028,.010)),(.5,(.028,.062,.018)),(.66,(.065,.10,.03))])); g.bump(g.noise(p,.25,8),1,3.)
haze(hill); haze(grass)
n=150; gx=np.sinh(np.linspace(-3.1,3.1,n))*170+60; gy=np.sinh(np.linspace(-3.1,3.1,n))*170+60; H=np.array([[ground(x,y) for x in gx] for y in gy])
fc=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)]
obj('Terreno',[(gx[i],gy[j],H[j,i]) for j in range(n) for i in range(n)],fc,[grass,hill],[int(H[q[0]//n,q[0]%n]>.6) for q in fc],smooth=True)
fm=mat('Fuji',rough=.9); g=G(fm); p=g.pos(); z=g.n('SeparateXYZ',{0:p}).outputs[2]
g.set('Base Color',g.ramp(g.math('ADD',g.math('DIVIDE',z,760.),g.math('MULTIPLY',g.math('SUBTRACT',g.noise(p,.012,8),.5),.75)),[(.0,(.035,.06,.04)),(.42,(.06,.065,.085)),(.50,(.16,.17,.21)),(.56,(.86,.88,.92))])); haze(fm,6500)
v=[]; nr,nt=90,240
for i in range(nr):
    for j in range(nt):
        r=(i/(nr-1))**1.2; t=2*math.pi*j/nt; q=noise.fractal(Vector((math.cos(t)*3.2,math.sin(t)*3.2,r*1.5)),1,2,6)
        h=690*(1-r)**2.15*(1+.10*q*min(1,r*6)); h=min(h,655+8*q); v.append(FUJI+Vector((math.cos(t)*r*2050,math.sin(t)*r*2050,h-6)))
obj('Fuji',v,[(i*nt+j,(i+1)*nt+j,(i+1)*nt+(j+1)%nt,i*nt+(j+1)%nt) for i in range(nr-1) for j in range(nt)],fm,smooth=True)

# ---------- cielo y sol ----------
sd=Vector((.52,-.70,.62)).normalized(); W=S.world=D.worlds.new('Cielo'); W.use_nodes=True; t=W.node_tree; bg=next(x for x in t.nodes if x.type=='BACKGROUND')
class GW(G):
    def __init__(s,t): s.t=t
g=GW(t); co=g.n('TexCoord').outputs['Generated']; z=g.n('SeparateXYZ',{0:co}).outputs[2]
sky=g.ramp(z,[(0,(.62,.72,.86)),(.10,(.40,.57,.84)),(.35,(.15,.32,.68)),(1,(.05,.14,.42))])
pr=g.n('VectorMath',{0:co,1:g.n('CombineXYZ',{0:g.math('ADD',z,.12),1:g.math('ADD',z,.12),2:1.}).outputs[0]},operation='DIVIDE').outputs[0]
cl=g.ramp(g.noise(pr,1.3,9),[(.50,(0,0,0)),(.72,(1,1,1))]); mx=g.n('Mix',{0:g.math('MULTIPLY',cl,.8),6:sky,7:(1.0,.97,.94,1)},data_type='RGBA').outputs[2]
t.links.new(mx,bg.inputs[0]); bg.inputs[1].default_value=.95
sun=D.objects.new('Sol',D.lights.new('Sol','SUN')); sun.data.energy=4.6; sun.data.angle=.012; sun.data.color=(1,.90,.76); sun.rotation_euler=sd.to_track_quat('Z','Y').to_euler(); S.collection.objects.link(sun)

# ---------- letreros ----------
FONT=D.fonts.load(os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts','YuGothB.ttc'))
def text(body,loc,size,rz,m,maxw=None):
    c=D.curves.new('T','FONT'); c.body=body; c.font=FONT; c.size=size; c.align_x,c.align_y='CENTER','CENTER'; c.extrude=.01; c.materials.append(m)
    o=D.objects.new('T',c); o.location=loc; o.rotation_euler=(math.pi/2,0,rz); S.collection.objects.link(o)
    if maxw:
        bpy.context.view_layer.update()
        if o.dimensions.x>maxw: c.size*=maxw/o.dimensions.x
    return o
R90=math.pi/2
strip('MuroIzq',-216,420,[(-10.7,0),(-10.7,1.05),(-11.0,1.05),(-11.0,0)],conc); strip('MuroDer',-190,420,[(13.3,0),(13.3,1.05),(13.0,1.05),(13.0,0)],conc)
b=B(); ads=['桜サーキット','頑張れ！','最速','日本 JAPAN','全開','カマロ CAMARO','勝利','富士の麓']; wh=mat('BlancoAd',(.8,.8,.78),.4)
for i in range(52):
    s=-205+i*6.5; q=[redm,wh,blue,black][i%4]; tx=[wh,redm,wh,lead][i%4]
    b.box(P(s,-10.68,.55),(.02,3.1,.42),i%4); text(ads[i%8],P(s,-10.64,.53),.62,R90,tx,5.4)
    b.box(P(s,12.98,.55),(.02,3.1,.42),(i+1)%4); text(ads[(i+3)%8],P(s,12.94,.53),.62,-R90,[wh,redm,wh,lead][(i+1)%4],5.4)
b.make('Anuncios',[redm,wh,blue,black])
b=B()   # malla de proteccion: postes y cables
for i in range(80): p=P(-214+i*6.5,-11.15); b.tube([p,p+Vector((0,0,3.4)),p+Vector((.5,0,3.9))],[.045]*3,0,8)
for z in (1.35,1.75,2.15,2.55,2.95,3.35): b.tube([P(-214,-11.1,z),P(300,-11.1,z)],[.009]*2,0,5)
b.make('Reja',[steel],True)
b=B()   # portico de meta
for a in (-1,1):
    for q in (-.6,.6): b.tube([P(q,a*11.6),P(q,a*11.6,8.2)],[.13]*2,0,12)
    for z in np.arange(.6,8,1.): b.tube([P(-.6,a*11.6,z),P(.6,a*11.6,z+.8)],[.05]*2,0,6)
b.box((0,0,7.1),(12,.62,1.05),1); b.box((0,0,8.22),(12.1,.7,.07),2); b.box((0,0,5.98),(12.1,.7,.07),2)
for i in range(48):
    for j in range(2):
        for y in (-.64,.64):
            if (i+j)%2 and abs(i-23.5)>16: b.box((-11.75+i*.5,y,6.6+j*.5+.25),(.25,.02,.25),3)
b.make('Portico',[steel,black,redm,wh])
for y,rz in ((-.68,0),(.68,math.pi)): text('ゴール  FINISH',(0,y,7.05),1.55,rz,ledw,14)
b=B(); b.box((-14.2,3,6.6),(2.6,.25,1.9),0); b.tube([(-14.2,3.1,0),(-14.2,3.1,5)],[.16]*2,1,10); b.make('Pantalla',[black,steel])
for o in (text('優勝',(-14.2,2.72,7.4),1.3,0,lead),text('1  CAMARO',(-14.2,2.72,6.2),.8,0,ledw)):   # el ganador sale al cruzar
    for f,h in ((0,True),(364,False)): o.hide_render=h; o.keyframe_insert('hide_render',frame=f); text('桜サーキット',(-14.2,2.72,5.3),.5,0,lead)

# ---------- publico ----------
def pick(name,cols,rough=.8):
    m=mat(name,rough=rough); g=G(m); k=len(cols); g.set('Base Color',g.ramp(g.math('FRACT',g.math('MULTIPLY',g.n('ObjectInfo').outputs['Random'],{'Ropa':1.,'Pantalon':7.3,'Piel':13.7,'Pelo':19.1}[name])),[(i/k,c) for i,c in enumerate(cols)],'CONSTANT')); return m
shirt=pick('Ropa',[(.62,.62,.6),(.42,.02,.02),(.02,.02,.025),(.02,.05,.18),(.55,.40,.14),(.60,.59,.55),(.05,.13,.09),(.52,.27,.30),(.16,.28,.42),(.22,.22,.24),(.03,.03,.035),(.66,.66,.65)])
g=G(shirt); b0=g.b.inputs['Base Color'].links[0].from_socket; oc=g.n('TexCoord').outputs['Object']; rr=g.n('ObjectInfo').outputs['Random']
st=g.math('MULTIPLY',g.math('GREATER_THAN',g.math('FRACT',g.math('MULTIPLY',g.n('SeparateXYZ',{0:oc}).outputs[2],13.)),.62),g.math('GREATER_THAN',g.math('FRACT',g.math('MULTIPLY',rr,37.7)),.74))
g.set('Base Color',g.n('Mix',{0:st,6:b0,7:(.6,.6,.58,1)},data_type='RGBA').outputs[2]); g.bump(g.noise(oc,14,4),.55,.03)
pants=pick('Pantalon',[(.02,.03,.07),(.015,.015,.018),(.25,.20,.13),(.05,.08,.15),(.12,.12,.13)])
skin=pick('Piel',[(.58,.34,.22),(.50,.28,.17),(.64,.40,.27),(.42,.22,.13)],.5); bsdf(skin).inputs['Subsurface Weight'].default_value=0
hair=pick('Pelo',[(.008,.006,.005),(.015,.009,.006),(.035,.016,.008),(.006,.006,.008)],.45); eye=mat('Ojo',(.01,.008,.008),.15); lip=mat('Boca',(.25,.05,.045),.5)
flagm=mat('Bandera',(.8,.8,.78),.7); redc=mat('Sol rojo',(.6,.008,.02),.7); PM=[shirt,pants,skin,hair,eye,lip,flagm,redc,black,redm,wh]
def person(kind,ph,female,cap,seed):
    r=random.Random(seed); wd=.90 if female else 1.; b=B(); lean=r.uniform(-.02,.03)
    for a in (-1,1):
        b.tube([(a*.085,0,.97),(a*.10,0,.80),(a*.10,-.015,.5),(a*.105,.01,.28),(a*.105,.015,.07)],[(.092,.10),(.088,.092),(.062,.066),(.056,.06),(.05,.055)],1,10)
        b.ball((a*.108,-.045,.045),(.047,.125,.05),8 if seed%2 else 10,10,6)
    b.tube([(0,0,.80),(0,0,.90),(0,0,1.0)],[(.10,.09),(.160,.108),(.142,.10)],1,14)
    fat=r.uniform(.94,1.12); hw=.155 if female else .150
    b.tube([(0,0,.905),(0,0,.915),(0,0,.97),(0,-.004,1.09),(0,-.010,1.24),(0,-.006,1.35),(0,.0,1.425),(0,.004,1.465),(0,.006,1.485)],[(.12,.08),(hw*fat+.012,.112*fat),(hw*fat+.004,.110*fat),((.122 if female else .138)*fat,.098*fat),(.165*wd,.116),(.182*wd,.106),(.150*wd,.086),(.085,.066),(.060,.056)],0,18)
    b.tube([(0,.004,1.462),(0,.0,1.497)],[(.068,.066),(.060,.060)],0,14)
    if seed%3==1: b.tube([(-.13,-.075,.98),(-.02,-.125,1.2),(.10,-.09,1.40)],[(.018,.012)]*3,8,6)
    b.tube([(0,.008,1.47),(0,0,1.60)],[.052,.05],2,10)
    def face(p):
        q=p.copy(); fr=max(0,-q.y/.098)
        if q.z<-.03: q.x*=1-.28*min(1,(-q.z-.03)/.09)
        if fr>.8 and abs(q.x)<.022 and -.045<q.z<.03: q.y-=.020*(1-abs(q.x)/.022)
        return q
    hc=Vector((0,-.012+lean,1.675)); b.ball(hc,(.077,.098,.118),2,20,16,face)
    for a in (-1,1):
        b.ball(hc+Vector((a*.077,.008,-.005)),(.012,.022,.032),2,8,6); b.ball(hc+Vector((a*.030,-.089,.018)),(.0135,.008,.0075),4,8,6)
        b.box(hc+Vector((a*.031,-.091,.040)),(.016,.004,.0035),3)
    b.ball(hc+Vector((0,-.086,-.052)),(.024,.010,.013 if kind!='fono' else .006),5,10,6)
    def cut(p):
        q=p.copy()
        if q.y<-.02 and q.z<.055: q.y=-.02+(q.y+.02)*.15; q.x*=.99
        if not female and q.z<-.03: q.z=-.03+(q.z+.03)*.35; q.x*=.93; q.y*=.95
        return q
    b.ball(hc+Vector((0,.010,.014)),(.086,.104,.121),3,20,14,cut)
    if female: b.tube([hc+Vector((0,.06,.03)),hc+Vector((0,.085,-.10)),hc+Vector((0,.08,-.24))],[(.075,.045),(.082,.04),(.055,.022)],3,12)
    if cap:
        b.ball(hc+Vector((0,.006,.052)),(.091,.110,.088),9 if seed%2 else 10,18,8,lambda p:Vector((p.x,p.y,max(p.z,-.005)))); b.box(hc+Vector((0,-.135,.050)),(.062,.055,.005),9 if seed%2 else 10)
    w=.5+.5*ph   # ph -1..1: las dos puntas del movimiento de los brazos
    def arm(a,el,ha):
        sh=Vector((a*.178*wd,0,1.415)); el,ha=Vector(el),Vector(ha); mid=(sh+el)/2; long=seed%3==0
        b.tube([sh-Vector((a*.05,0,.02)),sh,mid,el.lerp(sh,.12)],[(.05,.055),(.056,.058),.049,.044],0,10)
        b.tube([el.lerp(sh,.25),el,(el+ha)/2,ha],[.037,.037,.034,.024] if not long else [.041,.041,.038,.032],0 if long else 2,10)
        d=(ha-el).normalized(); b.ball(ha+d*.035,(.030,.022,.036),2,10,6)
        for q in (-1,-.33,.33,1): b.tube([ha+d*.05+Vector((q*.022,0,0)),ha+d*.085+Vector((q*.030,-.004,0)),ha+d*.112+Vector((q*.032,-.012,0))],[.0085,.0080,.0062],2,6)
        b.tube([ha+d*.02+Vector((-a*.022,0,0)),ha+d*.065+Vector((-a*.052,-.008,0))],[.0095,.0075],2,6)
        return ha+d*.05
    dn=lambda a:((a*.26,.02,1.16),(a*.24,-.10,.93))
    if kind=='arriba':
        for a in (-1,1): arm(a,(a*(.29+.05*w),-.04,1.63),(a*(.22+.20*w),-.06-.05*w,1.88))
    elif kind=='aplauso':
        for a in (-1,1): arm(a,(a*.27,-.10,1.20),(a*(.035+.13*w),-.33,1.33))
    elif kind=='puno':
        arm(1,(.30,-.10,1.52+.10*w),(.24,-.13-.05*w,1.72+.16*w)); arm(-1,*dn(-1))
    elif kind=='fono':
        for a in (-1,1): arm(a,(a*.21,-.20,1.40),(a*.055,-.34,1.60+.01*w))
        b.box((0,-.37,1.70),(.078,.005,.039),8)
    elif kind=='bandera':
        h=arm(1,(.31,-.06,1.60),(.24+.16*(w-.5)*2,-.10,1.85)); arm(-1,(-.27,-.10,1.20),(-.16,-.30,1.36)); tilt=.45*(w-.5)*2
        up=Vector((math.sin(tilt),0,math.cos(tilt))); rt=Vector((math.cos(tilt),0,-math.sin(tilt))); b.tube([h-up*.08,h+up*.62],[.007]*2,10,6)
        nx,nz=16,10; o=h+up*.20; v=[]; wave=lambda i:.035*math.sin(i*.75-ph*3)*(i/nx)
        for j in range(nz+1): v+=[o+rt*(i*.6/nx)+up*(j*.4/nz)+Vector((0,wave(i),0)) for i in range(nx+1)]
        b.add(v,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)],6)
        for sg in (-1,1):
            c=o+rt*.3+up*.2; v=[]; f=[]
            for j in range(5):
                for i in range(24): q=(rt*math.cos(i*math.pi/12)+up*math.sin(i*math.pi/12))*(.004+.029*j); v.append(c+q+Vector((0,wave(8+q.dot(rt)*nx/.6)+sg*.007,0)))
            for j in range(4): f+=[(j*24+i,j*24+(i+1)%24,j*24+24+(i+1)%24,j*24+24+i) for i in range(24)]
            b.add(v,f,7)
    else:
        for a in (-1,1): arm(a,*dn(a))
    return b
kinds=['arriba','aplauso','puno','fono','bandera','arriba','aplauso','bandera','arriba','puno','aplauso','arriba']
CLK=np.zeros(N+3)   # reloj del publico: corre mas lento en la camara lenta de la meta
for f in range(1,N+3): CLK[f]=CLK[f-1]+(.30 if 313<=f<=408 else 1.)/24
people=[]
for i,k in enumerate(kinds):
    fem=i%2==1; lo=person(k,-1,fem,i%4==2,i); hi=person(k,1,fem,i%4==2,i); sc=(.94 if fem else 1.02)*(.97+.02*(i%4))
    M=Matrix.Rotation(R90+(-.35,.0,.3,.12,-.15)[i%5],4,'Z')@Matrix.Scale(sc,4)
    o=lo.make(f'Persona{i}',PM,True); o.data.transform(M); o.shape_key_add(name='Base'); kb=o.shape_key_add(name='Mueve')
    kb.data.foreach_set('co',np.array([M@Vector(p) for p in hi.v],np.float32).ravel()); o.modifiers.new('S','SUBSURF').render_levels=1
    w=(2.0,2.6,1.7,.4,1.3)[i%5]
    for f in range(0,N+3,2): kb.value=.5+.5*math.sin(CLK[f]*w*6.283+i*1.7); kb.keyframe_insert('value',frame=f)
    people.append(o)
spots=[]; ROWS=17
for r in range(ROWS):
    for i in range(int(250/.56)):
        if rnd.random()<.93 and (i%40)>1: spots.append((-17-r*.85+rnd.uniform(-.08,.08),150-i*.56+rnd.uniform(-.1,.1),1.60+r*.46))
for i in range(int(230/.5)):
    for r in range(2):
        if rnd.random()<.88: spots.append((-12.5-r*.75+rnd.uniform(-.15,.15),140-i*.5+rnd.uniform(-.12,.12),0))
grp={}
for q in spots: grp.setdefault((rnd.randrange(len(people)),rnd.randrange(3)),[]).append(q)
for (k,h),pts in grp.items():
    child=people[k] if h==0 else D.objects.new(f'Persona{k}_{h}',people[k].data)
    if h: child.modifiers.new('S','SUBSURF').render_levels=1
    o=cloud(f'Publico{k}_{h}',pts,child); am=(.16,.05,.13,.01,.07)[k%5]; ph=rnd.random()*6; w=rnd.uniform(1.5,2.1)
    for f in range(0,N+3,2): o.location.z=am*abs(math.sin(CLK[f]*w*3.1416+ph)); o.keyframe_insert('location',index=2,frame=f)
b=B()   # tribuna
for r in range(ROWS):
    z=1.6+r*.46; b.box((-17.05-r*.85,25,z/2-.02),(.425,126,z/2),0)
    for i in range(12): b.box((-17.36-r*.85,25-115+i*21,z+.22),(.05,9.7,.20),1+(i%2))
b.box((-16.5,25,.95),(.08,126,.95),1); b.box((-33.5,25,8),(.25,126,8),0); b.box((-24.5,25,15.4),(9.6,127,.14),4); b.box((-15,25,15.4),(.12,127,.55),4)
for i in range(13): y=-100+i*21; b.tube([(-32.5,y,0),(-32.5,y,15.3)],[.28]*2,3,12); b.tube([(-32.4,y,11),(-17,y,15.2)],[.13]*2,3,10)
b.make('Tribuna',[conc,blue,redm,steel,wh])
for i,q in enumerate(['桜サーキット','頑張れ！カマロ','日本 JAPAN','最速','桜サーキット','頑張れ！カマロ']): text(q,(-14.86,-80+i*42,15.38),.95,R90,redm)
b=B()   # boxes
gl=mat('Vidrio',(.02,.035,.05),.05,.3,coat=1)
b.box((33,20,4.4),(6,120,4.4),0); b.box((26.4,20,8.9),(1.6,121,.12),1); b.box((26.95,20,6.4),(.08,118,1.3),2)
for i in range(24): y=-95+i*10; b.box((26.96,y,1.9),(.07,3.9,1.75),3); b.box((26.9,y+5,4),(.1,.12,4.3),1); b.box((26.9,y,4.25),(.06,4.4,.35),4+i%2)
b.make('Boxes',[wh,steel,gl,dark,redm,blue])

# ---------- cerezos, cedros, torii y pagoda ----------
bark=mat('Corteza',(.055,.035,.028),.9); pet=mat('Petalo',(.80,.42,.52),.6); g=G(pet); g.set('Base Color',g.ramp(g.noise(g.pos(),2.2,3),[(.3,(.74,.33,.45)),(.5,(.86,.56,.65)),(.7,(.93,.76,.80))])); bsdf(pet).inputs['Transmission Weight'].default_value=0
bsdf(pet).inputs['Emission Color'].default_value=(.8,.42,.52,1); bsdf(pet).inputs['Emission Strength'].default_value=.10
ceda=mat('Cedro',(.018,.045,.016),.85); haze(ceda)
def quads(c,size,dirs=None):
    n=len(c); a=rng.normal(size=(n,3)); a/=np.linalg.norm(a,axis=1)[:,None]; q=rng.normal(size=(n,3)); q-=a*(q*a).sum(1)[:,None]; q/=np.linalg.norm(q,axis=1)[:,None]
    z=(size*rng.uniform(.7,1.3,n))[:,None]; a,q=a*z,q*z; return np.stack([c-a-q*.6,c+a-q*.6,c+a+q*.6,c-a+q*.6],1).reshape(-1,3),[(4*i,4*i+1,4*i+2,4*i+3) for i in range(n)]
def sakura(seed):
    r=random.Random(seed); b=B(); tips=[]
    def grow(p,d,l,rad,dep):
        e=p+d*l; m=(p+e)/2+Vector((r.uniform(-1,1),r.uniform(-1,1),0))*l*.07; b.tube([p,m,e],[rad,rad*.85,rad*.7],0,8 if dep<2 else 5)
        if dep>=2: tips.extend([m,e])
        if dep<5:
            for _ in range(3 if dep<4 else 2):
                q=(d+Vector((r.uniform(-1,1),r.uniform(-1,1),r.uniform(-.25,.5)))*.85).normalized(); grow(e,q,l*r.uniform(.62,.82),rad*.62,dep+1)
    grow(Vector((0,0,-.2)),Vector((r.uniform(-.1,.1),r.uniform(-.1,.1),1)).normalized(),2.1,.21,0)
    t=np.array([tuple(q) for q in tips]); c=t[rng.integers(0,len(t),30000)]+rng.normal(size=(30000,3))*.27; v,f=quads(c,.05); b.add(v,f,1); return b.make(f'Cerezo{seed}',[bark,pet])
sak=[sakura(i) for i in range(4)]; pl=[[],[],[],[]]
def off(s,u): q=P(s,u); return (q.x,q.y,ground(q.x,q.y)+.02)
for i in range(75): pl[i%4].append(off(-860+i*8.6+rnd.uniform(-1.5,1.5),-20-rnd.uniform(0,3)))
for i in range(60): pl[(i+2)%4].append(off(-860+i*10.5+rnd.uniform(-2,2),-31-rnd.uniform(0,8)))
for i in range(44): pl[(i+1)%4].append(off(-860+i*14+rnd.uniform(-2,2),25+rnd.uniform(0,9)))
for i in range(14): pl[i%4].append(off(190+i*11,-19-rnd.uniform(0,6)))
for i in range(4): cloud(f'Cerezos{i}',pl[i],sak[i])
b=B(); b.tube([(0,0,-1),(0,0,15)],[.3,.04],0,7); n=9000; h=rng.uniform(0,1,n)**.8; rr=(1-h)*3.1*np.sqrt(rng.uniform(.25,1,n))*(.75+.25*np.sin(h*70)); th=rng.uniform(0,6.283,n)
v,f=quads(np.stack([np.cos(th)*rr,np.sin(th)*rr,2+h*14],1),.20); b.add(v,f,1); ced=b.make('Cedro',[bark,ceda]); pts=[]
while len(pts)<5200:
    a=rnd.uniform(0,6.283); r=rnd.uniform(120,1000); x,y=60+math.cos(a)*r,90+math.sin(a)*r; z=ground(x,y)
    if z>2.5 and noise.noise(Vector((x,y,5))*.012)>-.25: pts.append((x,y,z-.3))
cloud('Cedros',pts,ced)
tuft=B()
for i in range(22):
    a=rnd.random()*6.283; l=rnd.uniform(.05,.12); c=Vector((rnd.uniform(-.09,.09),rnd.uniform(-.09,.09),0)); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0))*.005
    tuft.add([c-s,c+s,c+d*l*.4+Vector((0,0,l))],[(0,1,2)],0)
tuft=tuft.make('Mata',[grass]); pts=[]
for i in range(60000): a=rnd.choice((-1,1)); q=P(rnd.uniform(-520,-222),a*(8.3+rnd.random()**1.5*7)); pts.append((q.x,q.y,-.06))
cloud('Matas',pts,tuft)
strip('Guarda',-880,-222,[(-15.6,.25),(-15.55,.42),(-15.6,.5),(-15.55,.58),(-15.6,.75)],steel)
b=B()
for a in (-1,1): b.tube([(a*4.2,0,-.5),(a*3.8,0,9.4)],[.42,.36],0,20); b.box((a*4.2,0,.2),(.6,.6,.5),1)
b.box((0,0,7.4),(5.4,.22,.32),0); b.box((0,0,8.4),(.28,.2,.7),0)
for i in range(24):
    x=-6.4+i*.557; z=9.6+.55*(abs(x)/6.4)**2.4; b.box((x,0,z),(.29,.42,.28),0); b.box((x,0,z+.40),(.29,.58,.12),1)
tor=b.make('Torii',[verm,dark]); q=P(-318,-31); tor.location=(q.x,q.y,ground(q.x,q.y)); tor.rotation_euler.z=yaw(-318)+R90; tor.scale=(1.25,)*3
b=B()   # pagoda de cinco pisos
for i in range(5):
    w=3.6-i*.42; z=1+i*4.1; b.box((0,0,z+1.35),(w*.62,w*.62,1.4),0); b.box((0,0,z+.2),(w*.82,w*.82,.1),2)
    for a in range(4):
        for k in (-1,-.33,.33,1): b.box(Matrix.Rotation(a*R90,3,'Z')@Vector((k*w*.6,w*.63,z+1.35)),(.12,.12,1.4),2)
    n=8; v=[]; f=[]
    for j in range(5):
        t=j/4; e=w*1.45*(1-t)+w*.45*t; zz=z+2.75+1.25*t**.65
        for a in range(4):
            for k in range(n):
                x=-1+2*k/n; v.append(Matrix.Rotation(a*R90,3,'Z')@Vector((x*e,-e,zz+.55*(1-t)*abs(x)**3)))
    m4=4*n
    for j in range(4): f+=[(j*m4+k,j*m4+(k+1)%m4,(j+1)*m4+(k+1)%m4,(j+1)*m4+k) for k in range(m4)]
    f+=[tuple(range(m4-1,-1,-1)),tuple(range(4*m4,5*m4))]; b.add(v,f,1)
b.tube([(0,0,21),(0,0,29)],[.16,.05],3,8)
for i in range(7): b.ball((0,0,23+i*.7),(.55-.04*i,.55-.04*i,.07),3,14,4)
gold=mat('Oro',(.8,.5,.12),.3,1); tile=mat('Teja',(.045,.05,.055),.6); pag=b.make('Pagoda',[wh,tile,verm,gold]); pag.location=(118,330,ground(118,330)-.5); pag.scale=(1.5,)*3

# ---------- autos ----------
def sceneobjs(): return set(D.objects)
def empty(name,loc=(0,0,0),par=None):
    e=D.objects.new(name,None); S.collection.objects.link(e); e.parent=par; e.location=loc; return e
def rig(name,parts,wheels):
    """parts: piezas; wheels: funcion que dice si una pieza es rueda. Devuelve raiz, carroceria y 4 ruedas."""
    root=empty(name); body=empty(name+'_c',par=root); bpy.context.view_layer.update(); W={}
    for o in parts:
        if o.type=='MESH' and wheels(o):
            p=[o.matrix_world@Vector(c) for c in o.bound_box]; c=sum(p,Vector())/8; W.setdefault((c.x>0,c.y>0),[]).append((o,p))
    out=[]
    for k,l in W.items():
        p=max(l,key=lambda t:max(q.z for q in t[1])-min(q.z for q in t[1]))[1]; lo=[min(q[i] for q in p) for i in range(3)]; hi=[max(q[i] for q in p) for i in range(3)]
        e=empty(name+'_r',[(a+b)/2 for a,b in zip(lo,hi)],root); bpy.context.view_layer.update()
        for o,_ in l: mw=o.matrix_world.copy(); o.parent=e; o.matrix_parent_inverse=Matrix(); o.matrix_world=mw; o.cycles.use_motion_blur=True; o.cycles.motion_steps=4
        out.append((e,(hi[2]-lo[2])/2))
    done={o for l in W.values() for o,_ in l}
    for o in parts:
        if o not in done and o.parent is None: o.parent=body
    print('AUTO',name,'ruedas',len(out),[round(r,3) for _,r in out],flush=True); return root,body,out
cam_parts=[o for o in D.objects if o.users_scene and (o.name.startswith(('camaro','LOD_A','Sketch','RootNode','GLTF')) or (o.type=='MESH' and any(m and m.name in('material','tyre','wheel','glass','lights','misc','int1','badges','chassis','black_glass') for m in o.data.materials)))]
allp=set(cam_parts)
for o in list(cam_parts):
    q=o.parent
    while q: allp.add(q); q=q.parent
    allp.update(o.children_recursive)
CAM=rig('Camaro',list(allp),lambda o:o.data.materials and o.data.materials[0] and o.data.materials[0].name in('tyre','wheel'))
hel=B(); hel.ball((.38,.30,1.085),(.125,.145,.135),0,24,16); hel.ball((.38,.27,1.09),(.118,.140,.055),1,24,10); hel.tube([(.38,.36,.55),(.38,.34,.78),(.38,.32,.93),(.38,.31,.99)],[(.17,.11),(.22,.13),(.17,.10),(.07,.07)],2,14)
for a in (-1,1): hel.tube([(.38+a*.19,.31,.90),(.38+a*.22,.12,.80),(.38+a*.13,-.18,.93)],[.06,.05,.04],2,10)
suit=mat('Traje',(.5,.02,.015),.7); h=hel.make('Piloto',[mat('Casco',(.8,.8,.8),.15,coat=1),mat('Visor',(.01,.01,.012),.05),suit],True); h.parent=CAM[1]
def load(name,kind,yawdeg,wheelmats,paint=None,color=None):
    old=sceneobjs(); bpy.ops.import_scene.gltf(filepath=os.path.join(BASE,'mobile/assets/models',kind+'.glb')); new=[o for o in D.objects if o not in old]; bpy.context.view_layer.update()
    ms=[o for o in new if o.type=='MESH']; Rz=Matrix.Rotation(math.radians(yawdeg),4,'Z')
    for o in ms: mw=o.matrix_world.copy(); o.parent=None; o.data.transform(Rz@mw); o.matrix_world=Matrix()
    for o in new:
        if o.type!='MESH': D.objects.remove(o)
    p=np.concatenate([np.array([v.co for v in o.data.vertices]) for o in ms]); lo,hi=p.min(0),p.max(0); mv=Matrix.Translation((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2]))
    parts=[]
    for o in ms:
        o.data.transform(mv); base=o.data.materials[0].name if o.data.materials else ''
        if any(base==w or base.startswith(w+'.') and base[len(w)+1:].isdigit() and w!='material' for w in wheelmats) or (kind=='asx' and base.split('.')[0] in wheelmats):
            import bmesh
            for sx in (0,1):
                for sy in (0,1):
                    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if (f.calc_center_median().x>0)!=bool(sx) or (f.calc_center_median().y>0)!=bool(sy)],context='FACES')
                    me=D.meshes.new('Rueda'); bm.to_mesh(me); bm.free()
                    for m in o.data.materials: me.materials.append(m)
                    q=D.objects.new('Rueda_'+name,me); S.collection.objects.link(q); parts.append(q)
            D.objects.remove(o)
        else: parts.append(o)
        for m in ({x for x in parts[-1].data.materials} if parts else ()):
            if paint and m.name.startswith(paint):
                q=bsdf(m).inputs; q['Coat Weight'].default_value=1; q['Coat Roughness'].default_value=.04; q['Roughness'].default_value=.3; q['Metallic'].default_value=0
                if color: q['Base Color'].default_value=(*color,1)
            if 'Front_Light.' in m.name or m.name.startswith('Material.'): q=bsdf(m).inputs; q['Emission Color'].default_value=(1,.97,.9,1); q['Emission Strength'].default_value=1.6
    return rig(name,parts,lambda o:o.name.startswith('Rueda_'))
PW=('EXT_Rim.004','EXT_Tyre.004','EXT_Disc.001','EXT_Rim','EXT_Tyre','EXT_Disc')
CARS={'cam':CAM,'por':load('Porsche','porsche',0,PW,'EXT_Carpaint.'),'bla':load('PorscheB','porsche',0,PW,'EXT_Carpaint.',(.72,.73,.75)),'azu':load('PorscheA','porsche',0,PW,'EXT_Carpaint.',(.01,.09,.42)),'asx':load('Mitsubishi','asx',90,('material','material_15'),'material_9')}

# ---------- tomas ----------
def ease(t): t=min(max(t,0),1); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
# cada auto: (adelanto inicial, adelanto final, u inicial, u final) respecto al punto de la toma. El Camaro mide 4.78 m y el Porsche 4.55 m.
SH=[(1,84,-346,-237,{'por':(5.5,5.0,-1.8,1.2),'cam':(-3,-2.2,1.6,-1.6),'bla':(-10,-10.5,-2.2,.8),'asx':(-19,-23,1.8,2.2),'azu':(-14.5,-15,2.6,-2.4)}),
    (85,162,-425,-228,{'cam':(-3.4,1.1,1.9,1.9),'por':(2.6,1.9,-1.9,-1.9),'bla':(-9.5,-11,-1.2,-1.6),'azu':(-15,-17,1.6,1.8),'asx':(-27,-32,-1,-1)}),
    (163,222,-6,118,{'por':(1.4,1.2,-2.2,-2.2),'cam':(.6,.9,1.5,1.5),'bla':(-10,-10,-2,-1.6),'azu':(-17,-17,2,2),'asx':(-32,-34,0,0)}),
    (223,312,-212,-22,{'cam':(-1.9,.05,-1.75,-1.45),'por':(.3,.0,1.75,1.45),'bla':(-9,-10,-1.4,-2.8),'azu':(-13,-14,2.6,3),'asx':(-28,-32,-.4,0)}),
    (313,408,-11,6,{'cam':(.0,.42,1.7,1.7),'por':(-.05,-.06,-1.9,-1.9),'bla':(-10.5,-11.3,2.6,2.6),'azu':(-14.5,-15.5,-1.4,-1.4),'asx':(-34,-36,0,0)}),
    (409,480,16,104,{'cam':(.8,2.6,.6,.0),'por':(-.8,-3.4,-3.0,-3.4),'bla':(-11,-13,2.4,3.2),'azu':(-15,-19,-1,-1),'asx':(-34,-40,1,1)})]
def lin(o):
    for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        fc.keyframe_points.foreach_set('interpolation',[1]*len(fc.keyframe_points)); fc.update()
CAMS=[]
for i,(a,z,s0,s1,cars) in enumerate(SH):
    c=D.objects.new(f'Cam{i}',D.cameras.new(f'Cam{i}')); S.collection.objects.link(c); c.data.clip_end=9000; c.data.sensor_width=36; CAMS.append(c); c.rotation_mode='QUATERNION'
    d=c.data.dof; d.use_dof=True; d.aperture_fstop=(4,3.2,4,4,4,3.5)[i]
    m=S.timeline_markers.new(f'c{i}',frame=a); m.camera=c; pq=None
    fs=[a-.0]+list(range(a+1,z+1))+[z+.9]
    for f in fs:
        t=(f-a)/(z-a); T=f/24; s=lerp(s0,s1,t) if i!=4 else lerp(s0,s1,t)
        where={}
        for n,(d0,d1,u0,u1) in cars.items():
            root,body,wh4=CARS[n]; k=ease(t); sc=s+lerp(d0,d1,k); u=lerp(u0,u1,k); h=hash(n)%1 if 0 else {'cam':0,'por':1.3,'bla':2.1,'azu':3.7,'asx':5.2}[n]
            root.location=P(sc,u); du=(u1-u0)*6*max(0,t*(1-t))/abs(s1-s0); root.rotation_euler=(0,0,yaw(sc)+math.atan(du)); where[n]=(sc,u)
            root.keyframe_insert('location',frame=f); root.keyframe_insert('rotation_euler',index=2,frame=f)
            q=T*(1 if i!=4 else .3); body.location.z=.006*math.sin(q*23+h)+.004*math.sin(q*37+h*2); lean=.022 if i<2 else 0
            body.rotation_euler=(.0035*math.sin(q*17+h),lean+.005*math.sin(q*13+h*3),0); body.keyframe_insert('location',index=2,frame=f); body.keyframe_insert('rotation_euler',frame=f)
            for e,r in wh4: e.rotation_euler.x=(sc+900)/r; e.keyframe_insert('rotation_euler',index=0,frame=f)
        cs,cu=where['cam']; ps,pu=where['por']; sh=Vector((math.sin(T*31),math.sin(T*27+1),math.sin(T*35+2)))
        if i==0: loc=P(-226,lerp(-9.4,-8.9,t),lerp(1.3,1.9,t)); tg=P(s-1,0,lerp(9.5,1.6,ease(t)**1.5)); L=lerp(36,40,t); foc=P(cs,cu,.6); loc+=sh*.004
        elif i==1: loc=P(cs+lerp(3.6,2.2,t),6.3,lerp(.75,.95,t)); tg=P(cs-lerp(.6,.1,t),0,.72); L=30; foc=P(cs,cu+.9,.6); loc+=sh*.007
        elif i==2: loc=Vector((7.6,lerp(-46,-47.5,t),1.75)); tg=Vector((-14,lerp(-43,-46,t),2.55)); L=lerp(40,44,t); foc=Vector((-13,-44,1.5)); loc+=sh*.002
        elif i==3: loc=P(s+lerp(8.6,7.4,t),lerp(-2.4,.9,ease(t)),lerp(.62,.85,t)); tg=P(s,0,lerp(.95,.85,t)); L=33; foc=P(cs+2.2,cu,.6); loc+=sh*.006
        elif i==4: loc=Vector((lerp(9.2,8.2,t),lerp(-7.6,-9.4,t),lerp(2.5,2.9,t))); tg=Vector((-.6,lerp(2.2,-3.9,ease(t)**1.6),.75)); L=30; foc=P(cs+1.5,cu+.9,.6)
        else: loc=P(cs+lerp(7.6,9.5,t),lerp(4.6,2.2,t),lerp(.6,1.5,t)); tg=P(cs+.3,cu-.6,lerp(.85,1.25,t)); L=lerp(36,32,t); foc=P(cs+1.8,cu,.6); loc+=sh*.005
        c.location=loc; q=(tg-loc).to_track_quat('-Z','Y'); q.make_compatible(pq) if pq else None; pq=q; c.rotation_quaternion=q; c.data.lens=L; d.focus_distance=max(1,(foc-loc).length)
        c.keyframe_insert('location',frame=f); c.keyframe_insert('rotation_quaternion',frame=f); c.data.keyframe_insert('lens',frame=f); d.keyframe_insert('focus_distance',frame=f) if False else c.data.keyframe_insert('dof.focus_distance',frame=f)
    lin(c); lin(c.data)
for root,body,wh4 in CARS.values():
    for o in (root,body,*[e for e,_ in wh4]): lin(o)

# ---------- bandera a cuadros, confeti y petalos ----------
def marshal(x,y,z,face):
    b=person('x',0,False,True,3); v=[Vector(p) for p in b.v]; o=b.make('Juez',PM,True); o.location=(x,y,z); o.rotation_euler.z=face; o.modifiers.new('S','SUBSURF').render_levels=1
    b=B(); b.box((x,y,z/2),(.6,.6,z/2),0); b.make('Tarima',[redm])
    e=empty('Asta',(x+.25,y,z+1.25)); p=B(); p.tube([(0,0,-.2),(0,0,1.75)],[.014]*2,0,8); q=p.make('Palo',[wh],True); q.parent=e
    nx,ny=40,28; vv=[(i*1.25/nx,0,.80+j*.9/ny) for j in range(ny+1) for i in range(nx+1)]
    fl=obj('BanderaMeta',vv,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)],chk,uv=[(a*3.2,b_*3.2) for a,_,b_ in vv],smooth=True); fl.parent=e
    fl.shape_key_add(name='B')
    for n in range(2):
        kb=fl.shape_key_add(name=f'O{n}'); kb.slider_min=-1; kb.data.foreach_set('co',np.array([(p[0]*.96,.16*(p[0]/1.25)*math.sin(p[0]*6.5+p[2]*1.2+n*R90),p[2]-.05*p[0]) for p in vv],np.float32).ravel())
        for f in range(0,N+3,2): kb.value=math.sin(CLK[f]*9+n*R90); kb.keyframe_insert('value',frame=f)
    e.rotation_mode='XYZ'
    for f in range(0,N+3,2): e.rotation_euler=(.35*math.sin(CLK[f]*4),.5*math.sin(CLK[f]*5.5)+.25,face); e.keyframe_insert('rotation_euler',frame=f)
marshal(-9.6,-1.6,1.1,R90)
def flakes(name,m,n,box,size,f0,f1,vel,seed,burst=False):
    """Papelitos: cada grupo cae y gira a su propio ritmo."""
    r=np.random.default_rng(seed)
    for k in range(10):
        ch=obj(f'{name}h{k}',[(-size,-size*.6,0),(size,-size*.6,0),(size,size*.6,size*.3),(-size,size*.6,size*.3)],[(0,1,2,3)],m[k%len(m)])
        lo,hi=np.array(box[0]),np.array(box[1]); o=cloud(f'{name}{k}',r.uniform(lo,hi,(n//10,3)),ch); vz=r.uniform(.7,1.3); ax=r.uniform(-7,7,3); o.hide_render=True
        o.keyframe_insert('hide_render',frame=0); o.hide_render=False; o.keyframe_insert('hide_render',frame=f0)
        for f in range(f0,min(f1,N)+3,2):
            q=CLK[min(f,N+2)]-CLK[f0]; o.location=[vel[0]*q+.3*math.sin(q*2+k),vel[1]*q+.3*math.cos(q*1.7+k),vel[2]*vz*q]; ch.rotation_euler=ax*q+k; o.keyframe_insert('location',frame=f); ch.keyframe_insert('rotation_euler',frame=f)
        if f1<N: o.hide_render=True; o.keyframe_insert('hide_render',frame=f1+1)
colr=[mat(f'Conf{i}',c,.35,.2) for i,c in enumerate([(.8,.04,.04),(.85,.6,.05),(.8,.8,.8),(.05,.25,.7),(.85,.3,.45)])]
flakes('ConfA',colr,7000,((-12,-9,5.5),(12,9,13)),.022,362,408,(.2,-.2,-2.6),1)
flakes('ConfB',colr,26000,((-12,-125,.5),(12,2,12)),.022,409,480,(.3,-.4,-1.4),2)
a=P(-452); q=P(-215); lo=(min(a.x,q.x)-15,min(a.y,q.y)-15,.2); hi=(max(a.x,q.x)+15,max(a.y,q.y)+25,7)
flakes('Pet',[pet],42000,(lo,hi),.014,1,162,(1.2,-.8,-.5),3)

# ---------- render ----------
S.camera=CAMS[0]; S.frame_start,S.frame_end,S.render.fps=1,N,24
R=S.render; R.resolution_x,R.resolution_y,R.resolution_percentage=3840,2160,PCT
R.image_settings.file_format='JPEG'; R.image_settings.quality=97
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=float(os.environ.get('EXPO','.55'))
R.use_motion_blur=True; S.render.motion_blur_position='START'
R.engine='CYCLES'; c=S.cycles; c.samples=SPP; c.use_denoising=True; c.use_adaptive_sampling=True; c.adaptive_threshold=.02
pref=bpy.context.preferences.addons['cycles'].preferences; gpu=None
for kind in ('OPTIX','CUDA','HIP','ONEAPI'):
    try: pref.compute_device_type=kind
    except TypeError: continue
    pref.refresh_devices()
    if any(d.type==kind for d in pref.devices):
        for d in pref.devices: d.use=d.type==kind
        gpu=kind; c.device='GPU'; c.denoising_use_gpu=True; break
print('MOTOR',gpu or 'CPU',[d.name for d in pref.devices if d.use] if gpu else '',flush=True)
c.max_bounces,c.diffuse_bounces,c.glossy_bounces,c.transmission_bounces,c.transparent_max_bounces=5,2,3,2,8
c.sample_clamp_indirect=3; c.caustics_reflective=c.caustics_refractive=False; c.denoising_prefilter='ACCURATE'; c.denoising_quality='HIGH'
R.use_persistent_data=True; c.use_auto_tile=True; c.tile_size=2048
os.makedirs(OUT,exist_ok=True)
for f in FR:
    p=f"{OUT}/{f:04d}.jpg"
    if os.path.exists(p) and len(FR)>8: continue
    t0=time.time(); R.motion_blur_shutter=.18 if 313<=f<=408 else .5; S.frame_set(f); R.filepath=OUT+'/_tmp'; bpy.ops.render.render(write_still=True); os.replace(OUT+'/_tmp.jpg',p); print('CUADRO',f,round(time.time()-t0,1),'s',flush=True)
