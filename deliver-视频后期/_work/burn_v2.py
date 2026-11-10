# -*- coding: utf-8 -*-
"""第二版全片烧字幕（沿用第一版样式）"""
import subprocess, os, shutil

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
OUT = r"{{REPO}}\deliver-视频后期"
WORK = os.path.join(OUT, "_work")

IN = os.path.join(WORK, "v2_full.mp4")
SRT = os.path.join(OUT, "字幕-v4.srt")
DST = os.path.join(OUT, "成片-第二版-反向传播可视化实验室-字幕.mp4")

sub_ascii = os.path.join(WORK, "sub2.srt")
shutil.copyfile(SRT, sub_ascii)

style = ("FontName=Microsoft YaHei,FontSize=20,PrimaryColour=&H00FFFFFF,"
         "OutlineColour=&H00000000,BackColour=&H80000000,"
         "BorderStyle=1,Outline=1.6,Shadow=0.6,Alignment=2,MarginV=40")

cmd = [FF, "-y", "-i", IN,
       "-vf", "subtitles=sub2.srt:force_style='%s'" % style,
       "-map", "0:v:0", "-map", "0:a:0?",
       "-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-c:a", "copy", "-movflags", "+faststart", DST]

# 前置校验：源必须带音轨，否则直接失败（v1 曾在此静默丢掉整条音轨）
src = subprocess.run([FF, "-hide_banner", "-i", IN], capture_output=True, text=True,
                     encoding="utf-8", errors="replace")
if "Audio:" not in (src.stderr or ""):
    print("!! 源文件无音轨，拒绝烧字幕：%s" % IN, flush=True)
    raise SystemExit(1)

print("burning subtitles...", flush=True)
r = subprocess.run(cmd, capture_output=True, text=True, cwd=WORK)
print("rc=", r.returncode, flush=True)
if r.returncode != 0:
    print((r.stderr or "")[-3000:], flush=True)
else:
    r2 = subprocess.run([FF, "-hide_banner", "-i", DST], capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    txt = r2.stderr or ""
    print([l.strip() for l in txt.splitlines() if "Duration" in l or "Stream" in l], flush=True)
    if "Audio:" not in txt:
        print("!! 成片无音轨 —— 烧字幕失败", flush=True)
        raise SystemExit(1)
    print("OK 音轨在 ->", DST, flush=True)
print("DONE_BURN")
