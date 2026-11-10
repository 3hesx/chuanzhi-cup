# -*- coding: utf-8 -*-
"""
构建第二版全片字幕 SRT

时间映射（实测，见 build_v2full.py）：
  原片   0.00- 321.40 -> 不变
  原片 321.40-368.92 -> 压成 321.43-329.43（保留 8s，静止报告页 + 微浮动）
  原片 368.92-424.15 -> 平移 -39.52
  补录 A 17.92s      -> 384.66-402.58
  补录 B 31.57s      -> 402.58-434.15   （源 39.50s 已压短，见 rebuild_B.py）
  原片 424.15-448.35 -> 平移 +10.00     （434.15 - 424.15）

B 段内部二次映射（源时间 -> 压短后时间）：
  源   0.00- 5.80 -> 不变
  源   5.80-16.75 -> 3.65x 加速（10.95s -> 3.00s）
  源  16.75-39.50 -> 平移 -7.95

字幕叙事对齐（重要）：
  原 #76-78 (412.55-420.52) = 「受时长限制，视频里我现场跑其中两套：
                                回归测试 79 项和真实浏览器验收 66 项。」
  这三句是 A+B 的引入语，保留不动，正好说完就切到 A、B 画面。

台词以 补录A-B-录制台本.md 为准（whisper small 同音字错误太多，只用它取时间戳）。
"""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_SRT = os.path.join(HERE, "..", "字幕.srt")
OUT_SRT = os.path.join(HERE, "..", "字幕-v2.srt")

FREEZE_A, FREEZE_B = 321.40, 368.92
KEEP = 8.00
SHIFT_MID = -(FREEZE_B - FREEZE_A - KEEP)          # -39.52
A_START = 384.66
A_DUR = 17.92
B_START = A_START + A_DUR                          # 402.58
B_NEW = 31.57
CUT = 424.15
SHIFT_TAIL = (B_START + B_NEW) - CUT               # 434.15 - 424.15 = +10.00

# B 段内部压缩参数
BZ0, BZ1, BSP = 5.80, 16.75, 3.65
B_SHIFT = (BZ1 - BZ0) - (BZ1 - BZ0) / BSP          # 7.95


def bmap(t):
    """补录B 源时间 -> 压短后时间"""
    if t <= BZ0:
        return t
    if t <= BZ1:
        return BZ0 + (t - BZ0) / BSP
    return t - B_SHIFT


def sec(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def ts(t):
    if t < 0:
        t = 0.0
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t - h * 3600 - m * 60
    ms = int(round((s - int(s)) * 1000))
    if ms >= 1000:
        ms = 999
    return "%02d:%02d:%02d,%03d" % (h, m, int(s), ms)


def parse(path):
    raw = open(path, encoding="utf-8-sig").read()
    out = []
    for b in re.split(r"\n\s*\n", raw.strip()):
        ls = [x for x in b.strip().splitlines() if x.strip()]
        if len(ls) < 3:
            continue
        a, bb = ls[1].split("-->")
        out.append([sec(a), sec(bb), " ".join(ls[2:])])
    return out


def remap(t):
    if t <= FREEZE_A:
        return t
    if t <= FREEZE_B:
        return FREEZE_A + (t - FREEZE_A) * (KEEP / (FREEZE_B - FREEZE_A))
    if t <= CUT:
        return t + SHIFT_MID
    return t + SHIFT_TAIL


orig = parse(SRC_SRT)
print("原字幕 %d 条" % len(orig))

items = [[remap(a), remap(b), txt] for a, b, txt in orig]

# ---- A 字幕（台词取台本，时间取转写实测）----
A_SUB = [
    (0.00, 4.06, "这个梯度校验脚本是 AI 写的，"),
    (4.06, 5.54, "它让学习率等于零。"),
    (5.54, 8.74, "我不放心，追问：有副作用吗？"),
    (11.56, 15.68, "它说对了：学习率为零也会把参数写回一遍。"),
    (15.68, 17.86, "所以差分得基于自己拷贝的那份。"),
]
for a, b, t in A_SUB:
    items.append([A_START + a, A_START + b, t])

# ---- B 字幕（同法）----
B_SUB = [
    (0.00, 2.30, "那就现场跑，不念报告。"),
    (2.96, 5.58, "回归测试 79 项，全过。"),
    (16.78, 22.88, "真实浏览器验收 66 项，也全过——"),
    (22.88, 25.14, "这是真开了一个 Edge 窗口在验证，不是模拟。"),
    (25.14, 28.88, "再加梯度校验 631 项，失败 0 项，"),
    (28.88, 33.16, "最大误差三点七八乘以十的负十一次方。"),
    (34.99, 37.09, "这些数字不是我提前写好的，"),
    (37.09, 39.00, "就是刚才这几秒跑出来的。"),
]
for a, b, t in B_SUB:
    items.append([B_START + bmap(a), B_START + bmap(b), t])

items.sort(key=lambda x: x[0])

# 重叠修正：下一条起点若早于上一条终点，压到上一条终点
for i in range(len(items) - 1):
    if items[i][1] > items[i + 1][0]:
        items[i][1] = max(items[i][0] + 0.6, items[i + 1][0] - 0.03)

with open(OUT_SRT, "w", encoding="utf-8") as f:
    for i, (a, b, t) in enumerate(items, 1):
        f.write("%d\n%s --> %s\n%s\n\n" % (i, ts(a), ts(b), t))

print("输出 %d 条 -> %s" % (len(items), OUT_SRT))
print("末条 %.2f（成片 458.32）" % items[-1][1])
print("\nB 段台词落点检查（源 -> 成片）：")
for a, b, t in B_SUB:
    print("  源%6.2f -> 成片%8.2f  %s" % (a, B_START + bmap(a), t))
