# -*- coding: utf-8 -*-
"""把 1280x1144 素材按 zoompan 方案转成 1920x1080 的镜头片段（含缓推）"""
import os, sys, subprocess, json

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
SRC = "{{DESKTOP}}/反向视频/补录A-AI追问.mp4"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "segsA2")
os.makedirs(OUT, exist_ok=True)

# 源 1280x1144；目标 1920x1080
# 方案：先 scale 到 1920x1716，再用 zoompan 做"取 1080 高的窗口 + 缓推"
# zoompan 以 s=WxH 输出；用 z 起步 1.0、随时间线性到 zoom_end。
# 推导：以 out_h=1080 为基准，z=1 时窗口高 = ih_out = 1080，
# 但我们要窗口高 1080 覆盖在 1716 高图上 —— 所以先 crop 出 1920x1716，
# 再 zoompan z 从 zs 到 ze。z=1 时窗口=整帧(1920x1716) 会被缩到 1920x1080（不是我们要的）。
# 正确做法：zoompan 的输入就是 1920x1716，输出 s=1920x1080，
# 想让"窗口"高 1080 时 z = 1716/1080 = 1.5889。
Z1 = 1716.0 / 1080.0
# s5 缓推时 zoom 变大，垂直窗口 = 1716/z 会小于 1080 输出高，
# 不先 pad 会被 ffmpeg 自动放大顶替。故 s5 保留中间画布 1716x1920 后居中裁切。
Z5 = Z1 * 1.28
CROP_Y = 1080.0 / 2 - (1716.0 / Z1) / 2   # 未推时窗口在中心时的偏移 = 318

SEGS = [
    # name, start, dur, z_start, z_end, pan   ("center" | "top")
    ("s1_open",   5.40, 11.00, Z1,        Z1,        "center"),
    ("s2_type",  17.20,  6.40, Z1,        Z1,        "center"),  # 2x
    ("s3_think", 26.00,  4.00, Z1,        Z1,        "center"),  # 2x
    ("s4_wait",  29.50,  8.00, Z1,        Z1,        "center"),
    ("s5_push",  22.20,  3.50, Z1,        Z1 * 1.28, "top"),
    ("s6_ans",   42.00,  9.00, Z1,        Z1,        "center"),
]

for name, ss, dur, zs, ze, pan in SEGS:
    zexpr = "%.5f+%.5f*on/%d" % (zs, ze - zs, int(dur * 30))
    if pan == "top":
        yexpr = "0"
        xexpr = "iw/2-(iw/zoom/2)"
        zexpr2 = "%.5f+%.5f*on/%d" % (Z1, Z5 - Z1, int(dur * 30))
        vf = (
            "scale=1920:1716:flags=lanczos,"
            "zoompan=z='%s':x='%s':y='%s':d=1:s=1920x1716:fps=30,"
            "crop=1920:1080:0:%.1f,setsar=1,"
            "tpad=stop_mode=clone:stop_duration=%d,fps=30" % (zexpr2, xexpr, yexpr, CROP_Y, int(dur + 5))
        )
    else:
        yexpr = "ih/2-(ih/zoom/2)"
        xexpr = "iw/2-(iw/zoom/2)"
        vf = (
            "scale=1920:1716:flags=lanczos,"
            "zoompan=z='%s':x='%s':y='%s':d=1:s=1920x1080:fps=30,"
            "setsar=1,tpad=stop_mode=clone:stop_duration=%d,fps=30" % (zexpr, xexpr, yexpr, int(dur + 5))
        )
    # 关键：-ss/-t 放在 -i 之前会因关键帧对齐丢帧，导致输出比预期短。
    # 改为先完整解码再用 trim 精确截取，保证时长一比一。
    out = os.path.join(OUT, name + ".mp4")
    cmd = [FF, "-y", "-v", "error",
           "-i", SRC, "-vf", vf,
           "-ss", "%.2f" % ss, "-t", "%.2f" % dur,
           "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
           "-pix_fmt", "yuv420p", "-r", "30", out]
    subprocess.run(cmd, check=True)
    print("ok", name, dur)
