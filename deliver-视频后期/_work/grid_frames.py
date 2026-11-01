import subprocess, os, math

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
SRC = r"{{DESKTOP}}\反向视频"
FRAMES = r"{{REPO}}\deliver-视频后期\_work\frames"

# vNN -> (interval_sec, cols, rows)
PLAN = {
    'v01': (6, 4, 2),
    'v02': (1, 3, 3),
    'v03': (10, 3, 3),
    'v04': (8, 3, 3),
    'v05': (10, 3, 3),
    'v06': (11, 3, 3),
    'v07': (4, 3, 3),
    'v08': (40, 5, 2),
    'v09': (3, 4, 2),
}

files = sorted([f for f in os.listdir(SRC) if f.lower().endswith('.mp4')])
for idx, fn in enumerate(files, 1):
    tag = f"v{idx:02d}"
    interval, cols, rows = PLAN[tag]
    path = os.path.join(SRC, fn)
    outp = os.path.join(FRAMES, f"grid_{tag}.jpg")
    vf = f"fps=1/{interval},scale=320:-1,tile={cols}x{rows}"
    subprocess.run([FF, '-y', '-i', path, '-vf', vf, '-frames:v', '1', outp],
                   capture_output=True)
    print(f"{tag} grid ok ({fn[:40]}...)", flush=True)

print("DONE_GRIDS")
