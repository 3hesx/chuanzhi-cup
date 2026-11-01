import os, json, subprocess, wave
import numpy as np

FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"
OUT = r"{{REPO}}\deliver-视频后期"
SEGS = os.path.join(OUT, "_work", "segments")
WAV = os.path.join(OUT, "_work", "wav")
os.makedirs(WAV, exist_ok=True)

durs = json.load(open(os.path.join(SEGS, "seg_durations.json"), encoding="utf-8"))

SPEAK = ["seg01.mp4", "seg02.mp4", "seg03.mp4", "seg04.mp4", "seg06.mp4", "seg07.mp4", "seg08.mp4"]
ALL = ["seg00.mp4", "seg01.mp4", "seg02.mp4", "seg03.mp4", "seg04.mp4",
       "seg05.mp4", "seg06.mp4", "seg07.mp4", "seg08.mp4"]

offsets = {}
t = 0.0
for name in ALL:
    offsets[name] = t
    t += durs.get(name, 0.0)
print("offsets:", json.dumps(offsets, ensure_ascii=False), flush=True)
print("total:", round(t, 2), flush=True)


def fmt_ts(sec):
    h = int(sec // 3600); m = int((sec % 3600) // 60); s = sec % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


def extract_wav(src, dst):
    r = subprocess.run([FF, "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000",
                        "-c:a", "pcm_s16le", dst], capture_output=True, text=True)
    return r.returncode == 0


def load_wav_pcm(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes(); ch = w.getnchannels(); sw = w.getsampwidth()
        data = w.readframes(n)
    if sw != 2:
        raise ValueError(f"unsupported sampwidth {sw}")
    a = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return a


def transcribe(path, model):
    wav = os.path.join(WAV, os.path.basename(path) + ".wav")
    if not os.path.exists(wav) or os.path.getsize(wav) < 1000:
        if not extract_wav(path, wav):
            print("WAV FAIL", path, flush=True)
            return []
    audio = load_wav_pcm(wav)
    segs, info = model.transcribe(
        audio, language="zh", beam_size=5,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 350, "speech_pad_ms": 120},
        condition_on_previous_text=False,
        no_speech_threshold=0.75,
        initial_prompt="以下是普通话的讲解，内容关于神经网络、反向传播、梯度下降、学习率、激活函数、测试。")
    out = []
    for s in segs:
        txt = s.text.strip()
        if txt:
            out.append((s.start, s.end, txt))
    return out


def main():
    from faster_whisper import WhisperModel
    base_dir = os.path.join(SEGS, "..", "models")
    local = None
    for cand in ["faster-whisper-small", "faster-whisper-base"]:
        p = os.path.abspath(os.path.join(base_dir, cand))
        mb = os.path.join(p, "model.bin")
        if os.path.exists(mb) and os.path.getsize(mb) > 100 * 1024 * 1024:
            local = p
            break
    print("using model:", local, flush=True)
    model = WhisperModel(local, device="cpu", compute_type="int8")
    print("model loaded", flush=True)

    all_cues = []
    for name in SPEAK:
        path = os.path.join(SEGS, name)
        cues = transcribe(path, model)
        off = offsets[name]
        for st, en, txt in cues:
            all_cues.append((st + off, en + off, txt))
        print(f"{name}: {len(cues)} cues (offset {off:.1f}s)", flush=True)

    all_cues.sort(key=lambda x: x[0])
    srt_path = os.path.join(OUT, "字幕-原始.srt")
    with open(srt_path, "w", encoding="utf-8-sig") as f:
        for i, (st, en, txt) in enumerate(all_cues, 1):
            f.write(f"{i}\n{fmt_ts(st)} --> {fmt_ts(en)}\n{txt}\n\n")
    print(f"WROTE {srt_path} with {len(all_cues)} cues", flush=True)
    print("DONE_SRT")


if __name__ == "__main__":
    main()
