# -*- coding: utf-8 -*-
"""把每日三件套 Markdown 转成可阅读的 HTML（供预览/存档）。用法：python scripts/md2html.py 输入.md 输出.html 标题"""
import re, sys, html as H

def inline(s):
    s = H.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2" target="_blank">\1</a>', s)
    return s

def md2html(text):
    lines = text.replace("\r\n", "\n").split("\n")
    out, i, n = [], 0, len(lines)
    toc = []
    while i < n:
        line = lines[i]
        if line.strip().startswith("```"):
            lang = line.strip()[3:]
            j = i + 1; buf = []
            while j < n and not lines[j].strip().startswith("```"):
                buf.append(lines[j]); j += 1
            out.append(f'<pre><code class="lang-{H.escape(lang)}">{H.escape(chr(10).join(buf))}</code></pre>')
            i = j + 1; continue
        if re.match(r"^\|.*\|\s*$", line) and i + 1 < n and re.match(r"^\|[\s:|-]+\|\s*$", lines[i + 1]):
            rows = []
            while i < n and re.match(r"^\|.*\|\s*$", lines[i]):
                rows.append(lines[i].strip()); i += 1
            def cells(r):
                return [c.strip() for c in r.strip("|").split("|")]
            head = cells(rows[0]); body = [cells(r) for r in rows[2:]]
            t = ['<div class="tablewrap"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"]
            for b in body:
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in b) + "</tr>")
            t.append("</tbody></table></div>")
            out.append("".join(t)); continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            lv = len(m.group(1)); txt = m.group(2).strip()
            anchor = f"h{len(toc)}"
            if lv <= 2:
                toc.append((lv, anchor, re.sub(r"[*`]", "", txt)))
            out.append(f'<h{lv} id="{anchor}">{inline(txt)}</h{lv}>'); i += 1; continue
        if re.match(r"^\s*---+\s*$", line):
            out.append("<hr>"); i += 1; continue
        if line.startswith(">"):
            buf = []
            while i < n and lines[i].startswith(">"):
                buf.append(lines[i][1:].strip()); i += 1
            out.append('<div class="callout">' + "<br>".join(inline(b) for b in buf) + "</div>"); continue
        if re.match(r"^\s*([-*]|\d+\.)\s+", line):
            ordered = bool(re.match(r"^\s*\d+\.", line))
            tag = "ol" if ordered else "ul"
            items = []
            while i < n and re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                it = re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i])
                it = re.sub(r"^\[ \]\s*", "☐ ", it)
                items.append(f"<li>{inline(it)}</li>"); i += 1
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>"); continue
        if line.strip() == "":
            i += 1; continue
        buf = []
        while i < n and lines[i].strip() and not re.match(r"^\s*(#{1,4}\s|```|\||>|\s*([-*]|\d+\.)\s+|---+\s*$)", lines[i]):
            buf.append(lines[i].strip()); i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")
    return "\n".join(out), toc

CSS = """
:root{--bg:#f3f6fb;--card:#fff;--ink:#1a2233;--sub:#5c6878;--line:#e2e8f0;--brand:#2f5fe0;--soft:#eef3ff;--amber:#b45309}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:"Segoe UI","Microsoft YaHei","PingFang SC",system-ui,sans-serif;line-height:1.78;font-size:15px}
.layout{max-width:1180px;margin:0 auto;padding:24px 16px 70px;display:grid;grid-template-columns:220px 1fr;gap:22px}
aside{position:sticky;top:20px;align-self:start;background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 14px;font-size:13px;max-height:calc(100vh - 40px);overflow:auto}
aside b{display:block;margin-bottom:8px;color:var(--brand)}aside a{display:block;color:var(--sub);text-decoration:none;padding:3px 6px;border-radius:6px}aside a:hover{background:var(--soft);color:var(--brand)}aside .lv2{padding-left:14px;font-size:12.5px}
main{min-width:0}header.hero{background:linear-gradient(135deg,#132a63,#2f5fe0);color:#fff;border-radius:18px;padding:24px 28px;margin-bottom:16px}
header.hero h1{margin:0 0 6px;font-size:24px;border:0;padding:0}header.hero p{margin:2px 0;opacity:.9;font-size:13.5px}
article{background:#fff;border:1px solid var(--line);border-radius:18px;padding:8px 30px 26px;box-shadow:0 6px 24px rgba(24,45,100,.05)}
h1{font-size:23px;margin:26px 0 12px;padding-bottom:8px;border-bottom:2px solid var(--soft)}
h2{font-size:20px;margin:28px 0 12px;padding:8px 12px;border-left:5px solid var(--brand);background:var(--soft);border-radius:0 10px 10px 0}
h3{font-size:16.5px;margin:22px 0 8px;color:#1e3a8a}
h4{font-size:15px;margin:16px 0 6px}
p{margin:9px 0}strong{color:#0f2a6b}em{color:var(--sub)}
code{background:#eef2f8;color:#1f3a8a;padding:1px 6px;border-radius:5px;font-family:Consolas,"Cascadia Code",monospace;font-size:13px}
pre{background:#0f172a;color:#e2e8f0;padding:14px 16px;border-radius:10px;overflow:auto;font-size:13px;line-height:1.6}pre code{background:none;color:inherit;padding:0}
.tablewrap{overflow:auto;margin:10px 0;border:1px solid var(--line);border-radius:10px}
table{width:100%;border-collapse:collapse;font-size:13.5px}th,td{border-bottom:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}th{background:#f6f8fd;color:var(--sub);white-space:nowrap;position:sticky;top:0}tr:last-child td{border-bottom:0}
.callout{background:#fbfcff;border-left:4px solid #9db7ff;padding:9px 14px;border-radius:0 10px 10px 0;color:var(--sub);font-size:13.5px;margin:10px 0}
hr{border:0;border-top:1px dashed var(--line);margin:24px 0}
ol,ul{padding-left:24px;margin:8px 0}li{margin:5px 0}
a{color:var(--brand)}footer{text-align:center;color:var(--sub);font-size:12px;margin-top:18px}
@media(max-width:900px){.layout{grid-template-columns:1fr}aside{display:none}article{padding:6px 16px 20px}h2{font-size:18px}}
@media print{body{background:#fff}.layout{display:block;padding:0}aside{display:none}article{border:0;box-shadow:none}}
"""

def build(src, dst, title, subtitle):
    text = open(src, encoding="utf-8").read()
    body, toc = md2html(text)
    toc_html = "".join(f'<a class="lv{lv}" href="#{a}">{H.escape(t)}</a>' for lv, a, t in toc)
    page = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{H.escape(title)}</title><style>{CSS}</style></head><body><div class="layout">
<aside><b>目录</b>{toc_html}</aside>
<main><header class="hero"><h1>{H.escape(title)}</h1><p>{H.escape(subtitle)}</p></header>
<article>{body}</article>
<footer>WorkBuddy · 每日三件套 · 生成于 2026-12-20</footer></main></div></body></html>"""
    open(dst, "w", encoding="utf-8").write(page)

if __name__ == "__main__":
    src, dst, title, subtitle = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    build(src, dst, title, subtitle)
    print("wrote", dst)
