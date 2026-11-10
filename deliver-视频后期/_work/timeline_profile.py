# -*- coding: utf-8 -*-
"""直接对整条源视频做 20ms RMS 轮廓，一次性看清 5 句口播的真实起止"""
import subprocess, wave, os, numpy as np
FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
SRC = "{{DESKTOP}}/反向视频/补录B_2.0.mp4"
WAV = os.path.abspath("b20_full.wav")
subprocess.run([FF,"-y","-v","error","-i",SRC,"-vn","-ac","1","-ar","16000",
                "-c:a","pcm_s16le",WAV],check=True)
w=wave.open(WAV,"rb"); sr=w.getframerate()
a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
w.close()
hop=0.02; W=int(sr*hop); rms=[]
for i in range(0,len(a)-W,W): rms.append(float(np.sqrt((a[i:i+W]**2).mean())))
rms=np.array(rms); med=np.median(rms); peak=rms.max()
print("总长 %.2fs  med %.4f  peak %.4f" % (len(a)/sr, med, peak))
thr=max(med*2.0, peak*0.10)
print("阈值 %.4f" % thr)
on=False; segs=[]
for j,v in enumerate(rms):
    t=j*hop
    if v>thr and not on: s=t; on=True
    elif v<=thr and on: segs.append((s,t)); on=False
if on: segs.append((s,len(rms)*hop))
mg=[]
for s,e in segs:
    if mg and s-mg[-1][1]<0.32: mg[-1]=(mg[-1][0],e)
    else: mg.append((s,e))
mg=[x for x in mg if x[1]-x[0]>=0.18]
for i,(s,e) in enumerate(mg,1):
    print("  #%d  %7.2f - %7.2f   %.2fs" % (i,s,e,e-s))
