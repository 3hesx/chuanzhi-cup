# -*- coding: utf-8 -*-
import io
import os

p = os.path.abspath("build_v2full.py")
s = io.open(p, encoding="utf-8").read()

old = '''        fc = ("[0:v]crop=1920:1020:0:30,"
              "scale=1920:1280:flags=lanczos,"
              "scale=1620:1080:flags=lanczos,split=3[f][l][r];"
              "[l]crop=140:1080:0:0,scale=150:1080:flags=bilinear,gblur=sigma=30[l2];"
              "[r]crop=140:1080:1480:0,scale=150:1080:flags=bilinear,gblur=sigma=30[r2];"
              "[l2][f][r2]hstack=inputs=3,setsar=1,fps=30[v];"
              "[0:a]aresample=48000,aformat=channel_layouts=stereo[a]")'''

new = '''        fc = ("[0:v]crop=1920:1020:0:30,"
              "scale=1920:1280:flags=lanczos,"
              "scale=1700:1133:flags=lanczos,"
              "crop=1700:1080:0:26,split=3[f][l][r];"
              "[l]crop=130:1080:0:0,scale=110:1080:flags=bilinear,gblur=sigma=28[l2];"
              "[r]crop=130:1080:1570:0,scale=110:1080:flags=bilinear,gblur=sigma=28[r2];"
              "[l2][f][r2]hstack=inputs=3,setsar=1,fps=30[v];"
              "[0:a]aresample=48000,aformat=channel_layouts=stereo[a]")'''

assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)

s = s.replace(
    '''#     主体占 84.4%，两侧各 150px 是同源模糊填充。''',
    '''#     主体占 88.5%，两侧各 110px 是从界面边缘延展出去的柔和暗底。''')

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched")
