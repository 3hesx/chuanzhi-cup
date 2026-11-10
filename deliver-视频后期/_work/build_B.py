# -*- coding: utf-8 -*-
"""
补录B 剪辑：源 78.17s / 1920x1140 -> 1920x1080 / 目标 ≤ 52s
  段1  2.20- 5.00   2.80s  ①「那就现场跑，不念报告」
  段2  8.10-24.60  16.50s  回归测试滚动 + 79 项汇总（×4 加速 = 4.13s）
  段3 41.70-51.00   9.30s  ③「真实浏览器验收 66 项…不是模拟」
  段4 63.80-72.50   8.70s  ④「再加梯度校验 631 项…」
  段5 72.80-77.00   4.20s  ⑤「这些数字不是我提前写好的」
  段6  6.00- 8.10   2.10s  提示符 -> 输入命令（回插，补②的画面起点）
"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "{{DESKTOP}}/反向视频/补录B.mp4"
OUT = os.path.join(HERE, "segsB")
os.makedirs(OUT, exist_ok=True)

# 1920x1140 -> 1920x1080：上下各裁 30px，无缩放
VF = "crop=1920:1080:0:30,setsar=1,fps=30"

SEGS = [
    ("b1_open", 2.20, 2.80, 1.0),
    ("b2_reg", 8.10, 16.50, 4.0),
    ("b3_browser", 41.70, 9.30, 1.0),
    ("b4_grad", 63.80, 8.70, 1.0),
    ("b5_close", 72.80, 4.20, 1.0),
    ("b6_cmd", 6.00, 2.10, 1.0),
]


def run(a, tag):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s\n%s" % (tag, (r.stderr or "")[-1200:]))
        raise SystemExit(1)
    print("ok " + tag)


total = 0.0
for name, ss, dur, sp in SEGS:
    p = os.path.join(OUT, name + ".mp4")
    vf = VF
    if sp > 1.0:
        vf = "crop=1920:1080:0:30,setsar=1,fps=%d,setpts=%.4f*PTS,fps=30" % (30 * int(sp), 1.0 / sp)
    run([FF, "-y", "-v", "error", "-ss", "%.2f" % ss, "-t", "%.2f" % dur, "-i", SRC,
         "-vf", vf, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
         "-pix_fmt", "yuv420p", "-r", "30", p], "seg " + name)
    total += dur / sp
    r = subprocess.run([FF, "-hide_banner", "-i", p], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    dl = [l.strip() for l in (r.stderr or "").splitlines() if "Duration" in l]
    print("   %s 目标 %.2fs  实际 %s" % (name, dur / sp, dl[0] if dl else "?"))

print("视频合计 %.2fs" % total)
