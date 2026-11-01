import subprocess, os, re, json

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
SRC = r"{{DESKTOP}}\反向视频"
WORK = r"{{REPO}}\deliver-视频后期\_work"
FRAMES = os.path.join(WORK, "frames")
os.makedirs(FRAMES, exist_ok=True)

def dur_to_sec(s):
    m = re.search(r'Duration:\s*(\d+):(\d+):(\d+\.\d+)', s)
    if m:
        h, mi, se = map(float, m.groups())
        return h*3600+mi*60+se
    return None

def parse_streams(s):
    info = {'video': {}, 'audio': {}}
    for line in s.splitlines():
        if 'Video:' in line:
            v = {}
            m = re.search(r'(\d{3,4}x\d{3,4})', line)
            if m: v['resolution'] = m.group(1)
            m = re.search(r'(\d+(?:\.\d+)?)\s*fps', line)
            if m: v['fps'] = float(m.group(1))
            m = re.search(r'Video:\s*(\S+)', line)
            if m: v['codec'] = m.group(1)
            info['video'] = v
        if 'Audio:' in line:
            a = {}
            m = re.search(r'Audio:\s*(\S+)', line)
            if m: a['codec'] = m.group(1)
            m = re.search(r'(\d+)\s*Hz', line)
            if m: a['hz'] = int(m.group(1))
            m = re.search(r'(stereo|mono|5\.1|2\.1|5\.0|7\.1)', line)
            if m: a['channels'] = m.group(1)
            info['audio'] = a
    return info

results = []
for idx, fn in enumerate(sorted(os.listdir(SRC)), 1):
    if not fn.lower().endswith('.mp4'):
        continue
    path = os.path.join(SRC, fn)
    sz = os.path.getsize(path)
    p = subprocess.run([FF, '-hide_banner', '-i', path], capture_output=True, text=True)
    out = p.stderr
    dur = dur_to_sec(out)
    streams = parse_streams(out)
    entry = {'file': fn, 'size_mb': round(sz/1024/1024, 1),
             'duration': round(dur, 2) if dur else None, 'streams': streams}
    results.append(entry)
    if dur:
        times = [1, max(1.0, dur/2.0), max(1.0, dur-2.0)]
        for i, t in enumerate(times):
            outp = os.path.join(FRAMES, f"v{idx:02d}_f{i}.jpg")
            subprocess.run([FF, '-y', '-ss', str(t), '-i', path, '-frames:v', '1',
                            '-vf', 'scale=640:-1', outp], capture_output=True)
    print(f"{fn}\n   dur={entry['duration']}s size={entry['size_mb']}MB res={streams['video'].get('resolution')} fps={streams['video'].get('fps')} vcodec={streams['video'].get('codec')} audio={streams['audio']}")

with open(os.path.join(WORK, 'scan_report.json'), 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print("\nDONE. frames in", FRAMES)
