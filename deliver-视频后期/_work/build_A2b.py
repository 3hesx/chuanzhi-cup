# -*- coding: utf-8 -*-
"""分步合成补录A v2 —— 每步单独验证，避免滤镜图静默失败"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
VID = os.path.join(HERE, "A_v3_video.mp4")


def run(args, tag):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s FAILED" % tag)
        print((r.stderr or "")[-1500:])
        raise SystemExit(1)
    print("ok " + tag)


def vd(path):
    r = subprocess.run([FF, "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    s = r.stdout + (r.stderr or "")
    mean = [l.split("] ")[-1] for l in s.splitlines() if "mean_volume" in l]
    return mean[0] if mean else "?"


# 1) 三条口播统一响度后拼接
for i in range(3):
    run([FF, "-y", "-v", "error", "-i", os.path.join(HERE, "v%d.m4a" % i),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
         "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
         os.path.join(HERE, "n%d.m4a" % i)], "loudnorm v%d" % i)
    print("   v%d -> %s" % (i, vd(os.path.join(HERE, "n%d.m4a" % i))))

with open(os.path.join(HERE, "vc.txt"), "w", encoding="utf-8") as f:
    for i in range(3):
        f.write("file '%s'\n" % os.path.join(HERE, "n%d.m4a" % i).replace("\\", "/"))

VOICE = os.path.join(HERE, "voiceA_v2.m4a")
run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
     "-i", os.path.join(HERE, "vc.txt"), "-c", "copy", VOICE], "concat voice")
r = subprocess.run([FF, "-hide_banner", "-i", VOICE], capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
print([l.strip() for l in (r.stderr or "").splitlines() if "Duration" in l])

# 2) 视频 29s + 音频 15.52s -> 音频延迟 0.60s，视频裁到 21.66s
OUT = os.path.join(HERE, "A_v2.mp4")
run([FF, "-y", "-v", "error",
     "-i", VID, "-i", VOICE,
     "-filter_complex",
     "[1:a]adelay=600|600,apad=whole_dur=21.66,atrim=0:21.66,"
     "afade=t=out:st=21.46:d=0.20[a]",
     "-map", "0:v", "-map", "[a]",
     "-t", "21.66", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", OUT], "mux")
print("done", OUT, vd(OUT))
