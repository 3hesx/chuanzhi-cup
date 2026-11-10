# -*- coding: utf-8 -*-
import wave, numpy as np
def prof(path, label, hop=0.05):
    w = wave.open(path, "rb"); sr = w.getframerate(); n = w.getnframes()
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32)/32768.0
    w.close()
    if a.ndim > 1: a = a.mean(axis=1)
    W = int(sr*hop); out = []
    for i in range(0, len(a)-W, W):
        out.append(float(np.sqrt((a[i:i+W]**2).mean())))
    m = max(out) if out else 0
    # 有声区间：> 8% 峰值
    thr = m*0.08; on = False; segs = []
    for j, v in enumerate(out):
        t = j*hop
        if v > thr and not on: s = t; on = True
        elif v <= thr and on: segs.append((s, t)); on = False
    if on: segs.append((s, len(out)*hop))
    merged = []
    for s, e in segs:
        if merged and s - merged[-1][1] < 0.22: merged[-1] = (merged[-1][0], e)
        else: merged.append((s, e))
    print("%-4s 峰值 %.4f  有声段：" % (label, m), " ".join("[%.2f-%.2f]" % s for s in merged))
    return merged
for f, lb in [("wv/v1.wav","v1"),("wv/v2.wav","v2"),("wv/v3.wav","v3"),
              ("wv/v4.wav","v4"),("wv/v5.wav","v5")]:
    prof(f, lb)
