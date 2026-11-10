# -*- coding: utf-8 -*-
"""
字幕 v3 -> v4：把 4 处「字幕跑到无人声区 / 与口播错位」的条目按实测人声重排。

依据：_work/v6/final16k.wav 上 faster-whisper base 的逐词时间戳
      （_work/v6/asr_final.json），以及人工复核的 VAD 空档。

改动范围（4 组共 17 条）：
  A  #10-#18  原片 38.5s-82.1s 是一段 44 秒无口播的纯操作演示，
               字幕却从 51.11s 就开始跑，且其后逐条比人声早 31s→2s 递减。
               这是本次用户反馈的现象，按实测人声整体重排。
  B  #25-#27  比人声早 5.7s（空镜期就把字幕放出来了）。
  C  #45-#48  比人声早 5.7s→0.5s。
  D  #81-#82 / #86-#88  补录 B 段内字幕比人声晚 3.0s / 早 1.3s 交错。

其余 81 条与实测人声偏差均在 ±1.5s 内（多为 ASR 分段边界差），保持原样。
"""
import re

SRC = "字幕-v3.srt"
DST = "字幕-v4.srt"


def sec(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def ts(x):
    if x < 0:
        x = 0.0
    ms = int(round(x * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


lines = []          # [(idx, start, end, [text...])]
blk = []
for ln in open(SRC, encoding="utf-8-sig").read().splitlines():
    if ln.strip() == "":
        if blk:
            lines.append(blk)
            blk = []
    else:
        blk.append(ln.rstrip())
if blk:
    lines.append(blk)

items = []
for b in lines:
    a, c = b[1].split("-->")
    items.append({"i": int(b[0]), "s": sec(a.strip()), "e": sec(c.strip()),
                  "t": b[2:]})

# ---- 目标时间（实测人声，秒）----
NEW = {
    # A：44s 无口播空档之后，按逐词时间重排
    10: (82.05, 84.45),   # 三步就能用：选数据、点播放、
    11: (84.63, 85.45),   # 拖学习率。
    12: (86.11, 89.85),   # 中间这一块是网络结构和每个连线的权重，
    13: (90.45, 93.60),   # 右上角这一块是损失曲线，
    14: (93.93, 98.32),   # 这一块是模型画出来的决策边界。
    15: (98.39, 101.33),  # 把学习率从 0.5 拖到最大 3，
    16: (101.39, 105.15), # 你会看到学习曲线明显掉得更快，
    17: (105.21, 106.68), # 但这里我要说句实话——
    18: (106.73, 109.05), # 在这个默认配置上，
    # B
    25: (136.80, 138.95), # 这是整个项目最核心的一块。
    26: (139.00, 140.05), # 点一根线，
    27: (140.10, 146.10), # 面板就会把这条链的账算给你看：
    # C
    45: (257.10, 259.14), # 教学模式是给课堂用的：
    46: (259.18, 262.44), # 五幕从“为什么要训练”讲到“误差怎么往回传”，
    47: (262.48, 266.46), # 每一步都用当前真实的数字，不写死文案。
    48: (266.50, 270.18), # 六张实验卡是可以自己动手的对照实验，
    49: (270.22, 272.90), # 比如这张“学习率过大”——（第一次试说，之后有停顿重说）
    50: (276.00, 279.97), # 它会真的用 η=20 跑 200 步，
    # E：句式切换处字幕比人声早 2.1s（中间有 1.4s 停顿）
    42: (198.20, 201.35), # 测试里还保留了反向对照：
    # D
    81: (387.34, 390.32), # 我不放心，追问：有副作用吗？
    82: (393.45, 397.10), # 它说对了：学习率为零也会把参数写回一遍。（实测 390.4s 处只是拖音，393.5s 才起句）
    86: (408.30, 411.22), # 真实浏览器验收 66 项，也全过——
    87: (411.30, 415.05), # 这是真开了一个 Edge 窗口在验证，不是模拟。
    88: (416.62, 420.45), # 再加梯度校验 631 项，失败 0 项，
}

print("改动 %d 条\n" % len(NEW))
print("%4s %9s %9s | %9s %9s | %7s  %s" % ("#", "旧起", "旧止", "新起", "新止", "位移", "字幕"))
for it in items:
    n = NEW.get(it["i"])
    if not n:
        continue
    d = n[0] - it["s"]
    print("%4d %8.2f %8.2f | %8.2f %8.2f | %+7.2f  %s"
          % (it["i"], it["s"], it["e"], n[0], n[1], d, "".join(it["t"])[:36]))

# ---- 安全校验 ----
for it in items:
    if it["i"] in NEW:
        it["s"], it["e"] = NEW[it["i"]]
bad = []
for k, it in enumerate(items):
    if it["e"] <= it["s"]:
        bad.append("#%d 时长 <= 0" % it["i"])
    if k and it["s"] < items[k - 1]["e"] - 0.005:
        bad.append("#%d 与 #%d 重叠 %.3f" % (it["i"], items[k - 1]["i"],
                                          items[k - 1]["e"] - it["s"]))
for it in items:
    if it["e"] - it["s"] > 10.0:
        bad.append("#%d 时长 %.2fs > 10s" % (it["i"], it["e"] - it["s"]))
durs = [it["e"] - it["s"] for it in items]
print("\n条数 %d  总时长 %.2fs（末条 %.2f）  最长 %.2fs  最短 %.2fs"
      % (len(items), sum(durs), items[-1]["e"], max(durs), min(durs)))
if bad:
    print("!! 校验失败：")
    for x in bad:
        print("   " + x)
    raise SystemExit(1)
print("校验通过：单调、无重叠、单条 ≤10s")

with open(DST, "w", encoding="utf-8", newline="\r\n") as f:
    for it in items:
        f.write("%d\n%s --> %s\n" % (it["i"], ts(it["s"]), ts(it["e"])))
        for t in it["t"]:
            f.write(t + "\n")
        f.write("\n")
print("已写出 ->", DST)
