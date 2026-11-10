# -*- coding: utf-8 -*-
"""
补录B 合成：三块结构
  块A  0.00- 4.27  b2_reg      回归测试滚动 -> 「通过 79 项，失败 0 项」   (4x 加速)
  块B  4.27-16.77  b3+b4+b5    ① 浏览器 66 项 -> ④ 梯度 631 项 -> ⑤ 收尾
  块C 16.77-18.87  b6_cmd      回到提示符，为下一段衔接
"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segsB")
OUT = os.path.join(HERE, "B_v1.mp4")


def run(a, tag):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s\n%s" % (tag, (r.stderr or "")[-1500:]))
        raise SystemExit(1)
    print("ok " + tag)


ORDER = ["b2_reg", "b3_browser", "b4_grad", "b5_close", "b6_cmd"]
with open(os.path.join(HERE, "bt.txt"), "w", encoding="utf-8") as f:
    for n in ORDER:
        f.write("file '%s'\n" % os.path.join(SEG, n + ".mp4").replace("\\", "/"))
VID = os.path.join(HERE, "B_v1_video.mp4")
run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
     "-i", os.path.join(HERE, "bt.txt"), "-c", "copy", VID], "concat video")
r = subprocess.run([FF, "-hide_banner", "-i", VID], capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
print([l.strip() for l in (r.stderr or "").splitlines() if "Duration" in l])

# 口播布局（成片时间轴，秒）
#  b1 2.80s  -> 块A 起点 0.00（「那就现场跑，不念报告」压住 79 项画面）
#  b3 9.70s  -> 块B 起点 4.27
#  b4 8.00s  -> 4.27+9.70 = 13.97
#  b5 4.60s  -> 13.97+8.00 = 21.97  ← 超过 18.87，需重排
LAYOUT = [(0, 0.00), (1, 4.27), (2, 13.30), (3, 20.90)]
TOTAL = 25.00

filt, mix = [], []
for i, (n, st) in enumerate(LAYOUT):
    ms = int(round(st * 1000))
    filt.append("[%d:a]adelay=%d|%d[a%d]" % (1 + i, ms, ms, i))
    mix.append("[a%d]" % i)
filt.append("%samix=inputs=%d:duration=longest:normalize=0,apad,atrim=0:%.2f,"
            "afade=t=out:st=%.2f:d=0.20[aout]"
            % ("".join(mix), len(LAYOUT), TOTAL, TOTAL - 0.20))

run([FF, "-y", "-v", "error", "-i", VID,
     "-i", os.path.join(SEG, "b1_open.m4a"),
     "-i", os.path.join(SEG, "b3_browser.m4a"),
     "-i", os.path.join(SEG, "b4_grad.m4a"),
     "-i", os.path.join(SEG, "b5_close.m4a"),
     "-filter_complex", ";".join(filt),
     "-map", "0:v", "-map", "[aout]", "-t", "%.2f" % TOTAL,
     "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", OUT], "mux")
print("OUT", OUT)
