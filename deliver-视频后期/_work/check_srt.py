import re, os, json, sys

OUT = r"{{REPO}}\deliver-视频后期"
SRT_IN = os.path.join(OUT, "字幕-校对.srt")


def parse_srt(path):
    txt = open(path, encoding="utf-8-sig").read()
    blocks = re.split(r"\n\s*\n", txt.strip())
    cues = []
    for b in blocks:
        lines = [l for l in b.splitlines() if l.strip() != ""]
        if len(lines) < 3:
            continue
        tm = lines[1].strip()
        m = re.match(r"(\d\d):(\d\d):(\d\d)[,.](\d\d\d)\s*-->\s*(\d\d):(\d\d):(\d\d)[,.](\d\d\d)", tm)
        if not m:
            continue
        g = m.groups()
        def tos(h, mi, s, ms):
            return int(h)*3600 + int(mi)*60 + int(s) + int(ms)/1000.0
        st = tos(*g[:4]); en = tos(*g[4:])
        text = " ".join(lines[2:]).strip()
        cues.append({"st": st, "en": en, "text": text})
    return cues


def fmt_ts(sec):
    if sec < 0:
        sec = 0
    h = int(sec // 3600); m = int((sec % 3600) // 60); s = sec % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


def write_srt(cues, path):
    with open(path, "w", encoding="utf-8-sig") as f:
        for i, c in enumerate(cues, 1):
            f.write(f"{i}\n{fmt_ts(c['st'])} --> {fmt_ts(c['en'])}\n{c['text']}\n\n")


PUNCT = "，。、；：？！,;:!?—"


def split_sentences(txt):
    # protect decimal points inside numbers (0.5 / 0.926109) so they never split
    tmp = re.sub(r"(\d)\.(\d)", "\\1\x00\\2", txt)
    parts = re.split(r"(?<=[" + PUNCT + r"])|(?<=\.)(?=\s|$)", tmp)
    return [p.replace("\x00", ".") for p in parts if p.strip()]


def split_long(cues, max_chars=24, max_dur=7.0):
    """Split ONLY at punctuation boundaries; never cut inside a word/number/code token."""
    out = []
    for c in cues:
        txt = c["text"].strip()
        dur = c["en"] - c["st"]
        if not txt:
            continue
        if len(txt) <= max_chars and dur <= max_dur:
            out.append({"st": c["st"], "en": c["en"], "text": txt})
            continue

        # 1) sentence-level pieces (split after punctuation only)
        sents = split_sentences(txt)
        fine = []
        for s in sents:
            if len(s) <= max_chars:
                fine.append(s)
            else:
                # 2) still too long: split at secondary punctuation, then greedy merge
                subs = [x for x in re.split(r"(?<=[、，,])", s) if x.strip()]
                if len(subs) <= 1:
                    fine.append(s)  # cannot split safely -> keep whole (may exceed limit)
                    continue
                buf = ""
                for x in subs:
                    if len(buf) + len(x) <= max_chars:
                        buf += x
                    else:
                        if buf:
                            fine.append(buf)
                        buf = x
                if buf:
                    fine.append(buf)

        # 3) greedy merge pieces into blocks limited by chars AND estimated duration
        per_char = dur / max(1, len(txt))
        blocks = []
        buf = ""
        for s in fine:
            cand = len(buf) + len(s)
            if buf and (cand > max_chars or cand * per_char > max_dur):
                blocks.append(buf)
                buf = s
            else:
                buf += s
        if buf:
            blocks.append(buf)

        total = sum(len(b) for b in blocks) or 1
        t = c["st"]
        for b in blocks:
            share = dur * (len(b) / total)
            st = t
            en = min(c["en"], t + share)
            out.append({"st": st, "en": en, "text": b.strip()})
            t = en
    return out


def fix_overlap_and_short(cues, min_dur=1.0, gap=0.03):
    """Remove overlaps, enforce min duration."""
    # sort by start
    cues = sorted(cues, key=lambda x: x["st"])
    for i in range(len(cues) - 1):
        if cues[i]["en"] > cues[i+1]["st"] - gap:
            cues[i]["en"] = max(cues[i]["st"] + 0.3, cues[i+1]["st"] - gap)
    # enforce min duration (only if room)
    for i in range(len(cues)):
        if cues[i]["en"] - cues[i]["st"] < min_dur:
            limit = cues[i+1]["st"] - gap if i+1 < len(cues) else cues[i]["st"] + min_dur
            cues[i]["en"] = min(cues[i]["st"] + min_dur, max(cues[i]["st"] + 0.3, limit))
    return cues


def audit(cues):
    issues = {"overlap": [], "too_short": [], "too_long_text": [], "empty": [], "bad_order": []}
    for i, c in enumerate(cues):
        d = c["en"] - c["st"]
        if not c["text"].strip():
            issues["empty"].append(i)
        if d < 0.999:
            issues["too_short"].append((i, round(d, 2), c["text"][:20]))
        if len(c["text"]) > 42:
            issues["too_long_text"].append((i, len(c["text"]), c["text"][:30]))
        if d <= 0:
            issues["bad_order"].append(i)
        if i + 1 < len(cues) and c["en"] > cues[i+1]["st"] + 0.001:
            issues["overlap"].append((i, round(c["en"] - cues[i+1]["st"], 2)))
    return issues


def main():
    cues = parse_srt(SRT_IN)
    print(f"parsed {len(cues)} cues", flush=True)
    pre = audit(cues)
    print("PRE issues:", json.dumps({k: len(v) for k, v in pre.items()}, ensure_ascii=False), flush=True)

    cues = split_long(cues)
    cues = fix_overlap_and_short(cues)
    cues = [c for c in cues if c["text"].strip()]

    post = audit(cues)
    print("POST issues:", json.dumps({k: len(v) for k, v in post.items()}, ensure_ascii=False), flush=True)

    final_path = os.path.join(OUT, "字幕.srt")
    write_srt(cues, final_path)
    print("WROTE", final_path, len(cues), flush=True)

    # dump readable text for manual proofread
    with open(os.path.join(OUT, "_work", "字幕-校对用.txt"), "w", encoding="utf-8") as f:
        for i, c in enumerate(cues, 1):
            f.write(f"[{i}] {fmt_ts(c['st'])}-{fmt_ts(c['en'])} ({c['en']-c['st']:.1f}s) {c['text']}\n")
    print("DONE_CHECK")


if __name__ == "__main__":
    main()
