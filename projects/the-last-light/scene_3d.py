import bpy, math, os
from mathutils import Vector
from math import sin, cos, pi
# Clean scene
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for d in bpy.data.materials: bpy.data.materials.remove(d)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys() else 'BLENDER_EEVEE'
scene.eevee.taa_render_samples=32 if hasattr(scene,'eevee') else 32
scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.fps=24; scene.frame_start=1; scene.frame_end=192
scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
scene.world.color=(0.008,0.015,0.035)
scene.view_settings.view_transform='Standard'
def mat(name,color,metal=0,rough=.5, emission=None):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
 if emission:
  p.inputs['Emission Color'].default_value=(*color,1); p.inputs['Emission Strength'].default_value=emission
 return m
deep=mat('Midnight basalt',(0.012,.035,.055),.15,.85)
stone=mat('Lighthouse stone',(.28,.39,.39),.25,.55)
dark=mat('Iron roof',(.025,.06,.075),.55,.4)
water=mat('Deep ocean',(.008,.055,.075),.3,.25)
glow=mat('Bioluminescent teal',(.02,.8,.65),.1,.25,4)
warm=mat('Beacon glass',(.85,.95,.72),.1,.2,5)
moonmat=mat('Moon',(.58,.75,.78),0,.8,1.5)
def assign(o,m): o.data.materials.append(m); return o
def cube(name,loc,scale,ma,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); assign(o,ma)
 if bevel:
  mod=o.modifiers.new('Soft edges','BEVEL'); mod.width=bevel; mod.segments=3
 return o
def uv(name,loc,scale,ma):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=1,location=loc); o=bpy.context.object; o.name=name; o.scale=scale; assign(o,ma); bpy.ops.object.shade_smooth(); return o
def cyl(name,loc,r,depth,ma,vertices=48):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc); o=bpy.context.object; o.name=name; assign(o,ma); bevel=o.modifiers.new('Edge bevel','BEVEL'); bevel.width=.08; bevel.segments=3; o.modifiers.new('Weighted normals','WEIGHTED_NORMAL'); return o
# Ocean plane grid with rolling waves
verts=[]; faces=[]; nx=48; ny=72
for j in range(ny+1):
 y=-18+j*36/ny
 for i in range(nx+1):
  x=-12+i*24/nx; z=-.12+0.16*sin(x*.55+y*.28)
  verts.append((x,y,z))
for j in range(ny):
 for i in range(nx):
  a=j*(nx+1)+i; faces.append((a,a+1,a+nx+2,a+nx+1))
me=bpy.data.meshes.new('Wave mesh'); me.from_pydata(verts,[],faces); me.update()
o=bpy.data.objects.new('Endless dark ocean',me); bpy.context.collection.objects.link(o); assign(o,water)
for p in me.polygons:p.use_smooth=True
# Animated low-amplitude swells make the ocean move throughout the shot.
wave=o.modifiers.new('Rolling ocean swells','WAVE'); wave.height=.18; wave.width=1.8; wave.speed=.15; wave.narrowness=1.2
wave.time_offset=0.0; wave.keyframe_insert(data_path='time_offset',frame=1)
wave.time_offset=2.4; wave.keyframe_insert(data_path='time_offset',frame=193)
# Cliff headland right side
cliff=cube('Jagged headland',(5,-1,-1.8),(8,10,3.5),deep, .35); cliff.rotation_euler[1]=-.12
# Lighthouse tower
tower=cyl('Lighthouse tower',(4.6,-1,1.0),.72,5.6,stone)
cap=cyl('Lantern room',(4.6,-1,4.0),.92,.75,dark)
glass=cube('Glowing lantern',(4.6,-1,4.55),(1.25,1.25,.75),warm,.08)
roof=cyl('Lantern roof',(4.6,-1,5.05),.95,.22,dark,6)
# beacon point light and animated rotation
bpy.ops.object.light_add(type='AREA', location=(4.6,-1,4.55)); beam=bpy.context.object; beam.name='Rotating lighthouse beacon'; beam.data.energy=1700; beam.data.color=(.65,1,.85); beam.data.shape='DISK'; beam.data.size=1.5
beam.rotation_euler=(math.radians(75),0,0)
for f,ang in [(1,0),(193,2*pi)]:
 beam.rotation_euler[2]=ang; beam.keyframe_insert(data_path='rotation_euler',frame=f)
# Moon and stars
uv('Moon',(-4,5,9),(1.25,1.25,1.25),moonmat)
# Whale body rises from ocean; parent empty for animation
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(-1,-1,-1.2)); rig=bpy.context.object; rig.name='Rising ancient sea creature'
body=uv('Whale body',(0,0,0),(3.3,1.05,.9),deep); body.parent=rig; body.location=(0,0,0)
tail=uv('Tail fluke',(3.0,0,.1),(1.1,.22,.75),glow); tail.rotation_euler[1]=.35; tail.parent=rig; tail.location=(3,0,.1)
fin=uv('Pectoral fin',(-.2,-.25,-.55),(1.1,.2,.18),glow); fin.rotation_euler[1]=-.25; fin.parent=rig; fin.location=(-.2,-.25,-.55)
eye=uv('Creature eye',(-2.35,-.88,.15),(.12,.07,.12),warm); eye.parent=rig; eye.location=(-2.35,-.88,.15)
# bioluminescent back ridges
for k in range(7):
 ridge=uv('Glowing dorsal ridge',(-1.4+k*.48,-.05,.82),(.06,.06,.18),glow); ridge.parent=rig; ridge.location=(-1.4+k*.48,-.05,.82)
for f,z in [(1,-3.3),(45,-1.7),(90,-.25),(132,-.15),(170,-1.0),(193,-3.3)]:
 rig.location.z=z; rig.keyframe_insert(data_path='location',frame=f)
# Fog atmosphere
world=scene.world; world.use_nodes=True; bg=world.node_tree.nodes.get('Background'); bg.inputs[0].default_value=(.006,.018,.04,1); bg.inputs[1].default_value=.35
# Lighting
bpy.ops.object.light_add(type='AREA',location=(-3,-5,8)); key=bpy.context.object; key.data.energy=1800; key.data.color=(.25,.65,.75); key.data.shape='DISK'; key.data.size=8; key.rotation_euler=(math.radians(25),0,math.radians(-25))
bpy.ops.object.light_add(type='AREA',location=(1,4,5)); rim=bpy.context.object; rim.data.energy=1100; rim.data.color=(.08,.8,.68); rim.data.size=7; rim.rotation_euler=(math.radians(35),0,0)
# Camera portrait
bpy.ops.object.camera_add(location=(0,-22,7.2)); cam=bpy.context.object; cam.name='Cinematic portrait camera'
target=Vector((0,-.5,1.1)); cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=38; scene.camera=cam
# camera slight push-in
cam.location=(0,-24,7.6); cam.keyframe_insert(data_path='location',frame=1); cam.location=(0,-21.5,7.1); cam.keyframe_insert(data_path='location',frame=193)
# Blender 5 compositor API differs from older versions; keep the render portable.
# Glow is intentionally deferred to the post-production stage.
# output
out=os.path.join(os.path.dirname(__file__),'out'); os.makedirs(out,exist_ok=True)
scene.render.filepath=os.path.join(out,'frame_')
scene.render.image_settings.file_format='PNG'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,'the_last_light_3d.blend'))
bpy.ops.render.render(animation=True)
