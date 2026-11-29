
import bpy, math, random
from mathutils import Vector
from math import sin, cos, pi
random.seed(44)
bpy.ops.wm.open_mainfile(filepath='/content/the_last_signal.blend')
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'
s.eevee.taa_render_samples=16
s.render.resolution_x=640; s.render.resolution_y=360; s.render.resolution_percentage=100
s.render.fps=24; s.frame_start=1; s.frame_end=720
s.render.image_settings.file_format='PNG'
s.render.filepath='/content/full_frames/shot_'
s.render.film_transparent=False
# turn off expensive cycles
s.cycles.samples=8
# object/material helpers
def mat(name,color,metal=0,rough=.5,emission=None,strength=0):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
 m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
 if emission:
  bs.inputs['Emission Color'].default_value=(*emission,1); bs.inputs['Emission Strength'].default_value=strength
 return m
def smooth(o):
 if o.type=='MESH':
  for p in o.data.polygons:p.use_smooth=True
 return o
def uv(name,loc,scale,material):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=1,location=loc)
 o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(material);smooth(o);return o
def cube(name,loc,scale,material,bevel=.1):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material)
 if bevel:
  b=o.modifiers.new('Machined edge','BEVEL');b.width=bevel;b.segments=3
  o.modifiers.new('Normals','WEIGHTED_NORMAL')
 return o
def aim(frame,loc,target):
 cam=s.camera;cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.keyframe_insert(data_path='location',frame=frame);cam.keyframe_insert(data_path='rotation_euler',frame=frame)
# camera story: landing -> discovery -> approach -> awakening -> reveal -> departure
aim(1,(-13,-24,8),(-2,0,2))
aim(95,(-8,-17,6),(-1,0,2.5))
aim(96,(0,-16,5.2),(0,1,4))
aim(215,(0,-12,4.8),(0,1,4.5))
aim(216,(5,-9,8),(0,1,5))
aim(335,(3,-8,7),(0,1,5))
aim(336,(-7,-13,9),(0,1,5))
aim(455,(-5,-10,8),(0,1,5))
aim(456,(0,-19,11),(0,1,4))
aim(575,(0,-14,9),(0,1,4.5))
aim(576,(10,-20,7),(0,1,4))
aim(720,(22,-28,11),(0,0,3))
# smooth camera keys but retain cinematic transitions
for fc in s.camera.animation_data.action.fcurves:
 for kp in fc.keyframe_points: kp.interpolation='BEZIER'
# crashed exploration capsule on left side of dais
silver=mat('Pod silver',(.16,.24,.31),.82,.25)
orange=mat('Emergency orange',(.8,.12,.025),.3,.3,(1,.08,.01),2.5)
pod=uv('Wrecked survey capsule',(-7,-3,1.0),(2.1,1.1,.72),silver)
pod.rotation_euler[1]=-.18
uv('Pod nose',(-8.8,-3,1.15),(.6,.72,.58),mat('Nose ceramic',(.035,.08,.12),.8,.2))
for i in range(3):
 bpy.ops.mesh.primitive_torus_add(major_radius=.58-i*.1,minor_radius=.06,location=(-6.4+i*.5,-3,1.1),rotation=(0,pi/2,0))
 bpy.context.object.data.materials.append(orange)
for x in [-7.8,-6.4]:
 beacon=uv('Blinking distress beacon',(x,-3,1.8),(.13,.13,.13),orange)
 beacon.scale=(.13,.13,.13);beacon.keyframe_insert(data_path='scale',frame=1)
 beacon.scale=(.3,.3,.3);beacon.keyframe_insert(data_path='scale',frame=36)
 beacon.scale=(.13,.13,.13);beacon.keyframe_insert(data_path='scale',frame=72)
 beacon.scale=(.3,.3,.3);beacon.keyframe_insert(data_path='scale',frame=108)
# trail of glowing footprints from pod toward astronaut
footmat=mat('Footprint phosphor',(.02,.25,.38),.1,.3,(.01,.3,.7),1.5)
for i in range(9):
 x=-5.4+i*.55;y=-2.8+i*.17
 f=uv('Glowing footprint',(x,y,.54),(.12,.24,.035),footmat)
 f.rotation_euler[2]=-.25
# huge entity rises from ocean behind the spire: shadow body with glowing eyes
entitymat=mat('Deep one skin',(.002,.012,.027),.25,.35)
entity=uv('The deep one',(0,12,7),(3.0,1.3,5.5),entitymat)
entity.scale=(.001,.001,.001);entity.keyframe_insert(data_path='scale',frame=330)
entity.scale=(.001,.001,.001);entity.keyframe_insert(data_path='scale',frame=430)
entity.scale=(1,1,1);entity.keyframe_insert(data_path='scale',frame=520)
entity.scale=(1.1,1.1,1.05);entity.keyframe_insert(data_path='scale',frame=620)
# crown tentacles
tent=mat('Tentacle edge',(.01,.07,.12),.4,.25,(.0,.08,.16),.6)
for i in range(7):
 x=(i-3)*.75
 bpy.ops.mesh.primitive_torus_add(major_radius=1.4+random.random()*.4,minor_radius=.09,major_segments=32,minor_segments=8,location=(x*.7,11.4,8.7+i*.12),rotation=(pi/2,.1*x,0))
 t=bpy.context.object;t.name='Crown tendril';t.scale=(.65,.8,1);t.data.materials.append(tent)
 t.scale=(.001,.001,.001);t.keyframe_insert(data_path='scale',frame=330)
 t.scale=(.001,.001,.001);t.keyframe_insert(data_path='scale',frame=430)
 t.scale=(1,1,1);t.keyframe_insert(data_path='scale',frame=520)
# eyes ignite late
eye=mat('Ancient eye light',(.01,.5,.9),.1,.2,(.01,.65,1),0)
for x in [-1.15,1.15]:
 e=uv('Eye of the deep',(x,10.7,8.1),(.34,.16,.25),eye)
 bs=eye.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Emission Strength'].default_value=0
 bs.inputs['Emission Strength'].keyframe_insert(data_path='default_value',frame=480)
 bs.inputs['Emission Strength'].default_value=9
 bs.inputs['Emission Strength'].keyframe_insert(data_path='default_value',frame=560)
# wave rings around island to show pulse
for r in [5.7,7.2,8.8,10.5]:
 bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=.035,major_segments=96,minor_segments=6,location=(0,1,.35))
 ring=bpy.context.object;ring.name='Signal shockwave';ring.data.materials.append(footmat)
 ring.scale=(.1,.1,.1);ring.keyframe_insert(data_path='scale',frame=355)
 ring.scale=(1,1,1);ring.keyframe_insert(data_path='scale',frame=445)
 ring.scale=(1.4,1.4,1.4);ring.keyframe_insert(data_path='scale',frame=520)
# orbiting core pulse
core=bpy.data.objects.get('Signal core')
if core:
 core.scale=(.45,.45,.45);core.keyframe_insert(data_path='scale',frame=1)
 core.scale=(1.25,1.25,1.25);core.keyframe_insert(data_path='scale',frame=350)
 core.scale=(.45,.45,.45);core.keyframe_insert(data_path='scale',frame=450)
 core.scale=(1.6,1.6,1.6);core.keyframe_insert(data_path='scale',frame=550)
# final luminous beam
beam=mat('Signal beam',(.02,.35,.8),.05,.2,(.01,.3,1),0)
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.16,depth=1,location=(0,1,15))
ray=bpy.context.object;ray.name='Beam into the sky';ray.data.materials.append(beam)
ray.scale=(.001,.001,.001);ray.keyframe_insert(data_path='scale',frame=500)
ray.scale=(1,1,15);ray.keyframe_insert(data_path='scale',frame=590)
ray.scale=(.001,.001,.001);ray.keyframe_insert(data_path='scale',frame=650)
# camera subtle handheld/dolly via focal length
cam=s.camera
cam.data.lens=36;cam.data.keyframe_insert(data_path='lens',frame=1)
cam.data.lens=55;cam.data.keyframe_insert(data_path='lens',frame=215)
cam.data.lens=42;cam.data.keyframe_insert(data_path='lens',frame=456)
cam.data.lens=32;cam.data.keyframe_insert(data_path='lens',frame=720)
# animate main halo rotations already animated; ensure all interpolations smooth
for ob in s.objects:
 if ob.animation_data and ob.animation_data.action:
  for fc in ob.animation_data.action.fcurves:
   for kp in fc.keyframe_points: kp.interpolation='BEZIER'
# render
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='/content/the_last_signal_full.blend')
