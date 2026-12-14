"""Generate social preview cards with Playwright Chromium from the repository root."""
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(viewport={"width": 1200, "height": 630})
    for lang, role, focus in [
        ("en", "Senior Software Engineer", "Applied AI · Computer vision · Infrastructure"),
        ("fr", "Ingénieur logiciel senior", "IA appliquée · Vision par ordinateur · Infrastructure"),
    ]:
        page.set_content(f"""
        <style>
          body {{background:#182334;color:#fff;font:32px Arial,sans-serif;
                 margin:0;padding:72px 84px;border-left:20px solid #ee694e}}
          b {{color:#ff997e;letter-spacing:2px}}
          h1 {{font-size:88px;letter-spacing:-3px;margin:72px 0 42px;line-height:1}}
          p {{margin:14px 0;color:#e3eaf5}}
        </style>
        <b>alexgirard.com</b>
        <h1>Alexandre<br>Girard Davila</h1>
        <b>{role}</b><p>{focus}</p>""")
        page.screenshot(path=f"static/profile-{lang}.png")
    browser.close()
