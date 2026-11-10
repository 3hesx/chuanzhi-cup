# -*- coding: utf-8 -*-
"""
补录A 终版：三镜头 × 三句口播，一一咬合，全片有声。
  镜头1 s1_open   0.00-5.50   口播① 0.20-5.60  (开场：聊天框 + 已处理 4s，镜头内有一处界面跳变)
  镜头2 s2_type   5.50-11.70  口播② 5.70-8.76  (打字动作，画面持续变化)
  镜头3 s6_ans   11.70-17.70  口播③ 11.60-18.66 -> 裁到 17.70
"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segsA2")


def run(args, tag):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s FAILED\n%s" % (tag, (r.stderr or "")[-1500:]))
        raise SystemExit(1)
    print("ok " + tag)


SHOTS = [("s1_open", 5.50), ("s2_type", 6.20), ("s6_ans", 6.20)]
TOTAL = sum(d for _, d in SHOTS)
print("TOTAL %.2fs" % TOTAL)


def cut(name, dur, tag):
    p = os.path.join(HERE, "u_%s.mp4" % name)
    run([FF, "-y", "-v", "error", "-ss", "0", "-t", "%.2f" % dur,
         "-i", os.path.join(SEG, name + ".mp4"), "-an",
         "-c:v", "libx264", "-preset", "medium", "-crf", "17",
         "-pix_fmt", "yuv420p", "-r", "30", p], tag)
    return p


parts = [cut(n, d, "cut " + n) for n, d in SHOTS]
with open(os.path.join(HERE, "ut.txt"), "w", encoding="utf-8") as f:
    for p in parts:
        f.write("file '%s'\n" % p.replace("\\", "/"))
VID = os.path.join(HERE, "A_v5_video.mp4")
run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
     "-i", os.path.join(HERE, "ut.txt"), "-c", "copy", VID], "concat")
r = subprocess.run([FF, "-hide_banner", "-i", VID], capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
print([l.strip() for l in (r.stderr or "").splitlines() if "Duration" in l])

# 口播起点（成片时间轴，秒）
LAYOUT = [(0, 0.20), (1, 5.70), (2, 11.60)]
filt, mix = [], []
for i, (n, st) in enumerate(LAYOUT):
    ms = int(round(st * 1000))
    filt.append("[%d:a]adelay=%d|%d[a%d]" % (1 + i, ms, ms, i))
    mix.append("[a%d]" % i)
filt.append("%samix=inputs=3:duration=longest:normalize=0,apad,atrim=0:%.2f,"
            "afade=t=out:st=%.2f:d=0.20[aout]"
            % ("".join(mix), TOTAL, TOTAL - 0.20))

OUT = os.path.join(HERE, "A_v5.mp4")
run([FF, "-y", "-v", "error", "-i", VID,
     "-i", os.path.join(HERE, "n0.m4a"),
     "-i", os.path.join(HERE, "n1.m4a"),
     "-i", os.path.join(HERE, "n2.m4a"),
     "-filter_complex", ";".join(filt),
     "-map", "0:v", "-map", "[aout]", "-t", "%.2f" % TOTAL,
     "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", OUT], "mux")
print("OUT", OUT)
