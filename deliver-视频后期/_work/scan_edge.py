# -*- coding: utf-8 -*-
"""精确边界：315.0-322.0 与 366.0-370.0"""
import subprocess, numpy as np
FF="{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
SRC="成片-演示视频-反向传播可视化实验室.mp4"
W,H=480,270
def fr(t):
    r=subprocess.run([FF,"-v","error","-ss","%.3f"%t,"-i",SRC,"-frames:v","1",
                      "-vf","scale=%d:%d,format=gray"%(W,H),"-f","rawvideo","-pix_fmt","gray","-"],
                     capture_output=True)
    a=np.frombuffer(r.stdout,dtype=np.uint8)
    return a.astype(np.float32) if len(a)==W*H else None
for lo,hi in [(315.0,322.0),(365.0,371.0)]:
    print("=== %s ===" % ("起点" if lo<330 else "终点"))
    prev=None; t=lo
    while t<hi:
        f=fr(t)
        if f is not None and prev is not None:
            d=float(np.abs(f-prev).mean())
            if d>0.5 or (lo<330 and 316<=t<=320.2): print("  t=%7.2f diff=%6.2f"%(t,d))
        prev=f if f is not None else prev
        t+=0.1
    print()
