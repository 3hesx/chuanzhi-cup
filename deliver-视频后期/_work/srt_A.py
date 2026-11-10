# -*- coding: utf-8 -*-
"""转写补录A 成片，生成 SRT"""
import os, wave, subprocess
import numpy as np
from faster_whisper import WhisperModel
HERE=os.path.dirname(os.path.abspath(__file__))
FF="{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
MODEL=os.path.join(HERE,"models","faster-whisper-small")
TMP="{{TEMP}}"

def wav(p, name):
    w=os.path.join(TMP,name)
    subprocess.run([FF,"-y","-v","error","-i",p,"-map","0:a","-ac","1","-ar","16000",
                    "-c:a","pcm_s16le","-f","wav",w],check=True)
    f=wave.open(w,"rb"); sr=f.getframerate()
    a=np.frombuffer(f.readframes(f.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
    f.close(); return a,sr

def ts(t):
    h=int(t//3600); m=int((t%3600)//60); s=t%60
    return "%02d:%02d:%06.3f"%(h,m,s)

m=WhisperModel(MODEL,device="cpu",compute_type="int8")
for tag, f in [("A","../补录A-成片-17.9s.mp4"),("B","../补录B-成片-39.5s.mp4")]:
    a,sr=wav(f,"srt_%s.wav"%tag)
    segs,info=m.transcribe(a,language="zh",beam_size=10,vad_filter=True,
                           word_timestamps=True)
    print("=== %s ==="%tag)
    for s in segs:
        print("  [%6.2f-%6.2f] %s"%(s.start,s.end,s.text.strip()))
        for w in s.words:
            pass
