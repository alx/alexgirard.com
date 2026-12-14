"""Run from repo root with Playwright and Chromium after editing static/resume*.json."""
import json
import os
from html import escape
from pathlib import Path
from playwright.sync_api import sync_playwright

STATIC = Path("static")
STYLE = """
body {font:16px/1.45 Arial,sans-serif;color:#17283b;max-width:760px;margin:auto;padding:2rem}
h1 {font-size:2em;line-height:1.1;margin:0}
h2 {font-size:1.13em;color:#913321;border-bottom:1px solid #ccc;margin:1em 0 .4em}
h3,p {font-size:1em;margin:.25em 0}
a {color:#185670;overflow-wrap:anywhere}
article {break-inside:avoid;margin:.65em 0}
nav {margin-bottom:2em}
@page {size:A4;margin:13mm 15mm}
@media print {body {padding:0;font:10pt/1.26 Arial,sans-serif}nav {display:none}a {text-decoration:none}}
"""


def render(browser, fr):
    suffix = "-fr" if fr else ""
    lang = "fr" if fr else "en"
    stem = "resume" + suffix
    pdf = "Alex_Girard_" + stem + ".pdf"
    data = json.loads((STATIC / (stem + ".json")).read_text())
    b = data["basics"]
    name = escape(b["name"])
    email = escape(b["email"])
    other = "resume.html" if fr else "resume-fr.html"
    parts = [f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} | {escape(b['label'])}</title><style>{STYLE}</style></head>
<body><nav><a href="{pdf}" download>PDF</a> · <a href="{stem}.json">JSON</a> ·
<a href="{other}">{'English' if fr else 'Français'}</a></nav>
<main><h1>{name}</h1><p><strong>{escape(b['label'])}</strong></p>"""]
    links = [f'<a href="mailto:{email}">{email}</a>', f'<a href="{escape(b["url"])}">alexgirard.com</a>']
    links += [f'<a href="{escape(p["url"])}">{escape(p["network"])}</a>' for p in b["profiles"]]
    parts.append('<p>' + ' · '.join(links) + '</p>')
    parts.append(f'<p>{escape(b["summary"])}</p>')
    parts.append('<h2>Expérience</h2>' if fr else '<h2>Experience</h2>')
    for job in data["work"]:
        end = job.get("endDate", "en cours" if fr else "present")
        parts.append(f"""<article><h3>{escape(job['position'])} · {escape(job['name'])}</h3>
<p>{escape(job['startDate'])} – {escape(end)}</p><p>{escape(job['summary'])}</p></article>""")
    parts.append('<h2>Compétences</h2>' if fr else '<h2>Skills</h2>')
    for skill in data["skills"]:
        parts.append(f'<p><strong>{escape(skill["name"])}</strong> · {escape(", ".join(skill["keywords"]))}</p>')
    parts.append('<p>' + ' · '.join(escape(p["language"] + ' (' + p["fluency"] + ')') for p in data["languages"]) + '</p>')
    parts.append('<h2>Formation</h2>' if fr else '<h2>Education</h2>')
    for item in data["education"]:
        parts.append('<p>' + ' · '.join(escape(item[k]) for k in ('institution','area','studyType','startDate','endDate')) + '</p>')
    parts.append('<h2>Projets</h2>' if fr else '<h2>Projects</h2>')
    for p in data["projects"]:
        parts.append(f'<p><a href="{escape(p["url"])}">{escape(p["name"])}</a> · {escape(p["description"])}</p>')
    parts.append('</main></body></html>')
    html = STATIC / (stem + '.html')
    html.write_text('\n'.join(parts) + '\n')
    page = browser.new_page()
    page.goto(html.resolve().as_uri())
    page.pdf(path=STATIC / pdf, prefer_css_page_size=True, tagged=True)
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        for french in (False, True):
            render(browser, french)
        browser.close()
