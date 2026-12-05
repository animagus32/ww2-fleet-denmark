"""Mesh assembly in metres: x across ship, y towards bow, z above waterline."""
import math
from mathutils import Vector
import bpy
import bmesh
from finishes import FAMILY, prepare

PALETTE = {
    'Hull':('#6c787c',.79), 'Hood grey':('#505b62',.81), 'Upperworks':('#949d9b',.79),
    'Splinter shield':('#7a8686',.77),'Painted edge':('#b1b8ae',.74),
    'Iron':('#323c3f',.66),'Charcoal':('#212727',.88),'Boot topping':('#263031',.72),
    'Oxide red':('#74493b',.84),'Graphite bottom':('#464e50',.85),'Teak':('#a39679',.88),
    'Stained deck':('#8597aa',.88),
    'Corticine':('#74644e',.89),'Varnished wood':('#8f6841',.64),'Bronze':('#a27f4b',.40),
    'Boat enamel':('#8c9290',.58),'Boat timber':('#9f8560',.66),'Thwart timber':('#ab916b',.66),
    'Canvas':('#c8c1a5',.92),'Glazing':('#435e66',.22),'Navy serge':('#343f4c',.96),
    'Face':('#af8971',.85),'White':('#dddccc',.83),'Red':('#9b473d',.79),
    'Roundel blue':('#293d58',.8),'Air sea grey':('#717c75',.74),'Air green':('#525e51',.76),
    'Luftwaffe green':('#414f4c',.73),'Pale blue':('#a1b4b5',.76),'Black':('#262923',.76),
    'Flax webbing':('#a39776',.91),'Lamp silver':('#b8c7c4',.24),'Signal yellow':('#d7b456',.89),
    'Fleet hull':('#4f5a61',.76),'Fleet upperworks':('#5e6b72',.78),'Grey canvas':('#606b70',.8),
    'Fleet splinter':('#566269',.77),'Fleet edge':('#778389',.74),
    'MacArthur grey':('#636d71',.77),'Aluminium cap':('#a6aeaf',.54),
    'Gun steel':('#3d464b',.58),'Degaussing':('#374044',.74),'Radar brass':('#6c695d',.54),
    'Funnel black':('#1d2223',.87),
    'Non-slip':('#626562',.88),'Roof grey':('#495157',.76),
    'Dark end paint':('#535e64',.72),'False wave paint':('#b6b9b4',.74),
    'Wing cloth grey':('#646e71',.66),'Wing cloth green':('#616a5e',.66),'Wing cloth pale':('#a5b1a5',.69),
    'Tail cloth green':('#4a554d',.64),'Tail cloth dark':('#35483f',.65),'Maritime green':('#35483f',.58),
    'Watch wool':('#36475a',.91),'Reefer blue':('#394753',.89),'Collar blue':('#52677c',.88),
    'Cap cloth':('#b5b5a3',.86),'Cap ribbon':('#242b32',.81),'Boot leather':('#303432',.56),
    'Hair':('#4c4236',.91),'Dull buckle':('#92816a',.49),'Engine alloy':('#515858',.38),
    'Exhaust bronze':('#816046',.55),'Machined rim':('#909698',.38),'Float lacquer':('#687a79',.48),
    'Canopy glass':('#f7fcfc',.095),'Canopy seal':('#353c37',.84),
    'Arado float paint':('#43524c',.52),'Arado cowling':('#414f4c',.29),'Arado skin join':('#3e4741',.57),'Arado rivet head':('#616c5b',.36),
    'Walrus upper wing':('#646e71',.66),'Walrus lower wing':('#a5b1a5',.69),
    'Cockpit lining':('#38443e',.72),'Seat leather':('#4c392d',.69)
}
FLEET_GREY = {'Upperworks':'Fleet upperworks','Splinter shield':'Fleet splinter',
              'Painted edge':'Fleet edge','Hull':'Fleet hull','Hood grey':'Fleet hull'}
UV_METRES = {'Planked teak':(15,4.8),'Belt plating':(27,12),'Deckhouse paint':(8.5,4.2),
             'Underwater coating':(19,11),'Waterline coating':(14,3.5),
             'Deck surfacing':(7.5,4.2),'Canvas weave':(.28,.14),'Doped linen':(.62,.31),
             'Airframe finish':(3.1,1.55),'Painted aircraft alloy':(1.65,.825),
             'Aircraft canopy':(.72,.36),'Varnished grain':(2.8,.55)}
def linear(x):
    x=int(x,16)/255
    return ((x+.055)/1.055)**2.4 if x>.04045 else x/12.92

def material(name):
    mat=bpy.data.materials.get(name)
    if mat: return mat
    hexcode,rough=PALETTE[name]
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    color=[linear(hexcode[i:i+2]) for i in (1,3,5)]+[1]
    mat.diffuse_color=color
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=color
    shader.inputs['Roughness'].default_value=rough
    shader.inputs['Metallic'].default_value={'Bronze':.76,'Iron':.55,'Lamp silver':.85,'Aluminium cap':.36,'Gun steel':.36,'Degaussing':.16,'Radar brass':.48,'Engine alloy':.66,'Machined rim':.72,'Exhaust bronze':.56,'Arado rivet head':.25}.get(name,0)
    if name=='Canopy glass':
        shader.inputs['Transmission Weight'].default_value=1
        shader.inputs['IOR'].default_value=1.49
        shader.inputs['Specular IOR Level'].default_value=.44
        mat.use_backface_culling=False
    prepare(mat)
    return mat

class Mesh:
    def __init__(self):
        self.vertices=[]; self.faces=[]; self.materials=[]; self.indices=[]; self.smooth=[]
    def quad(self,points,mat):
        start=len(self.vertices)
        self.vertices.extend((x,-y,z) for x,y,z in points)
        self.faces.append(tuple(range(start,start+len(points))))
        if mat not in self.materials:self.materials.append(mat)
        self.indices.append(self.materials.index(mat));self.smooth.append(False)
    def shell(self,rings,mat,smooth=False,caps=True,closed=True):
        start=len(self.vertices); n=len(rings[0])
        faces=[]
        for ring in rings:
            self.vertices.extend((x,-y,z) for x,y,z in ring)
        for j in range(len(rings)-1):
            a=start+j*n
            faces.extend((a+i,a+(i+1)%n,a+(i+1)%n+n,a+i+n) for i in range(n if closed else n-1))
        if caps:
            faces.extend([tuple(reversed(range(start,start+n))),tuple(range(start+(len(rings)-1)*n,start+len(rings)*n))])
        if mat not in self.materials: self.materials.append(mat)
        self.faces.extend(faces); self.indices.extend([self.materials.index(mat)]*len(faces))
        self.smooth.extend([smooth]*(len(faces)-2 if caps else len(faces))+([False,False] if caps else []))
    def block(self,x,y,z,w,l,h,mat='Upperworks',cut=.16,top=.96):
        rings=[]
        for height,size in [(z,1),(z+h*.91,top),(z+h,top*.976)]:
            rings.append([(x+dx*w*.5*size,y+dy*l*.5*size,height) for dx,dy in
                [(-1,-1+cut),(-1+cut,-1),(1-cut,-1),(1,-1+cut),(1,1-cut),(1-cut,1),(-1+cut,1),(-1,1-cut)]])
        self.shell(rings,mat)
    def box(self,x,y,z,w,l,h,mat='Upperworks',top=1.0):
        hw,hl=w*.5,l*.5
        rings=[]
        for height,size in [(z,1.0),(z+h,top)]:
            rings.append([(x-hw*size,y-hl*size,height),(x+hw*size,y-hl*size,height),
                          (x+hw*size,y+hl*size,height),(x-hw*size,y+hl*size,height)])
        self.shell(rings,mat)
    def prism(self,pts,z0,z1,mat='Upperworks',top_scale=1.0,center=None,caps=True):
        if center is None:
            cx=sum(p[0] for p in pts)/len(pts)
            cy=sum(p[1] for p in pts)/len(pts)
        else:
            cx,cy=center
        r0=[(px,py,z0) for px,py in pts]
        r1=[(cx+(px-cx)*top_scale,cy+(py-cy)*top_scale,z1) for px,py in pts]
        self.shell([r0,r1],mat,False,caps)
    def tube(self,points,r,mat='Iron',n=6,caps=False,smooth=True):
        if len(points)<2:return
        vecs=[Vector(p) for p in points]
        rings=[]
        prev_u=None
        for i,p in enumerate(vecs):
            if i==0:
                t=(vecs[1]-vecs[0])
            elif i==len(vecs)-1:
                t=(vecs[-1]-vecs[-2])
            else:
                t=(vecs[i+1]-vecs[i-1])
            if t.length<1e-6:continue
            t.normalize()
            if prev_u is None:
                ref=Vector((0,0,1)) if abs(t.z)<.9 else Vector((0,1,0))
                u=t.cross(ref).normalized()
            else:
                u=prev_u-t*prev_u.dot(t)
                if u.length<1e-6:
                    ref=Vector((0,0,1)) if abs(t.z)<.9 else Vector((0,1,0))
                    u=t.cross(ref).normalized()
                else:
                    u.normalize()
            v=t.cross(u)
            prev_u=u
            rings.append([p+u*(r*math.cos(k*math.tau/n))+v*(r*math.sin(k*math.tau/n)) for k in range(n)])
        if len(rings)>=2:
            self.shell(rings,mat,smooth,caps)
    def rod(self,a,b,r,mat='Iron',n=7,end=None):
        p,q=Vector(a),Vector(b); direction=(q-p).normalized()
        perp=direction.cross(Vector((0,0,1)) if abs(direction.z)<.9 else Vector((0,1,0))).normalized()
        cross=direction.cross(perp)
        circle=[perp*math.cos(i*math.tau/n)+cross*math.sin(i*math.tau/n) for i in range(n)]
        self.shell([[v+u*radius for u in circle] for v,radius in [(p,r),(q,r if end is None else end)]],mat,True)
    def ellipse(self,x,y,z,rx,ry,h,mat,end=.98,n=20):
        circle=[(math.cos(i*math.tau/n),math.sin(i*math.tau/n)) for i in range(n)]
        self.shell([[(x+rx*a*s,y+ry*b*s,z+dz) for a,b in circle] for dz,s in [(0,1),(h,end)]],mat,True)
    def ellipsoid(self,x,y,z,rx,ry,rz,mat,n=16):
        rings=[]
        for j in range(11):
            theta=-math.pi*.499+j*math.pi*.998/10
            rings.append([(x+rx*math.cos(theta)*math.cos(i*math.tau/n),y+ry*math.cos(theta)*math.sin(i*math.tau/n),z+rz*math.sin(theta)) for i in range(n)])
        self.shell(rings,mat,True)
    def rail(self,points,h=1.05,gap=2.3):
        for a,b in zip(points,points[1:]):
            a,b=Vector(a),Vector(b)
            for level in [.44,h]:
                d=Vector((0,0,level));self.rod(a+d,b+d,.037,'Painted edge',5)
            steps=math.ceil((a-b).length/gap)
            for j in range(steps):
                p=a.lerp(b,j/steps); self.rod(p,p+Vector((0,0,h)),.055,'Splinter shield',6)
    def finish(self,name,collection):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices,[],self.faces)
        for name_ in self.materials:
            finish=FLEET_GREY.get(name_,name_) if collection.name in ('hood','wales') else name_
            mesh.materials.append(material(finish))
        mesh.polygons.foreach_set('material_index',self.indices)
        mesh.polygons.foreach_set('use_smooth',self.smooth)
        # Recalculate after reflecting the longitudinal axis into Blender space.
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(mesh);bm.free()
        mesh.update()
        uv=mesh.uv_layers.new(name='Surface metres')
        for poly in mesh.polygons:
            normal=poly.normal
            kind=self.materials[poly.material_index]
            family=FAMILY.get(kind)
            scale=UV_METRES.get(family,(6,3.2))
            for index in poly.loop_indices:
                x,y,z=mesh.vertices[mesh.loops[index].vertex_index].co
                if abs(normal.z)>.72:a,b=-y,x
                elif abs(normal.y)>.78:a,b=x,z
                else:a,b=-y,z
                if kind=='Thwart timber' and abs(normal.z)>.72:a,b=x,-y
                uv.data[index].uv=(a/scale[0],b/scale[1])
        if collection.name in ('arado','walrus'):
            livery=mesh.uv_layers.new(name='Livery')
            for loop in mesh.loops:
                x,y,z=mesh.vertices[loop.vertex_index].co
                livery.data[loop.index].uv=(.5+x/15,.5-y/16+z*.032)
            if collection.name=='walrus':
                wing=mesh.uv_layers.new(name='Wing plan')
                for loop in mesh.loops:
                    x,y,z=mesh.vertices[loop.vertex_index].co
                    wing.data[loop.index].uv=(.5+x/15,.5-y/16)
            mesh.uv_layers.active_index=0
        ob=bpy.data.objects.new(name,mesh);collection.objects.link(ob)
        return ob

