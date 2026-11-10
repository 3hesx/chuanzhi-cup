# -*- coding: utf-8 -*-
"""生成缓推镜头 s7_zoom：源 21.70-28.20（聊天框 -> 处理中，画面有动画）"""
import subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
SRC = "{{DESKTOP}}/反向视频/补录A-AI追问.mp4"
Z1 = 1716.0 / 1080.0
SS, DUR = 21.70, 6.50
ZE = Z1 * 1.55
zexpr = "%.5f+%.5f*on/%d" % (Z1, ZE - Z1, int(DUR * 30))

vf = (
    "scale=1920:1716:flags=lanczos,"
    "zoompan=z='%s':x='iw/2-(iw/zoom/2)':y='0':d=1:s=1920x1716:fps=30,"
    "crop=1920:1080:0:318,setsar=1,tpad=stop_mode=clone:stop_duration=6,fps=30" % zexpr
)
out = "segsA2/s7_zoom.mp4"
r = subprocess.run([FF, "-y", "-v", "error", "-ss", "%.2f" % SS, "-t", "%.2f" % DUR,
                    "-i", SRC, "-vf", vf, "-an",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-r", "30", out],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
print(r.returncode, (r.stderr or "")[-400:])
