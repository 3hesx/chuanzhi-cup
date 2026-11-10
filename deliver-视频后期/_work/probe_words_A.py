# -*- coding: utf-8 -*-
"""补录A 逐词时间戳，精确定位口播边界与静音段"""
import os, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "faster-whisper-small")
WAV = "{{TEMP}}/wordsA.wav"

from faster_whisper import WhisperModel

m = WhisperModel(MODEL, device="cpu", compute_type="int8")

w = wave.open(WAV, "rb")
sr = w.getframerate()
raw = w.readframes(w.getnframes())
w.close()
a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

segs, info_tmp = m.transcribe(a, language="zh", beam_size=10, vad_filter=False, word_timestamps=True)
segs = list(segs)

for s in segs:
    print("[SEG %6.2f - %6.2f] %s" % (s.start, s.end, s.text.strip()))
    for wd in (s.words or []):
        print("    %6.2f - %6.2f  %s" % (wd.start, wd.end, wd.word))
