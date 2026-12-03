#!/usr/bin/env python3
"""Original procedural short film: Flower in a Hurricane."""
from __future__ import annotations
import argparse, math, os, random, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS, DURATION = 720, 1280, 30, 18.0
SEED = 840213
OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(parents=True, exist_ok=True)

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def smooth(a, b, x):
    q = clamp((x-a)/(b-a))
    return q*q*(3-2*q)

def mix(a, b, t):
    return a + (b-a)*t

def bezier(p0, p1, p2, p3, u):
    v = 1-u
    return (v**3*p0[0] + 3*v*v*u*p1[0] + 3*v*u*u*p2[0] + u**3*p3[0],
            v**3*p0[1] + 3*v*v*u*p1[1] + 3*v*u*u*p2[1] + u**3*p3[1])

def font(path_candidates, size):
    for p in path_candidates:
        if os.path.exists(p):
            try: return ImageFont.truetype(p, size=size)
            except Exception: pass
    return ImageFont.load_default()

SERIF = font([
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
], 43)
SERIF_BOLD = font([
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
], 52)
SMALL = font([
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
], 17)

def centered_tracking(draw, center_x, y, text, fnt, fill, tracking=3, anchor="mm"):
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + tracking*max(0, len(text)-1)
    x = center_x - total/2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill, anchor="lm")
        x += w + tracking

class Film:
    def __init__(self):
        self.rng = random.Random(SEED)
        self.np_rng = np.random.default_rng(SEED)
        self.bg = self.make_background()
        self.vignette = self.make_vignette()
        self.clouds = self.make_clouds()
        self.rain = [(self.rng.uniform(-80,W+80), self.rng.uniform(-H,H),
                      self.rng.uniform(360,850), self.rng.uniform(9,28),
                      self.rng.uniform(.4,1.0)) for _ in range(260)]
        self.grass = [(self.rng.uniform(-20,W+20), self.rng.uniform(1010,1270),
                       self.rng.uniform(38,155), self.rng.uniform(-.8,.8),
                       self.rng.uniform(1.2,4.2), self.rng.random()) for _ in range(110)]
        self.wind_seeds = [(self.rng.uniform(-250,700), self.rng.uniform(180,1000),
                            self.rng.uniform(.6,1.4), self.rng.uniform(40,150))
                           for _ in range(28)]
        self.stars = [(self.rng.uniform(0,W), self.rng.uniform(80,550), self.rng.uniform(.6,1.6))
                      for _ in range(70)]

    def make_background(self):
        y = np.linspace(0,1,H)[:,None,None]
        top = np.array([7,17,31],dtype=np.float32)[None,None,:]
        mid = np.array([18,43,55],dtype=np.float32)[None,None,:]
        low = np.array([34,55,57],dtype=np.float32)[None,None,:]
        a = np.clip(y/.63,0,1)
        upper = top*(1-a)+mid*a
        b = np.clip((y-.63)/.37,0,1)
        arr = upper*(1-b)+low*b
        arr = np.repeat(arr,W,axis=1)
        # Restrained atmospheric haze behind the distant ridge.
        yy,xx = np.mgrid[0:H,0:W]
        haze = np.exp(-(((xx-370)/330)**2+((yy-760)/260)**2)*1.7)[...,None]
        arr += haze*np.array([9,19,17])[None,None,:]
        arr = np.clip(arr,0,255).astype(np.uint8)
        img = Image.fromarray(arr,"RGB").convert("RGBA")
        d = ImageDraw.Draw(img,"RGBA")
        # Distant, layered ridges.
        d.polygon([(0,850),(90,790),(180,840),(270,770),(390,835),(505,780),(620,835),(720,785),(720,1100),(0,1100)], fill=(11,26,36,210))
        d.polygon([(0,910),(120,865),(240,900),(360,842),(500,900),(610,855),(720,900),(720,1150),(0,1150)], fill=(9,22,30,235))
        # Near ridge and the rooted patch.
        d.polygon([(0,1040),(110,1015),(210,1034),(330,995),(440,1024),(560,998),(720,1020),(720,1280),(0,1280)], fill=(7,17,23,255))
        # Thin blue-green rim along ridge.
        d.line([(0,1040),(110,1015),(210,1034),(330,995),(440,1024),(560,998),(720,1020)], fill=(49,81,81,125), width=4)
        return img

    def make_clouds(self):
        layer = Image.new("RGBA",(W,H),(0,0,0,0))
        d = ImageDraw.Draw(layer,"RGBA")
        # Large shelves of storm cloud; each cluster is fixed-seed and softly merged.
        for cx,cy,rx,ry,count,col in [
            (80,285,260,135,19,(9,23,39,205)),
            (390,225,330,155,26,(12,29,45,228)),
            (700,335,250,145,18,(14,35,51,220)),
            (220,485,260,90,15,(19,43,55,170)),
            (570,505,260,100,16,(16,38,53,180))
        ]:
            for _ in range(count):
                x=cx+self.rng.gauss(0,rx*.55); y=cy+self.rng.gauss(0,ry*.48)
                rw=self.rng.uniform(rx*.12,rx*.43); rh=self.rng.uniform(ry*.18,ry*.62)
                d.ellipse((x-rw,y-rh,x+rw,y+rh),fill=col)
        layer=layer.filter(ImageFilter.GaussianBlur(34))
        # Broad dark shelf under the cloud bank.
        shelf=Image.new("RGBA",(W,H),(0,0,0,0)); sd=ImageDraw.Draw(shelf,"RGBA")
        sd.ellipse((-170,330,900,710),fill=(4,14,26,75))
        shelf=shelf.filter(ImageFilter.GaussianBlur(55))
        return Image.alpha_composite(layer,shelf)

    def make_vignette(self):
        yy,xx=np.mgrid[0:H,0:W]
        nx=(xx-W/2)/(W*.72); ny=(yy-H/2)/(H*.7)
        r=np.sqrt(nx*nx+ny*ny)
        alpha=np.clip((r-.48)*88,0,105).astype(np.uint8)
        rgba=np.zeros((H,W,4),dtype=np.uint8)
        rgba[:,:,:3]=[1,5,12]; rgba[:,:,3]=alpha
        return Image.fromarray(rgba,"RGBA")

    def storm_strength(self,t):
        rise=smooth(2.3,6.2,t)
        hold=1-smooth(9.2,13.0,t)
        return clamp(.12+.88*rise*hold)

    def severity(self,t):
        return smooth(3.25,8.6,t)*(1-smooth(10.25,15.0,t))

    def recovery(self,t):
        return smooth(10.4,15.0,t)

    def head(self,t):
        s=self.severity(t)
        w=self.storm_strength(t)
        sway=math.sin(t*2.25)*18*w + math.sin(t*4.8)*5*w
        return (356+230*s+sway, 608+118*s-45*self.recovery(t))

    def make_light(self,t,im):
        recovery=self.recovery(t)
        if recovery>0:
            glow=Image.new("RGBA",(W,H),(0,0,0,0))
            gd=ImageDraw.Draw(glow,"RGBA")
            cx,cy=385,500
            strength=int(90*recovery)
            gd.ellipse((cx-310,cy-280,cx+310,cy+280),fill=(244,184,105,strength))
            glow=glow.filter(ImageFilter.GaussianBlur(120))
            im=Image.alpha_composite(im,glow)
            # A few broad light shafts, revealed through the clearing cloud.
            rays=Image.new("RGBA",(W,H),(0,0,0,0)); rd=ImageDraw.Draw(rays,"RGBA")
            for i in range(5):
                x=250+i*78
                rd.polygon([(x,390),(x+28,390),(x+155,980),(x-115,980)],
                           fill=(255,221,157,int(9*recovery)))
            rays=rays.filter(ImageFilter.GaussianBlur(28))
            im=Image.alpha_composite(im,rays)
        return im

    def draw_lightning(self,t,im):
        # Brief, motivated illumination: one reveal, one weaker echo.
        flash=0.0
        for center,amp in [(1.28,1.0),(1.52,.35),(5.18,.48)]:
            flash+=amp*math.exp(-((t-center)/.075)**2)
        if flash<.025: return im
        flash=clamp(flash,0,1)
        veil=Image.new("RGBA",(W,H),(178,213,225,int(88*flash)))
        im=Image.alpha_composite(im,veil)
        bolt=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(bolt,"RGBA")
        pts=[(520,80),(482,235),(518,226),(438,405),(468,294),(432,307)]
        d.line(pts,fill=(231,245,244,int(245*flash)),width=5,joint="curve")
        d.line(pts,fill=(130,203,227,int(115*flash)),width=16,joint="curve")
        bolt=bolt.filter(ImageFilter.GaussianBlur(5))
        im=Image.alpha_composite(im,bolt)
        sharp=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(sharp).line(pts,fill=(242,250,247,int(230*flash)),width=3)
        return Image.alpha_composite(im,sharp)

    def draw_rain(self,im,t,strength,foreground=False):
        if strength<.015: return im
        layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer,"RGBA")
        for i,(x0,y0,speed,length,depth) in enumerate(self.rain):
            if (i%3==0) != foreground: continue
            y=(y0+speed*t)%(H+160)-80
            x=x0 + (y/H)*160 + 24*t*depth
            alpha=int((22+55*depth)*strength*(.35 if foreground else 1))
            col=(151,195,205,alpha)
            dx=length*.26
            d.line((x,y,x+dx,y+length),fill=col,width=1 if depth<.7 else 2)
        if foreground:
            layer=layer.filter(ImageFilter.GaussianBlur(.5))
        return Image.alpha_composite(im,layer)

    def draw_wind(self,im,t,strength):
        if strength<.05: return im
        layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer,"RGBA")
        for i,(sx,sy,rate,span) in enumerate(self.wind_seeds):
            pts=[]
            for j in range(18):
                u=j/17
                x=sx+u*(W+240)
                y=sy + math.sin((u*2.2+t*rate+i*.17))*span*strength + math.sin(u*5.2+t*.7)*20*strength
                pts.append((x,y))
            alpha=int((16+(i%5)*4)*strength)
            d.line(pts,fill=(147,190,195,alpha),width=1 if i%3 else 2)
        return Image.alpha_composite(im,layer)

    def draw_grass(self,im,t,strength):
        layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer,"RGBA")
        for x,y,h,ang,w,phase in self.grass:
            sway=math.sin(t*2.1+phase*8+x*.011)*(.12+.85*strength)
            tipx=x+math.sin(ang+sway)*h*.62
            tipy=y-h
            midx=x+math.sin(ang+sway*.45)*h*.28
            midy=y-h*.53
            color=(30+int(12*(1-strength)),58+int(18*(1-strength)),54,int(125+70*strength))
            d.line([(x,y),(midx,midy),(tipx,tipy)],fill=color,width=max(1,int(w)))
        return Image.alpha_composite(im,layer)

    def draw_leaf(self,d,anchor,angle,length,width,flip=1):
        ux,uy=math.cos(angle),math.sin(angle)
        px,py=-uy,ux
        tip=(anchor[0]+ux*length,anchor[1]+uy*length)
        base=(anchor[0],anchor[1])
        pts=[base,
             (anchor[0]+ux*length*.25+px*width*.55*flip,anchor[1]+uy*length*.25+py*width*.55*flip),
             (anchor[0]+ux*length*.62+px*width*.8*flip,anchor[1]+uy*length*.62+py*width*.8*flip),
             tip,
             (anchor[0]+ux*length*.55-px*width*.65*flip,anchor[1]+uy*length*.55-py*width*.65*flip),
             (anchor[0]+ux*length*.18-px*width*.42*flip,anchor[1]+uy*length*.18-py*width*.42*flip)]
        d.polygon(pts,fill=(30,93,72,255))
        d.line([base,tip],fill=(103,147,102,210),width=2)
        d.line([(anchor[0]+ux*length*.32,anchor[1]+uy*length*.32),
                (anchor[0]+ux*length*.48+px*width*.32*flip,anchor[1]+uy*length*.48+py*width*.32*flip)],
               fill=(80,130,88,190),width=1)

    def petal_polygon(self,cx,cy,angle,length,width):
        ux,uy=math.cos(angle),math.sin(angle); px,py=-uy,ux
        # A tapered, rounded almond. Extra points give the silhouette an organic shoulder.
        vals=[(0,0),(.16,-.48),(.43,-.88),(.72,-.72),(.93,-.36),(1,0),
              (.93,.36),(.72,.72),(.43,.88),(.16,.48)]
        pts=[]
        for along,side in vals:
            pts.append((cx+ux*along*length+px*side*width,
                        cy+uy*along*length+py*side*width))
        return pts

    def draw_flower(self,im,t):
        s=self.severity(t); rec=self.recovery(t); wind=self.storm_strength(t)
        # Root stays fixed. The top yields under a constrained, eased bend.
        base=(365,1114)
        headx,heady=self.head(t)
        p0=base
        p1=(350+28*wind,920)
        p2=(360+250*s,810+85*s)
        p3=(headx,heady+48)
        pts=[bezier(p0,p1,p2,p3,i/48) for i in range(49)]
        layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer,"RGBA")
        # Tapered stem segments.
        for i in range(len(pts)-1):
            width=int(mix(17,7,i/len(pts)))
            d.line([pts[i],pts[i+1]],fill=(31,91,67,255),width=width)
        d.line(pts,fill=(93,139,90,145),width=3)
        # Two alternating leaves, attached to the same stem in every shot.
        for u,ang,length,wid,flip in [(.38,-.42,132,34,-1),(.67,2.65,104,29,1)]:
            anchor=bezier(p0,p1,p2,p3,u)
            tangent=bezier(p0,p1,p2,p3,min(.99,u+.015))
            local=math.atan2(tangent[1]-anchor[1],tangent[0]-anchor[0])
            self.draw_leaf(d,anchor,local+ang,length,wid,flip)
        # Bloom opens again during the final act.
        openness=.86 + .14*rec - .16*smooth(6.0,9.0,t)*(1-smooth(9.0,13.0,t))
        openness=clamp(openness,.68,1)
        tilt=.14+.72*s
        # Petals are placed deterministically around the amber heart.
        palette=[(216,112,117,255),(233,139,139,255),(195,88,103,255),
                 (226,126,131,255),(242,158,150,255)]
        for i in range(12):
            a=(2*math.pi*i/12)+tilt
            L=99*openness*(1+.045*math.sin(i*8.1))
            ww=35*openness
            poly=self.petal_polygon(headx+math.cos(a)*7,heady+math.sin(a)*7,a,L,ww)
            d.polygon(poly,fill=palette[i%len(palette)],outline=(249,177,161,160))
            # Petal fold, a small vein of reflected light.
            q1=(headx+math.cos(a)*24+math.cos(a+.34)*20,
                heady+math.sin(a)*24+math.sin(a+.34)*20)
            q2=(headx+math.cos(a)*72,heady+math.sin(a)*72)
            d.line([q1,q2],fill=(255,193,181,105),width=2)
        # Inner ring adds depth without changing the flower's identity.
        for i in range(6):
            a=2*math.pi*i/6+tilt+.3
            poly=self.petal_polygon(headx+math.cos(a)*8,heady+math.sin(a)*8,a,48,16)
            d.polygon(poly,fill=(246,166,145,255))
        # Amber center and tiny pollen points.
        r=31
        d.ellipse((headx-r,heady-r,headx+r,heady+r),fill=(199,133,53,255),outline=(255,207,116,245),width=3)
        for i in range(36):
            a=i*2.399
            rr=5+(i%5)*3
            x=headx+math.cos(a)*rr; y=heady+math.sin(a)*rr
            d.ellipse((x-1.7,y-1.7,x+1.7,y+1.7),fill=(255,224,151,220))
        # Water beads catch the recovering light.
        for i in range(5):
            a=i*2.1+.4
            x=headx+math.cos(a)*65; y=heady+math.sin(a)*65
            d.ellipse((x-3,y-5,x+3,y+5),fill=(192,228,225,180),outline=(246,250,236,190))
        return Image.alpha_composite(im,layer)

    def draw_detached_petal(self,im,t):
        # One petal from this bloom: it tears loose, travels downwind, then leaves frame.
        amount=smooth(5.35,5.7,t)*(1-smooth(10.25,10.9,t))
        if amount<.001: return im
        age=t-5.55
        x=420+age*82+math.sin(age*3.4)*38
        y=690+age*98+math.sin(age*2.7)*42
        angle=age*2.3+.6
        scale=1.0
        if 7.5<t<10.8: scale=1.25
        layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer,"RGBA")
        poly=self.petal_polygon(x,y,angle,82*scale,27*scale)
        d.polygon(poly,fill=(227,119,126,235),outline=(255,190,180,200))
        d.line([(x+math.cos(angle)*12,y+math.sin(angle)*12),
                (x+math.cos(angle)*62*scale,y+math.sin(angle)*62*scale)],
               fill=(255,204,183,150),width=2)
        if 7.5<t<10.8: layer=layer.filter(ImageFilter.GaussianBlur(1.2))
        return Image.alpha_composite(im,layer)

    def draw_lens_drops(self,im,t):
        if not (7.5<t<10.8): return im
        a=smooth(7.5,7.9,t)*(1-smooth(10.2,10.8,t))
        layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer,"RGBA")
        for x,y,r in [(90,260,12),(632,400,9),(130,920,7),(590,1040,13),(500,210,5)]:
            d.ellipse((x-r,y-r,x+r,y+r),fill=(170,216,218,int(23*a)),outline=(222,242,232,int(85*a)),width=2)
            d.arc((x-r*.6,y-r*.7,x+r*.45,y+r*.35),190,295,fill=(246,251,245,int(110*a)),width=2)
        layer=layer.filter(ImageFilter.GaussianBlur(.5))
        return Image.alpha_composite(im,layer)

    def camera(self,im,t):
        # A single motivated move per beat: push, macro, then pull back.
        z=1.0 + .08*smooth(0,3.6,t)
        z=mix(z,1.18,smooth(3.6,7.4,t))
        z=mix(z,1.66,smooth(7.4,8.15,t))
        z=mix(z,1.66*(1-smooth(10.5,12.9,t))+1.07*smooth(10.5,12.9,t),0.0)
        # Explicitly eased macro exit.
        if t>10.5:
            z=mix(1.66,1.18,smooth(10.5,13.0,t))
        hx,hy=self.head(t)
        cx=clamp(hx,350,510); cy=clamp(hy+30,600,760)
        if z<=1.001: return im
        cw=W/z; ch=H/z
        box=(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)
        return im.crop(box).resize((W,H),Image.Resampling.LANCZOS)

    def draw_text(self,im,t):
        overlay=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(overlay,"RGBA")
        if t<3.2:
            a=smooth(.42,.92,t)*(1-smooth(2.55,3.2,t))
            if a>0:
                # A restrained top vignette creates readable negative space.
                d.rectangle((60,92,660,286),fill=(1,8,17,int(38*a)))
                centered_tracking(d,360,155,"THE WIND",SERIF,(237,234,221,int(245*a)),4)
                centered_tracking(d,360,220,"TESTS EVERYTHING.",SMALL,(195,211,202,int(220*a)),3)
        if t>14.25:
            a=smooth(14.35,15.0,t)
            # Bottom gradient bar, not a solid title card.
            for y in range(930,1210,4):
                aa=int((y-930)/280*72*a)
                d.rectangle((0,y,W,y+4),fill=(1,8,14,aa))
            centered_tracking(d,360,1030,"STILL HERE.",SERIF,(250,239,215,int(250*a)),3)
            centered_tracking(d,360,1106,"STILL BLOOMING.",SERIF_BOLD,(255,211,169,int(250*a)),1)
            centered_tracking(d,360,1176,"A FLOWER IN A HURRICANE",SMALL,(194,207,194,int(210*a)),2)
        return Image.alpha_composite(im,overlay)

    def frame(self,t):
        strength=self.storm_strength(t); recovery=self.recovery(t)
        im=self.bg.copy()
        # Cloud banks drift just enough to keep the world alive.
        cloud=self.clouds
        shift=int(math.sin(t*.19)*16)
        cloud=ImageChops.offset(cloud,shift,0)
        im=Image.alpha_composite(im,cloud)
        im=self.make_light(t,im)
        im=self.draw_lightning(t,im)
        im=self.draw_rain(im,t,strength,False)
        im=self.draw_wind(im,t,strength)
        im=self.draw_grass(im,t,strength*(1-recovery*.7))
        im=self.draw_flower(im,t)
        im=self.draw_detached_petal(im,t)
        im=self.draw_rain(im,t,strength*.75,True)
        im=self.draw_lens_drops(im,t)
        # Fine film grain: deterministic, low-amplitude, not digital snow.
        if int(t*FPS)%3==0:
            grain=self.np_rng.integers(0,256,(H//4,W//4),dtype=np.uint8)
            g=Image.fromarray(grain,"L").resize((W,H),Image.Resampling.BILINEAR).convert("RGBA")
            g.putalpha(7 if strength>.5 else 5)
            im=Image.alpha_composite(im,g)
        im=Image.alpha_composite(im,self.vignette)
        im=self.camera(im,t)
        im=self.draw_text(im,t)
        return im.convert("RGB")

    def preview(self,path):
        times=[1.3,5.9,8.7,10.0,12.4,16.0]
        thumbs=[]
        for t in times:
            frame=self.frame(t)
            th=frame.resize((240,427),Image.Resampling.LANCZOS)
            d=ImageDraw.Draw(th)
            d.rectangle((0,0,240,30),fill=(0,0,0,145))
            d.text((10,7),f"{t:04.1f}s",font=SMALL,fill=(255,255,255))
            thumbs.append(th)
        sheet=Image.new("RGB",(720,854),(8,14,22))
        for i,th in enumerate(thumbs):
            sheet.paste(th,((i%3)*240,(i//3)*427))
        sheet.save(path,quality=88,optimize=True)
        print(f"PREVIEW={path}",flush=True)

    def render(self,path,seconds=DURATION,fps=FPS,start_seconds=0.0):
        silent=str(Path(path).with_name("picture_only.mp4"))
        cmd=["ffmpeg","-y","-hide_banner","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
             "-s",f"{W}x{H}","-r",str(fps),"-i","-","-an","-c:v","libx264","-preset","veryfast",
             "-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",silent]
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        total=int(round(seconds*fps))
        start=time.time()
        try:
            for i in range(total):
                t=start_seconds+i/fps
                frame=self.frame(t)
                proc.stdin.write(frame.tobytes())
                if (i+1)%30==0 or i+1==total:
                    print(f"RENDER_PROGRESS {i+1}/{total}",flush=True)
            proc.stdin.close()
            code=proc.wait()
            if code!=0: raise RuntimeError(f"ffmpeg picture encode failed: {code}")
        except Exception:
            try: proc.stdin.close()
            except Exception: pass
            proc.kill()
            raise
        print(f"PICTURE_SECONDS={time.time()-start:.1f}",flush=True)
        return silent

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--preview",action="store_true")
    ap.add_argument("--seconds",type=float,default=DURATION)
    ap.add_argument("--fps",type=int,default=FPS)
    ap.add_argument("--start",type=float,default=0.0)
    ap.add_argument("--output",default="picture_only.mp4")
    args=ap.parse_args()
    film=Film()
    if args.preview:
        film.preview(OUT/"storyboard_contact_sheet.jpg")
        # A hero still is included as a separate easy-to-inspect cover.
        film.frame(16.0).save(OUT/"cover_frame.jpg",quality=94)
        return
    silent=film.render(OUT/args.output,args.seconds,args.fps,args.start)
    print(f"PICTURE_ONLY={silent}",flush=True)

if __name__=="__main__":
    main()
