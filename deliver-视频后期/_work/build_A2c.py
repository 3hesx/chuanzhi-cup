# -*- coding: utf-8 -*-
"""补录A v2b：口播②延后到 8.40s 收尾，整段 19.10s"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
VID = os.path.join(HERE, "A_v3_video.mp4")


def run(args, tag):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s FAILED\n%s" % (tag, (r.stderr or "")[-1200:]))
        raise SystemExit(1)
    print("ok " + tag)


# 口播 -> 在成片里的起点
# ① 5.40s  -> 0.30   收尾 5.70
# ② 3.06s  -> 8.40   收尾 11.46
# ③ 7.06s  -> 12.00  收尾 19.06  (= 42.74 起「它说对了」)
LAYOUT = [(0, 300), (1, 8400), (2, 12000)]
TOTAL = 19.10

filt = []
mix = []
for i, (n, ms) in enumerate(LAYOUT):
    # 音频输入索引 = 1 + i（0 是视频）
    filt.append("[%d:a]adelay=%d|%d,apad[a%d]" % (1 + i, ms, ms, i))
    mix.append("[a%d]" % i)
filt.append("%samix=inputs=3:duration=longest:normalize=0,atrim=0:%.2f,"
            "afade=t=out:st=%.2f:d=0.20[aout]" % ("".join(mix), TOTAL, TOTAL - 0.20))

cmd = [FF, "-y", "-v", "error",
       "-i", VID, "-i", os.path.join(HERE, "n0.m4a"),
       "-i", os.path.join(HERE, "n1.m4a"), "-i", os.path.join(HERE, "n2.m4a"),
       "-filter_complex", ";".join(filt),
       "-map", "0:v", "-map", "[aout]",
       "-t", "%.2f" % TOTAL, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
       "-movflags", "+faststart", os.path.join(HERE, "A_v2b.mp4")]
run(cmd, "mux A_v2b")
print("layout: ①0.30-5.70  ②8.40-11.46  ③12.00-19.06")
