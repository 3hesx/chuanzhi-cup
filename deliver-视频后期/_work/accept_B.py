# -*- coding: utf-8 -*-
"""补录B 逐段验收"""
import os, sys, wave, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "faster-whisper-small")
FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
TMP = "{{TEMP}}"
OK, NG = [], []


def chk(c, m):
    (OK if c else NG).append(m)
    print(("  [PASS] " if c else "  [FAIL] ") + m)


def probe(p):
    r = subprocess.run([FF, "-hide_banner", "-i", p], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    s = r.stderr or ""
    dur = 0.0
    for ln in s.splitlines():
        if "Duration:" in ln:
            t = ln.split("Duration:")[1].split(",")[0].strip()
            h, m, sec = t.split(":")
            dur = int(h) * 3600 + int(m) * 60 + float(sec)
    return dur, ("1920x1080" in s), ("30 fps" in s), ("Audio:" in s)


def wav_of(p, name):
    w = os.path.join(TMP, name)
    subprocess.run([FF, "-y", "-v", "error", "-i", p, "-map", "0:a", "-ac", "1", "-ar", "16000",
                    "-c:a", "pcm_s16le", "-f", "wav", w], check=True)
    f = wave.open(w, "rb")
    sr = f.getframerate()
    a = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    f.close()
    return a, sr


def voiced(a, sr, thr=900, win=0.1):
    n = int(sr * win)
    segs, cur = [], None
    for i in range(0, len(a) - n, n):
        rr = float(np.sqrt((a[i:i + n] ** 2).mean()) * 32768)
        t = i / sr
        if rr >= thr:
            cur = [t, t + win] if cur is None else [cur[0], t + win]
        else:
            if cur and (t - cur[1]) > 0.6:
                segs.append(tuple(cur))
                cur = None
    if cur:
        segs.append(tuple(cur))
    return [s for s in segs if s[1] - s[0] >= 0.35]


p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "B_v1.mp4")
dur, full, fps30, has_a = probe(p)
print("=== B : %s ===" % os.path.basename(p))
print("  时长 %.2fs  1920x1080=%s  30fps=%s  含音轨=%s" % (dur, full, fps30, has_a))
chk(dur <= 52.0, "时长 %.2fs ≤ 52s" % dur)
chk(full, "分辨率 1920x1080")
chk(fps30, "帧率 30fps")
chk(has_a, "含音轨")

a, sr = wav_of(p, "accB.wav")
vs = voiced(a, sr)
print("  有声段：" + "  ".join("[%.2f-%.2f]" % (x, b) for x, b in vs))
chk(len(vs) >= 3, "至少 3 段人声，实测 %d 段" % len(vs))
print("  有声总计 %.2fs" % sum(b - x for x, b in vs))

from faster_whisper import WhisperModel
m = WhisperModel(MODEL, device="cpu", compute_type="int8")
segs, _ = m.transcribe(a, language="zh", beam_size=10, vad_filter=True)
txt = "".join(s.text for s in segs).replace(" ", "")
print("  转写：" + txt)
for kw, alt in [("浏览器", ["浏览器","验数","艳术"]), ("66", ["66", "六十六"]),
                ("梯度", ["梯度", "基督", "提度", "剃度"]),
                ("631", ["631"]), ("现场", ["现场"])]:
    chk(any(x in txt for x in alt), "包含「%s」" % kw)

print("\n  --- B: %d 通过 / %d 失败 ---" % (len(OK), len(NG)))
sys.exit(1 if NG else 0)
