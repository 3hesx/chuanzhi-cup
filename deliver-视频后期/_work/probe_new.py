# -*- coding: utf-8 -*-
import wave, numpy as np
for n in ["v1","v2","v3","v4","v5"]:
    w=wave.open("wv/n%s.wav"%n,"rb"); sr=w.getframerate()
    a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
    w.close()
    if a.ndim>1: a=a.mean(axis=1)
    hop=0.02; W=int(sr*hop); rms=np.array([float(np.sqrt((a[i:i+W]**2).mean())) for i in range(0,len(a)-W,W)])
    med=np.median(rms); peak=rms.max(); thr=max(med*2.0,peak*0.10)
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
    print("%-3s len%.2f " % (n,len(a)/sr) + " ".join("[%.2f-%.2f]"%x for x in mg))
