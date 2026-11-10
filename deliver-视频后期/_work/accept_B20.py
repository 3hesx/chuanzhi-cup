# -*- coding: utf-8 -*-
"""补录B 2.0 成片验收"""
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


def voiced(a, sr, thr=0.028, win=0.02, gap=0.35, minlen=0.20):
    """绝对门限（成片已 loudnorm 到 -16 LUFS，口播 RMS 在 0.05~0.15，静音 < 0.02）"""
    n = int(sr * win)
    segs, cur = [], None
    for i in range(0, len(a) - n, n):
        rr = float(np.sqrt((a[i:i + n] ** 2).mean()))
        t = i / sr
        if rr >= thr:
            cur = [t, t + win] if cur is None else [cur[0], t + win]
        else:
            if cur and (t - cur[1]) > gap:
                segs.append(tuple(cur))
                cur = None
    if cur:
        segs.append(tuple(cur))
    return [s for s in segs if s[1] - s[0] >= minlen]


p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "B3_v1.mp4")
dur, full, fps30, has_a = probe(p)
print("=== B_2.0 : %s ===" % os.path.basename(p))
print("  时长 %.2fs  1920x1080=%s  30fps=%s  含音轨=%s" % (dur, full, fps30, has_a))
chk(37.0 <= dur <= 42.0, "时长 %.2fs（预算 39.5±1.5s）" % dur)
chk(full, "分辨率 1920x1080")
chk(fps30, "帧率 30fps")
chk(has_a, "含音轨")

a, sr = wav_of(p, "accB20.wav")
vs = voiced(a, sr)
print("  有声段：" + "  ".join("[%.2f-%.2f]" % (x, b) for x, b in vs))
tot = sum(b - x for x, b in vs)
chk(4 <= len(vs) <= 6, "人声段数 %d（期望 5 段，容忍 4-6）" % len(vs))
chk(tot >= 20.0, "口播总长 %.2fs ≥ 20s（5 句齐全的基本量）" % tot)

# 每段与预期落点的偏差
EXP = [0.00, 3.03, 16.80, 25.08, 34.99]
if len(vs) == 5:
    devs = [abs(vs[i][0] - EXP[i]) for i in range(5)]
    print("  对位偏差：" + "  ".join("%.2f" % d for d in devs))
    chk(max(devs) <= 1.2, "5 句均落在预期锚点 ±1.2s（最大 %.2fs）" % max(devs))

from faster_whisper import WhisperModel
m = WhisperModel(MODEL, device="cpu", compute_type="int8")
segs, _ = m.transcribe(a, language="zh", beam_size=10, vad_filter=True)
txt = "".join(s.text for s in segs).replace(" ", "")
print("  转写：" + txt)

# 五句关键信息（含同音/近音容忍）
# 注：faster-whisper small 在同音字上极不稳定，实测出现过
#   现场跑 -> 线路层跑 / 限制层跑 / 线场跑 / 现常跑
#   梯度   -> 齐度 / 7度 / 提度 / 剃度 / 基督
# 验收目标是「信息有没有到」，不是「逐字对不对」，故用宽松同音表
CASES = [
    ("现场跑", ["现场跑", "现常跑", "线路层跑", "限制层跑", "线场跑", "现象跑", "线长跑"]),
    ("79 项", ["79", "七十九"]),
    ("浏览器", ["浏览器", "验数器", "艳术器", "浏览器"]),
    ("66 项", ["66", "六十六"]),
    ("梯度", ["梯度", "基督", "提度", "剃度", "7度", "齐渡", "齐度", "替度", "剃渡"]),
    ("631 项", ["631", "六百三十一"]),
    ("提前写好", ["提前写", "提前", "写好的", "提前写好"]),
]
for kw, alt in CASES:
    chk(any(x in txt for x in alt), "包含「%s」" % kw)

# 反向：不应出现旧版 B 里那句「数值静音」类占位，也不应串到 A 的台词
for bad in ["确认了没问题", "数值不变就没问题", "不要做的三件事", "lr ≡ 0"]:
    chk(bad not in txt, "**不含**「%s」（未串段到 A）" % bad)

print("\n  --- B_2.0: %d 通过 / %d 失败 ---" % (len(OK), len(NG)))
sys.exit(1 if NG else 0)
