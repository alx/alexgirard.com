"""Generate public feeds, then optionally deliver private watchlists after deploy."""
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

PROFILE = "https://mastodon.tetaneutral.net/@alx"
API = "https://mastodon.tetaneutral.net/api/v1/accounts/28695/statuses?limit=40&exclude_replies=true&exclude_reblogs=true"
DATA = Path("data/radar.json")
FEEDS = Path("static/radar")
PUBLIC_DAYS = 14
DIGEST_DAYS = 7

# Keep feed IDs stable. Each matching topic also selects its parent sector.
RULES = {
    "infra": ("Software & Digital Infrastructure", "Logiciels et infrastructure numérique", {
        "sovereignty": r"sovereign\w*|souverain\w*|self.host\w*|auto.héberg\w*|offline|hors ligne",
        "open-source": r"open weights|open[ -]source|logiciels? libres?",
        "hosting": r"cloud|datacenters?|data cent(?:er|re)s?|servers?|serveurs?|cloudflare|ovh|hosting|hébergement",
        "systems": r"linux|kubernetes|home assistant|docker|containers?|sandbox|operating systems?|firmware",
        "networking": r"dns|tcp|networking|nostr|protocols?|protocoles?",
        "decentralization": r"peer.to.peer|decentrali[sz]ation|décentralisation|gpus? in [0-9]+ countries",
        "distributed-inference": r"distributed inference|inférence distribuée|served .{1,100} across [0-9]+ gpus?",
        "local-ai": r"local inference|on.device|local models?|inférence locale",
        "databases": r"databases?|postgres\w*|sqlite",
        "developer-tools": r"programming languages?|code review|review code|developer tools?|git|php|rust|python|javascript|typescript|compilers?|webassembly|wasm|webgpu",
    }),
    "ai": ("AI & Automation", "IA et automatisation", {
        "artificial-intelligence": r"ai|ia|intelligence artificielle",
        "language-models": r"llms?|llama\w*|qwen\w*|language models?|localllama|modèles? de langage",
        "agents": r"agentic|ai agents?|agents? ia|coding agents?|agent swarms?",
        "automation": r"automation|automatisation|automated workflows?",
        "generative-media": r"midjourney|stable ?diffusion|generative video|clonage de voix",
        "multimodal": r"multimodal[a-z]*|vision.language models?",
        "inference": r"inference|inférence",
        "deepseek": r"deepseek",
        "openai": r"gpt\w*|codex|openai|chatgpt",
        "anthropic": r"claude|anthropic",
        "gemini": r"gemini",
    }),
    "hardware": ("Hardware, Robotics & Industry", "Matériel, robotique et industrie", {
        "gpu": r"gpus?",
        "semiconductors": r"cpus?|chips?|semiconductors?|fpga|pentium|transistors?",
        "telemetry": r"sensors?|capteurs?|telemetry|télémétrie|ads.b|lidar|radars?|cameras?|caméras?",
        "electronics": r"hardware|embedded|raspberry pi|arduino|circuits?|electronics|esp32|microcontrollers?|pcbs?|batteries|battery|batterie",
        "interfaces": r"claviers?|keyboards?|wearables?|headsets?|vr glasses|laptops?|thinkpad|neuralink",
        "robotics": r"robotics|robots?|robotique|drones?|autonomous vehicles?|waymo",
        "manufacturing": r"3d print\w*|impression 3d|(?<!software )factories|manufacturing|usines?|industrial|industriel\w*|plotters?",
        "aerospace": r"airbus|satellites?|spacecraft|spacex|starship|aviation|aerospace|aéronautique",
    }),
    "policy": ("Security, Privacy & Governance", "Sécurité, vie privée et gouvernance", {
        "regulation": r"policy|policies|regulations?|réglementation|legislation|législation|gdpr|rgpd|parliament|parlement|senate|sénat|loi|ai act|kids act|copyright|antitrust|european commission|watchdog|governance|gouvernance",
        "security": r"security|cyber(?:security|sécurité|attack\w*)?|sécurité|encryption|chiffrement|end.to.end encryption|e2e verify|hacks?|hacked|hacking|malware|ransomware|phishing|skimmers?|hijack\w*|scams?|fraude|supply chain attack",
        "privacy": r"privacy|vie privée|surveillance|data brokers?|anonymity|data protection|données personnelles",
        "data-breaches": r"breach\w*|data leaks?|fuite de données|piraté\w*|data theft|piratage",
        "vulnerabilities": r"vulnerabilit\w*|vulnérabilit\w*|failles?|cve",
        "ai-safety": r"prompt injection|jailbreak\w*|rogue agents?|ai safety|risk reports?",
        "digital-rights": r"digital rights|censorship|censure|nsa|age verification|droits numériques|contrôle parental",
    }),
}
TOPICS = {tag: re.compile(r"\b(?:" + pattern + r")\b", re.I)
          for _, _, group in RULES.values() for tag, pattern in group.items()}


class Bookmark(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.links = []
        self.anchor = False

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.anchor = True
            url = dict(attrs).get("href") or ""
            parsed = urlsplit(url)
            if parsed.scheme in ("https", "http") and parsed.hostname and not parsed.username:
                if parsed.hostname != "mastodon.tetaneutral.net":
                    self.links.append(url)
        elif tag in ("p", "br"):
            self.text.append(" ")

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor = False

    def handle_data(self, data):
        if not self.anchor:
            self.text.append(data)


def extract(post):
    if (post["visibility"] != "public" or post["account"]["acct"] != "alx"
            or post["reblog"] or post["in_reply_to_id"] or post["sensitive"]
            or post["spoiler_text"] or not post["id"].isdigit()):
        return
    parser = Bookmark()
    parser.feed(post["content"])
    text = " ".join("".join(parser.text).split())
    if not text.startswith("🔖") or not parser.links:
        return
    url = parser.links[-1]
    title = text[1:].strip() or urlsplit(url).hostname
    subject = re.sub(r"^.{1,80} on X: ", "", title)
    tags = [tag for tag, pattern in TOPICS.items() if pattern.search(subject)]
    sectors = [key for key, (_, _, group) in RULES.items() if group.keys() & tags]
    if tags:
        return dict(title=title[:280], url=url, source=f"{PROFILE}/{post['id']}",
                    published=post["created_at"], sectors=sectors, tags=tags)


def timeline(start):
    cursor = ""
    for _ in range(50):
        for attempt in range(3):
            try:
                with urlopen(API + cursor, timeout=25) as response:
                    page = json.load(response)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if not isinstance(page, list):
            raise ValueError("Invalid timeline")
        if not page:
            return
        for post in page:
            if datetime.fromisoformat(post["created_at"]) < start:
                return
            yield post
        cursor = "&max_id=" + str(int(page[-1]["id"]))
    raise RuntimeError("Pagination limit reached before start of public window")


def snapshot(posts, now):
    unique = {}
    start = now - timedelta(days=PUBLIC_DAYS)
    for post in posts:
        if not start <= datetime.fromisoformat(post["created_at"]) <= now:
            continue
        item = extract(post)
        if item:
            unique.setdefault(item["url"], item)
    sectors = [dict(id=key, en=en, fr=fr,
                    items=[i for i in unique.values() if key in i["sectors"]])
               for key, (en, fr, _) in RULES.items()]
    return dict(as_of=now.strftime("%Y-%m-%d %H:%M:%S"), sectors=sectors, window_days=PUBLIC_DAYS)


def publish(data):
    FEEDS.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(data))
    for sector in data["sectors"]:
        key = sector["id"]
        (FEEDS / f"{key}.json").write_text(json.dumps(dict(as_of=data["as_of"], window_days=PUBLIC_DAYS, **sector)))
        rss = ET.Element("rss", version="2.0")
        channel = ET.SubElement(rss, "channel")
        ET.SubElement(channel, "title").text = "Alex Girard · " + sector["en"]
        ET.SubElement(channel, "link").text = "https://alexgirard.com/radar/"
        ET.SubElement(channel, "description").text = f"Public bookmarks from the last {PUBLIC_DAYS} days"
        for item in sector["items"]:
            node = ET.SubElement(channel, "item")
            ET.SubElement(node, "title").text = item["title"]
            ET.SubElement(node, "link").text = item["url"]
            ET.SubElement(node, "guid").text = item["source"]
            ET.SubElement(node, "pubDate").text = format_datetime(datetime.fromisoformat(item["published"]))
            for tag in item["sectors"]:
                ET.SubElement(node, "category").text = tag
            for topic in item["tags"]:
                ET.SubElement(node, "category", domain="https://alexgirard.com/radar/topics").text = topic
        ET.ElementTree(rss).write(FEEDS / f"{key}.xml", encoding="utf-8", xml_declaration=True)


def digest(data, watch):
    keys = set(watch["sectors"])
    terms = watch.get("terms", [])
    if not keys or keys - RULES.keys() or not isinstance(terms, list):
        raise ValueError("Invalid watchlist")
    tags = watch.get("tags", [])
    if not isinstance(tags, list) or set(tags) - TOPICS.keys():
        raise ValueError("Invalid topic tags")
    day = datetime.fromisoformat(data["as_of"]).replace(tzinfo=timezone.utc)
    start = day - timedelta(days=DIGEST_DAYS)
    hits = {}
    for sector in data["sectors"]:
        if sector["id"] in keys:
            for item in sector["items"]:
                if datetime.fromisoformat(item["published"]) < start:
                    continue
                if tags and not set(tags).intersection(item["tags"]):
                    continue
                if not terms or any(t.casefold() in item["title"].casefold() for t in terms):
                    hits[item["source"]] = item
    items = sorted(hits.values(), key=lambda i: i["published"], reverse=True)
    result = dict(as_of=data["as_of"], window_days=DIGEST_DAYS, items=items)
    if day.weekday() == 0:
        memo = [f"Weekly research draft · {day.date()}",
                f"{len(items)} distinct bookmarks. Counts measure curation only."]
        for sector in data["sectors"]:
            selected = [i for i in items if sector["id"] in i["sectors"]]
            if selected and sector["id"] in keys:
                memo.append(f"{sector['en']} ({len(selected)}) · {selected[0]['title']}\n"
                            f"{selected[0]['source']}\n{watch['notes'][sector['id']]}")
        for item in (i for i in items if len(i["sectors"]) > 1):
            overlap = " × ".join(RULES[k][0] for k in item["sectors"])
            memo.append(f"Cross-sector lead · {overlap} · {item['title']}\n{item['url']}")
            break
        result["memo_draft"] = "\n\n".join(memo)
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def deliver():
    data = json.loads(DATA.read_text())
    failed = []
    for index, watch in enumerate(json.loads(os.getenv("RADAR_WATCHLISTS") or "[]")):
        try:
            dest = urlsplit(watch["url"])
            if dest.scheme != "https" or not dest.hostname or dest.username:
                raise ValueError
            # Validate operator-written commentary before the first Monday.
            if not all(watch["notes"][k].strip() for k in watch["sectors"]):
                raise ValueError
            body = json.dumps(digest(data, watch)).encode()
            request = Request(watch["url"], data=body, headers={
                "Content-Type": "application/json",
                "Idempotency-Key": f"radar-{data['as_of'][:10]}-{index}"})
            with build_opener(NoRedirect).open(request, timeout=15):
                pass
        except Exception:
            failed.append(index)  # Never print secret URLs or client terms.
    if failed:
        raise RuntimeError(f"Check watchlist entries {failed}")


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        now = datetime.now(timezone.utc).replace(microsecond=0)
        publish(snapshot(timeline(now - timedelta(days=PUBLIC_DAYS)), now))
    elif sys.argv[1:] == ["deliver"]:
        deliver()
    else:
        sys.exit("Usage: radar.py build|deliver")
