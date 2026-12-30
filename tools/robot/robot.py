import bpy, sys, math, json
from mathutils import Vector, Matrix, Quaternion, Euler
from math import sin, cos, radians as R, pi
D=bpy.data; C=bpy.context
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=C.scene
def mat(n,col,rough=.3,metal=0,emit=0,coat=0):
    m=D.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
    if emit: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    return m
CREAM=mat('cream',(.92,.86,.75),.30,0,0,.6); DARK=mat('dark',(.012,.012,.014),.32,0,0,.3); GLASS=mat('glass',(.003,.004,.006),.06,0,0,1)
GOLD=mat('gold',(.62,.38,.12),.28,1); BLUE=mat('blue',(.07,.40,1),.4,0,1.7); BALL=mat('ball',(.06,.42,1),.25,0,1.3); SEAM=mat('seam',(.10,.075,.045),.5)
def lin(c): return tuple(((v/255)/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in c)
def empty(name,parent=None,loc=(0,0,0)):
    o=D.objects.new(name,None); sc.collection.objects.link(o); o.parent=parent; o.location=loc; o.rotation_mode='QUATERNION'; return o
def mesh(name,v,f,m,parent=None,loc=(0,0,0),scale=(1,1,1)):
    me=D.meshes.new(name); me.from_pydata(v,[],f); me.materials.append(m); me.update()
    for p in me.polygons: p.use_smooth=True
    o=D.objects.new(name,me); sc.collection.objects.link(o); o.parent=parent; o.location=loc; o.scale=scale; return o
def smooth(p,k=8):
    out=[]; q=[p[0]]+list(p)+[p[-1]]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3]
        for j in range(k):
            t=j/k; out.append(tuple(max(0,.5*(2*b[n]+(c[n]-a[n])*t+(2*a[n]-5*b[n]+4*c[n]-d[n])*t*t+(3*b[n]-a[n]-3*c[n]+d[n])*t**3)) if n==0 else .5*(2*b[n]+(c[n]-a[n])*t+(2*a[n]-5*b[n]+4*c[n]-d[n])*t*t+(3*b[n]-a[n]-3*c[n]+d[n])*t**3) for n in (0,1)))
    return out+[p[-1]]
def lathe(name,p,m,parent=None,loc=(0,0,0),scale=(1,1,1),n=64,sm=True):
    if sm: p=smooth(p)
    v=[(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for r,z in p for i in range(n)]
    f=[(a*n+i,a*n+(i+1)%n,(a+1)*n+(i+1)%n,(a+1)*n+i) for a in range(len(p)-1) for i in range(n)]
    f+=[tuple(reversed(range(n))),tuple(range((len(p)-1)*n,len(p)*n))]
    return mesh(name,v,f,m,parent,loc,scale)
def ball(name,r,m,parent=None,loc=(0,0,0),scale=(1,1,1)):
    return lathe(name,[(r*sin(pi*i/32)+1e-5,-r*cos(pi*i/32)) for i in range(33)],m,parent,loc,scale,sm=False)
def capsule(name,r0,r1,L,m,parent=None,loc=(0,0,0),scale=(1,1,1)):
    p=[(r0*sin(pi/2*i/10)+1e-5,-r0*cos(pi/2*i/10)) for i in range(11)]+[(r1*cos(pi/2*i/10)+1e-5,L+r1*sin(pi/2*i/10)) for i in range(11)]
    return lathe(name,p,m,parent,loc,scale,40,False)
def tube(name,pts,r,m,parent=None,cyc=False,loc=(0,0,0)):
    cu=D.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=5; cu.use_fill_caps=True; s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for a,b in zip(s.points,pts): a.co=(*b,1)
    s.use_cyclic_u=cyc; cu.materials.append(m); o=D.objects.new(name,cu); sc.collection.objects.link(o); o.parent=parent; o.location=loc; return o
def patch(name,fn,a,b,n,m,parent,rings=24,seg=96):
    def bd(t): c,s=cos(t),sin(t); k=(abs(c)**n+abs(s)**n)**(-1/n); return a*c*k,b*s*k
    v=[fn(0,0)]; f=[]
    for i in range(1,rings+1):
        for j in range(seg): x,y=bd(2*pi*j/seg); v.append(fn(x*i/rings,y*i/rings))
    for j in range(seg): f.append((0,1+j,1+(j+1)%seg))
    for i in range(rings-1):
        for j in range(seg): q=1+i*seg; f.append((q+j,q+seg+j,q+seg+(j+1)%seg,q+(j+1)%seg))
    mesh(name,v,f,m,parent); return [fn(*bd(2*pi*j/seg)) for j in range(seg)]
wave=lambda u:sin(u*pi*2*1.5)
def gradmat(name,axis_len):
    m=mat(name,(1,1,1),.4); nt=m.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); mr=nt.nodes.new('ShaderNodeMapRange'); cr=nt.nodes.new('ShaderNodeValToRGB')
    mr.inputs[1].default_value=-axis_len; mr.inputs[2].default_value=axis_len
    e=cr.color_ramp.elements; e[0].color=(*lin((255,200,30)),1); e[1].color=(*lin((50,215,200)),1); x=e.new(.5); x.color=(*lin((165,225,60)),1)
    L=nt.links.new; L(tc.outputs['Object'],sx.inputs[0]); L(sx.outputs[0],mr.inputs[0]); L(mr.outputs[0],cr.inputs[0]); L(cr.outputs[0],b.inputs['Emission Color']); L(cr.outputs[0],b.inputs['Base Color']); b.inputs['Emission Strength'].default_value=1.0; return m
root=empty('root'); body=empty('body',root)
# ---- head
head=empty('head',body,(0,0,6.70)); head.scale=(.77,.77,.77); H=empty('H',head,(0,0,.98))
hx,hy,hz=1.04,1.0,.97
def hp(az,el,r=1): return (hx*r*sin(az)*cos(el),-hy*r*cos(az)*cos(el),hz*r*sin(el))
ball('skull',1,CREAM,H,(0,0,0),(hx,hy,hz))
E0=R(-7); vf=lambda r:(lambda x,y:hp(x,y*(1-.10*(x/.95)**2)+E0,r))
patch('visor_rim',vf(1.012),R(56),R(29),4.2,GOLD,H); patch('visor',vf(1.022),R(54),R(27),4.2,GLASS,H)
b0=[vf(1.012)(*(lambda c,s:(R(55)*c*(abs(c)**4.2+abs(s)**4.2)**(-1/4.2),R(28)*s*(abs(c)**4.2+abs(s)**4.2)**(-1/4.2)))(cos(2*pi*j/140),sin(2*pi*j/140))) for j in range(140)]
tube('rim',b0,.022,DARK,H,True)
fr=1.034
for s in(-1,1): tube('eye',[hp(s*R(24)+R(9.5)*cos(t),R(-3)+R(11)*sin(t),fr) for t in [pi*i/24 for i in range(25)]],.026,BLUE,H)
tube('mouth',[hp(R(-11+22*i/40),R(-19)+R(3.0)*sin(i/40*2*pi*2)*(1),fr) for i in range(41)],.021,BLUE,H)
# crown seam band ear to ear, panel seams
for off,r,m in((.20,.030,DARK),):
    tube('band',[(hx*1.0*cos(t)*math.sqrt(1-off*off),off,hz*math.sqrt(1-off*off)*sin(t)) for t in [pi*i/60 for i in range(61)]],r,m,H)
tube('brow',[hp(R(-72+144*i/60),R(33)+R(5)*cos(R(-72+144*i/60)),1.0) for i in range(61)],.007,SEAM,H)
for s in(-1,1):
    e=empty('ear',H,(s*.93,.05,-.06)); e.rotation_quaternion=Vector((0,0,1)).rotation_difference(Vector((s,0,0)))
    lathe('earA',[(.0,-.05),(.50,-.05),(.52,.02),(.50,.13),(.46,.16),(.0,.16)],CREAM,e,sm=False,n=72)
    lathe('earG',[(.0,.15),(.445,.15),(.445,.19),(.0,.19)],GOLD,e,sm=False,n=72)
    lathe('earB',[(.0,.18),(.43,.18),(.44,.24),(.41,.31),(.36,.335),(.0,.335)],CREAM,e,sm=False,n=72)
    lathe('earD',[(.0,.33),(.335,.33),(.33,.35),(.0,.36)],GLASS,e,sm=False,n=72)
    tube('earR',[(.325*cos(2*pi*i/64),.325*sin(2*pi*i/64),.352) for i in range(64)],.013,BLUE,e,True)
    d=e.rotation_quaternion.inverted()
    tube('earW',[tuple(d@Vector((s*.372,s*.19*(2*i/40-1),.055*wave(i/40)*1))) for i in range(41)],.016,BLUE,e)
an=empty('ant',H,(0,.05,.95))
lathe('antB',[(.0,-.03),(.15,-.03),(.14,.03),(.07,.09),(.045,.13),(.0,.13)],DARK,an,sm=False)
capsule('antR',.026,.02,.26,GOLD,an,(0,0,.1)); ball('antT',.115,BALL,an,(0,0,.46))
# ---- torso
lathe('neck',[(.33,6.40),(.29,6.58),(.31,6.66),(.27,6.74),(.29,6.82),(.32,6.95)],DARK,body)
TP=smooth([(.60,4.72),(.70,4.85),(.86,5.25),(1.02,5.75),(1.00,6.15),(.74,6.42),(.36,6.54)],10); ty=.66
lathe('torso',TP,CREAM,body,scale=(1,ty,1),sm=False,n=96)
def tr(z):
    for a,b in zip(TP,TP[1:]):
        if a[1]<=z<=b[1]: return a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1])
    return TP[0][0]
def tp(x,z,o=0): r=tr(z)+o; x=max(-r,min(r,x)); return (x,-ty*math.sqrt(max(0,r*r-x*x)),z)
def badge(o): return lambda x,y: tp(x*(1+.16*(y/.24)),5.66+y,o)
patch('bdR',badge(.010),.46,.255,3.0,GOLD,body); patch('bd',badge(.022),.435,.230,3.0,GLASS,body)
tube('bdW',[tp(.27*(2*i/50-1),5.665-.060*wave(i/50),.040) for i in range(51)],.026,gradmat('grad',.27),body)
tube('sm1',[tp(.95*sin(a),5.10+.12*abs(sin(a)),.0) for a in [R(-80+160*i/60) for i in range(61)]],.008,SEAM,body)
for q in(-1,1): tube('sm2',[tp(q*(.10+.72*i/40),6.02+.16*(i/40)**2,.0) for i in range(41)],.008,SEAM,body)
tube('sm3',[tp(0,4.80+.28*i/20,.0) for i in range(21)],.008,SEAM,body)
tube('collar',[(.44*cos(2*pi*i/60),.44*.76*sin(2*pi*i/60),6.50) for i in range(60)],.05,DARK,body,True)
lathe('waist',[(.56,4.22),(.61,4.30),(.55,4.37),(.61,4.45),(.55,4.52),(.61,4.60),(.56,4.67),(.60,4.80)],DARK,body,scale=(1,.70,1))
lathe('pelvis',[(.14,3.52),(.44,3.62),(.70,3.90),(.71,4.08),(.60,4.24),(.50,4.30)],CREAM,body,scale=(1,.70,1))
for s in(-1,1):
    L=empty('leg',root,(s*.40,0,0)); L.rotation_quaternion=Euler((0,-s*R(4.5),s*R(14))).to_quaternion()
    ball('hip',.34,DARK,L,(0,0,3.78)); ball('knee',.235,DARK,L,(0,-.02,2.08))
    lathe('thigh',[(.20,2.22),(.29,2.28),(.315,2.60),(.375,3.15),(.36,3.55),(.24,3.76),(.10,3.80)],CREAM,L)
    lathe('shin',[(.18,.50),(.235,.56),(.255,.90),(.335,1.45),(.30,1.82),(.20,1.95),(.10,1.97)],CREAM,L)
    kp=lathe('kcap',[(.001,0),(.10,.01),(.17,.04),(.185,.08)],CREAM,L,(0,-.265,2.08),(1,1.25,1)); kp.rotation_euler=(R(-90),0,0)
    lathe('ank',[(.19,.30),(.165,.42),(.19,.56)],DARK,L)
    P=[(.27,.0),(.30,.05),(.29,.15),(.21,.29),(.09,.36),(.001,.37)]
    lathe('foot',P,CREAM,L,(0,-.20,.03),(1.0,1.9,1)); lathe('sole',[(.295,.0),(.31,.03),(.31,.07)],DARK,L,(0,-.20,0),(1.0,1.9,1),sm=False)
# ---- arms: local +Z runs along the limb, local -Y is the back of the hand
arms={}
UA,FA=1.28,1.12
for s in(-1,1):
    sh=empty('sh',body,(s*1.14,0,6.12)); u=empty('u',sh); ball('shD',.32,DARK,sh,(-s*.20,0,0))
    lathe('pauld',[(.001,-.40),(.25,-.33),(.41,-.08),(.40,.14),(.32,.30),(.24,.33),(.001,.33)],CREAM,u,(0,0,.04)); capsule('ua',.19,.17,UA-.15,DARK,u,(0,0,.1))
    lathe('uac',[(.20,.46),(.255,.50),(.265,.72),(.225,.98),(.18,1.02)],CREAM,u)
    el=empty('el',u,(0,0,UA)); ball('elb',.205,DARK,el)
    lathe('fa',[(.16,.14),(.235,.20),(.29,.42),(.265,.68),(.205,.92),(.15,.95)],CREAM,el); lathe('cuff',[(.155,.90),(.165,1.12)],DARK,el,sm=False)
    w=empty('w',el,(0,0,FA)); w.scale=(1.62,1.62,1.62); ball('palm',.15,CREAM,w,(0,0,.13),(.98,.60,1.12))
    fs=[]
    for k in range(4):
        x=-.105+.070*k; F=empty('f',w,(x,-.01,.24)); capsule('f1',.042,.040,.12,CREAM,F); F2=empty('f2',F,(0,0,.14)); capsule('f2',.039,.034,.11,CREAM,F2); fs.append((F,F2))
    T=empty('t',w,(-s*.11,.03,.07)); capsule('t1',.048,.040,.14,CREAM,T); T.rotation_quaternion=Euler((R(-15),-s*R(40),0)).to_quaternion()
    arms[s]=(sh,u,el,w,fs,T)
def basis(z,y):
    z=Vector(z).normalized(); y=Vector(y); y=(y-z*y.dot(z)).normalized(); x=y.cross(z); return Matrix((x,y,z)).transposed().to_quaternion()
def setarm(s,up,fo,palm,curl):
    sh,u,el,w,fs,T=arms[s]; q=basis(up,palm); q2=basis(fo,palm); u.rotation_quaternion=q; el.rotation_quaternion=q.inverted()@q2
    for (F,F2),c in zip(fs,curl):
        F.rotation_quaternion=Euler((-R(82)*c,0,0)).to_quaternion(); F2.rotation_quaternion=Euler((-R(95)*c,0,0)).to_quaternion()
# ---- lights
def area(loc,size,power,col,tgt=(0,0,4.6)):
    l=D.lights.new('a','AREA'); l.size=size; l.energy=power; l.color=col; o=D.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
k=area((-6,-9.5,12.5),4.2,1800,(1,.90,.78)); f=area((6,-10,5),7,200,(.8,.95,1)); f.visible_glossy=False; area((-7,4.4,7),4.6,2600,(1,.58,.14)); area((7,4,6),5.2,2500,(.10,1,.62)); g=area((0,-7,-2),5,90,(1,.8,.6)); g.visible_glossy=False
w=D.worlds.new('w'); sc.world=w; w.use_nodes=True; next(x for x in w.node_tree.nodes if x.type=='BACKGROUND').inputs[0].default_value=(.035,.04,.045,1)
cam=D.objects.new('c',D.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
def camera(cx,cz,h,rx,ry):
    cam.data.type='PERSP'; cam.data.lens=110; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=24; d=h*110/24
    cam.location=(cx,-d,cz+.09*d); cam.rotation_euler=(Vector((cx,0,cz))-cam.location).to_track_quat('-Z','Y').to_euler(); sc.render.resolution_x=rx; sc.render.resolution_y=ry
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=True; sc.cycles.max_bounces=5; sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.view_settings.exposure=0
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.use_persistent_data=True; sc.render.threads_mode='FIXED'; sc.render.threads=4
def pose(p):
    root.rotation_quaternion=Euler((0,0,R(p['yaw']))).to_quaternion(); body.rotation_quaternion=Euler((R(p['lean'][0]),R(p['lean'][1]),0)).to_quaternion()
    head.rotation_quaternion=Euler((R(p['head'][0]),R(p['head'][1]),R(p['head'][2])),'XYZ').to_quaternion()
    iv=(root.rotation_quaternion@body.rotation_quaternion).inverted()
    for s,k in((1,'R'),(-1,'L')): a=p[k]; setarm(s,iv@Vector(a[0]),iv@Vector(a[1]),iv@Vector(a[2]),a[3])
def mix(a,b,t):
    if isinstance(a,dict): return {k:mix(a[k],b[k],t) for k in a}
    if isinstance(a,(list,tuple)): return [mix(x,y,t) for x,y in zip(a,b)]
    return a+(b-a)*t

REST=dict(yaw=8,lean=(0,0),head=(0,0,-2),R=((.20,.04,-1),(.10,-.26,-1),(-1,.1,0),(.30,.34,.38,.42)),L=((-.20,.04,-1),(-.10,-.26,-1),(1,.1,0),(.42,.38,.34,.30)))
def pt(up,fo,hp_): return dict(yaw=16,lean=(0,1.5),head=(hp_,0,15),R=(up,fo,(0,.45,-1),(.0,.95,1,1)),L=REST['L'])
P1,P2,P3=pt((.62,-.30,-.62),(.72,-.35,.72),-9),pt((.60,-.25,-.80),(.95,-.35,.0),3),pt((.42,-.15,-1),(.74,-.35,-.62),13)
WAVE=lambda k:dict(yaw=-4,lean=(3,-2),head=(3,-6-k*2,2),R=((.70,-.25,-.72),(.22+k*.36,-.30,1),(0,1,0),(.02,.0,.02,.05)),L=REST["L"])
ease=lambda t:t*t*(3-2*t)
def ring(i):
    ks=[(0,REST),(9,P1),(15,P2),(21,P3),(30,REST)]
    for (a,A),(b,B) in zip(ks,ks[1:]):
        if a<=i<=b: return mix(A,B,ease((i-a)/(b-a)))
def shot(p,path): pose(p); sc.render.filepath=path; bpy.ops.render.render(write_still=True)
