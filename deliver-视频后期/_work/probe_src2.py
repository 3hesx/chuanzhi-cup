# -*- coding: utf-8 -*-
import wave, numpy as np
def prof(path, label, hop=0.02):
    w = wave.open(path,"rb"); sr=w.getframerate()
    a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
    w.close()
    if a.ndim>1: a=a.mean(axis=1)
    W=max(1,int(sr*hop)); rms=[]
    for i in range(0,len(a)-W,W): rms.append(float(np.sqrt((a[i:i+W]**2).mean())))
    rms=np.array(rms); peak=rms.max(); med=np.median(rms)
    thr=max(med*2.2, peak*0.12)
    on=False; segs=[]
    for j,v in enumerate(rms):
        t=j*hop
        if v>thr and not on: s=t; on=True
        elif v<=thr and on: segs.append((s,t)); on=False
    if on: segs.append((s,len(rms)*hop))
    mg=[]
    for s,e in segs:
        if mg and s-mg[-1][1]<0.35: mg[-1]=(mg[-1][0],e)
        else: mg.append((s,e))
    mg=[x for x in mg if x[1]-x[0]>=0.12]
    print("%-3s pk%.3f med%.3f thr%.3f  " % (label,peak,med,thr) + " ".join("[%.2f-%.2f]"%x for x in mg))
for f,l in [("wv/v1_src.wav","v1"),("wv/v2_src.wav","v2"),("wv/v3_src.wav","v3"),
            ("wv/v4_src.wav","v4"),("wv/v5_src.wav","v5")]:
    prof(f,l)
