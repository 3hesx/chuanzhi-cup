import subprocess, os, json

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
SRC = r"{{DESKTOP}}\反向视频"
OUT = r"{{REPO}}\deliver-视频后期"
SEGS = os.path.join(OUT, "_work", "segments")
os.makedirs(SEGS, exist_ok=True)

files = sorted([f for f in os.listdir(SRC) if f.lower().endswith('.mp4')])
V = {f"v{i:02d}": os.path.join(SRC, fn) for i, fn in enumerate(files, 1)}

VF = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p"
AF = "loudnorm=I=-16:TP=-1.5:LRA=11"
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]

def probe_dur(path):
    p = subprocess.run([FF, "-hide_banner", "-i", path], capture_output=True, text=True)
    import re
    m = re.search(r'Duration:\s*(\d+):(\d+):(\d+\.\d+)', p.stderr)
    if m:
        return float(m.group(1))*3600 + float(m.group(2))*60 + float(m.group(3))
    return None

def process(src, out):
    cmd = [FF, "-y", "-i", src, "-vf", VF, "-af", AF] + ENC + [out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    d = probe_dur(out) if r.returncode == 0 else None
    print(f"SEG {os.path.basename(out)} rc={r.returncode} dur={d}", flush=True)
    if r.returncode != 0:
        print(r.stderr[-1200:], flush=True)

F_MSYHBD = "C\\:/Windows/Fonts/msyhbd.ttc"
F_MSYH = "C\\:/Windows/Fonts/msyh.ttc"

def title(out, main, sub, dur):
    vf = (f"drawtext=fontfile='{F_MSYHBD}':text='{main}':fontcolor=0xE6E8EE:fontsize=92:"
          f"x=(w-text_w)/2:y=(h-text_h)/2-60,"
          f"drawtext=fontfile='{F_MSYH}':text='{sub}':fontcolor=0x8B90A0:fontsize=40:"
          f"x=(w-text_w)/2:y=(h-text_h)/2+70")
    cmd = [FF, "-y",
           "-f", "lavfi", "-i", f"color=c=0x0f1117:s=1920x1080:d={dur}:r=30",
           "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
           "-vf", vf, "-t", str(dur), "-shortest"] + ENC + [out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    d = probe_dur(out) if r.returncode == 0 else None
    print(f"TITLE {os.path.basename(out)} rc={r.returncode} dur={d}", flush=True)
    if r.returncode != 0:
        print(r.stderr[-1200:], flush=True)

# ---- build order ----
order = [
    ("title", "seg00.mp4", ("反向传播可视化实验室", "参赛演示视频 · Backprop Lab", 3)),
    ("seg",   "seg01.mp4", V["v01"]),
    ("seg",   "seg02.mp4", V["v04"]),
    ("seg",   "seg03.mp4", V["v05"]),
    ("seg",   "seg04.mp4", V["v06"]),
    ("title", "seg05.mp4", ("AI 协同过程复现展示", "Prompt · 代码生成 · 验证报告", 4)),
    ("seg",   "seg06.mp4", V["v02"]),
    ("seg",   "seg07.mp4", V["v03"]),
    ("seg",   "seg08.mp4", V["v09"]),
]

durs = {}
for kind, name, arg in order:
    out = os.path.join(SEGS, name)
    if kind == "title":
        title(out, *arg)
    else:
        process(arg, out)
    durs[name] = probe_dur(out) or 0

json.dump(durs, open(os.path.join(SEGS, "seg_durations.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("durations:", json.dumps(durs, ensure_ascii=False), flush=True)

# ---- concat ----
lst = os.path.join(SEGS, "list.txt")
with open(lst, "w", encoding="utf-8") as f:
    for _, name, _ in order:
        f.write(f"file '{name}'\n")

main_out = os.path.join(OUT, "成片-演示视频-反向传播可视化实验室.mp4")
r = subprocess.run([FF, "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", main_out],
                   capture_output=True, text=True)
print("CONCAT rc=", r.returncode, flush=True)
if r.returncode != 0:
    print(r.stderr[-1200:], flush=True)
else:
    d = probe_dur(main_out)
    print(f"MAIN OUT dur={d}", flush=True)

print("DONE_BUILD")
