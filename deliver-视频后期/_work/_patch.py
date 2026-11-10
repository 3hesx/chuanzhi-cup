# -*- coding: utf-8 -*-
import io

p = "build_v2full.py"
s = io.open(p, encoding="utf-8").read()

a = '"[bg][fg]overlay=(W-w)/2:0,setsar=1,fps=30[v]")'
b = ('"[bg][fg]overlay=(W-w)/2:0,setsar=1,fps=30[v];"\n'
     '              "[0:a]aresample=48000,pan=stereo|c0=c0|c1|c1[a]")')
print("A", s.count(a))
s = s.replace(a, b)

c = '        fc = "[0:v]setsar=1,fps=30[v]"'
d = ('        fc = ("[0:v]setsar=1,fps=30[v];"\n'
     '              "[0:a]aresample=48000,pan=stereo|c0=c0|c1|c1[a]")')
print("B", s.count(c))
s = s.replace(c, d)

e = '"-filter_complex", fc, "-map", "[v]",'
f = '"-filter_complex", fc, "-map", "[v]", "-map", "[a]",'
print("C", s.count(e))
s = s.replace(e, f)

g = '"-af", "aresample=48000,pan=stereo|c0=c0|c1|c1"]'
print("D", s.count(g))
s = s.replace(g, ']')

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("written")
