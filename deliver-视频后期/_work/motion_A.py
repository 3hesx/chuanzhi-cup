# -*- coding: utf-8 -*-
"""
检查补录A 素材里"画面在动"的区间，用于决定哪些段可以当"有变化"的镜头填充。
输出：逐 0.5s 的帧间差异（灰度缩略图 MAE），以及 motion 段列表。
"""
import os, subprocess, re
import numpy as np

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
SRC = "{{DESKTOP}}/反向视频/补录A-AI追问.mp4"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motionA")
os.makedirs(OUT, exist_ok=True)

# 每 0.5s 抽一帧缩略图（w=160）
cmd = [FF, "-y", "-v", "error", "-i", SRC, "-vf", "fps=2,scale=160:-2", os.path.join(OUT, "%04d.png")]
subprocess.run(cmd, check=True)

files = sorted(f for f in os.listdir(OUT) if f.endswith(".png"))
print("frames:", len(files))

import struct, zlib
def read_png_gray(path):
    # 用 ffmpeg 自带能力太绕，这里退回 PIL 若可用
    from PIL import Image
    im = Image.open(path).convert("L")
    return np.asarray(im, dtype=np.float32)

prev = None
rows = []
for i, f in enumerate(files):
    t = i * 0.5
    g = read_png_gray(os.path.join(OUT, f))
    if prev is not None and prev.shape == g.shape:
        mae = float(np.abs(g - prev).mean())
    else:
        mae = 0.0
    rows.append((t, mae, g.mean()))
    prev = g

print("\n t(s)   MAE   bright")
for t, mae, br in rows:
    bar = "#" * int(min(mae, 40))
    print("%6.1f %6.2f %7.1f %s" % (t, mae, br, bar))

# 动作段：MAE > 1.2 视为画面有变化
thr = 1.2
segs = []
cur = None
for t, mae, br in rows:
    if mae > thr:
        if cur is None:
            cur = [t - 0.5, t]
        else:
            cur[1] = t
    else:
        if cur is not None and cur[1] - cur[0] >= 1.0:
            segs.append(tuple(cur))
        cur = None
if cur is not None and cur[1] - cur[0] >= 1.0:
    segs.append(tuple(cur))

print("\n=== 画面变化段 (MAE>%.1f, >=1.0s) ===" % thr)
for a, b in segs:
    print("  %6.1f - %6.1f   %.1fs" % (a, b, b - a))
print("合计动作时长: %.1fs" % sum(b - a for a, b in segs))
