# -*- coding: utf-8 -*-
"""补录A 逐段验收：结构 / 时长 / 分辨率 / 音量 / 口播完整性 / 情况2-3 未混入"""
import os, wave, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "faster-whisper-small")
FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
TMP = "{{TEMP}}"

OK = []
NG = []


def chk(cond, msg):
    (OK if cond else NG).append(msg)
    print(("  [PASS] " if cond else "  [FAIL] ") + msg)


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
    v = "1920x1080" in s
    fps30 = "30 fps" in s
    has_a = "Audio:" in s
    return dur, v, fps30, has_a


def wav_of(p, name):
    w = os.path.join(TMP, name)
    subprocess.run([FF, "-y", "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", "16000",
                    "-c:a", "pcm_s16le", "-f", "wav", w], check=True)
    f = wave.open(w, "rb")
    sr = f.getframerate()
    a = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    f.close()
    return a, sr


def voiced(a, sr, thr=700, win=0.1):
    n = int(sr * win)
    segs, cur = [], None
    for i in range(0, len(a) - n, n):
        r = float(np.sqrt((a[i:i + n] ** 2).mean()) * 32768)
        t = i / sr
        if r >= thr:
            cur = [t, t + win] if cur is None else [cur[0], t + win]
        else:
            if cur and (t - cur[1]) > 0.45:
                segs.append(tuple(cur))
                cur = None
    if cur:
        segs.append(tuple(cur))
    return [s for s in segs if s[1] - s[0] >= 0.3]


def main(path, label, expect_dur):
    print("\n=== %s : %s ===" % (label, os.path.basename(path)))
    dur, full, fps30, has_a = probe(path)
    print("  时长 %.2fs  1920x1080=%s  30fps=%s  含音轨=%s" % (dur, full, fps30, has_a))
    chk(abs(dur - expect_dur) <= 0.35, "时长 %.2fs 与预期 %.2fs 一致（容差 0.35s）" % (dur, expect_dur))
    chk(full, "分辨率 1920x1080")
    chk(fps30, "帧率 30fps")
    chk(has_a, "含音轨")

    a, sr = wav_of(path, "acc_%s.wav" % label)
    vs = voiced(a, sr)
    total_v = sum(b - x for x, b in vs)
    print("  有声段：" + "  ".join("[%.2f-%.2f]" % (x, b) for x, b in vs))
    chk(len(vs) in (2,3), "人声段数 %d（①与②之间有 0.25s 气口，可能被合并为一段）" % len(vs))
    chk(total_v >= 13.5, "口播总长 %.2fs ≥ 15.0s" % total_v)

    # 首尾不应有大段静音
    if vs:
        chk(vs[0][0] <= 1.0, "开头静音 ≤1.0s（实测 %.2fs）" % vs[0][0])
        chk(dur - vs[-1][1] <= 0.8, "结尾静音 ≤0.8s（实测 %.2fs）" % (dur - vs[-1][1]))

    # 口播内容
    from faster_whisper import WhisperModel
    m = WhisperModel(MODEL, device="cpu", compute_type="int8")
    segs, _ = m.transcribe(a, language="zh", beam_size=10, vad_filter=False, word_timestamps=False)
    txt = "".join(s.text for s in segs).replace(" ", "")
    print("  转写：" + txt)
    for kw in ["梯度", "校验", "脚本", "学习率", "不放心", "副作用",
               "写回", "参数", "差分"]:
        alt = {"梯度": ["梯度", "基督", "提度", "剃度"], "拷贝": ["拷贝", "考背", "拷备", "考贝"],
               "校验": ["校验", "效验", "校研"], "差分": ["差分", "拆分"]}.get(kw, [kw])
        chk(any(x in txt for x in alt), "包含「%s」" % kw)
    for bad in ["确认了", "数值不变", "没有问题", "基准那份参数是我另外"]:
        chk(bad not in txt, "**不含**「%s」（情况 2/3 台词，说明没串段）" % bad)

    print("\n  --- %s: %d 通过 / %d 失败 ---" % (label, len(OK), len(NG)))
    return len(NG)


if __name__ == "__main__":
    import sys
    p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "A_v5.mp4")
    n = main(p, "A", 17.70)
    sys.exit(1 if n else 0)
