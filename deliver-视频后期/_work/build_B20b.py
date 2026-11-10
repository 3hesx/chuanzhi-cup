# -*- coding: utf-8 -*-
"""
补录B 2.0 合成 v3（与 build_B20a.py 的 10 段一一对应）

视频段累计起点：
  c1_idle     0.00 -  2.90
  c2_reg79    2.90 -  6.30
  c3_reg79b   6.30 -  7.90
  c4_edge     7.90 - 11.50
  c5_run     11.50 - 17.00
  c6_br66    17.00 - 20.20
  c7_br66b   20.20 - 25.40
  c8_grad    25.40 - 28.80
  c9_gradb   28.80 - 35.20
  c10_tail   35.20 - 39.50

口播（切片内前导已实测，adelay = 目标语音起点 − 切片前导）：
  v1  0.00- 2.30  那就现场跑，不念报告        （c1 待命终端）
  v2  3.03- 5.75  回归测试 79 项，全过        （c2 79 项页）
  v3 16.80-23.86  真实浏览器验收 66 项…不是模拟（c6/c7 66 项页）
  v4 25.08-33.50  再加梯度校验 631 项…3.78e-11（c8/c9 631 项页）
  v5 34.99-38.73  这些数字不是我提前写好的…    （c10 631 项尾）
"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segsB3")

ORDER = ["c1_idle", "c2_reg79", "c3_reg79b", "c4_edge", "c5_run",
         "c6_br66", "c7_br66b", "c8_grad", "c9_gradb", "c10_tail"]
DUR = {"c1_idle": 2.90, "c2_reg79": 3.40, "c3_reg79b": 1.60, "c4_edge": 3.60,
       "c5_run": 5.50, "c6_br66": 3.20, "c7_br66b": 5.20, "c8_grad": 3.40,
       "c9_gradb": 6.40, "c10_tail": 4.30}

start, acc = {}, 0.0
for n in ORDER:
    start[n] = acc
    acc += DUR[n]
TOTAL = round(acc, 2)
print("总长 %.2fs" % TOTAL)
for n in ORDER:
    print("  %-11s %6.2f - %6.2f  (%.2fs)" % (n, start[n], start[n] + DUR[n], DUR[n]))

# 口播切片 + adelay（已扣前导）
LAYOUT = [
    ("v1", 0.00),
    ("v2", 3.03),
    ("v3", 16.80),
    ("v4", 25.08),
    ("v5", 34.99),
]


def run(a, tag):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s\n%s" % (tag, (r.stderr or "")[-2000:]))
        raise SystemExit(1)
    print("ok " + tag)


# 1) 拼视频
with open(os.path.join(HERE, "bt3.txt"), "w", encoding="utf-8") as f:
    for n in ORDER:
        f.write("file '%s'\n" % os.path.join(SEG, n + ".mp4").replace("\\", "/"))
VID = os.path.join(HERE, "B3_video.mp4")
run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
     "-i", os.path.join(HERE, "bt3.txt"), "-c", "copy", VID], "concat video")

# 2) 混音
filt, mix, inputs = [], [], ["-i", VID]
for i, (n, st) in enumerate(LAYOUT):
    inputs += ["-i", os.path.join(SEG, n + ".m4a")]
    ms = int(round(st * 1000))
    filt.append("[%d:a]adelay=%d|%d[a%d]" % (i + 1, ms, ms, i))
    mix.append("[a%d]" % i)
filt.append("%samix=inputs=%d:duration=longest:normalize=0,apad,atrim=0:%.2f,"
            "afade=t=out:st=%.2f:d=0.25[aout]"
            % ("".join(mix), len(LAYOUT), TOTAL, TOTAL - 0.25))

OUT = os.path.join(HERE, "B3_v1.mp4")
run([FF, "-y", "-v", "error"] + inputs + [
    "-filter_complex", ";".join(filt),
    "-map", "0:v", "-map", "[aout]", "-t", "%.2f" % TOTAL,
    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
    "-movflags", "+faststart", OUT], "mux")

r = subprocess.run([FF, "-hide_banner", "-i", OUT], capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
print([l.strip() for l in (r.stderr or "").splitlines() if "Duration" in l or "Stream" in l])
