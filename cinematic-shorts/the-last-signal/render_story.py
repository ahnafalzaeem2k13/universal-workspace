
import bpy
s=bpy.context.scene
# compress original 30-second animation to a 20-second story at 12fps
factor=1.0/3.0
for action in bpy.data.actions:
 for fc in action.fcurves:
  for kp in fc.keyframe_points:
   kp.co.x*=factor
   kp.handle_left.x*=factor
   kp.handle_right.x*=factor
s.frame_start=1;s.frame_end=240;s.render.fps=12
s.render.resolution_x=720;s.render.resolution_y=405;s.render.resolution_percentage=100
s.eevee.taa_render_samples=1
s.use_nodes=False;s.render.use_compositing=False
s.render.image_settings.file_format='PNG'
s.render.filepath='/content/story_frames/f_'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=25
s.render.film_transparent=False
s.render.threads_mode='FIXED';s.render.threads=4
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='/content/the_last_signal_final.blend')
bpy.ops.render.render(animation=True)
