# -*- coding: utf-8 -*-
"""补录A v2d：全片有声，口播零覆盖。三段镜头 5.5s + 6.2s + 6.0s = 17.70s"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segsA2")
SRC = "{{DESKTOP}}/反向视频/补录A-AI追问.mp4"

SHOTS = [("s1_open", 5.50), ("s2_type", 6.20), ("s6_ans", 6.00)]
TOTAL = sum(d for _, d in SHOTS)

# 口播 (n文件, 起点ms)
LAYOUT = [(0, 200), (1, 5700), (2, 11300)]
print("total %.2fs" % TOTAL)


def run(args, tag):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s FAILED\n%s" % (tag, (r.stderr or "")[-1200:]))
        raise SystemExit(1)
    print("ok " + tag)


# 1) 逐个镜头：从 A_v3_video 对应区间裁出（A_v3 是 6 镜拼接，顺序固定）
# A_v3 布局：s1 0-2 / s5 2-7.9 / s2 7.9-12.77 / s3 12.77-17.07 / s4 17.07-23.57 / s6 23.57-29
SPANS = {"s1_open": (0.00, 2.00), "s5_push": (2.00, 7.90), "s2_type": (7.90, 12.77),
         "s3_think": (12.77, 17.07), "s4_wait": (17.07, 23.57), "s6_ans": (23.57, 29.00)}
V3 = os.path.join(HERE, "A_v3_video.mp4")
parts = []
for name, dur in SHOTS:
    a, b = SPANS[name]
    avail = b - a
    if avail + 1e-6 < dur:
        print("!! %s 只有 %.2fs，不够 %.2fs" % (name, avail, dur))
        parts = []
        break
    p = os.path.join(HERE, "t_%s.mp4" % name)
    run([FF, "-y", "-v", "error", "-ss", "%.2f" % a, "-t", "%.2f" % dur, "-i", V3,
         "-an", "-c:v", "copy", p], "cut " + name)
    parts.append(p)

if parts:
    with open(os.path.join(HERE, "vt.txt"), "w", encoding="utf-8") as f:
        for p in parts:
            f.write("file '%s'\n" % p.replace("\\", "/"))
    VID2 = os.path.join(HERE, "A_v4_video.mp4")
    run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", os.path.join(HERE, "vt.txt"), "-c", "copy", VID2], "concat video")

    filt = []
    mix = []
    for i, (n, ms) in enumerate(LAYOUT):
        filt.append("[%d:a]adelay=%d|%d,apad[a%d]" % (1 + i, ms, ms, i))
        mix.append("[a%d]" % i)
    filt.append("%samix=inputs=3:duration=longest:normalize=0,atrim=0:%.2f[aout]"
                % ("".join(mix), TOTAL))

    OUT = os.path.join(HERE, "A_v2d.mp4")
    run([FF, "-y", "-v", "error", "-i", VID2,
         "-i", os.path.join(HERE, "n0.m4a"),
         "-i", os.path.join(HERE, "n1.m4a"),
         "-i", os.path.join(HERE, "n2.m4a"),
         "-filter_complex", ";".join(filt),
         "-map", "0:v", "-map", "[aout]", "-t", "%.2f" % TOTAL,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", OUT], "mux A_v2d")
    print("done", OUT)
