# -*- coding: utf-8 -*-
import wave, numpy as np
def prof(path, label, hop=0.02):
    w = wave.open(path, "rb"); sr = w.getframerate(); n = w.getnframes()
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32)/32768.0
    w.close()
    if a.ndim > 1: a = a.mean(axis=1)
    W = max(1,int(sr*hop)); out = []
    for i in range(0, len(a)-W, W):
        out.append(float(np.sqrt((a[i:i+W]**2).mean())))
    m = max(out) if out else 0
    thr = m*0.06; on=False; segs=[]
    for j,v in enumerate(out):
        t=j*hop
        if v>thr and not on: s=t; on=True
        elif v<=thr and on: segs.append((s,t)); on=False
    if on: segs.append((s,len(out)*hop))
    mg=[]
    for s,e in segs:
        if mg and s-mg[-1][1] < 0.30: mg[-1]=(mg[-1][0],e)
        else: mg.append((s,e))
    mg=[x for x in mg if x[1]-x[0] >= 0.15]
    print("%-3s 峰值%.4f 段长%.2f  " % (label,m,len(a)/sr) + " ".join("[%.2f-%.2f]"%x for x in mg))
for f,l in [("wv/v1_src.wav","v1"),("wv/v2_src.wav","v2"),("wv/v3_src.wav","v3"),
            ("wv/v4_src.wav","v4"),("wv/v5_src.wav","v5")]:
    prof(f,l)
