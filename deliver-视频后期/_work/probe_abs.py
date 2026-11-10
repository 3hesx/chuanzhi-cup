# -*- coding: utf-8 -*-
import wave, numpy as np
for n in ["v1","v2","v3","v4","v5"]:
    w=wave.open("wv/n%s.wav"%n,"rb"); sr=w.getframerate()
    a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
    w.close()
    if a.ndim>1: a=a.mean(axis=1)
    hop=0.01; W=int(sr*hop); rms=np.array([float(np.sqrt((a[i:i+W]**2).mean())) for i in range(0,len(a)-W,W)])
    db=20*np.log10(rms+1e-9)
    print("%-3s len%.2f  dB 中位%.1f 峰%.1f  P10 %.1f P90 %.1f" % (n,len(a)/sr,np.median(db),db.max(),np.percentile(db,10),np.percentile(db,90)))
    # 绝对门限 -30dBFS（归一化后口播应在 -20 上下，静音在 -45 以下）
    on=False; segs=[]
    for j,d in enumerate(db):
        t=j*hop
        if d>-30 and not on: s=t; on=True
        elif d<=-30 and on: segs.append((s,t)); on=False
    if on: segs.append((s,len(db)*hop))
    mg=[]
    for s,e in segs:
        if mg and s-mg[-1][1]<0.25: mg[-1]=(mg[-1][0],e)
        else: mg.append((s,e))
    mg=[x for x in mg if x[1]-x[0]>=0.10]
    print("    语音 " + " ".join("[%.2f-%.2f]"%x for x in mg))
