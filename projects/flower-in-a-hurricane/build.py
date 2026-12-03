#!/usr/bin/env python3
"""Build, mux and quality-check Flower in a Hurricane. Reuses completed segments."""
from __future__ import annotations
import hashlib, json, subprocess, sys, time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"out"
OUT.mkdir(exist_ok=True)
SEGMENTS=OUT/"segments"

def run(cmd):
    print("+"," ".join(map(str,cmd)),flush=True)
    subprocess.run(cmd,check=True)

def probe(path):
    raw=subprocess.check_output([
        "ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)
    ],text=True)
    return json.loads(raw)

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def picture_master():
    parts=[SEGMENTS/f"part_{i:02d}.mp4" for i in range(6)]
    if all(p.exists() and p.stat().st_size>100000 for p in parts):
        concat=OUT/"segments.txt"
        concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
        master=OUT/"picture_only.mp4"
        run(["ffmpeg","-y","-hide_banner","-loglevel","warning","-f","concat","-safe","0",
             "-i",str(concat),"-c","copy","-movflags","+faststart",str(master)])
        print("REUSED_RENDER_SEGMENTS",len(parts),flush=True)
        return master
    master=OUT/"picture_only.mp4"
    run([sys.executable,str(ROOT/"render.py"),"--output","picture_only.mp4"])
    return master

def main():
    started=time.time()
    picture=picture_master()
    run([sys.executable,str(ROOT/"score.py")])
    audio=OUT/"soundtrack.wav"
    final=OUT/"Flower_in_a_Hurricane_720x1280.mp4"
    run(["ffmpeg","-y","-hide_banner","-loglevel","warning","-i",str(picture),"-i",str(audio),
         "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k",
         "-af","loudnorm=I=-16:TP=-1.5:LRA=11","-ar","48000","-ac","2",
         "-shortest","-movflags","+faststart",str(final)])
    meta=probe(final)
    streams=meta.get("streams",[])
    video=next((s for s in streams if s.get("codec_type")=="video"),{})
    aud=next((s for s in streams if s.get("codec_type")=="audio"),{})
    duration=float(meta.get("format",{}).get("duration",0))
    checks={
        "file_exists":final.exists(),
        "duration_18s":17.7<=duration<=18.3,
        "width_720":video.get("width")==720,
        "height_1280":video.get("height")==1280,
        "fps_30":video.get("r_frame_rate")=="30/1",
        "video_h264":video.get("codec_name")=="h264",
        "audio_aac":aud.get("codec_name")=="aac",
        "audio_stereo":aud.get("channels")==2,
        "audio_48khz":int(aud.get("sample_rate",0))==48000,
        "size_bytes_positive":final.stat().st_size>1000000 if final.exists() else False
    }
    # Extract a hero still and a contact sheet at one frame per second.
    run(["ffmpeg","-y","-hide_banner","-loglevel","error","-ss","15.6","-i",str(final),
         "-frames:v","1",str(OUT/"cover_frame_final.jpg")])
    run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(final),
         "-vf","fps=1,scale=180:-1,tile=6x3","-frames:v","1",str(OUT/"qa_contact_sheet.jpg")])
    # Sample decoded frames and ensure the film is neither black nor frozen.
    import cv2
    cap=cv2.VideoCapture(str(final))
    sample=[]
    for sec in [0.5,2.5,5.5,8.5,11.5,14.5,16.5]:
        cap.set(cv2.CAP_PROP_POS_MSEC,sec*1000)
        ok,frame=cap.read()
        if ok:
            sample.append({"second":sec,"mean_luma":round(float(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY).mean()),2)})
    cap.release()
    checks["seven_decodable_samples"]=len(sample)==7
    checks["no_black_sample_frames"]=all(x["mean_luma"]>3 for x in sample)
    checks["picture_not_static"]=len({x["mean_luma"] for x in sample})>=5
    report={
        "file":final.name,"duration_seconds":duration,
        "video":{"codec":video.get("codec_name"),"width":video.get("width"),"height":video.get("height"),
                 "frame_rate":video.get("r_frame_rate"),"frames":video.get("nb_frames")},
        "audio":{"codec":aud.get("codec_name"),"sample_rate":aud.get("sample_rate"),
                 "channels":aud.get("channels"),"bit_rate":aud.get("bit_rate")},
        "sample_frames":sample,
        "size_bytes":final.stat().st_size if final.exists() else 0,
        "sha256":sha256(final) if final.exists() else None,
        "checks":checks,"all_checks_passed":all(checks.values()),
        "render_wall_seconds":round(time.time()-started,2),
        "source":"original procedural frames and original synthesized score; no stock footage or external music"
    }
    (OUT/"QA_REPORT.json").write_text(json.dumps(report,indent=2)+"\n")
    print("QA_REPORT",json.dumps(report,indent=2),flush=True)
    if not report["all_checks_passed"]:
        raise SystemExit("One or more delivery checks failed.")

if __name__=="__main__":
    main()
