# -*- coding: utf-8 -*-
"""按 0.25s 采样，找源视频的画面变化点（文字区域像素差）"""
import subprocess, os, numpy as np
FF="{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
SRC="{{DESKTOP}}/反向视频/补录B_2.0.mp4"
W,H=480,285
def frame(t):
    r=subprocess.run([FF,"-v","error","-ss","%.3f"%t,"-i",SRC,"-frames:v","1",
                      "-vf","scale=%d:%d,format=gray"%(W,H),"-f","rawvideo","-pix_fmt","gray","-"],
                     capture_output=True)
    return np.frombuffer(r.stdout,dtype=np.uint8).astype(np.float32) if len(r.stdout)==W*H else None
prev=None; t=0.0; marks=[]
while t<73.0:
    f=frame(t)
    if f is not None:
        if prev is not None:
            d=float(np.abs(f-prev).mean())
            if d>0.6: marks.append((t,d))
        prev=f
    t+=0.25
print("变化点（阈值 0.6）：")
for t,d in marks: print("  t=%6.2f  diff=%.2f" % (t,d))
