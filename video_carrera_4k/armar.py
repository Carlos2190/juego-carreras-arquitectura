"""Une los cuadros en un MP4. blender -b --python armar.py -- CARPETA SALIDA ancho alto crf"""
import bpy, sys, os, glob
src,dst,w,h,q=sys.argv[-5:]
fs=sorted(glob.glob(os.path.join(src,'[0-9]*.jpg'))+glob.glob(os.path.join(src,'*.png'))); n=len(fs); assert n==480,n
S=bpy.context.scene; s=S.sequence_editor_create().strips.new_image('v',fs[0],1,1)
for f in fs[1:]: s.elements.append(os.path.basename(f))
s.frame_final_duration=n; S.frame_start,S.frame_end=1,n
s.blend_type='ALPHA_OVER'
for f,a in ((1,0),(8,1),(n-16,1),(n,0)): s.blend_alpha=a; s.keyframe_insert('blend_alpha',frame=f)
R=S.render; R.fps,R.resolution_x,R.resolution_y=24,int(w),int(h); R.resolution_percentage=100
S.view_settings.view_transform='Standard'; S.view_settings.look='None'
im=R.image_settings
if hasattr(im,'media_type'): im.media_type='VIDEO'
im.file_format='FFMPEG'; R.ffmpeg.format='MPEG4'; R.ffmpeg.codec='H264'; R.ffmpeg.constant_rate_factor=q; R.ffmpeg.ffmpeg_preset='GOOD'
R.filepath=dst; R.use_file_extension=False; bpy.ops.render.render(animation=True)
