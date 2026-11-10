# -*- coding: utf-8 -*-
"""扫描 210-260s，看 40 秒空档里画面是否真的在动"""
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
prev=None; t=210.0; res=[]
while t<260.0:
    f=fr(t)
    if f is not None and prev is not None:
        res.append((t,float(np.abs(f-prev).mean())))
    prev=f if f is not None else prev
    t+=0.5
d=np.array([x[1] for x in res])
print("210-260s 帧差：均值%.2f 最大%.2f" % (d.mean(),d.max()))
for t,v in res:
    if v>2.0: print("  变化 t=%7.2f diff=%6.2f"%(t,v))
