# -*- coding: utf-8 -*-
"""
第二版全片合成（v2 —— 修复音轨丢失）

原片：成片-演示视频-反向传播可视化实验室.mp4（无字幕母版，448.35s / 1920x1080 / 30fps / aac 48k stereo）

v1 事故：原片各段用了 -an，只有 A/B 带音频；concat 以 p1 为模板 -> 全片丢音轨。
v2 修复：每段统一 aac 48k stereo 192k；并在合成后硬校验「每段有音轨」「成片有音轨」。

压缩依据（实测）：
  321.40 - 368.92 共 47.52s 是完全静止的同一张 AI 报告页
  处理：保留 8.00s + 微浮动，省出 39.52s

插入点：原片 424.15 硬切点（WorkBuddy 页 -> 浏览器页），A+B 插在此处
  正好落在字幕 #78「现场跑其中两套」与 #79「一句话总结」之间
"""
import os, subprocess, sys

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = r"{{REPO}}\deliver-视频后期\成片-演示视频-反向传播可视化实验室.mp4"
A = os.path.join(HERE, "..", "补录A-成片-17.9s.mp4")
B = os.path.join(HERE, "..", "补录B-成片-31.5s.mp4")   # 已压短静音段（39.5 -> 31.5）
OUT = os.path.join(HERE, "v2_full.mp4")
P = os.path.join(HERE, "parts2")
os.makedirs(P, exist_ok=True)

FREEZE_A, FREEZE_B = 321.40, 368.92
CUT = 424.15
KEEP = 8.00

# 统一音频规范
ACODEC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
VCODEC = ["-c:v", "libx264", "-preset", "slow", "-crf", "17",
          "-pix_fmt", "yuv420p", "-r", "30"]


def run(a, tag):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s\n%s" % (tag, (r.stderr or "")[-2500:]))
        raise SystemExit(1)
    print("ok " + tag)
    return r


def probe(p):
    """返回 (duration, has_audio)"""
    r = subprocess.run([FF, "-hide_banner", "-i", p], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    txt = r.stderr or ""
    d = 0.0
    for ln in txt.splitlines():
        if "Duration:" in ln:
            t = ln.split("Duration:")[1].split(",")[0].strip()
            if "N/A" not in t:
                h, m, s = t.split(":")
                d = int(h) * 3600 + int(m) * 60 + float(s)
    has_a = "Audio:" in txt
    return d, has_a


# ---- p3 段（368.92-424.15 = WorkBuddy 对话 + 代码讲解）----
# 2026-11-09 第四轮定论：这段素材【本来就没有变形，不需要任何修正】。
#
# 前几轮一直按"被纵向压缩过、真实内容是 1920x1280(3:2)"来修（v1 拉伸补黑边、
# v3 比例还原+模糊边），用户连续两次反馈"瘦身"。本轮把源帧里的圆形发送按钮
# 放大到像素级实测：宽 328px / 高 330px —— 是正圆，误差 0.6%。素材根本没有被压。
# 那 1.2549 的"比例还原"实际是把整段纵向拉长了 25%，中文字全被拉成瘦高，
# 这才是"瘦身感"的真正来源（对比 p1 原片直出的 5:20 帧，同一处 UI 文字比例正常）。
#
# 所以 p3 改回【原片直出】：cropdetect 报的 1920x1020:y30 是深色菜单栏+底部状态栏
# 被误判为黑边，不是真的黑边；直出即满幅 1920x1080、零变形、零裁切。
# 与 p1 / p6 的做法一致。
ASPR = 1.2549          # 1280 / 1020（历史参数，现已不再使用）
HEAD_TRIM = 2.90       # 片头静音剪掉（实测 0-3.06s 无人声）

JOBS = [
    ("p1", HEAD_TRIM, FREEZE_A - HEAD_TRIM, False),
    ("p3", FREEZE_B, CUT - FREEZE_B, False),   # 直出，不做任何几何修正
    ("p6", CUT, 448.35 - CUT, False),
]
for name, ss, dur, needfix in JOBS:
    dst = os.path.join(P, name + ".mp4")
    if needfix:
        # 主体等比缩到 1620x1080；背景取同画面放大后高斯模糊 + 压暗 + 降饱和
        # 主体 1620x1080 居中；左右各 150px 取主体最外侧 140px 横向拉伸 + 模糊，
        # 形成从界面边缘自然延展出去的柔和暗底（不是整幅模糊，避免镜像重影）
        fc = ("[0:v]crop=1920:1020:0:30,"
              "scale=1920:1280:flags=lanczos,"
              "scale=1700:1133:flags=lanczos,"
              "crop=1700:1080:0:26,split=3[f][l][r];"
              "[l]crop=130:1080:0:0,scale=110:1080:flags=bilinear,gblur=sigma=28[l2];"
              "[r]crop=130:1080:1570:0,scale=110:1080:flags=bilinear,gblur=sigma=28[r2];"
              "[l2][f][r2]hstack=inputs=3,setsar=1,fps=30[v];"
              "[0:a]aresample=48000,aformat=channel_layouts=stereo[a]")
    else:
        fc = ("[0:v]setsar=1,fps=30[v];"
              "[0:a]aresample=48000,aformat=channel_layouts=stereo[a]")
    run([FF, "-y", "-v", "error",
         "-ss", "%.3f" % ss, "-t", "%.3f" % dur, "-i", ORIG,
         "-filter_complex", fc, "-map", "[v]", "-map", "[a]"]
        + VCODEC + ACODEC + ["-t", "%.3f" % dur, dst],
        "原片 %-3s %7.2f +%.2f -> %.2f%s" % (name, ss, dur, probe(dst)[0],
                                             "  [比例还原+模糊边]" if needfix else ""))

# ---- 1b. （已废弃）特写柔化 + 首尾画框对齐 ----
# 上一版用「拉伸 + 左右黑边」，需要给特写段单独 unsharp、给首尾段补黑对齐画框。
# 本版改为「比例还原 + 模糊边」，整段本就是满画幅，这两步全部不再需要，
# 也把 p3 的重编码次数从 4 次降回 1 次（画质因此更好）。

# ---- 2. 静止段：保留 8s + 微浮动（音频同样取自原片，保证旁白/环境音连续）----
dst = os.path.join(P, "p2.mp4")
run([FF, "-y", "-v", "error",
     "-ss", "%.3f" % FREEZE_A, "-t", "8.6", "-i", ORIG,
     "-vf", "crop=1920:1040:0:'50+22*sin(PI*t/8)',setsar=1,fps=30,pad=1920:1080:0:20",
     "-af", "aresample=48000,aformat=channel_layouts=stereo"]
    + VCODEC + ACODEC + ["-t", "%.2f" % KEEP, dst],
    "静止压缩 %.2fs" % probe(dst)[0])

# ---- 3. A / B 统一格式 ----
for src, name in [(A, "p4"), (B, "p5")]:
    dst = os.path.join(P, name + ".mp4")
    run([FF, "-y", "-v", "error", "-i", src,
         "-vf", "setsar=1,fps=30", "-af", "aresample=48000,aformat=channel_layouts=stereo"]
        + VCODEC + ACODEC + [dst],
        "%s %.2fs" % (name, probe(dst)[0]))

ORDER = ["p1", "p2", "p3", "p4", "p5", "p6"]

# ---- 4. 逐段硬校验：有音轨 ----
print("\n各段时长：")
tot = 0.0
bad = []
for n in ORDER:
    d, a = probe(os.path.join(P, n + ".mp4"))
    print("  %-3s %7.2f - %7.2f  (%.2f)  音轨=%s" % (n, tot, tot + d, d, "有" if a else "!!无"))
    if not a:
        bad.append(n)
    tot += d
print("  合计 %.2f = %d:%05.2f" % (tot, int(tot // 60), tot % 60))
if bad:
    print("!! 以下分段缺音轨：%s" % bad)
    sys.exit(1)

lst = os.path.join(HERE, "concat2.txt")
with open(lst, "w", encoding="utf-8") as f:
    for n in ORDER:
        f.write("file '%s'\n" % os.path.join(P, n + ".mp4").replace("\\", "/"))

run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
     "-c", "copy", "-movflags", "+faststart", OUT], "concat 全片")

d, a = probe(OUT)
print("最终 %.2fs  音轨=%s" % (d, "有" if a else "!!无"))
if not a:
    sys.exit(1)
print("DONE_V2FULL")
