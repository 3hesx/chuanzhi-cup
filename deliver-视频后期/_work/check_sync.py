# -*- coding: utf-8 -*-
"""用 Silero VAD 独立测出「有人声」区间，逐条量化字幕落在人声外的比例。"""
import re
import wave
import numpy as np

SR = 16000
w = wave.open("_work/v6/final16k.wav")
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

from faster_whisper.vad import VadOptions, get_speech_timestamps

opts = VadOptions(threshold=0.45, min_speech_duration_ms=180,
                  min_silence_duration_ms=200, speech_pad_ms=80)
sp = get_speech_timestamps(a, opts, sampling_rate=SR)
iv = [(t["start"] / SR, t["end"] / SR) for t in sp]
# 合并相邻
merged = []
for s, e in iv:
    if merged and s - merged[-1][1] < 0.35:
        merged[-1] = (merged[-1][0], max(merged[-1][1], e))
    else:
        merged.append((s, e))
print("VAD 人声段 %d 个，合计 %.1fs / %.1fs"
      % (len(merged), sum(e - s for s, e in merged), len(a) / SR))

gaps = []
prev = 0.0
for s, e in merged:
    if s - prev > 1.0:
        gaps.append((prev, s))
    prev = e
if len(a) / SR - prev > 1.0:
    gaps.append((prev, len(a) / SR))
print("\n超过 1s 的无口播空档：")
for s, e in gaps:
    print("  %7.2f - %7.2f  (%.2fs)" % (s, e, e - s))


def sec(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def load(p):
    out = []
    for blk in re.split(r"\n\s*\n", open(p, encoding="utf-8-sig").read().strip()):
        ls = [x for x in blk.splitlines() if x.strip()]
        if len(ls) < 3:
            continue
        x, y = ls[1].split("-->")
        out.append((int(ls[0]), sec(x), sec(y), "".join(ls[2:])))
    return out


def outside_frac(s, e):
    """字幕区间里落在「非人声」上的比例"""
    if e <= s:
        return 0.0
    cov = 0.0
    for ms, me in merged:
        lo, hi = max(s, ms), min(e, me)
        if hi > lo:
            cov += hi - lo
    return 1.0 - cov / (e - s)


for p in ("字幕-v3.srt", "字幕-v4.srt"):
    subs = load(p)
    bad = [(i, s, e, outside_frac(s, e), t) for i, s, e, t in subs]
    over = [b for b in bad if b[3] > 0.60]
    hi = [(i, s, e, f, t) for i, s, e, f, t in bad if f > 0.35]
    avg = sum(b[3] for b in bad) / len(bad)
    print("\n===== %s =====" % p)
    print("  条数 %d  平均「落在无人声区」比例 %.1f%%  超 60%% 的 %d 条  超 35%% 的 %d 条"
          % (len(subs), avg * 100, len(over), len(hi)))
    for i, s, e, f, t in hi:
        print("   #%3d %7.2f-%7.2f 无人口%3.0f%%  %s" % (i, s, e, f * 100, t[:30]))
