# -*- coding: utf-8 -*-
"""
补录A 视频轨（v2）重建 —— 合成优先，视觉优先。
画面 6 镜铺满 24s，口播 ①② + 情况1 按锚点叠上去。
"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segsA2")
OUT = os.path.join(HERE, "A_v2_raw.mp4")
SRC = "{{DESKTOP}}/反向视频/补录A-AI追问.mp4"

# 画面轨（顺序即时间轴）
SHOTS = [
    ("s1_open",  2.00),
    ("s5_push",  5.90),
    ("s2_type",  4.87),
    ("s3_think", 4.30),
    ("s4_wait",  6.50),
    ("s6_ans",   5.43),
]
total = sum(d for _, d in SHOTS)
print("画面总长 %.2fs" % total)

# 口播叠放：源素材的绝对起点 → 成片时间轴起点
# ① 5.740-11.140  ② 13.460-16.520  情况1 42.740-49.800
VOC = [
    ("①", 5.740, 11.140, 0.60),
    ("②", 13.460, 16.520, 4.60),
    ("③", 42.740, 49.800, 14.60),
]
for name, a, b, off in VOC:
    print("%s  源 %6.2f-%6.2f (%.2fs)  -> 成片 %5.2f-%5.2f" % (name, a, b, b - a, off, off + b - a))

# 1) 拼接画面轨
lst = os.path.join(HERE, "concatA2.txt")
with open(lst, "w", encoding="utf-8") as f:
    for n, _ in SHOTS:
        f.write("file '%s'\n" % os.path.join(SEG, n + ".mp4").replace("\\", "/"))
video_only = os.path.join(HERE, "A_v3_video.mp4")
subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                "-c", "copy", video_only], check=True)

# 2) 抽出每条口播，整体平移
inputs = ["-i", video_only]
filt = []
mix = []
for i, (name, a, b, off) in enumerate(VOC):
    inputs += ["-t", "%.2f" % (b - a), "-ss", "%.2f" % a, "-i", SRC]
    idx = i + 1
    ms = int(round(off * 1000))
    # 轻微淡入淡出消除爆音
    filt.append("[%d:a]aresample=48000,atrim=0:%.2f,asetpts=PTS-STARTPTS,"
                "afade=t=in:st=0:d=0.04,afade=t=out:st=%.2f:d=0.06,"
                "adelay=%d|%d,volume=1.0[a%d]"
                % (idx, b - a, b - a - 0.06, ms, ms, i))
    mix.append("[a%d]" % i)

filt.append("%samix=inputs=%d:duration=longest:normalize=0,"
            "apad=whole_dur=%.2f[aout]" % ("".join(mix), len(VOC), total))

cmd = [FF, "-y", "-v", "error"] + inputs + [
    "-filter_complex", ";".join(filt),
    "-map", "0:v", "-map", "[aout]",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
    "-t", "%.2f" % total, "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
print("written", OUT)
