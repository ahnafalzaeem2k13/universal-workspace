#!/usr/bin/env python3
"""Compose an original synchronized storm score and procedural soundscape."""
from __future__ import annotations
import math
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR=48000
DURATION=18.0
N=int(SR*DURATION)
OUT=Path(__file__).resolve().parent/"out"
OUT.mkdir(parents=True,exist_ok=True)
RNG=np.random.default_rng(840213)

def smooth_np(a,b,x):
    z=np.clip((x-a)/(b-a),0,1)
    return z*z*(3-2*z)

def note(freq,start,duration,amp=.04,decay=3.6,pan=0.0,kind="bell"):
    i0=max(0,int(start*SR)); i1=min(N,int((start+duration)*SR))
    if i1<=i0: return np.zeros((N,2),dtype=np.float32)
    tt=np.arange(i1-i0,dtype=np.float64)/SR
    if kind=="bell":
        env=(1-np.exp(-tt*85))*np.exp(-tt*decay)
        wave=np.sin(2*np.pi*freq*tt)+.34*np.sin(2*np.pi*freq*2.01*tt)+.11*np.sin(2*np.pi*freq*3.98*tt)
    else:
        env=np.minimum(1,tt/.55)*np.minimum(1,(duration-tt)/.7)
        env=np.maximum(0,env)
        wave=np.sin(2*np.pi*freq*tt)+.15*np.sin(2*np.pi*freq*1.003*tt)
    voice=wave*env*amp
    pan=np.clip(pan,-1,1)
    left=math.sqrt((1-pan)*.5); right=math.sqrt((1+pan)*.5)
    out=np.zeros((N,2),dtype=np.float32)
    out[i0:i1,0]=voice*left
    out[i0:i1,1]=voice*right
    return out

def add_stereo(a,b):
    a += b

def main():
    t=np.arange(N,dtype=np.float64)/SR
    storm=(.10+.90*smooth_np(1.5,5.7,t)*(1-smooth_np(9.2,12.8,t)))
    opening=smooth_np(10.2,14.2,t)

    # Filtered, stereo wind. Two noise layers create body and airy motion.
    white=RNG.normal(0,1,(N,2))
    sos_w=butter(3,520,fs=SR,btype="lowpass",output="sos")
    wind=sosfilt(sos_w,white,axis=0)
    wind/=max(1e-9,np.max(np.abs(wind)))
    air=RNG.normal(0,1,(N,2))
    sos_air=butter(2,[1300,8500],fs=SR,btype="bandpass",output="sos")
    air=sosfilt(sos_air,air,axis=0)
    air/=max(1e-9,np.max(np.abs(air)))
    gust=(.18+.82*np.maximum(0,np.sin(2*np.pi*(.105*t)+.4))**1.8)
    stormbed=wind*(.20*storm*gust[:,None])+air*(.045*storm[:,None])

    # Rain is a high, fine texture, not white-noise static.
    rain_noise=RNG.normal(0,1,(N,2))
    rain=sosfilt(butter(3,[1700,10500],fs=SR,btype="bandpass",output="sos"),rain_noise,axis=0)
    rain/=max(1e-9,np.max(np.abs(rain)))
    rainbed=rain*(.050*storm[:,None])

    # Two distant thunder events, each with a low-frequency roll and a soft transient.
    thunder=np.zeros((N,2),dtype=np.float64)
    low=sosfilt(butter(3,180,fs=SR,btype="lowpass",output="sos"),RNG.normal(0,1,N))
    low/=max(1e-9,np.max(np.abs(low)))
    for center,amp in [(1.22,.23),(5.12,.15)]:
        env=np.exp(-np.maximum(0,t-center)/2.1)*((t>=center)&(t<center+4.0))
        attack=np.exp(-((t-center)/.10)**2)
        event=low*env*amp + np.sin(2*np.pi*38*(t-center))*attack*amp*.35
        thunder[:,0]+=event
        thunder[:,1]+=np.roll(event,3600)*.88

    # Harmony slowly turns from D minor to F major as the flower recovers.
    music=np.zeros((N,2),dtype=np.float64)
    chords=[
        (0.0,4.7,[73.42,110.00,146.83,174.61,220.00,293.66]),
        (4.1,9.3,[58.27,116.54,146.83,174.61,220.00,261.63]),
        (8.8,13.7,[87.31,130.81,174.61,196.00,261.63,349.23]),
        (13.0,18.0,[87.31,130.81,174.61,196.00,261.63,349.23,392.00])
    ]
    for ci,(start,end,frequencies) in enumerate(chords):
        i0=int(start*SR); i1=min(N,int(end*SR))
        tt=t[i0:i1]
        local=np.minimum(1,(tt-start)/.75)*np.minimum(1,(end-tt)/1.0)
        local=np.clip(local,0,1)
        swell=.75+.25*np.sin(np.pi*np.clip((tt-start)/(end-start),0,1))
        for j,f in enumerate(frequencies):
            phase=(ci*1.27+j*.73)
            detune=.22 if j%2 else -.17
            voice=np.sin(2*np.pi*f*tt+phase)+.22*np.sin(2*np.pi*(f*2.002)*tt+phase*.6)
            amp=.017/(1+j*.18)
            pan=(-.35 if j%2==0 else .35)
            music[i0:i1,0]+=voice*local*swell*amp*math.sqrt((1-pan)*.5)
            music[i0:i1,1]+=np.sin(2*np.pi*(f+detune)*tt+phase)*local*swell*amp*math.sqrt((1+pan)*.5)

    # A sparse, original five-note motif. The long gaps leave the storm audible.
    motif=[
        (.72,587.33,.43), (1.90,698.46,.40), (3.05,880.00,.50),
        (4.78,698.46,.42), (6.04,587.33,.40), (7.28,523.25,.44),
        (9.55,440.00,.42), (10.68,523.25,.43), (11.82,698.46,.46),
        (13.58,880.00,.45), (14.56,1046.50,.42), (15.62,880.00,.40),
        (16.75,698.46,.58)
    ]
    for k,(start,f,dur) in enumerate(motif):
        pan=math.sin(k*1.7)*.28
        music += note(f,start,dur,amp=.038 if start<13 else .046,decay=4.3,pan=pan)

    # A subtle two-beat pulse at the emotional breaking point.
    heartbeat=np.zeros((N,2),dtype=np.float64)
    for center in [8.42,9.24]:
        tt=t-center
        thump=(np.exp(-np.maximum(0,tt)*22)*(tt>=0)*(tt<.42))
        pulse=(np.sin(2*np.pi*54*tt)+.35*np.sin(2*np.pi*82*tt))*thump*.13
        heartbeat[:,0]+=pulse
        heartbeat[:,1]+=pulse*.94

    # A quiet rising shimmer before the eye opens.
    shimmer_noise=RNG.normal(0,1,N)
    shimmer=sosfilt(butter(2,[2400,9000],fs=SR,btype="bandpass",output="sos"),shimmer_noise)
    shimmer/=max(1e-9,np.max(np.abs(shimmer)))
    rise=np.clip((t-10.4)/3.2,0,1)
    shimmerbed=shimmer*(.018*rise*(1-smooth_np(14.8,17.8,t)))

    # Mix and add stereo width without crushing the center.
    mix=np.zeros((N,2),dtype=np.float64)
    mix += stormbed*.72
    mix += rainbed*.78
    mix += thunder
    mix += music*.9
    mix += heartbeat
    mix[:,0] += shimmerbed*.7
    mix[:,1] += shimmerbed*.9
    # Master fade at head and tail; no abrupt clip edge.
    fade_in=smooth_np(0,.7,t)
    fade_out=1-smooth_np(17.1,18.0,t)
    mix *= (fade_in*fade_out)[:,None]
    peak=np.max(np.abs(mix))
    if peak>0: mix *= .88/peak
    sf.write(OUT/"soundtrack.wav",mix.astype(np.float32),SR,subtype="PCM_16")
    report={
        "sample_rate":SR,"channels":2,"duration_seconds":DURATION,
        "peak_before_normalization":float(peak),"peak_after_normalization":float(np.max(np.abs(mix))),
        "external_samples":False,"music":"original synthesized D-minor-to-F-major score"
    }
    import json
    (OUT/"audio_report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("AUDIO_WRITTEN",OUT/"soundtrack.wav")
    print("AUDIO_REPORT",report)

if __name__=="__main__":
    main()
