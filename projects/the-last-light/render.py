import math, os, subprocess
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter
W,H,FPS,D=540,960,24,12
ROOT=os.path.dirname(__file__); OUT=os.path.join(ROOT,"out"); os.makedirs(OUT,exist_ok=True)
silent=os.path.join(OUT,"visual.mp4"); wav=os.path.join(OUT,"score.wav"); final=os.path.join(OUT,"THE_LAST_LIGHT.mp4")
cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",silent]
enc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
rng=np.random.default_rng(11); stars=[(int(rng.integers(0,W)),int(rng.integers(30,500)),float(rng.random())) for _ in range(85)]
Y=np.linspace(0,1,H)[:,None,None]; top=np.array([5,12,34])[None,None,:]; mid=np.array([13,39,65])[None,None,:]; low=np.array([4,15,29])[None,None,:]
grad=np.where(Y<.58,top+(mid-top)*(Y/.58),mid+(low-mid)*((Y-.58)/.42))
for f in range(FPS*D):
 t=f/FPS; a=np.broadcast_to(grad,(H,W,3)).copy(); im=Image.fromarray(a.astype("uint8")).convert("RGBA"); d=ImageDraw.Draw(im,"RGBA")
 d.ellipse((344,118,476,250),fill=(114,177,191,16)); d.ellipse((357,131,463,237),fill=(190,216,205,225)); d.ellipse((380,112,486,218),fill=(7,20,39,245))
 for x,y,p in stars: d.ellipse((x,y,x+2,y+2),fill=(190,226,235,int(80+130*(.5+.5*math.sin(t*1.4+p*8)))))
 for j in range(3):
  pts=[(x,270+j*42+math.sin(x*.012+t*.55+j)*38+math.sin(x*.026-t*.8)*15) for x in range(-20,W+30,8)]
  d.line(pts,fill=(43,220,190,30),width=25); d.line(pts,fill=(88,244,211,35),width=3)
 for j in range(8):
  x=((j*113-t*18)%(W+180))-90; y=300+j*25; d.ellipse((x-90,y-30,x+120,y+42),fill=(10,28,47,105))
 d.rectangle((0,565,W,H),fill=(3,15,29,255))
 d.polygon([(0,584),(55,548),(96,576),(145,554),(208,586),(0,620)],fill=(5,19,31,255))
 d.polygon([(380,580),(432,541),(470,568),(540,548),(540,630)],fill=(5,18,30,255))
 # Whale breaks the surface; glowing linework and eye.
 rise=max(0,min(1,(t-2.2)/2.5)); cx=258+24*math.sin(t*.55); cy=706-75*rise+18*math.sin(t*.8)
 whale=Image.new("RGBA",(W,H)); wd=ImageDraw.Draw(whale)
 wd.ellipse((cx-205,cy-80,cx+205,cy+65),fill=(2,28,43,245),outline=(35,210,190,220),width=4)
 wd.polygon([(cx-155,cy-10),(cx-280,cy-98),(cx-260,cy+12),(cx-300,cy+70),(cx-155,cy+45)],fill=(3,34,49,250),outline=(45,205,187,190))
 wd.polygon([(cx+130,cy-5),(cx+245,cy-75),(cx+230,cy+25),(cx+275,cy+65),(cx+130,cy+40)],fill=(3,34,49,250),outline=(45,205,187,190))
 for k in range(8):
  yy=cy-54+k*13; wd.line([(int(cx-145+i*19),int(yy+math.sin(i*.65+t+k)*7)) for i in range(16)],fill=(76,255,217,140),width=2)
 wd.ellipse((cx+112,cy-28,cx+131,cy-9),fill=(176,255,220,255))
 im=Image.alpha_composite(im,whale.filter(ImageFilter.GaussianBlur(17))); im=Image.alpha_composite(im,whale)
 d=ImageDraw.Draw(im,"RGBA")
 # Lighthouse on jagged headland.
 d.polygon([(365,690),(410,635),(470,620),(540,660),(540,960),(335,960)],fill=(8,23,36,255))
 d.polygon([(410,650),(423,440),(465,440),(480,665)],fill=(184,192,177,255)); d.polygon([(440,445),(465,440),(480,665),(455,665)],fill=(85,113,116,255))
 d.rectangle((418,420,470,455),fill=(28,46,57,255)); d.rectangle((425,400,464,434),fill=(224,236,206,245)); d.polygon([(418,400),(444,378),(472,400)],fill=(20,34,45,255))
 ang=math.sin(t*.38)*.5; ex=445-460*math.cos(ang); ey=417-460*math.sin(ang)-30
 beam=Image.new("RGBA",(W,H)); ImageDraw.Draw(beam).polygon([(445,417),(ex-55,ey-70),(ex+55,ey+70)],fill=(204,244,218,25))
 im=Image.alpha_composite(im,beam.filter(ImageFilter.GaussianBlur(15))); d=ImageDraw.Draw(im,"RGBA")
 for layer in range(5):
  y0=585+layer*78
  for x in range(-30,W+30,38):
   yy=y0+math.sin(x*.027+t*(1.3+layer*.15)+layer)*12; d.arc((x,yy,x+18,yy+9),180,350,fill=(55,163,165,85-layer*10),width=2)
 for k in range(18):
  x=(k*71+int(t*54))%W; y=650+(k*47)%290; d.ellipse((x-2,y-2,x+2,y+2),fill=(150,231,213,90))
 d.polygon([(0,850),(55,806),(104,837),(150,960),(0,960)],fill=(4,14,25,255)); d.polygon([(470,790),(510,820),(540,805),(540,960),(450,960)],fill=(3,13,23,255))
 if t>9.25:
  alpha=int(255*max(0,min(1,(t-9.25)/1.2))); d.rectangle((0,0,W,H),fill=(1,7,17,int(95*alpha/255)))
  d.text((270,425),"THE LAST LIGHT",anchor="mm",fill=(225,246,234,alpha)); d.line((155,462,385,462),fill=(103,218,196,alpha),width=2); d.text((270,495),"WHEN THE DEEP AWAKES",anchor="mm",fill=(151,204,198,alpha))
 arr=np.asarray(im.convert("RGB")).copy(); arr=np.clip(arr.astype(np.int16)+rng.normal(0,1.5,(H,W,1)),0,255).astype("uint8"); enc.stdin.write(arr.tobytes())
enc.stdin.close(); assert enc.wait()==0
sr=24000; n=sr*D
with sf.SoundFile(wav,"w",samplerate=sr,channels=2,subtype="PCM_16") as wf:
 for start in range(0,n,sr):
  ix=np.arange(start,min(start+sr,n)); t=ix/sr; fade=np.minimum(1,t/1.4)*np.minimum(1,(D-t)/1.4)
  mono=.12*np.sin(2*np.pi*55*t)+.045*np.sin(2*np.pi*110*t)+.035*np.sin(2*np.pi*164.81*t+.4*np.sin(t*.4))+.10*(.5+.5*np.sin(2*np.pi*.42*t))**3*np.sin(2*np.pi*90*t)
  mono+=sum(.018*np.sin(2*np.pi*hz*t+np.sin(t*.6+k)*.7) for k,hz in enumerate([440,554.37,659.25]))
  for bt,hz in [(3.2,659),(6.1,880),(9.1,987)]:
   q=np.maximum(0,t-bt); mono+=.08*np.exp(-q*2.5)*np.sin(2*np.pi*hz*q)*(t>=bt)
  mono*=fade; wf.write(np.column_stack([mono*.98,mono*(.88+.1*np.sin(t*.2))]))
subprocess.run(["ffmpeg","-y","-i",silent,"-i",wav,"-c:v","copy","-c:a","aac","-b:a","160k","-shortest",final],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
print(final)
