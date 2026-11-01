import subprocess, os, re, json

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
SRC = r"{{DESKTOP}}\反向视频"
FRAMES = r"{{REPO}}\deliver-视频后期\_work\frames"

files = sorted([f for f in os.listdir(SRC) if f.lower().endswith('.mp4')])
report = []

# ---- Part 1: audio analysis (silencedetect + volumedetect) ----
for idx, fn in enumerate(files, 1):
    tag = f"v{idx:02d}"
    path = os.path.join(SRC, fn)
    p = subprocess.run([FF, '-i', path, '-af',
                        'silencedetect=noise=-35dB:d=2,volumedetect',
                        '-f', 'null', '-'], capture_output=True, text=True)
    err = p.stderr
    mv = re.search(r'mean_volume:\s*([-\d.]+) dB', err)
    xv = re.search(r'max_volume:\s*([-\d.]+) dB', err)
    durs = re.findall(r'silence_duration:\s*([\d.]+)', err)
    starts = re.findall(r'silence_start:\s*([\d.]+)', err)
    ends = re.findall(r'silence_end:\s*([\d.]+)', err)
    total_sil = sum(float(x) for x in durs)
    mdur = re.search(r'Duration:\s*(\d+):(\d+):(\d+\.\d+)', err)
    dur = None
    if mdur:
        dur = float(mdur.group(1))*3600 + float(mdur.group(2))*60 + float(mdur.group(3))
    n_sil = len(durs)
    report.append({
        'tag': tag, 'file': fn[:50],
        'duration': round(dur, 1) if dur else None,
        'mean_volume': mv.group(1) if mv else None,
        'max_volume': xv.group(1) if xv else None,
        'n_silences_2s': n_sil,
        'silence_total': round(total_sil, 1),
        'silence_ratio': round(total_sil/dur, 2) if dur else None,
        'longest_silence': round(max([float(x) for x in durs]), 1) if durs else 0,
        'silence_starts_first5': [round(float(x),1) for x in starts[:5]],
    })

for r in report:
    print(json.dumps(r, ensure_ascii=False))

json.dump(report, open(os.path.join(FRAMES, '..', 'audio_report.json'), 'w',
                       encoding='utf-8'), ensure_ascii=False, indent=2)

# ---- Part 2: dense sampling for v05 (20-50s) and v03 (every 8s) ----
def dense(tag, fn, times, cols, rows, outname):
    path = os.path.join(SRC, fn)
    # build select expression for exact times
    sel = '+'.join(f'eq(n,{int(t*30)})' for t in times)
    vf = (f"select='{sel}',scale=320:-1,tile={cols}x{rows}")
    outp = os.path.join(FRAMES, outname)
    subprocess.run([FF, '-y', '-i', path, '-vf', vf, '-vsync', 'vfr',
                    '-frames:v', '1', outp], capture_output=True)
    print(f"dense {tag} -> {outname} ({len(times)} frames)", flush=True)

# v05 = files[4] (19-41-27): times 20..50 step 3
v05 = files[4]
dense('v05', v05, [20,23,26,29,32,35,38,41,44,47,50], 4, 3, 'dense_v05.jpg')
# v03 = files[2] (WB 20-07-07): every 8s
v03 = files[2]
dense('v03', v03, list(range(0, 93, 8)), 4, 3, 'dense_v03.jpg')

print("DONE_ANALYSIS")
