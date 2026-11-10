# -*- coding: utf-8 -*-
import io
import os

p = os.path.abspath("review_v2.py")
s = io.open(p, encoding="utf-8").read()

reps = [
    ('SRT = os.path.join(OUT, "字幕-v2.srt")',
     'SRT = os.path.join(OUT, "字幕-v3.srt")'),
    ('CUT_NEW = 384.66', 'CUT_NEW = 381.75'),
    ('''EXPECT = {  # 段名: (起点, 时长)
    "原片1": (0.00, 321.43),
    "压缩段": (321.43, 8.00),
    "原片2": (329.43, 55.23),
    "补录A": (A_AT, A_DUR),
    "补录B": (B_AT, B_DUR),
    "原片3": (B_AT + B_DUR, 24.17),
}''', '''EXPECT = {  # 段名: (起点, 时长) —— 片头已剪 2.90s
    "原片1": (0.00, 318.52),
    "压缩段": (318.52, 8.00),
    "原片2": (326.52, 55.23),
    "补录A": (A_AT, A_DUR),
    "补录B": (B_AT, B_DUR),
    "原片3": (B_AT + B_DUR, 24.20),
}'''),
    ('BOUND = [321.43, 329.43, A_AT, A_AT + A_DUR, B_AT + B_DUR]',
     'BOUND = [318.52, 326.52, A_AT, A_AT + A_DUR, B_AT + B_DUR]'),
    ('cj_402.55.mp4', 'cj_399.67.mp4'),
]

for a, b in reps:
    n = s.count(a)
    print("%-40s -> %d" % (a[:38].replace("\n", " "), n))
    s = s.replace(a, b)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched")
