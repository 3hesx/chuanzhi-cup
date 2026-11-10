# -*- coding: utf-8 -*-
"""
补录B 2.0 剪辑 v4 —— 静态页加微平移，消除"画面冻结"

源结构（scan_change.py + 逐窗口量化实测）：
   窗口                   静止占比（源）
   空终端 6.0-11.2          75%
   79 项页 11.3-22.9        74%
   Edge 启动 23.0-26.9      17%
   Edge 跑测 27.0-38.4      22%
   66 项页 38.6-53.6        92%   <- 几乎是静态截图
   631 项页 53.8-68.2       96%   <- 几乎是静态截图

结论：三个"结果页"在源片里本就是静止截图，只要用它，任何剪辑都躲不开静止。
对策：静态页统一做 ±22px 的缓慢上下浮动（crop 的 y 用 sin(t) 驱动），
      文字完整可读、又看得见在动；动态段（Edge 启动/跑测）原样保留。

段              源区间          类型    处理            成片
c1_idle        6.00- 9.70      静态    浮动            2.90
c2_reg79      11.25-15.75      静态    浮动            3.40
c3_reg79b     11.25-17.55      静态    浮动            1.60
c4_edge       23.00-27.20      动态    原速            3.60
c5_run        27.00-37.50      动态    1.8x            5.50
c6_br66       38.50-42.50      静态    浮动            3.20
c7_br66b      38.50-44.50      静态    浮动            5.20
c8_grad       53.75-57.75      静态    浮动            3.40
c9_gradb      53.75-60.75      静态    浮动            6.40
c10_tail      68.30-73.30      静态    浮动            4.30
合计 39.50s
"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "{{DESKTOP}}/反向视频/补录B_2.0.mp4"
OUT = os.path.join(HERE, "segsB3")
TMP = "{{TEMP}}"
os.makedirs(OUT, exist_ok=True)

# 源 1920x1140。静态页：纵向裁 1040 高、留 100px 余量做浮动；动态段：直接裁 1080。
def build_vf(kind, want, sp):
    if kind == "static":
        # 行程 ±22px，围绕中心 50px，慢速单周期
        amp = 22
        base = 50
        y = "%d+%d*sin(PI*t/%.2f)" % (base, amp, max(want * sp, 0.5))
        vf = "crop=1920:1040:0:%s,setsar=1,fps=30,pad=1920:1080:0:20" % y
    else:
        vf = "crop=1920:1080:0:30,setsar=1,fps=30"
    if sp > 1.0:
        vf += ",setpts=N/%d/TB" % int(round(30 * sp))
    return vf


# name, ss, 源可用上限, speed, 成片目标时长, 类型
SEGS = [
    ("c1_idle",    6.00,  4.00, 1.0,  2.90, "static"),
    ("c2_reg79",  11.25,  4.80, 1.0,  3.40, "static"),
    ("c3_reg79b", 11.25,  7.00, 1.0,  1.60, "static"),
    ("c4_edge",   23.00,  4.20, 1.0,  3.60, "dyn"),
    ("c5_run",    27.00, 10.50, 1.8,  5.50, "dyn"),
    ("c6_br66",   38.50,  4.00, 1.0,  3.20, "static"),
    ("c7_br66b",  38.50,  6.00, 1.0,  5.20, "static"),
    ("c8_grad",   53.75,  4.00, 1.0,  3.40, "static"),
    ("c9_gradb",  53.75,  7.00, 1.0,  6.40, "static"),
    ("c10_tail",  68.30,  5.00, 1.0,  4.30, "static"),
]

total = 0.0
for name, ss, dur, sp, want, kind in SEGS:
    dst = os.path.join(OUT, name + ".mp4")
    need = want * sp
    take = min(dur, need + 0.60)
    if take < need:
        print("!! %s 源不足：需 %.2fs 只有 %.2fs" % (name, need, take))
    vf = build_vf(kind, want, sp)
    subprocess.run([FF, "-y", "-v", "error", "-ss", "%.3f" % ss, "-t", "%.3f" % take,
                    "-i", SRC, "-vf", vf, "-an", "-t", "%.3f" % want,
                    "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-r", "30", dst], check=True)
    r = subprocess.run([FF, "-hide_banner", "-i", dst], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    dl = [l.strip() for l in (r.stderr or "").splitlines() if "Duration" in l]
    print("%-11s %-6s 源 %6.2f +%.2f ÷%.1fx -> %5.2fs 实际 %s"
          % (name, kind, ss, take, sp, want, dl[0][10:22] if dl else "?"))
    total += want
print("视频合计 %.2fs" % total)
