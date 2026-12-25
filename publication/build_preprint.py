"""Render the preprint from paper.md using markdown-it-py and WeasyPrint. Override BYLINE, AFFILIATION and CONTACT to change the byline."""

import html as esc
import os
import re
from pathlib import Path
from markdown_it import MarkdownIt
from weasyprint import HTML

root = Path(__file__).resolve().parents[1]
paper = root / "paper"
out = root / "output/pdf"
out.mkdir(parents=True,exist_ok=True)
assets = paper.parent / "docs/assets"
markdown = (paper / "paper.md").read_text(encoding="utf-8")
byline = esc.escape(os.environ.get("BYLINE", "Ke Meng (孟轲)").strip())
affiliation = esc.escape(os.environ.get("AFFILIATION", "" if "BYLINE" in os.environ else "Independent Researcher, China").strip())
contact = esc.escape(os.environ.get("CONTACT", "" if "BYLINE" in os.environ else "hashot1@gmail.com").strip())
title, body = markdown.split("\n",1)
institution = f'<span class="contact">{affiliation}</span>' if affiliation else ''
address = f'<span class="contact">{contact}</span>' if contact else ''
author = f'<p class="byline">{byline}{institution}{address}</p>' if byline else ''
markdown = title + "\n\n" + author + "\n" + body
start = markdown.index('The PDF embeds')
end = markdown.index('## References',start)
markdown = markdown[:start] + """The companion archive contains decisions, paired outcomes, source digests and expected results. With NumPy and SciPy, run `python results/audit.py` to reproduce the policy and verification tables or `python results/verify.py` for the verification analyses alone. Timing, collision attribution, API diagnostics and the Object pilot require additional records. Simulator replay and VLM queries require separate assets and services.

**AI assistance.** OpenAI ChatGPT and Codex assisted with drafting and editing the abstract and main text, preparing figures and writing analysis and verification scripts.

""" + markdown[end:]
parser = MarkdownIt("commonmark", {"html": True}).enable("table")
sections = []
for page in markdown.split("<!-- page -->"):
    body = parser.render(page.strip())
    if "../docs/assets/t3.png" in body:
        start = body.index('<p><img src="../docs/assets/t3.png"')
        caption = body.index("<p>", start + 3)
        end = body.index("</p>", caption)
        body = (
            body[:start]
            + """<figure class="views">
<div class="frames"><div class="view full"></div><div class="view target"></div><div class="view other"></div></div>
<div class="labels"><span>Full main view</span><span>Target window</span><span>Distractor window</span></div>
<figcaption>"""
            + body[caption + 3 : end]
            + "</figcaption></figure>"
            + body[end + 4 :]
        )
    sections.append("<section>" + body + "</section>")
css = """
@page {
 size: A4; margin: 19mm 20mm 17mm;
 @top-left {content: "ROBOT MANIPULATION    /    LIBERO";color:#287270;font: bold 8pt 'Liberation Sans';letter-spacing:1pt}
 @top-right {content: "Target-Centric Visual Routing";font:9pt 'Liberation Sans';color:#566876}
 @bottom-left {content:"PREPRINT";font:7.5pt 'Liberation Sans';color:#567080;letter-spacing:1.1pt}
 @bottom-right {content:counter(page) "   /   " counter(pages);color:#165e60;font: bold 9pt 'Liberation Sans'}
}
body {margin:0;color:#162c3a;font:11pt/1.36 'Liberation Serif',serif;}
section {break-before:page;border-top:1.5pt solid #18736e;padding-top:10pt}
section:first-child {break-before:auto}
h1,h2,h3,h4,th,td,figcaption,.labels,ol {font-family:'Liberation Sans',sans-serif}
h1,h2,h3,h4 {break-after:avoid;line-height:1.15;margin:13pt 0 6pt;color:#12334a}
section > :first-child {margin-top:0}
.byline {color:#086965;font:600 12pt/1.35 "Liberation Sans","Noto Sans CJK SC",sans-serif}
.contact {display:block;color:#415969;font:normal 10pt/1.4 "Liberation Sans"}
h1 {font-size:25pt;letter-spacing:-.55pt;max-width:97%}
h2 {font-size:16pt;color:#086965}
h3 {font-size:13pt}
h4 {font-size:11pt;color:#116964}
p {margin:0 0 7pt;orphans:2;widows:2}
strong {color:#12384c}
section:first-child h2:first-of-type + p {background:#eef7f6;padding:10pt 12pt;border-left:2pt solid #18736e}
code {font:9pt 'Liberation Mono';color:#145f63}
a {color:#09635f;text-underline-offset:2px}
table {width:100%;border-collapse:collapse;break-inside:avoid;margin:8pt 0 10pt;font-size:9.2pt;line-height:1.22;font-variant-numeric:tabular-nums}
td,th {text-align:left;padding:4.1pt 4pt;border-bottom:.55pt solid #cddcde}
th {background:#15455a;color:#fff}
tr:nth-child(even) {background:#eff5f6}
img {display:block;max-width:100%;margin:9pt auto 4pt}
p:has(img) {break-after:avoid}
p:has(img)+p,figcaption {font:9pt/1.3 'Liberation Sans';color:#385568}
figure {break-inside:avoid;margin:10pt 0}
.frames,.labels {display:flex;justify-content:space-between}
.view,.labels span {width:32%}
@media print {.views {width:74%;margin:8pt auto} .views .view {height:114pt}}
.view {height:154pt;background-image:url(../docs/assets/t3.png);background-repeat:no-repeat;background-size:100% 100%}
.target {background-size:418.41% 418.41%;background-position:52.69% 76.22%}
.other {background-size:416.67% 416.67%;background-position:0% 43.42%}
.labels {margin:4pt 0 6pt;text-align:center;font-size:9pt;font-weight:bold;color:#126863}
ol {font-size:9pt;line-height:1.18;padding-left:16pt;margin:7pt 0}
li {margin-bottom:4pt}
@media screen {
 body {background:#e8eef0;font-size:17px}
 section {max-width:760px;margin:14px auto;padding:clamp(14px,4vw,44px);background:white}
 .view {height:auto;aspect-ratio:1}
 table {display:block;overflow:auto;font-size:14px}
 ol {font-size:14px}
}
"""
html = (
    """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Target-Centric Visual Routing and Selective Identity Verification for Efficient Robot Manipulation</title>
<style>"""
    + css
    + "</style></head><body>"
    + "\n".join(sections)
    + "</body></html>\n"
)
if byline:
    html = html.replace("</head>", f'<meta name="author" content="{byline}"></head>')
assert not re.search(r'href="(?!https://)',html)
doc=HTML(string=html,base_url=str(paper)+"/").render()
assert len(doc.pages)==12, "Check pagination"
doc.write_pdf(out / "target-centric-routing-preprint.pdf")
if (assets / "preprint.pdf").is_file():
    (assets / "preprint.pdf").write_bytes((out / "target-centric-routing-preprint.pdf").read_bytes())
abstract = markdown.split("## Abstract",1)[1].split("## 1 ",1)[0].strip()
Path(__file__).with_name("abstract.txt").write_text(abstract.replace("×","x")+"\n")
