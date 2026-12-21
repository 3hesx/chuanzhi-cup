# -*- coding: utf-8 -*-
"""只读提取 WorkBuddy 会话记录中的「用户提问 + 助手文本回复」。

用法：
    python _extract_turns.py                # 打印轮次索引（时间/长度/首句）
    python _extract_turns.py out.json       # 同时写出完整轮次 JSON
    set BPL_SESSION_JSON=xxx.jsonl          # 指定其他会话记录文件

规则：只读取 type=="message" 的 user/assistant 文本块；不读取工具调用与系统提示。
"""
import json, os, re, sys, datetime

SID = "d1f75f77-038e-41b4-aa68-b5b91e830094"
DEFAULT = os.path.join(
    os.path.expanduser("~"), ".workbuddy", "projects",
    "c-Users-<user>-WorkBuddy-2026-10-09-11-03-30",
    SID + ".jsonl",
)


def default_path():
    env = os.environ.get("BPL_SESSION_JSON")
    if env and os.path.isfile(env):
        return env
    base = os.path.expanduser("~/.workbuddy/projects")
    for name in os.listdir(base):
        if name.endswith("2026-10-09-11-03-30"):
            p = os.path.join(base, name, SID + ".jsonl")
            if os.path.isfile(p):
                return p
    return DEFAULT


def fmt(ts):
    if ts > 1e12:
        ts /= 1000
    return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


def main():
    path = default_path()
    if not os.path.isfile(path):
        print("会话记录不存在：" + path)
        sys.exit(1)
    turns, cur = [], None
    with open(path, "r", encoding="utf8", errors="ignore") as f:
        for line in f:
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("type") != "message":
                continue
            c = o.get("content")
            if not isinstance(c, list):
                continue
            if o.get("role") == "user":
                txt = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "input_text").strip()
                if not txt:
                    continue
                m = re.search(r"<user_query>(.*?)</user_query>", txt, re.S)
                if m is None and txt.startswith("<system-reminder"):
                    continue
                q = m.group(1).strip() if m else txt
                cur = {"ts": o.get("timestamp"), "time": fmt(o.get("timestamp")), "query": q, "assistant": []}
                turns.append(cur)
            elif o.get("role") == "assistant" and cur is not None:
                t = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "output_text").strip()
                if t:
                    cur["assistant"].append(t)
    for i, t in enumerate(turns):
        t["idx"] = i
        t["assistant"] = "\n\n".join(t["assistant"])
        print("%03d | %s | q=%d a=%d | %s" % (i, t["time"], len(t["query"]), len(t["assistant"]), t["query"][:80].replace("\n", " ")))
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf8") as f:
            json.dump(turns, f, ensure_ascii=False, indent=1)
        print("written:", sys.argv[1], "turns:", len(turns))


if __name__ == "__main__":
    main()
