# -*- coding: utf-8 -*-
"""
字幕与实测人声对账：把 98 条字幕逐行对齐到 ASR 实测分段，输出每行的时间偏差。

不改文件，只出报告。
"""
import json
import re
import unicodedata

SRT = "字幕-v3.srt"
ASR = "_work/v6/asr_final.json"


def sec(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def parse_srt(p):
    txt = open(p, encoding="utf-8-sig").read().strip()
    out = []
    for blk in re.split(r"\n\s*\n", txt):
        ls = [x for x in blk.splitlines() if x.strip()]
        if len(ls) < 3:
            continue
        a, b = ls[1].split("-->")
        out.append({"i": int(ls[0]), "s": sec(a.strip()), "e": sec(b.strip()),
                    "t": "".join(ls[2:])})
    return out


def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.lower()
    keep = []
    for ch in s:
        if ch.isdigit():
            keep.append("#")
        elif "a" <= ch <= "z":
            keep.append(ch)
        elif "\u4e00" <= ch <= "\u9fff":
            keep.append(ch)
    return "".join(keep)


from collections import Counter


def dice(a, b):
    ca, cb = Counter(a), Counter(b)
    if not ca or not cb:
        return 0.0
    inter = sum((ca & cb).values())
    return 2.0 * inter / (len(a) + len(b))


subs = parse_srt(SRT)
segs = json.load(open(ASR, encoding="utf-8"))
for k, s in enumerate(segs):
    s["n"] = norm(s["text"])
    s["ss"], s["ee"] = s["start"], s["end"]

N, M = len(subs), len(segs)
GAP = -0.30
BIAS = 0.12
S = [[0.0] * M for _ in range(N)]
for i in range(N):
    a = norm(subs[i]["t"])
    for j in range(M):
        S[i][j] = dice(a, segs[j]["n"]) - BIAS

dp = [[0.0] * (M + 1) for _ in range(N + 1)]
for i in range(1, N + 1):
    dp[i][0] = dp[i - 1][0] + GAP
for j in range(1, M + 1):
    dp[0][j] = dp[0][j - 1] + GAP
for i in range(1, N + 1):
    di, dp1, Si = dp[i], dp[i - 1], S[i - 1]
    for j in range(1, M + 1):
        best = dp1[j - 1] + Si[j - 1]
        v = dp1[j] + GAP
        if v > best:
            best = v
        v = di[j - 1] + GAP
        if v > best:
            best = v
        di[j] = best

# 回溯
i, j = N, M
pairs = []
while i > 0 and j > 0:
    if abs(dp[i][j] - (dp[i - 1][j - 1] + S[i - 1][j - 1])) < 1e-9:
        pairs.append((i - 1, j - 1))
        i, j = i - 1, j - 1
    elif abs(dp[i][j] - (dp[i - 1][j] + GAP)) < 1e-9:
        pairs.append((i - 1, None))
        i -= 1
    else:
        pairs.append((None, j - 1))
        j -= 1
while i > 0:
    pairs.append((i - 1, None))
    i -= 1
while j > 0:
    pairs.append((None, j - 1))
    j -= 1
pairs.reverse()

print("行↔段 对齐结果（只列字幕行）")
print("%4s %7s %7s | %7s %7s %6s | %5s  %s" %
      ("#", "旧起", "旧止", "人声起", "人声止", "偏差", "相似", "字幕"))
matched = {}
for a, b in pairs:
    if a is None:
        continue
    matched[a] = b

# 一组字幕行映射到同一段时按字数比例切分
from itertools import groupby
groups = {}
for a in range(N):
    groups.setdefault(matched.get(a), []).append(a)

newt = {}
for j, idxs in groups.items():
    if j is None:
        continue
    s0, s1 = segs[j]["ss"], segs[j]["ee"]
    lens = [max(1, len(norm(subs[a]["t"]))) for a in idxs]
    tot = float(sum(lens))
    cur = s0
    for a, L in zip(idxs, lens):
        d = (s1 - s0) * L / tot
        newt[a] = (cur, cur + d)
        cur += d

for a in range(N):
    nb = matched.get(a)
    if nb is None:
        print("%4d %7.2f %7.2f | %7s %7s %6s | %5s  %s" %
              (subs[a]["i"], subs[a]["s"], subs[a]["e"], "-", "-", "-", "-", subs[a]["t"]))
        continue
    ns, ne = newt[a]
    d = ns - subs[a]["s"]
    flag = "  <<< 偏差 %.2f" % d if abs(d) > 1.2 else ""
    print("%4d %7.2f %7.2f | %7.2f %7.2f %+6.2f | %5.2f  %s%s" %
          (subs[a]["i"], subs[a]["s"], subs[a]["e"], ns, ne, d,
           S[a][nb] + BIAS, subs[a]["t"][:34], flag))

# 未匹配的 ASR 段
print("\n未被任何字幕使用的 ASR 段：")
for b in range(M):
    if b not in matched.values():
        print("  %7.2f-%7.2f  %s" % (segs[b]["ss"], segs[b]["ee"], segs[b]["text"][:40]))
