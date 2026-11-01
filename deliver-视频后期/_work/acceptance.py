import subprocess, os, re, json

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
OUT = r"{{REPO}}\deliver-视频后期"
VER = os.path.join(OUT, "_work", "frames", "accept")
os.makedirs(VER, exist_ok=True)

MAIN = os.path.join(OUT, "成片-演示视频-反向传播可视化实验室.mp4")
SUB = os.path.join(OUT, "成片-演示视频-反向传播可视化实验室-字幕版.mp4")


def probe(p):
    r = subprocess.run([FF, "-hide_banner", "-i", p], capture_output=True, text=True)
    s = r.stderr
    info = {}
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", s)
    if m:
        info["dur"] = round(float(m.group(1))*3600 + float(m.group(2))*60 + float(m.group(3)), 2)
    m = re.search(r"Video:\s*(\S+).*?, (\d{3,4}x\d{3,4})", s)
    if m:
        info["vcodec"] = m.group(1); info["res"] = m.group(2)
    m = re.search(r"(\d+(?:\.\d+)?) fps", s)
    if m:
        info["fps"] = m.group(1)
    m = re.search(r"Audio:\s*(\S+).*?, (\d+) Hz, (stereo|mono)", s)
    if m:
        info["acodec"] = m.group(1); info["hz"] = m.group(2); info["ch"] = m.group(3)
    m = re.search(r"bitrate:\s*(\d+) kb/s", s)
    if m:
        info["bitrate"] = m.group(1)
    info["size_mb"] = round(os.path.getsize(p)/1024/1024, 1) if os.path.exists(p) else None
    return info


def shot(src, t, name):
    outp = os.path.join(VER, name)
    subprocess.run([FF, "-y", "-ss", str(t), "-i", src, "-frames:v", "1",
                    "-vf", "scale=960:-1", outp], capture_output=True)
    return outp


def main():
    rep = {"main": probe(MAIN), "sub": probe(SUB)}
    print(json.dumps(rep, ensure_ascii=False, indent=2), flush=True)

    # sample subtitle sync points (title card, feature demo, AI section, ending)
    pts = [(6, "s06_opening"), (95, "s95_ds"), (205, "s205_panel"),
           (335, "s335_ai_start"), (390, "s390_ai"), (432, "s432_end"), (445, "s445_thanks")]
    files = []
    for t, nm in pts:
        files.append(shot(SUB, t, nm + ".jpg"))
    print("SHOTS:", [os.path.basename(f) for f in files], flush=True)

    # AI collaboration section length: from seg05 title start to seg08 start
    durs = json.load(open(os.path.join(OUT, "_work", "segments", "seg_durations.json"), encoding="utf-8"))
    order = ["seg00.mp4", "seg01.mp4", "seg02.mp4", "seg03.mp4", "seg04.mp4",
             "seg05.mp4", "seg06.mp4", "seg07.mp4", "seg08.mp4"]
    off = {}
    t = 0.0
    for n in order:
        off[n] = t
        t += durs.get(n, 0.0)
    ai_start = off["seg05.mp4"]          # title card of AI section
    ai_content_start = off["seg06.mp4"]  # v02 report card
    ai_end = off["seg08.mp4"]            # before closing segment
    print(json.dumps({
        "ai_section_with_title": round(ai_end - ai_start, 2),
        "ai_content_only": round(ai_end - ai_content_start, 2),
        "ai_start": round(ai_start, 2), "ai_end": round(ai_end, 2)
    }, ensure_ascii=False), flush=True)

    json.dump(rep, open(os.path.join(OUT, "_work", "accept_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("DONE_ACCEPT")


if __name__ == "__main__":
    main()
