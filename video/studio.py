"""Blender background script. Only solid objects, no water is rendered here."""
import bpy as b, sys, os, math, json
from math import sin,cos,pi,radians as rad
from mathutils import Vector,Matrix
from pathlib import Path
w=Path(__file__).parent/'work'
params=json.loads((w/'studio.json').read_text())
scene=b.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=7
scene.cycles.use_denoising=True
scene.cycles.max_bounces=5
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_percentage=100
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.24,.32,.45,1)
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
def material(name,col,rough=.25,metal=0):
    m=b.data.materials.new(name)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*col,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    p.inputs['Coat Weight'].default_value=.22 if metal==0 else .06
    return m
milk=material('Porcelain',(.73,.85,.85),.2)
blue=material('Indigo',(.023,.078,.115),.19)
brass=material('Brass',(.65,.32,.09),.23,.77)
wood=material('Walnut',(.075,.03,.016),.36)
cloth=material('Linen',(.82,.83,.83),.9)
n=cloth.node_tree.nodes
noise=n.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=850
bump=n.new('ShaderNodeBump')
bump.inputs['Strength'].default_value=.31
bump.inputs['Distance'].default_value=.11
cloth.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
cloth.node_tree.links.new(bump.outputs['Normal'],n.get('Principled BSDF').inputs['Normal'])
I=Matrix.Identity(4)
def TF(x=0,z=0,a=0,y=0):
    return Matrix.Translation(Vector((x,y,z)))@Matrix.Rotation(rad(a),4,'Y')
def grid(rows,m,T=I,closed=True,sub=1):
    N=len(rows[0])
    faces=[]
    for j in range(len(rows)-1):
        for i in range(N-int(not closed)):
            k=j*N+i;l=j*N+(i+1)%N
            faces.append((k,l,l+N,k+N))
    mesh=b.data.meshes.new('Mesh')
    mesh.from_pydata([v for row in rows for v in row],[],faces)
    mesh.update()
    o=b.data.objects.new('Form',mesh)
    scene.collection.objects.link(o)
    o.matrix_world=T
    o.data.materials.append(m)
    for f in mesh.polygons:f.use_smooth=True
    if sub:
        mod=o.modifiers.new('Smooth','SUBSURF')
        mod.render_levels=sub
    return o
def lathe(prof,m,T=I,rib=0):
    rows=[]
    for z,r in prof:
        ring=[]
        for i in range(192):
            t=2*pi*i/192
            a=r+rib*(r/16)**3*cos(32*t)
            ring.append((a*cos(t),a*sin(t),z))
        rows.append(ring)
    grid(rows,m,T)
def band(z,r,s,m,T):
    lathe([(z+s*sin(i*pi/8),r+s*cos(i*pi/8)) for i in range(18)],m,T)
def tube(nodes,m,T=I):
    rows=[]
    for i,(x,z,r) in enumerate(nodes):
        a,b=nodes[max(0,i-1)],nodes[min(i+1,len(nodes)-1)]
        q=math.atan2(b[1]-a[1],b[0]-a[0])
        rows.append([(x-sin(q)*r*cos(t*pi/20),r*sin(t*pi/20),z+cos(q)*r*cos(t*pi/20)) for t in range(40)])
    grid(rows,m,T,True,2)
def tea(T):
    lathe([(-12,0),(-12,8),(-11.8,8.4),(-11,8.5),(-10.6,8.9),(-9.4,11.4),(-7,14),(-3,16.3),(2,16.6),(6,15),(9,12.5),(10,9.3),(10.7,8.9),(11.5,9),(11.9,8.4),(11.4,7),(9,0)],milk,T,.125)
    for z,r,s,m in [(-11.6,8.35,.2,brass),(10.7,9,.24,blue),(11.2,9,.12,brass),(12,9.4,.28,brass),(-10.5,9,.17,blue)]:
        band(z,r,s,m,T)
    lathe([(11.6,0),(11.6,9.4),(12,9.6),(12.65,9.2),(13.8,6),(14.3,1),(14.2,0)],blue,T)
    lathe([(14,0),(14,2),(15,1.4),(15.5,2.4),(16.4,2.45),(17,1.7),(17,0)],wood,T)
    band(14.55,1.75,.22,brass,T)
    tube([(-11,7,2.3),(-17,10,1.8),(-22,10,1.8),(-25,7,1.7),(-25,2,1.5),(-23,-4,1.5),(-18,-8,1.4),(-11,-7,1.9)],blue,T)
def mug(T,cup=False):
    lathe([(0,0),(0,5),(.45,5.25),(.7,5.25),(1.2,6.1),(2.6,7.3),(5.4,8.1),(7.7,8.3),(8,8.25),(8,7.8),(7.8,7.72),(5,7.5),(2,6.5),(1,4),(1,0)],milk,T,.055)
    band(7.84,8.15,.17,brass,T)
    band(6.87,8.21,.18,blue,T)
    tube([(7,6,.83),(10,7,.8),(12,6,.74),(12,3,.72),(10,1.4,.68),(7,2,.8)],milk,T)
def spout(pid,beta):
    # Revolve the saved profile to form the visible discharge edge, then sweep to the belly.
    prof=params[pid]['contour']
    end=prof[0][0]
    rear=end-6.7
    nodes=[(-23,2,6.1,-15),(-17,-.35,5.25,-18),(-12,-2.6,4.55,-8),(-8.6,-4.7,4.2,19),(-6.3,-5.7,4,50)]
    rows=[]
    ang=[i*pi/40 for i in range(80)]
    for x,z,r,a in nodes:
        rows.append([(x+sin(rad(a))*r*cos(t),r*sin(t),z-cos(rad(a))*r*cos(t)) for t in ang])
    def ring(x,y,r,depth,back,up):
        return [(x-r*(1-cos(t)),depth*sin(t),-y+up*(1-cos(t))/2) for t in ang]
    for x,y in reversed(prof):
        k=y/5.2
        back=rear*(1-k)+(-10)*k
        rows.append(ring(x,y,(x-back)/2,3.55+k*.85,back,4.8-2.95*k))
    for delta,y,up in [(.18,-.03,4.8),(.55,.14,4.55),(.78,.5,4.3),(1.2,2.4,3.9),(1.3,4,3.2),(3.3,5,0)]:
        rows.append(ring(end-delta,y,3.35-delta,3.55-delta,rear,up))
    o=grid(rows,milk,TF(a=beta))
    o.data.materials.append(blue)
    o.data.materials.append(brass)
    for f in o.data.polygons:
        j=f.index//80
        if j>=len(rows)-5:f.material_index=1
        elif j>=len(rows)-7:f.material_index=2
def plate(pid):
    tea(TF(-29,13,35))
    spout(pid,params[pid]['tilt'])
    level=-12.65 if pid=="R1" else -20.5
    mug(TF(12 if pid=="R1" else 11,level))
    rows=[]
    for j in range(188):
        y=j*.65-91
        rows.append([(x,y,level+.08*sin(.63*x+.26*y)+.06*cos(x*.3-.22*y)+.12*sin(.22*x+.12*y)) for x in range(-95,76)])
    grid(rows,cloth,I,False,0)
def icon(i):
    if i==1:
        tea(I)
        tube([(10,-2,6),(18,-2,5),(21,4,3.4),(24,10,2.8),(27,11,3.8)],milk)
    if i in (2,3,5):
        h={2:14,3:9,5:14}[i]
        l={2:10,3:12.5,5:7}[i]
        mat=blue if i==5 else milk
        lathe([(-h,0),(-h,10),(-h+1,11),(-h+4,12),(1,12),(.72*h,l),(h,l+1),(h,l),(.78*h,l-.9),(0,11),(-h+2,10),(-h+2,0)],mat,I,.15)
        band(h-.4,l+.45,.33,brass,I)
        tube([(-9,h*.76,1.6),(-16,h*.8,1.35),(-19,.5,1.25),(-17,-h*.65,1.2),(-9,-h*.56,1.7)],blue if i!=5 else wood)
        tube([(l-2,h-5,4),(l+2,h-3,3),(l+6,h+.4,1.6)],mat)
        if i==3:
            for j in range(5):tube([(-3,j*2.7-5,.3),(1+j%2*4,j*2.7-5,.3)],blue,TF(y=-11.94))
        if i==5:lathe([(h,0),(h,8),(h+.5,8),(h+2,3),(h+3,1),(h+4,2),(h+5,0)],wood)
    if i==4:
        lathe([(-11,0),(-11,14),(-10,15),(-5,15),(8,8),(9,8),(9,0)],blue)
        band(9,8,.35,brass,I)
        tube([(-7,6,2),(-17,10,2),(-22,6,1.8),(-19,-8,1.8),(-13,-8,1.8)],wood)
        tube([(11,-7,2.3),(19,-9,2),(21,-6,1.4),(21,12,1.2),(26,14,1.2),(31,12,1.35)],brass)
        lathe([(9,0),(9,3),(11,4),(12,0)],wood)
    if i==6:
        mug(TF(-2,-6)@Matrix.Diagonal(Vector((1.38,1.38,1.7,1))))
def aim(obj,loc,target):
    obj.location=loc
    obj.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def render(name,big):
    for o in list(b.data.objects):b.data.objects.remove(o,do_unlink=True)
    if big:plate(name)
    else:icon(int(name[-1]))
    for loc,energy,sz,col in [((-36,-46,61),68000,41,(1,.89,.76)),((17,23,48),91000,30,(.62,.83,1)),((40,-28,13),26000,21,(.68,.88,1)),((-50,13,24),37000,21,(1,.85,.65))]:
        b.ops.object.light_add(type='AREA')
        l=b.context.object
        aim(l,loc,(-12,0,3))
        l.data.energy=energy;l.data.shape='DISK';l.data.size=sz;l.data.color=col
    b.ops.object.camera_add()
    cam=scene.camera=b.context.object
    cam.data.type='ORTHO'
    cam.data.ortho_scale=90 if big else (57 if name=='icon4' else 58 if name=='icon1' else 44)
    cam.data.clip_end=500
    center=Vector((-14,0,9 if name=="R1" else 5)) if big else Vector((4 if name=='icon4' else 0,0,0))
    aim(cam,center+Vector((0 if big else 36,-135,24 if big else 42)),center)
    scene.render.resolution_x=1350 if big else 260
    scene.render.resolution_y=1080 if big else 220
    scene.render.filepath=str(w/(name+'.png'))
    b.ops.render.render(write_still=True)
for name in sys.argv[sys.argv.index('--')+1:]:render(name,not name.startswith('icon'))


