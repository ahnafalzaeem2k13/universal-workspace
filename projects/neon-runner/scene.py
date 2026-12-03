import bpy, math, os
from mathutils import Vector
# NEON RUNNER — original procedural Blender short
OUT = os.path.abspath("projects/neon-runner/render")
os.makedirs(OUT, exist_ok=True)
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.fps=24; scene.frame_start=1; scene.frame_end=192
scene.render.image_settings.file_format='PNG'
scene.render.filepath=os.path.join(OUT,"frame_")
scene.world.color=(0.004,0.006,0.025)
def mat(name,color,metal=0,rough=.4,emission=None,power=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
 if emission:
  p.inputs['Emission Color'].default_value=(*emission,1); p.inputs['Emission Strength'].default_value=power
 return m
asphalt=mat("Wet midnight asphalt",(.012,.018,.04),.45,.22)
dark=mat("Carbon black",(.008,.012,.022),.7,.25)
cyan=mat("Electric cyan",(.01,.5,.9),.25,.25,(.01,.45,1),5)
pink=mat("Neon magenta",(.8,.015,.2),.2,.3,(1,.005,.12),4)
gold=mat("Warm windows",(.8,.25,.025),.1,.3,(1,.12,.01),2)
rubber=mat("Tyres",(.004,.005,.008),.1,.8)
def cube(name,loc,scale,material, bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
 if bevel: mod=o.modifiers.new("Soft machined edges","BEVEL"); mod.width=bevel; mod.segments=2
 return o
def cyl(name,loc,r,depth,material,rot=(0,0,0)):
 bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=depth, location=loc, rotation=rot); o=bpy.context.object; o.name=name; o.data.materials.append(material); return o
# road and lane markings
cube("Endless road",(0,0,-.25),(18,100,.5),asphalt)
for x in [-3,3]:
 for y in range(-45,50,8): cube("Lane dash",(x,y,.015),(.12,3,.025),cyan)
# city canyon
for side in [-1,1]:
 for i in range(13):
  y=-40+i*7; h=8+(i*7%17); w=3+(i%3)*.8
  b=cube("Tower",(side*(7+w/2),y,h/2),(w,5,h),dark,.12)
  # glowing window grids on road-facing side
  for z in range(2,int(h)-1,3):
   for yy in [-1.5,0,1.5]:
    cube("Window",(side*(7-.015),y+yy,z),(.035,.65,.9),gold)
  # rooftop neon bars
  cube("Roof neon",(side*(7+w/2),y,h+.08),(w*.8,.08,.06),pink if i%2 else cyan)
# bike body, wheels, rider silhouette
bike_x=0
for y in [-1.05,1.0]:
 wheel=cyl("Motorbike wheel",(bike_x,y,.62),.58,.22,rubber,(math.pi/2,0,0))
 tor=wheel.modifiers.new("Tyre profile","BEVEL"); tor.width=.08; tor.segments=3
 cyl("Wheel hub",(bike_x,y,.62),.22,.24,cyan,(math.pi/2,0,0))
cube("Bike chassis",(0,0,1.1),(.62,2.25,.38),dark,.18)
cube("Fuel tank",(0,-.05,1.48),(.82,.8,.42),pink,.18)
cube("Front fairing",(0,-1.12,1.32),(.78,.48,.45),dark,.15)
cube("Headlight",(0,-1.37,1.34),(.48,.05,.16),cyan,.04)
# rider
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(0,.15,2.12)); rider=bpy.context.object; rider.name="Rider helmet"; rider.scale=(.38,.38,.42); rider.data.materials.append(dark)
cube("Rider torso",(0,.35,1.9),(.68,.55,.82),dark,.2)
# glowing trail strips behind bike
for x in [-.42,.42]:
 c=cube("Energy trail",(x,3,.55),(.07,5,.08),pink if x<0 else cyan)
 c.keyframe_insert(data_path="location",frame=1); c.location.y=7; c.keyframe_insert(data_path="location",frame=192)
# rain streaks as slender emissive rods
for i in range(90):
 x=((i*37)%170)/10-8.5; y=((i*19)%90)-45; z=((i*13)%15)+1
 o=cube("Rain streak",(x,y,z),(.018,.12,.018),cyan if i%4==0 else gold)
# camera
bpy.ops.object.camera_add(location=(0,7,5.0)); cam=bpy.context.object; scene.camera=cam
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
aim(cam,(0,-4,1.1)); cam.data.lens=38
cam.location=(0,9,5.5); cam.keyframe_insert(data_path="location",frame=1); cam.location=(0,3.5,3.5); cam.keyframe_insert(data_path="location",frame=192)
# lights
def area(loc,power,color,size):
 bpy.ops.object.light_add(type='AREA', location=loc); l=bpy.context.object; l.data.energy=power; l.data.color=color; l.data.shape='DISK'; l.data.size=size; aim(l,(0,0,0))
area((0,2,9),1800,(.08,.25,1),9); area((6,-4,5),1300,(1,.02,.12),7); area((-6,0,4),1000,(.02,.5,1),6)
bpy.ops.object.light_add(type='AREA', location=(0,-8,3)); key=bpy.context.object; key.data.energy=900; key.data.color=(.05,.5,1); key.data.size=4; aim(key,(0,0,0))
# compositor glow
scene.use_nodes=True; nt=scene.node_tree; nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers'); glare=nt.nodes.new('CompositorNodeGlare'); glare.glare_type='FOG_GLOW'; glare.threshold=1.2
out=nt.nodes.new('CompositorNodeComposite'); nt.links.new(rl.outputs['Image'],glare.inputs['Image']); nt.links.new(glare.outputs['Image'],out.inputs['Image'])
scene.view_settings.view_transform='AgX'
# title via text object in scene
bpy.ops.object.text_add(location=(-2.3,-3.0,4.8), rotation=(math.radians(72),0,0))
txt=bpy.context.object; txt.data.body="NEON RUNNER"; txt.data.align_x='CENTER'; txt.data.size=.62; txt.data.extrude=.008; txt.data.materials.append(cyan)
# title fades in by scale
txt.scale=(0,0,0); txt.keyframe_insert(data_path='scale',frame=1); txt.scale=(1,1,1); txt.keyframe_insert(data_path='scale',frame=28)
# output and render
scene.render.image_settings.color_mode='RGB'
scene.render.filepath=os.path.join(OUT,"frame_")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"NEON_RUNNER.blend"))
bpy.ops.render.render(animation=True)
