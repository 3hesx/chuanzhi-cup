# -*- coding: utf-8 -*-
import subprocess, numpy as np
FF="{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
SRC="{{DESKTOP}}/反向视频/补录B_2.0.mp4"
W,H=320,190
def fr(t):
    r=subprocess.run([FF,"-v","error","-ss","%.3f"%t,"-i",SRC,"-frames:v","1",
                      "-vf","scale=%d:%d,format=gray"%(W,H),"-f","rawvideo","-pix_fmt","gray","-"],
                     capture_output=True)
    a=np.frombuffer(r.stdout,dtype=np.uint8)
    return a.astype(np.float32) if len(a)==W*H else None
windows=[("79项页 11.3-22.9",11.3,22.9),("Edge启动 23.0-26.9",23.0,26.9),
         ("Edge跑测 27.0-38.4",27.0,38.4),("66项页 38.6-53.6",38.6,53.6),
         ("631项页 53.8-68.2",53.8,68.2),("空终端 6.0-11.2",6.0,11.2)]
for name,a,b in windows:
    ts=np.arange(a,b,0.6); diffs=[]; prev=fr(ts[0])
    for t in ts[1:]:
        cur=fr(t)
        if cur is not None and prev is not None: diffs.append(float(np.abs(cur-prev).mean()))
        prev=cur if cur is not None else prev
    d=np.array(diffs) if diffs else np.array([0.0])
    print("%-22s 采样%2d 均值%.3f 最大%.3f 静止占比%.0f%%"%(name,len(d),d.mean(),d.max(),(d<0.08).mean()*100))
