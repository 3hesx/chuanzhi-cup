# -*- coding: utf-8 -*-
"""
补录A 重建（修复横向拉伸 1.589 倍）

问题（实测确认）：
  源素材 1280x1144（宽高比 1.119，近正方形窗口录制）。
  旧 build_segs_A2.py 用
      scale=1920:1716 -> zoompan(z=1.5889, s=1920x1080)
  zoompan 在 z=1.5889 时从 1920x1716 里取窗口 1208x1080，再缩放到 1920x1080，
  等于**横向单独拉伸 1920/1208 = 1.589 倍**，纵向不动。
  结果：圆形头像变横椭圆、文字变宽扁。这就是成片 6:20 之后"被压扁"的根因。

修复：
  主体等比缩到 1208x1080（填满高度，比例 1208/1080 = 1.119 = 源比例，零变形），
  左右两侧用同画面放大 + 高斯模糊 + 压暗做背景填充，满幅 1920x1080。
  —— 满幅、无硬黑边、零裁切、比例正确。

镜头与口播沿用 A_v5 已验证的切法：
  s1_open 源 5.40 +5.50s / s2_type 源 17.20 +6.20s / s6_ans 源 42.00 +6.20s
"""
import os, subprocess

FF = "{{TOOLS}}/binaries/node/workspace/node_modules/ffmpeg-static/ffmpeg.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "{{DESKTOP}}/反向视频/补录A-AI追问.mp4"
OUT = os.path.join(HERE, "segsA3")
os.makedirs(OUT, exist_ok=True)

SHOTS = [("s1_open", 5.40, 5.50), ("s2_type", 17.20, 6.20), ("s6_ans", 42.00, 6.20)]

# ---- 2026-11-09 第四轮：主体加宽 + 背景去残影 ----
# 用户反馈"WorkBuddy 的画面还是瘦身的感觉"。实测：主体只占 75%（两侧各 240px），
# 且旧背景是【整幅镜像 + sigma=34 模糊 + 压暗】，左侧还能认出"新建任务/助理/项目"
# 的重影轮廓 —— 视觉上像"两个画框并排"，比纯黑边更显窄。
#
# 本轮两处改动：
#  1) 主体 1440 -> 1550（80.7%）。几何上限实测：源内容到 y=1125（输入框底），
#     要保住输入框那行字（y 952-976，s2"打字"镜头的核心），最多只能到 1550；
#     再宽就从"今天你想做些什么？"一行往下切了。
#  2) 背景不再是镜像，改为【取主体最外侧 8px 竖条 -> 横向拉伸到 185 -> 模糊】。
#     8px 里只有界面底色没有文字，拉开放大后是纯净暗色，与主体边缘同色无缝衔接，
#     看不出任何内容残留。
# 主体比例严格等比：1550/1386 = 1.1183 vs 源 1280/1144 = 1.1189，误差 0.05%。
FG = "scale=1550:1386:flags=lanczos,crop=1550:1080:0:111"
BG_L = "crop=8:1080:0:0,scale=185:1080:flags=bilinear,gblur=sigma=22"
BG_R = "crop=8:1080:1542:0,scale=185:1080:flags=bilinear,gblur=sigma=22"


def run(args, tag):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("!! %s\n%s" % (tag, (r.stderr or "")[-2000:]))
        raise SystemExit(1)
    print("ok " + tag)


for name, ss, dur in SHOTS:
    dst = os.path.join(OUT, name + ".mp4")
    fc = ("[0:v]%s,split=3[fg][fl][fr];"
          "[fl]%s[bl];"
          "[fr]%s[br];"
          "[bl][fg][br]hstack=inputs=3,setsar=1,fps=30[v]"
          % (FG, BG_L, BG_R))
    run([FF, "-y", "-v", "error",
         "-ss", "%.3f" % ss, "-t", "%.3f" % dur, "-i", SRC,
         "-filter_complex", fc, "-map", "[v]",
         "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
         "-pix_fmt", "yuv420p", "-r", "30", "-t", "%.3f" % dur, dst],
        "%s 源 %.2f +%.2fs" % (name, ss, dur))

# concat 三镜头
lst = os.path.join(HERE, "ut3.txt")
with open(lst, "w", encoding="utf-8") as f:
    for name, _, _ in SHOTS:
        f.write("file '%s'\n" % os.path.join(OUT, name + ".mp4").replace("\\", "/"))

VID = os.path.join(HERE, "A_fix_video.mp4")
run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
     "-c", "copy", VID], "concat 三镜头")

TOTAL = sum(d for _, _, d in SHOTS)
LAYOUT = [(0, 0.20), (1, 5.70), (2, 11.60)]
filt, mix = [], []
for i, (idx, st) in enumerate(LAYOUT):
    ms = int(round(st * 1000))
    filt.append("[%d:a]adelay=%d|%d[a%d]" % (1 + i, ms, ms, i))
    mix.append("[a%d]" % i)
filt.append("%samix=inputs=3:duration=longest:normalize=0,apad,atrim=0:%.2f,"
            "afade=t=out:st=%.2f:d=0.20[aout]"
            % ("".join(mix), TOTAL, TOTAL - 0.20))

FINAL = os.path.join(HERE, "..", "补录A-成片-17.9s.mp4")
run([FF, "-y", "-v", "error", "-i", VID,
     "-i", os.path.join(HERE, "n0.m4a"),
     "-i", os.path.join(HERE, "n1.m4a"),
     "-i", os.path.join(HERE, "n2.m4a"),
     "-filter_complex", ";".join(filt),
     "-map", "0:v", "-map", "[aout]", "-t", "%.2f" % TOTAL,
     "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", FINAL], "mux 成片")

r = subprocess.run([FF, "-hide_banner", "-i", FINAL], capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
print([l.strip() for l in (r.stderr or "").splitlines() if "Duration" in l or "Stream" in l])
print("DONE_A_FIX")
