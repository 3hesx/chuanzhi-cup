# -*- coding: utf-8 -*-
import io
import os

p = os.path.abspath("build_v2full.py")
s = io.open(p, encoding="utf-8").read()

old_fc = '''        fc = ("[0:v]crop=1920:1020:0:30,"
              "scale=1920:1280:flags=lanczos,split=2[a][b];"
              "[a]scale=1620:1080:flags=lanczos[fg];"
              "[b]scale=480:320:flags=bilinear,"
              "gblur=sigma=9,"
              "scale=1920:1080:flags=bilinear,"
              "eq=brightness=-0.16:saturation=0.5[bg];"
              "[bg][fg]overlay=(W-w)/2:0,setsar=1,fps=30[v];"
              "[0:a]aresample=48000,aformat=channel_layouts=stereo[a]")'''

new_fc = '''        # 主体 1620x1080 居中；左右各 150px 取主体最外侧 140px 横向拉伸 + 模糊，
        # 形成从界面边缘自然延展出去的柔和暗底（不是整幅模糊，避免镜像重影）
        fc = ("[0:v]crop=1920:1020:0:30,"
              "scale=1920:1280:flags=lanczos,"
              "scale=1620:1080:flags=lanczos,split=3[f][l][r];"
              "[l]crop=140:1080:0:0,scale=150:1080:flags=bilinear,gblur=sigma=30[l2];"
              "[r]crop=140:1080:1480:0,scale=150:1080:flags=bilinear,gblur=sigma=30[r2];"
              "[l2][f][r2]hstack=inputs=3,setsar=1,fps=30[v];"
              "[0:a]aresample=48000,aformat=channel_layouts=stereo[a]")'''

assert s.count(old_fc) == 1, "fc 未匹配 %d" % s.count(old_fc)
s = s.replace(old_fc, new_fc)

# p1 起点从 0.00 推到 HEAD_TRIM，剪掉片头静音
old_job = '    ("p1", 0.00, FREEZE_A - 0.00, False),'
new_job = '    ("p1", HEAD_TRIM, FREEZE_A - HEAD_TRIM, False),'
assert s.count(old_job) == 1
s = s.replace(old_job, new_job)

old_aspr = 'ASPR = 1.2549          # 1280 / 1020'
new_aspr = ('ASPR = 1.2549          # 1280 / 1020\n'
            'HEAD_TRIM = 2.90       # 片头静音剪掉（实测 0-3.06s 无人声）')
assert s.count(old_aspr) == 1
s = s.replace(old_aspr, new_aspr)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched")
