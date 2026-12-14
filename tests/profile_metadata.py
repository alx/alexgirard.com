"""Run after hugo --minify."""
import json
import re
from pathlib import Path

for lang, prefix in [('en',''),('fr','fr')]:
    html = (Path('public') / prefix / 'index.html').read_text()
    objects = [json.loads(v) for v in re.findall(
        r'<script type="?application/ld\+json"?>(.*?)</script>', html, re.S)]
    person, = [v for v in objects if v['@type'] == 'Person']
    profile, = [v for v in objects if v['@type'] == 'ProfilePage']
    assert profile['mainEntity']['@id'] == person['@id']
    assert profile['inLanguage'] == lang
    assert f'profile-{lang}.png' in html
