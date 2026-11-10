# -*- coding: utf-8 -*-
"""扫描原片 405-450s 的画面变化点，定位真实剪辑边界"""
import subprocess, numpy as np
FF="{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
SRC="成片-演示视频-反向传播可视化实验室.mp4"
W,H=320,180
def fr(t):
    r=subprocess.run([FF,"-v","error","-ss","%.3f"%t,"-i",SRC,"-frames:v","1",
                      "-vf","scale=%d:%d,format=gray"%(W,H),"-f","rawvideo","-pix_fmt","gray","-"],
                     capture_output=True)
    a=np.frombuffer(r.stdout,dtype=np.uint8)
    return a.astype(np.float32) if len(a)==W*H else None
prev=None; t=405.0; marks=[]
while t<450.0:
    f=fr(t)
    if f is not None:
        if prev is not None:
            d=float(np.abs(f-prev).mean())
            if d>1.0: marks.append((t,d))
        prev=f
    t+=0.25
print("405-450s 变化点：")
for t,d in marks: print("  t=%7.2f  diff=%6.2f"%(t,d))
