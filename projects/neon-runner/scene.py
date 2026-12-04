import bpy, math, os, random
from mathutils import Vector

# NEON RUNNER — detailed procedural motorcycle + animated chase sequence
OUT = os.path.abspath("projects/neon-runner/render")
os.makedirs(OUT, exist_ok=True)
random.seed(17)
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.fps=24; scene.frame_start=1; scene.frame_end=192
scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"
scene.render.filepath=os.path.join(OUT,"frame_")
scene.world.color=(.003,.005,.018)

def material(name,color,metal=0,rough=.4,emit=None,strength=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*color,1); p.inputs["Metallic"].default_value=metal; p.inputs["Roughness"].default_value=rough
 if emit:
  p.inputs["Emission Color"].default_value=(*emit,1); p.inputs["Emission Strength"].default_value=strength
 return m
asphalt=material("Rain black asphalt",(.012,.018,.035),.55,.22)
carbon=material("Forged carbon",(.009,.014,.024),.72,.24)
tire=material("Rubber",(.003,.004,.007),.05,.82)
steel=material("Brushed titanium",(.19,.25,.32),.82,.28)
cyan=material("Ion cyan",(.005,.35,.8),.3,.22,(.005,.42,1),5)
pink=material("Pulse magenta",(.55,.008,.11),.35,.24,(1,.005,.12),4)
gold=material("City windows",(.8,.18,.025),.1,.35,(1,.12,.015),2)
visor=material("Helmet visor",(.002,.035,.055),.8,.12,(.0,.12,.2),.8)

def cube(name,loc,scale,ma,bevel=.04):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(ma)
 if bevel:
  b=o.modifiers.new("Machined edge radii","BEVEL"); b.width=bevel; b.segments=3
 return o
def uv(name,loc,scale,ma):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=1,location=loc); o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(ma); bpy.ops.object.shade_smooth(); return o
def cyl(name,loc,r,depth,ma,rot=(math.pi/2,0,0),verts=32):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.data.materials.append(ma)
 for p in o.data.polygons:p.use_smooth=True
 return o
def torus(name,loc,major,minor,ma,rot=(math.pi/2,0,0)):
 bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=48,minor_segments=12,location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.data.materials.append(ma)
 for p in o.data.polygons:p.use_smooth=True
 return o
def beam(name,a,b,r,ma):
 d=Vector(b)-Vector(a); mid=(Vector(a)+Vector(b))/2
 o=cyl(name,mid,r,d.length,ma,rot=(0,0,0)); o.rotation_mode="QUATERNION"; o.rotation_quaternion=d.to_track_quat("Z","Y"); return o
def curve(name,points,bevel,ma):
 c=bpy.data.curves.new(name,"CURVE"); c.dimensions="3D"; c.bevel_depth=bevel; c.bevel_resolution=3
 s=c.splines.new("POLY"); s.points.add(len(points)-1)
 for p,co in zip(s.points,points):p.co=(*co,1)
 o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); o.data.materials.append(ma); return o

# Rain-polished road and dense city canyon
cube("Road",(0,0,-.28),(18,110,.5),asphalt,0)
for x in (-3,3):
 for y in range(-50,55,8): cube("Glowing lane marker",(x,y,.0),(.09,3,.025),cyan,.01)
for side in (-1,1):
 for i in range(16):
  y=-48+i*6.5; h=9+(i*11%19); w=3.4+(i%3)*.65
  cube("Tower",(side*(7+w/2),y,h/2),(w,5.8,h),carbon,.12)
  for z in range(2,int(h)-1,3):
   for yy in (-1.8,0,1.8):
    cube("Lit office window",(side*6.99,y+yy,z),(.035,.72,.95),gold,.015)
  cube("Roof neon",(side*(7+w/2),y,h+.08),(w*.82,.07,.06),pink if i%2 else cyan,.015)
# distant skyline haze pillars
for i in range(12):
 x=(-1 if i%2 else 1)*(9+random.random()*5); y=-38-random.random()*15; h=8+random.random()*15
 cube("Distant tower",(x,y,h/2),(2,3,h),carbon,.1)

# Motorcycle assembled around a single animated root. Forward direction is -Y.
root=bpy.data.objects.new("MOTORCYCLE motion rig",None); bpy.context.collection.objects.link(root)
parts=[]
def part(o): parts.append(o); return o
# Wheels, rims, hubs, spokes
for y in (-1.12,1.08):
 part(torus("Wide sport tyre",(0,y,.67),.49,.105,tire))
 part(torus("Forged alloy rim",(0,y,.67),.355,.035,steel))
 part(cyl("Wheel hub",(0,y,.67),.115,.30,steel))
 part(cyl("Cyan hub core",(0,y,.67),.055,.32,cyan))
 for k in range(10):
  a=2*math.pi*k/10
  part(beam("Wheel spoke",(0,y,.67),(math.sin(a)*.34,y,.67+math.cos(a)*.34),.014,steel))
 # brake discs and calipers
 part(torus("Perforated brake disc",(0,y+(.17 if y<0 else -.17),.67),.245,.018,steel))
 part(cube("Brake caliper",(.22,y,.76),(.12,.1,.2),pink,.025))
# Main frame and swingarm
part(beam("Main frame",(0,.75,1.0),(0,-.62,1.12),.075,steel))
part(beam("Lower frame",(0,.72,.82),(0,-.48,.83),.07,steel))
part(beam("Rear swingarm",(-.0,.85,.67),(0,.05,1.0),.075,steel))
part(beam("Front fork left",(-.22,-.75,1.45),(-.22,-1.12,.72),.055,steel))
part(beam("Front fork right",(.22,-.75,1.45),(.22,-1.12,.72),.055,steel))
# engine block, exhausts, radiator
part(uv("Engine block",(0,.1,.94),(.39,.53,.35),steel))
part(cube("Engine casing",(0,.12,.91),(.72,.66,.4),carbon,.12))
for x in (-.25,.25):
 part(cyl("Exhaust pipe",(x,.68,.72),.07,.85,steel,rot=(math.pi/2,0,0)))
 part(cyl("Exhaust tip",(x,1.12,.72),.09,.16,cyan))
part(cube("Radiator",(0,-.45,.98),(.58,.12,.42),steel,.035))
# sculpted tank and fairings
part(uv("Fuel tank",(0,-.05,1.43),(.48,.68,.32),pink))
part(uv("Tank top carbon",(0,-.12,1.69),(.28,.43,.07),carbon))
part(uv("Front fairing",(0,-.88,1.42),(.49,.42,.38),carbon))
part(uv("Rear tail cowl",(0,.78,1.35),(.38,.48,.22),carbon))
part(cube("Cyan headlight",(0,-1.255,1.39),(.38,.045,.13),cyan,.045))
part(cube("Tail light",(0,1.16,1.37),(.28,.04,.09),pink,.025))
# handlebars, mirrors, controls
part(beam("Handlebar",(-.48,-.69,1.57),(.48,-.69,1.57),.035,steel))
for x in (-.5,.5):
 part(beam("Mirror stalk",(x*.75,-.7,1.58),(x,-.82,1.82),.018,steel))
 part(uv("Mirror",(x,-.82,1.84),(.13,.09,.07),carbon))
# rider: tucked racing posture, helmet + visor, torso and limbs
part(uv("Rider torso",(0,.18,2.0),(.34,.48,.52),carbon))
part(uv("Racing helmet",(0,-.18,2.42),(.31,.34,.34),carbon))
part(uv("Dark visor",(0,-.47,2.44),(.255,.055,.16),visor))
part(cube("Helmet cyan stripe",(0,-.2,2.735),(.055,.12,.025),cyan,.01))
for side in (-1,1):
 x=side
 part(beam("Upper arm",(x*.27,.0,2.16),(x*.37,-.42,1.83),.105,carbon))
 part(beam("Forearm",(x*.37,-.42,1.83),(x*.38,-.68,1.58),.085,carbon))
 part(uv("Glove",(x*.38,-.7,1.56),(.10,.13,.08),pink))
 part(beam("Thigh",(x*.2,.38,1.85),(x*.34,.68,1.35),.14,carbon))
 part(beam("Shin",(x*.34,.68,1.35),(x*.28,.22,.92),.105,carbon))
 part(uv("Racing boot",(x*.28,.12,.88),(.14,.27,.12),carbon))
# attach every bike component to root without changing its local coordinates
for o in parts:o.parent=root
root.location=(0,0,0); root.keyframe_insert(data_path="location",frame=1)
root.location=(0,-10,0); root.keyframe_insert(data_path="location",frame=192)
for o in parts:
 if o.name.startswith(("Wide sport tyre","Forged alloy rim","Wheel hub","Cyan hub core","Perforated brake disc")):
  o.rotation_mode="XYZ"; o.keyframe_insert(data_path="rotation_euler",frame=1)
  o.rotation_euler[1] += math.tau*2.8; o.keyframe_insert(data_path="rotation_euler",frame=192)
# slight suspension and lean
root.rotation_euler[1]=math.radians(-2); root.keyframe_insert(data_path="rotation_euler",frame=1)
root.rotation_euler[1]=math.radians(3); root.keyframe_insert(data_path="rotation_euler",frame=96)
root.rotation_euler[1]=math.radians(-4); root.keyframe_insert(data_path="rotation_euler",frame=192)

# twin energy trails follow the bike
for x,ma in ((-.32,pink),(.32,cyan)):
 trail=curve("Ion wake",[(x,1.1,.55),(x,2.2,.55),(x,4.2,.55),(x,6.2,.55)],.045,ma)
 trail.parent=root
 trail.scale=(1,1,1)

# rain streaks and puddle reflections
for i in range(150):
 x=random.uniform(-8,8); y=random.uniform(-45,30); z=random.uniform(1,16)
 part_obj=cube("Rain streak",(x,y,z),(.012,.18,.012),cyan if i%5==0 else steel,.002)
# practical lighting
def area(loc,power,color,size,target=(0,0,0)):
 bpy.ops.object.light_add(type="AREA",location=loc); l=bpy.context.object; l.data.energy=power; l.data.color=color; l.data.shape="DISK"; l.data.size=size
 l.rotation_euler=(Vector(target)-l.location).to_track_quat("-Z","Y").to_euler()
area((0,0,9),1900,(.08,.24,1),9)
area((6,-5,5),1500,(1,.015,.12),7)
area((-6,1,5),1300,(.01,.45,1),7)
area((0,-8,3),1100,(.05,.55,1),4)
# camera rig follows the motorcycle for a dynamic rear chase
bpy.ops.object.camera_add(location=(0,9,4.1)); cam=bpy.context.object; scene.camera=cam
target=bpy.data.objects.new("Camera aim",None); bpy.context.collection.objects.link(target); target.parent=root; target.location=(0,-3.5,1.35)
track=cam.constraints.new("TRACK_TO"); track.target=target; track.track_axis="TRACK_NEGATIVE_Z"; track.up_axis="UP_Y"
cam.data.lens=38
cam.parent=root; cam.location=(0,9,4.1)
cam.keyframe_insert(data_path="location",frame=1); cam.location=(0,8,3.4); cam.keyframe_insert(data_path="location",frame=192)
# title card, restrained and timed
bpy.ops.object.text_add(location=(-2.1,-3.4,4.9),rotation=(math.radians(72),0,0))
title=bpy.context.object; title.data.body="NEON RUNNER"; title.data.align_x="CENTER"; title.data.size=.55; title.data.extrude=.006; title.data.materials.append(cyan)
title.scale=(0,0,0); title.keyframe_insert(data_path="scale",frame=1); title.scale=(1,1,1); title.keyframe_insert(data_path="scale",frame=25)
# Blender 5.x uses layered Actions; retain its default Bezier interpolation.
# Cinematic highlight bloom through the compositor.
scene.use_nodes=True
nodes=scene.node_tree.nodes; links=scene.node_tree.links; nodes.clear()
rl=nodes.new("CompositorNodeRLayers")
glow=nodes.new("CompositorNodeGlare"); glow.glare_type="FOG_GLOW"; glow.quality="MEDIUM"
glow.threshold=1.25; glow.size=8
comp=nodes.new("CompositorNodeComposite")
links.new(rl.outputs["Image"],glow.inputs["Image"])
links.new(glow.outputs["Image"],comp.inputs["Image"])
scene.view_settings.view_transform="AgX"
scene.render.filepath=os.path.join(OUT,"frame_")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"NEON_RUNNER.blend"))
bpy.ops.render.render(animation=True)
