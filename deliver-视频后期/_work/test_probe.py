import numpy as np, wave, os
from faster_whisper import WhisperModel

WAV = r"{{REPO}}\deliver-视频后期\_work\wav\seg04.mp4.wav"
MODEL = r"{{REPO}}\deliver-视频后期\_work\models\faster-whisper-small"


def load(p):
    with wave.open(p, "rb") as w:
        n = w.getnframes(); ch = w.getnchannels(); sw = w.getsampwidth(); fr = w.getframerate()
        d = w.readframes(n)
    a = np.frombuffer(d, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return a, fr


a, fr = load(WAV)
print("total_sec", round(len(a)/fr, 1), "sr", fr, "mean_abs", round(float(np.abs(a).mean()), 5), flush=True)
seg = a[:fr*40]
model = WhisperModel(MODEL, device="cpu", compute_type="int8")
print("model loaded", flush=True)

for ns in [0.6, 0.9]:
    segs, info = model.transcribe(seg, language="zh", beam_size=5, vad_filter=False,
                                  no_speech_threshold=ns, condition_on_previous_text=False)
    print(f"===== no_speech_threshold={ns} =====", flush=True)
    got = False
    for s in segs:
        t = s.text.strip()
        if t:
            got = True
            print(f"  {s.start:.1f}-{s.end:.1f} (nsp={getattr(s,'no_speech_prob',None)}) {t}", flush=True)
    if not got:
        print("  <NO OUTPUT>", flush=True)
print("DONE_PROBE")
