#!/usr/bin/env python3
"""Chunked, low-memory original storm score and synthesized soundscape."""
from __future__ import annotations
import json, math
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR=48000
DURATION=18.0
N=int(SR*DURATION)
CHUNK=2*SR
OUT=Path(__file__).resolve().parent/"out"
OUT.mkdir(parents=True,exist_ok=True)
RNG=np.random.default_rng(840213)

def smooth_np(a,b,x):
    z=np.clip((x-a)/(b-a),0,1)
    return z*z*(3-2*z)

def filtered(sos, x, zi):
    y,zf=sosfilt(sos,x,zi=zi)
    return y,zf

def main():
    # Only the final stereo buffer and one two-second working block are resident.
    output=np.zeros((N,2),dtype=np.float32)
    sos_w=butter(3,520,fs=SR,btype="lowpass",output="sos")
    sos_air=butter(2,[1300,8500],fs=SR,btype="bandpass",output="sos")
    sos_rain=butter(3,[1700,10500],fs=SR,btype="bandpass",output="sos")
    sos_thunder=butter(3,180,fs=SR,btype="lowpass",output="sos")
    z_w=[np.zeros((len(sos_w),2),dtype=np.float64) for _ in range(2)]
    z_air=[np.zeros((len(sos_air),2),dtype=np.float64) for _ in range(2)]
    z_rain=[np.zeros((len(sos_rain),2),dtype=np.float64) for _ in range(2)]
    z_th=[np.zeros((len(sos_thunder),2),dtype=np.float64) for _ in range(2)]

    chords=[
        (0.0,4.7,[73.42,110.00,146.83,174.61,220.00,293.66]),
        (4.1,9.3,[58.27,116.54,146.83,174.61,220.00,261.63]),
        (8.8,13.7,[87.31,130.81,174.61,196.00,261.63,349.23]),
        (13.0,18.0,[87.31,130.81,174.61,196.00,261.63,349.23,392.00])
    ]
    motif=[
        (.72,587.33,.43), (1.90,698.46,.40), (3.05,880.00,.50),
        (4.78,698.46,.42), (6.04,587.33,.40), (7.28,523.25,.44),
        (9.55,440.00,.42), (10.68,523.25,.43), (11.82,698.46,.46),
        (13.58,880.00,.45), (14.56,1046.50,.42), (15.62,880.00,.40),
        (16.75,698.46,.58)
    ]
    thunders=[1.22,5.12]
    heartbeats=[8.42,9.24]

    for block_no,start_i in enumerate(range(0,N,CHUNK)):
        end_i=min(N,start_i+CHUNK)
        tt=np.arange(start_i,end_i,dtype=np.float64)/SR
        m=len(tt)
        storm=.10+.90*smooth_np(1.5,5.7,tt)*(1-smooth_np(9.2,12.8,tt))
        recovery=smooth_np(10.2,14.2,tt)
        gust=.18+.82*np.maximum(0,np.sin(2*np.pi*.105*tt+.4))**1.8

        # Independent stereo noise streams, filtered with state carried across chunks.
        white=RNG.normal(0,1,(m,2))
        wind=np.empty((m,2),dtype=np.float64)
        air=np.empty((m,2),dtype=np.float64)
        rain_noise=np.empty((m,2),dtype=np.float64)
        rain=np.empty((m,2),dtype=np.float64)
        low_noise=np.empty((m,2),dtype=np.float64)
        low=np.empty((m,2),dtype=np.float64)
        for ch in range(2):
            wind[:,ch],z_w[ch]=filtered(sos_w,white[:,ch],z_w[ch])
            air[:,ch],z_air[ch]=filtered(sos_air,white[:,ch],z_air[ch])
            rn=RNG.normal(0,1,m)
            rain[:,ch],z_rain[ch]=filtered(sos_rain,rn,z_rain[ch])
            ln=RNG.normal(0,1,m)
            low[:,ch],z_th[ch]=filtered(sos_thunder,ln,z_th[ch])
        stormbed=(wind*5.2*(.20*storm*gust)[:,None])+(air*1.6*(.045*storm)[:,None])
        rainbed=rain*(.055*storm)[:,None]

        thunder=np.zeros((m,2),dtype=np.float64)
        for center,amp in [(1.22,.36),(5.12,.24)]:
            age=tt-center
            env=np.exp(-np.maximum(0,age)/2.1)*((age>=0)&(age<4.0))
            attack=np.exp(-((age)/.10)**2)
            event=low[:,0]*5.5*env*amp + np.sin(2*np.pi*38*age)*attack*amp*.30
            thunder[:,0]+=event
            thunder[:,1]+=low[:,1]*5.5*env*amp*.9 + np.sin(2*np.pi*38*age)*attack*amp*.27

        music=np.zeros((m,2),dtype=np.float64)
        for ci,(start,end,frequencies) in enumerate(chords):
            active=(tt>=start)&(tt<end)
            if not np.any(active): continue
            local=np.minimum(1,(tt-start)/.75)*np.minimum(1,(end-tt)/1.0)
            local=np.clip(local,0,1)
            swell=.75+.25*np.sin(np.pi*np.clip((tt-start)/(end-start),0,1))
            for j,f in enumerate(frequencies):
                phase=ci*1.27+j*.73
                detune=.22 if j%2 else -.17
                amp=.017/(1+j*.18)
                pan=(-.35 if j%2==0 else .35)
                left=np.sin(2*np.pi*f*tt+phase)+.22*np.sin(2*np.pi*f*2.002*tt+phase*.6)
                right=np.sin(2*np.pi*(f+detune)*tt+phase)
                music[:,0]+=left*local*swell*amp*math.sqrt((1-pan)*.5)
                music[:,1]+=right*local*swell*amp*math.sqrt((1+pan)*.5)

        # Sparse original bell/piano motif. Allocate only within the active block.
        for k,(note_start,f,dur) in enumerate(motif):
            a=max(start_i,int(note_start*SR)); b=min(end_i,int((note_start+dur)*SR))
            if b<=a: continue
            sl=slice(a-start_i,b-start_i)
            x=np.arange(a,b,dtype=np.float64)/SR-note_start
            env=(1-np.exp(-x*85))*np.exp(-x*4.3)
            wave=np.sin(2*np.pi*f*x)+.34*np.sin(2*np.pi*f*2.01*x)+.11*np.sin(2*np.pi*f*3.98*x)
            voice=wave*env*(.038 if note_start<13 else .046)
            pan=math.sin(k*1.7)*.28
            music[sl,0]+=voice*math.sqrt((1-pan)*.5)
            music[sl,1]+=voice*math.sqrt((1+pan)*.5)

        heartbeat=np.zeros((m,2),dtype=np.float64)
        for center in heartbeats:
            age=tt-center
            env=np.exp(-np.maximum(0,age)*22)*((age>=0)&(age<.42))
            pulse=(np.sin(2*np.pi*54*age)+.35*np.sin(2*np.pi*82*age))*env*.13
            heartbeat[:,0]+=pulse
            heartbeat[:,1]+=pulse*.94

        shimmer_noise=RNG.normal(0,1,m)
        shimmer=sosfilt(sos_air,shimmer_noise)
        shimmer/=max(1e-8,float(np.max(np.abs(shimmer))))
        rise=np.clip((tt-10.4)/3.2,0,1)
        shimmerbed=shimmer*(.018*rise*(1-smooth_np(14.8,17.8,tt)))

        fade_in=smooth_np(0,.7,tt)
        fade_out=1-smooth_np(17.1,18.0,tt)
        block=(stormbed*.72+rainbed*.78+thunder+music*.9+heartbeat)
        block[:,0]+=shimmerbed*.7
        block[:,1]+=shimmerbed*.9
        block*= (fade_in*fade_out)[:,None]
        output[start_i:end_i,:]=block.astype(np.float32)
        print(f"AUDIO_PROGRESS {block_no+1}/{math.ceil(N/CHUNK)}",flush=True)

    peak=float(np.max(np.abs(output)))
    if peak>0: output*=np.float32(.88/peak)
    sf.write(OUT/"soundtrack.wav",output,SR,subtype="PCM_16")
    report={
        "sample_rate":SR,"channels":2,"duration_seconds":DURATION,
        "peak_before_normalization":peak,"peak_after_normalization":float(np.max(np.abs(output))),
        "external_samples":False,"music":"original synthesized D-minor-to-F-major score",
        "generator":"chunked two-second blocks; bounded working memory"
    }
    (OUT/"audio_report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("AUDIO_WRITTEN",OUT/"soundtrack.wav")
    print("AUDIO_REPORT",json.dumps(report),flush=True)

if __name__=="__main__":
    main()
