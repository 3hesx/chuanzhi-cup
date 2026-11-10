# -*- coding: utf-8 -*-
"""
方案文档对账器（只读，可反复跑）

目的：02-补录方案与剪辑修订计划.md 里所有「派生型数字」都从这里重算一遍。
      派生型数字 = 时长、累计、上限、项数、代码行号、文件映射、台词秒数。
      改完文档跑一次，全绿才算数。

用法：
    python verify_plan.py           # 全量对账
    python verify_plan.py --calc    # 只算时长预算（快）

设计原则：
    1. 事实源必须来自磁盘（ffmpeg 读时长、读文件行、读 srt），不读文档正文；
    2. 存在性/唯一性一律 assert，失败就报 FAIL，绝不静默跳过；
    3. 文档里的结论值在这里写死成「期望值」，两边对不上就暴露。
"""
import os
import re
import sys
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
VID = os.path.dirname(HERE)              # deliver-视频后期
CUP = os.path.dirname(VID)               # chuanzhi-cup
LAB = os.path.join(CUP, "backprop-lab")
SRC = r"{{DESKTOP}}\反向视频"
FF = r"{{TOOLS}}\binaries\node\workspace\node_modules\ffmpeg-static\ffmpeg.exe"

RESULTS = []


def chk(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    return ok


def near(a, b, tol=0.02):
    return abs(a - b) <= tol


# ---------------------------------------------------------------- 事实读取

def media_duration(path):
    """用 ffmpeg -i 读时长（无 ffprobe，只有一个 ffmpeg.exe）"""
    p = subprocess.run([FF, "-i", path], capture_output=True, text=True,
                       errors="ignore", encoding="utf-8")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr)
    if not m:
        raise RuntimeError("读不到时长: " + path)
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def media_size(path):
    p = subprocess.run([FF, "-i", path], capture_output=True, text=True,
                       errors="ignore", encoding="utf-8")
    m = re.search(r"(\d{3,4})x(\d{3,4})", p.stderr)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def read_srt(path):
    raw = open(path, encoding="utf-8-sig").read().replace("\r\n", "\n")
    blocks = [b for b in raw.split("\n\n") if b.strip()]
    out = []
    for b in blocks:
        lines = [x for x in b.split("\n") if x.strip()]
        if len(lines) < 3:
            continue
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*"
                      r"(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        st = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        en = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        out.append((lines[0].strip(), st, en, "".join(lines[2:]).strip()))
    return out


def line_at(path, n):
    with open(path, encoding="utf-8", errors="ignore") as f:
        for i, ln in enumerate(f, 1):
            if i == n:
                return ln.rstrip("\n")
    return ""


# ---------------------------------------------------------------- 预算模型

OLD = 448.35        # 第一版成片
CUT1_RAW = 36.6     # 镜头4 前段无旁白操作时长
CUT2 = 10.97        # 压缩② 删除段（由字幕 21–24 条实测，不再手填 11.0）
SILENT3 = 6.00      # 字幕 24 末(127.97) 到 25 首(133.97) 的静默段，补救②的加速对象
LIMIT = 480.0       # 8:00 硬上限


def total(a, b, mult):
    """总时长 = 旧片 + A + B - 压缩① - 压缩②"""
    save1 = CUT1_RAW - CUT1_RAW / mult
    return OLD + a + b - save1 - CUT2


def calc():
    rows = [
        ("基准 22/45/4x", 22, 45, 4, 476.93),
        ("完整版 30/45/4x", 30, 45, 4, 484.93),
        ("30/48/5x", 30, 48, 5, 486.10),
    ]
    print("── 时长预算重算 ──")
    for name, a, b, m, exp in rows:
        t = total(a, b, m)
        chk("预算·" + name, near(t, exp), "重算 %.2f / 文档 %.2f" % (t, exp))
        print("  %-18s A=%-2d B=%-2d %dx → %8.2f  (余量 %+6.2f)  文档 %6.2f  %s"
              % (name, a, b, m, t, LIMIT - t, exp, "OK" if near(t, exp) else "MISMATCH"))

    # A+B 上限：解 480 = OLD + (A+B) - save1 - CUT2
    cap4 = LIMIT - (OLD - (CUT1_RAW - CUT1_RAW / 4) - CUT2)
    cap5 = LIMIT - (OLD - (CUT1_RAW - CUT1_RAW / 5) - CUT2)
    chk("上限·A+B@4x", near(cap4, 70.07), "%.2f" % cap4)
    chk("上限·A+B@5x", near(cap5, 71.90, 0.02), "%.2f" % cap5)
    print("  A+B 上限: 4x = %.2f s, 5x = %.2f s" % (cap4, cap5))

    # B 上限（A=22、4x）
    capB = LIMIT - (OLD + 22 - (CUT1_RAW - CUT1_RAW / 4) - CUT2)
    chk("上限·B@A=22,4x", near(capB, 48.07), "%.2f" % capB)
    print("  B 上限（A=22/4x）= %.2f s" % capB)

    # 补救三处后 B 最长可容
    slack = LIMIT - total(22, 45, 4)
    # 补救②: 镜头3 开头 6.00s 静默操作 2x 加速; 补救③: 4x -> 4.5x
    extra = (SILENT3 - SILENT3 / 2) + (CUT1_RAW - CUT1_RAW / 4.5) - (CUT1_RAW - CUT1_RAW / 4)
    chk("上限·B 极值", near(45 + slack + extra, 52.09, 0.02),
        "%.2f" % (45 + slack + extra))
    print("  补救②③后 B 最长 = %.2f s（余量 %.2f + 补救 %.2f）"
          % (45 + slack + extra, slack, extra))
    print()


# ---------------------------------------------------------------- 台词字数

def cn_len(s):
    """计有效字数：去标点空格，中文每字算 1，连续的 ASCII 词算 1 个单位"""
    s = re.sub(r"[，。：；、（）「」·—－\s?？]", "", s)
    return len(s)


def speech_seconds(text, lo=3.8, hi=5.2):
    n = cn_len(text)
    return n / hi, n / lo, n


def check_lines():
    print("── 台词字数 vs 标注秒数（精简版）──")
    lines = [
        ("①", "这个梯度校验脚本是 AI 写的，它让学习率等于零。", 6),
        ("②", "我不放心，追问：有副作用吗？", 4),
        ("④", "它说对了：学习率为零也会把参数写回一遍。所以差分得基于自己拷贝的那份。", 7),
    ]
    tot_fast = tot_slow = 0.0
    for tag, txt, plan in lines:
        f, sl, n = speech_seconds(txt)
        tot_fast += f
        tot_slow += sl
        okline = f <= plan + 2.0          # 允许 +2s 停顿冗余
        chk("台词·%s 可念完" % tag, okline, "%d字 需%.1f–%.1f s / 标 %d s" % (n, f, sl, plan))
        print("  %s %2d字 → %.1f–%.1f s   标注 %d s   %s"
              % (tag, n, f, sl, plan, "OK" if okline else "偏紧"))
    # 加上 ③ 的 5s 静默
    lo, hi = tot_fast + 5, tot_slow + 5
    print("  合计（含③静默5s）: %.1f–%.1f s   预算 A = 22 s   %s"
          % (lo, hi, "OK" if hi <= 24 else "压不住"))
    chk("台词·A 总长在预算内", hi <= 24.0, "%.1f–%.1f s" % (lo, hi))
    print()


# ---------------------------------------------------------------- 主流程

def main():
    only_calc = "--calc" in sys.argv

    calc()
    if only_calc:
        return report()

    # 1 成片
    film = os.path.join(VID, "成片-演示视频-反向传播可视化实验室.mp4")
    d = media_duration(film)
    w, h = media_size(film)
    chk("事实·成片时长 448.35", near(d, 448.35, 0.06), "%.2f" % d)
    chk("事实·成片 1920x1080", (w, h) == (1920, 1080), "%dx%d" % (w, h))

    # 2 原始素材
    files = sorted(f for f in os.listdir(SRC) if f.lower().endswith(".mp4")
                   and not f.startswith("补录"))
    chk("事实·原始素材 9 个", len(files) == 9, "%d 个" % len(files))
    sizes = {media_size(os.path.join(SRC, f)) for f in files}
    chk("事实·素材全 1920x1020", sizes == {(1920, 1020)}, str(sorted(sizes)))

    # 3 字幕
    srt = read_srt(os.path.join(VID, "字幕.srt"))
    chk("事实·字幕 85 条", len(srt) == 85, "%d 条" % len(srt))

    import difflib
    cut = srt[20:24]                       # 第 21–24 条
    t21 = "".join(x[3] for x in cut)
    t49 = "".join(x[3] for x in srt[48:51])  # 第 49–51 条
    span = cut[-1][2] - cut[0][1]
    overlap = difflib.SequenceMatcher(None, t21, t49).ratio()
    chk("压缩②·删除段时长 10.97s", near(span, CUT2), "%.2f s" % span)
    chk("压缩②·前边界是句末", srt[19][2] + 0.25 <= cut[0][1],
        "上句止 %.2f / 切点 %.2f" % (srt[19][2], cut[0][1]))
    chk("压缩②·后边界是整句", cut[-1][3][-1] in "。！？", cut[-1][3][-10:])
    chk("压缩②·不构成『重复』（是预告 vs 实演）", overlap < 0.6,
        "与 49–51 文本相似度 %.0f%%" % (overlap * 100))
    print("── 字幕与压缩② 切点 ──")
    print("  删除第 21–24 条 = %.2f–%.2f s（%.2f s）" % (cut[0][1], cut[-1][2], span))
    print("    内容: %s" % t21)
    print("  后文第 49–51 条 = %.2f–%.2f s" % (srt[48][1], srt[50][2]))
    print("    内容: %s" % t49)
    print("  文本相似度 %.0f%% → 两者是『预告』与『实演』，**不是重复**，文档措辞须照此写"
          % (overlap * 100))
    print("  第76–78条: %s" % "".join(x[3] for x in srt[75:78])[:70])
    print()

    # 4 代码行号
    idx = os.path.join(LAB, "index.html")
    gc = os.path.join(LAB, "_gradcheck.js")
    asserts = [
        ("index.html:268 prev 快照", idx, 268, "var prev"),
        ("index.html:303 b 更新", idx, 303, "net.b[l][j] -= lr * gb[l][j]"),
        ("index.html:307 W 更新", idx, 307, "net.W[l][j][i] -= lr * gW[l][j][i]"),
        ("_gradcheck.js:103 snap", gc, 103, "cloneNet(net0)"),
        ("_gradcheck.js:106 trainStep lr=0", gc, 106, "trainStep(net0, data, 0)"),
    ]
    print("── 代码行号断言 ──")
    for name, path, ln, needle in asserts:
        got = line_at(path, ln)
        ok = needle in got
        chk("行号·" + name, ok, got.strip()[:52])
        print("  %-30s %s  %s" % (name, "OK " if ok else "FAIL", got.strip()[:46]))
    print()

    # 5 文件映射（v 编号 = 文件名排序，不是时间顺序）
    print("── 素材 v 编号映射（v=排序号，非时间序）──")
    for i, fn in enumerate(files, 1):
        ts = re.search(r"(\d{4}-\d{2}-\d{2} \d{2}-\d{2}-\d{2})", fn)
        print("  v%02d  %s  %s" % (i, ts.group(1) if ts else "—", fn[-28:]))
    print()

    # 6 台词
    check_lines()

    return report()


def report():
    bad = [r for r in RESULTS if not r[1]]
    print("=" * 58)
    print("对账结果: %d 项检查, %d 项通过, %d 项失败" %
          (len(RESULTS), len(RESULTS) - len(bad), len(bad)))
    for name, ok, detail in bad:
        print("  [FAIL] %-26s %s" % (name, detail))
    print("=" * 58)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
