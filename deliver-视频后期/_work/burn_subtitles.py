import subprocess, os, shutil, sys

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
OUT = r"{{REPO}}\deliver-视频后期"
WORK = os.path.join(OUT, "_work")

IN = os.path.join(OUT, "成片-演示视频-反向传播可视化实验室.mp4")
SRT = os.path.join(OUT, "字幕.srt")
DST = os.path.join(OUT, "成片-演示视频-反向传播可视化实验室-字幕版.mp4")

# copy srt to ascii name for the subtitles filter (avoid CJK path issues)
sub_ascii = os.path.join(WORK, "sub.srt")
shutil.copyfile(SRT, sub_ascii)

style = ("FontName=Microsoft YaHei,FontSize=20,PrimaryColour=&H00FFFFFF,"
         "OutlineColour=&H00000000,BackColour=&H80000000,"
         "BorderStyle=1,Outline=1.6,Shadow=0.6,Alignment=2,MarginV=40")

cmd = [FF, "-y", "-i", IN,
       "-vf", f"subtitles=sub.srt:force_style='{style}'",
       "-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-c:a", "copy", DST]

print("burning subtitles...", flush=True)
r = subprocess.run(cmd, capture_output=True, text=True, cwd=WORK)
print("rc=", r.returncode, flush=True)
if r.returncode != 0:
    print(r.stderr[-2500:], flush=True)
else:
    print("OK ->", DST, flush=True)

print("DONE_BURN")
