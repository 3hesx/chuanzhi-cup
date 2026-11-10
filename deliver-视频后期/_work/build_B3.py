# -*- coding: utf-8 -*-
"""
补录B 终版合成：18.87s 视频 / 视频有声段严格对应
  块A  0.00- 4.27  回归测试滚动 -> 79 项汇总（4x 加速，无声）
        口播① 0.00-2.80 「那就现场跑，不念报告」
  块B  4.27-16.77  浏览器 66 项 (4.27-13.57) -> 梯度 631 项 (13.57-22.27) ...
  块C 16.77-18.87  提示符
但 b4/b5 超出视频长度，因此放大块B 视频到 23.00s（b3/b4/b5 各按原始长度原速）
"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segsB")
SRC = "{{DESKTOP}}/反向视频/补录B.mp4"
OUT = os.path.join(HERE, "B_v1.mp4")

# 视频顺序与时长（秒）：块A 4.27 / b3 9.30 / b4 8.70 / b5 4.20 / b6 2.10 = 28.57
ORDER = ["b2_reg", "b3_browser", "b4_grad", "b5_close", "b6_cmd"]
VID_DUR = {"b2_reg": 4.27, "b3_browser": 9.30, "b4_grad": 8.70, "b5_close": 4.20, "b6_cmd": 2.10}

# 口播起点
LAYOUT = [(0, 0.00)]          # b1_open 2.80s 压块A
# b3 音频 9.70s 从 b3 画面开始处 (4.27) 起
LAYOUT.append((1, 4.27))
# b4 音频 8.00s 紧跟其后
p_b4 = 4.27 + 9.70
LAYOUT.append((2, p_b4))
# b5 音频 4.60s
p_b5 = p_b4 + 8.00
LAYOUT.append((3, p_b5))
TOTAL = 28.57
print("b4 口播 %.2f-%.2f   b5 口播 %.2f-%.2f   视频总长 %.2f"
      % (p_b4, p_b4 + 8.0, p_b5, p_b5 + 4.6, TOTAL))
print("b4 画面起点 13.57   b5 画面起点 22.27")

with open(os.path.join(HERE, "bt.txt"), "w", encoding="utf-8") as f:
    for n in ORDER:
        f.write("file '%s'\n" % os.path.join(SEG, n + ".mp4").replace("\\", "/"))
VID = os.path.join(HERE, "B_v1_video.mp4")
subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                "-i", os.path.join(HERE, "bt.txt"), "-c", "copy", VID], check=True)

filt, mix = [], []
for i, (n, st) in enumerate(LAYOUT):
    ms = int(round(st * 1000))
    filt.append("[%d:a]adelay=%d|%d[a%d]" % (1 + i, ms, ms, i))
    mix.append("[a%d]" % i)
filt.append("%samix=inputs=%d:duration=longest:normalize=0,apad,atrim=0:%.2f,"
            "afade=t=out:st=%.2f:d=0.25[aout]"
            % ("".join(mix), len(LAYOUT), TOTAL, TOTAL - 0.25))

r = subprocess.run([FF, "-y", "-v", "error", "-i", VID,
                    "-i", os.path.join(SEG, "b1_open.m4a"),
                    "-i", os.path.join(SEG, "b3_browser.m4a"),
                    "-i", os.path.join(SEG, "b4_grad.m4a"),
                    "-i", os.path.join(SEG, "b5_close.m4a"),
                    "-filter_complex", ";".join(filt),
                    "-map", "0:v", "-map", "[aout]", "-t", "%.2f" % TOTAL,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", OUT],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
print("rc", r.returncode, (r.stderr or "")[-800:])
