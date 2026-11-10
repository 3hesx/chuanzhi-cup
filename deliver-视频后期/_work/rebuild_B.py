# -*- coding: utf-8 -*-
"""
重做补录B-成片（压短 10.95s 数字静音段）

问题：补录B 源素材 5.80-16.75s 是连续 10.95s 数字静音（<= -120 dBFS），
      画面在滚 Edge 跑测结果，但完全没有声音 —— 观众体感是"中间断电"。

处理：
  5.80 - 16.75 (10.95s)  ->  3.65x 加速  ->  3.00s
  前后 0.40s 音频交叉淡化，避免切点咔哒

源时间 -> 新时间（B 源内部）：
  0.00 -  5.80   保持        0.00 -  5.80
  5.80 - 16.75   3.65x       5.80 -  8.80
 16.75 - 39.50   保持        8.80 - 31.55
新增时长 31.55s（原 39.50s，省 7.95s）
"""
import os, subprocess, sys

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.abspath(os.path.join(HERE, ".."))
SRC = os.path.join(OUTD, "补录B-成片-39.5s.mp4")
DST = os.path.join(OUTD, "补录B-成片-31.5s.mp4")

S0, S1, SP = 5.80, 16.75, 3.65        # 静音段
W = 3.00                               # 压缩后时长
NEW_DUR = 39.50 - (S1 - S0) + W        # 31.55

VCODEC = ["-c:v", "libx264", "-preset", "slow", "-crf", "18",
          "-pix_fmt", "yuv420p", "-r", "30"]
ACODEC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]

T = os.path.join(HERE, "bseg")
os.makedirs(T, exist_ok=True)


def run(a, tag):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s\n%s" % (tag, (r.stderr or "")[-3000:]))
        sys.exit(1)
    print("ok " + tag)


# ---- 三块分别出片（音频统一 48k stereo）----
# 块1：0 - 5.80 原速
run([FF, "-y", "-v", "error", "-i", SRC,
     "-t", "%.3f" % S0,
     "-vf", "setsar=1,fps=30", "-af", "aresample=48000,pan=stereo|c0=c0|c1=c1"]
    + VCODEC + ACODEC + [os.path.join(T, "s1.mp4")], "块1 原速 0-%.2f" % S0)

# 块2：5.80 - 16.75 加速到 3.00s（视频 setpts + 音频 atempo）
#   setpts=N/(30*SP)/TB  —— 先落 30fps 再按倍数重定时
run([FF, "-y", "-v", "error",
     "-ss", "%.3f" % S0, "-t", "%.3f" % (S1 - S0), "-i", SRC,
     "-vf", "setsar=1,fps=30,setpts=N/(30*%.4f)/TB" % SP,
     "-af", "aresample=48000,pan=stereo|c0=c0|c1=c1,atempo=%.4f" % SP,
     "-t", "%.3f" % W] + VCODEC + ACODEC
    + [os.path.join(T, "s2.mp4")], "块2 加速 %.2fx -> %.2fs" % (SP, W))

# 块3：16.75 - 39.50 原速
run([FF, "-y", "-v", "error", "-ss", "%.3f" % S1, "-i", SRC,
     "-vf", "setsar=1,fps=30", "-af", "aresample=48000,pan=stereo|c0=c0|c1=c1"]
    + VCODEC + ACODEC + [os.path.join(T, "s3.mp4")], "块3 原速 %.2f-end" % S1)

# ---- 精确对齐块2 时长到 W（setpts 可能差几十毫秒）----
lst = os.path.join(T, "list.txt")
with open(lst, "w", encoding="utf-8") as f:
    for n in ["s1.mp4", "s2.mp4", "s3.mp4"]:
        f.write("file '%s'\n" % os.path.join(T, n).replace("\\", "/"))

# 拼接：三个独立输入，音频 acrossfade（40ms）无缝，视频 concat
run([FF, "-y", "-v", "error",
     "-i", os.path.join(T, "s1.mp4"),
     "-i", os.path.join(T, "s2.mp4"),
     "-i", os.path.join(T, "s3.mp4"),
     "-filter_complex",
     ("[0:v:0][1:v:0][2:v:0]concat=n=3:v=1:a=0[vout];"
      "[0:a:0][1:a:0]acrossfade=d=0.04:c1=tri:c2=tri[x1];"
      "[x1][2:a:0]acrossfade=d=0.04:c1=tri:c2=tri[aout]"),
     "-map", "[vout]", "-map", "[aout]"] + VCODEC + ACODEC
    + ["-movflags", "+faststart", DST], "拼接 + 40ms 交叉淡化")

r = subprocess.run([FF, "-hide_banner", "-i", DST], capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
txt = r.stderr or ""
d = 0.0
for ln in txt.splitlines():
    if "Duration:" in ln:
        t = ln.split("Duration:")[1].split(",")[0].strip()
        h, m, s = t.split(":")
        d = int(h) * 3600 + int(m) * 60 + float(s)
print("\n新 B 段 %.2fs（原 39.50，目标 %.2f）  音轨=%s" % (d, NEW_DUR, "有" if "Audio:" in txt else "!!无"))
print("DONE_BSEG")
