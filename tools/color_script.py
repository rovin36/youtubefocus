#!/usr/bin/env python3
"""대본 텍스트(.txt)를 색깔 구분된 .html / .rtf 로 바꾼다.

입력 형식 (SCRIPT-EXTRACT.md 참고):
    영화 제목: 쇼생크 탈출
    영상 제목: ...
    링크: https://youtu.be/...
    ---
    [나레이션] 1947년, 젊은 은행가 앤디는...
    [00:42][남자1] 난 결백해.
    [여자1] ...

사용법: python3 tools/color_script.py scripts/2026-12-03-제목/script.txt
같은 폴더에 script.html, script.rtf 가 생긴다.
"""
import html, re, sys
from pathlib import Path

# 고정 색: 사용자 규칙
FIXED = {
    "나레이션": "#7B2FBE",  # 보라
    "남자1": "#1F5FD6",     # 파랑
    "여자1": "#D62828",     # 빨강
}
# 그 밖의 인물은 순서대로 배정
PALETTE = ["#1A8F3A", "#E07A00", "#0096A6", "#B5179E", "#6D4C41",
           "#3D5A80", "#9C6644", "#2A9D8F", "#C1121F", "#5F0F40"]

LINE = re.compile(r"^(?:\[(\d{1,2}:\d{2}(?::\d{2})?)\])?\[([^\]]+)\]\s*(.*)$")


def key(speaker):
    # "남자1(앤디)" → "남자1"
    return re.sub(r"\(.*?\)", "", speaker).strip()


def parse(text):
    meta, rows, body = [], [], False
    for raw in text.splitlines():
        line = raw.strip()
        if not body:
            if line == "---":
                body = True
            elif ":" in line:
                k, v = line.split(":", 1)
                meta.append((k.strip(), v.strip()))
            continue
        if not line:
            continue
        m = LINE.match(line)
        if m:
            rows.append([m.group(1) or "", m.group(2).strip(), m.group(3)])
        elif rows:  # 이어지는 줄
            rows[-1][2] += " " + line
    return meta, rows


def colors_for(rows):
    cmap, i = dict(FIXED), 0
    for _, sp, _ in rows:
        k = key(sp)
        if k not in cmap:
            cmap[k] = PALETTE[i % len(PALETTE)]
            i += 1
    return cmap


def to_html(meta, rows, cmap):
    title = dict(meta).get("영화 제목", "대본")
    used = []
    for _, sp, _ in rows:
        if sp not in used:
            used.append(sp)
    legend = "".join(
        f'<span class="chip" style="color:{cmap[key(s)]};border-color:{cmap[key(s)]}">{html.escape(s)}</span>'
        for s in used)
    metas = "".join(f"<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>" for k, v in meta)
    body = []
    for ts, sp, t in rows:
        c = cmap[key(sp)]
        tsh = f'<span class="ts">{ts}</span>' if ts else ""
        body.append(f'<p style="color:{c}">{tsh}<b>[{html.escape(sp)}]</b> {html.escape(t)}</p>')
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} 대본</title>
<style>body{{font-family:'Malgun Gothic',sans-serif;max-width:860px;margin:24px auto;padding:0 16px;line-height:1.7;background:#fff;color:#222}}
table{{border-collapse:collapse;margin-bottom:12px}}th{{white-space:nowrap;text-align:left;padding:2px 12px 2px 0;color:#555}}
.chip{{display:inline-block;border:1px solid;border-radius:12px;padding:0 10px;margin:0 6px 6px 0;font-weight:bold}}
.ts{{color:#888;font-size:.85em;margin-right:6px}}p{{margin:6px 0}}</style></head><body>
<h1>{html.escape(title)}</h1><table>{metas}</table><div>{legend}</div><hr>
{''.join(body)}
</body></html>"""


def rtf_text(s):
    out = []
    for ch in s:
        o = ord(ch)
        if ch in "\\{}":
            out.append("\\" + ch)
        elif o < 128:
            out.append(ch)
        else:
            out.append(f"\\u{o if o < 32768 else o - 65536}?")
    return "".join(out)


def to_rtf(meta, rows, cmap):
    keys = list(dict.fromkeys(cmap))
    idx = {k: i + 2 for i, k in enumerate(keys)}  # 1 = 회색
    tbl = "\\red128\\green128\\blue128;" + "".join(
        f"\\red{int(cmap[k][1:3],16)}\\green{int(cmap[k][3:5],16)}\\blue{int(cmap[k][5:7],16)};" for k in keys)
    lines = ["{\\rtf1\\ansi\\ansicpg949\\deff0{\\fonttbl{\\f0 Malgun Gothic;}}",
             "{\\colortbl;" + tbl + "}", "\\f0\\fs22"]
    title = dict(meta).get("영화 제목", "대본")
    lines.append(f"{{\\b\\fs32 {rtf_text(title)}}}\\par")
    for k, v in meta:
        lines.append(f"{{\\cf1 {rtf_text(k)}: {rtf_text(v)}}}\\par")
    lines.append("\\par")
    for ts, sp, t in rows:
        tsr = f"{{\\cf1 {ts} }}" if ts else ""
        lines.append(f"{tsr}{{\\cf{idx[key(sp)]}\\b [{rtf_text(sp)}]\\b0  {rtf_text(t)}}}\\par")
    lines.append("}")
    return "\n".join(lines)


def main(path):
    p = Path(path)
    meta, rows = parse(p.read_text(encoding="utf-8"))
    cmap = colors_for(rows)
    p.with_suffix(".html").write_text(to_html(meta, rows, cmap), encoding="utf-8")
    p.with_suffix(".rtf").write_text(to_rtf(meta, rows, cmap), encoding="ascii")
    print(f"{len(rows)}줄 → {p.with_suffix('.html')}, {p.with_suffix('.rtf')}")


if __name__ == "__main__":
    main(sys.argv[1])
