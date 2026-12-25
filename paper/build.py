"""Build the HTML and both PDF copies from paper.md with markdown-it-py and WeasyPrint."""

import shutil
from pathlib import Path
from markdown_it import MarkdownIt
from weasyprint import Attachment, HTML

paper = Path(__file__).resolve().parent
assets = paper.parent / "docs/assets"
markdown = (paper / "paper.md").read_text(encoding="utf-8")
title, body = markdown.split("\n", 1)
markdown = (title + '\n\n<p class="byline">Ke Meng (孟轲)'
            '<span>Independent Researcher, China</span>'
            '<span>hashot1@gmail.com</span></p>\n' + body)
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
 @bottom-left {content:"EMPIRICAL STUDY";font:7.5pt 'Liberation Sans';color:#567080;letter-spacing:1.1pt}
 @bottom-right {content:counter(page) "   /   " counter(pages);color:#165e60;font: bold 9pt 'Liberation Sans'}
}
body {margin:0;color:#162c3a;font:11pt/1.36 'Liberation Serif',serif;}
section {break-before:page;border-top:1.5pt solid #18736e;padding-top:10pt}
section:first-child {break-before:auto}
h1,h2,h3,h4,th,td,figcaption,.labels,ol {font-family:'Liberation Sans',sans-serif}
h1,h2,h3,h4 {break-after:avoid;line-height:1.15;margin:13pt 0 6pt;color:#12334a}
section > :first-child {margin-top:0}
.byline {color:#086965;font:600 12pt/1.35 "Liberation Sans","Noto Sans CJK SC",sans-serif}
.byline span {display:block;color:#415969;font:normal 10pt/1.4 "Liberation Sans"}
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
ol {font-size:9pt;line-height:1.23;padding-left:16pt;margin:7pt 0}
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
<meta name="author" content="Ke Meng (孟轲)">
<title>Target-Centric Visual Routing and Selective Identity Verification for Efficient Robot Manipulation</title>
<style>"""
    + css
    + "</style></head><body>"
    + "\n".join(sections)
    + "</body></html>\n"
)
(paper / "paper.html").write_text(html, encoding="utf-8")
# Embed the files so the paper remains usable without a public hosting URL.
archive = assets / "results.zip"
bib = paper / "references.bib"
pdf_html = html
for href, label in (
    ("../results/README.md", "audit guide"),
    ("../docs/assets/results.zip", archive.name),
    ("references.bib", bib.name),
):
    pdf_html = pdf_html.replace(f'<a href="{href}">{label}</a>', label)
attachments = [
    Attachment(filename=str(path), name=path.name, description=description)
    for path, description in [
        (archive, "Rollout data and analysis scripts"),
        (bib, "BibTeX references"),
    ]
]
HTML(string=pdf_html, base_url=str(paper) + "/").write_pdf(
    paper / "paper.pdf", attachments=attachments
)
shutil.copyfile(paper / "paper.pdf", assets / "paper.pdf")
shutil.copyfile(bib, assets / bib.name)
