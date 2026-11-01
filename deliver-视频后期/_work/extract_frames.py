import subprocess, os, re, json

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
SRC = r"{{DESKTOP}}\反向视频"
FRAMES = r"{{REPO}}\deliver-视频后期\_work\frames"
os.makedirs(FRAMES, exist_ok=True)

files = sorted([f for f in os.listdir(SRC) if f.lower().endswith('.mp4')])
mapping = {}
for idx, fn in enumerate(files, 1):
    path = os.path.join(SRC, fn)
    p = subprocess.run([FF, '-hide_banner', '-i', path], capture_output=True, text=True)
    m = re.search(r'Duration:\s*(\d+):(\d+):(\d+\.\d+)', p.stderr)
    dur = None
    if m:
        dur = float(m.group(1))*3600 + float(m.group(2))*60 + float(m.group(3))
    if dur is None:
        dur = 10.0
    times = [1.0, dur/2.0, max(1.0, dur-2.0)]
    mapping[f"v{idx:02d}"] = {'file': fn, 'duration': round(dur, 2)}
    for i, t in enumerate(times):
        outp = os.path.join(FRAMES, f"v{idx:02d}_f{i}.jpg")
        subprocess.run([FF, '-y', '-ss', str(t), '-i', path, '-frames:v', '1',
                        '-vf', 'scale=640:-1', outp], capture_output=True)
    print(f"v{idx:02d} dur={dur:.1f}s -> {fn}", flush=True)

json.dump(mapping, open(os.path.join(FRAMES, 'mapping.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print("DONE_FRAMES")
