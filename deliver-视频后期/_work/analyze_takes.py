# -*- coding: utf-8 -*-
"""补录 A / B 素材结构分析：有声段、画面静止段、可用区间"""
import wave, numpy as np, subprocess, os

FF = r"{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
P  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "probeA")

def load(p):
    w = wave.open(p); sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    return a, sr

def voiced(a, sr, thr=350, win=0.25):
    W = int(sr*win); out=[]
    for i in range(0, len(a)-W, W):
        rms = np.sqrt((a[i:i+W]**2).mean())
        out.append((i/sr, rms))
    # 合并成段
    segs=[]; cur=None
    for t, r in out:
        on = r > thr
        if on and cur is None: cur = t
        if not on and cur is not None: segs.append((cur, t)); cur=None
    if cur is not None: segs.append((cur, len(a)/sr))
    # 合并间隔 <0.5s 的段
    merged=[]
    for s,e in segs:
        if merged and s - merged[-1][1] < 0.5: merged[-1] = (merged[-1][0], e)
        else: merged.append((s,e))
    return merged

for name in ("A.wav","B.wav"):
    a, sr = load(os.path.join(P,name))
    dur = len(a)/sr
    print("="*64); print("%s  时长 %.2fs" % (name, dur))
    vs = voiced(a, sr)
    print("  有声段:")
    for s,e in vs: print("    %6.2f - %6.2f   (%.2fs)" % (s,e,e-s))
    silent = [(vs[i][1], vs[i+1][0]) for i in range(len(vs)-1) if vs[i+1][0]-vs[i][1] > 1.0]
    print("  长静默(>1s):")
    for s,e in silent: print("    %6.2f - %6.2f   (%.2fs)" % (s,e,e-s))
