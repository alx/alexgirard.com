import json
import os
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

from scripts import radar

NOW = datetime(2026, 12, 14, 7, tzinfo=timezone.utc)
POST = dict(id="123", visibility="public", account={"acct": "alx"},
            reblog=None, in_reply_to_id=None, sensitive=False, spoiler_text="",
            created_at="2026-12-13T23:00:00.000Z",
            content='<p>🔖 AI &amp; GPU <a href="https://example.org/a">short</a></p>')
WATCH = dict(url="https://example.org/private", sectors=["hardware", "ai"],
             terms=["gpu"], notes={"ai": "Verify model size.", "hardware": "Check watts."})


class RadarTest(unittest.TestCase):
    def test_public_bookmarks_only(self):
        for change in (dict(visibility="unlisted"), dict(visibility="private"),
                       dict(reblog=True), dict(in_reply_to_id="1"), dict(sensitive=True),
                       dict(spoiler_text="CW"), dict(account={"acct": "other"}),
                       dict(content=POST["content"].replace("🔖", "")),
                       dict(content='🔖 AI <a href="javascript:alert(1)">bad</a>')):
            self.assertIsNone(radar.extract(POST | change))

    def test_sector_topics(self):
        def classify(title):
            return radar.extract(POST | dict(content=POST["content"].replace("AI &amp; GPU", title)))

        item = classify("We served DeepSeek across 11 GPUs in 7 countries")
        self.assertEqual(set(item["sectors"]), {"infra", "hardware", "ai"})
        self.assertEqual(set(item["tags"]), {"distributed-inference", "deepseek", "gpu", "decentralization"})
        self.assertEqual(classify("EduConnect piraté")["tags"], ["data-breaches"])
        self.assertEqual(classify("LiDAR Camera Module")["tags"], ["telemetry"])
        self.assertEqual(classify("International Cyber Digest on X: Robots")["sectors"], ["hardware"])
        self.assertIsNone(classify("A pirate game in a cyberpunk city"))

    def test_windows_and_tag_filters(self):
        def older(day):
            return POST | dict(id="456", created_at=f"2026-{day}T07:00:00Z",
                               content=POST["content"].replace("/a", "/b", 1))
        data = radar.snapshot([POST, older("11-30")], NOW)
        self.assertEqual(data["window_days"], 14)
        self.assertEqual(len(data["sectors"][1]["items"]), 2)
        self.assertFalse(radar.snapshot([older("11-29")], NOW)["sectors"][1]["items"])
        payload = radar.digest(data, WATCH | dict(tags=["gpu"]))
        self.assertEqual(payload["window_days"], 7)
        self.assertEqual(len(payload["items"]), 1)
        self.assertNotIn("/456", payload["memo_draft"])
        self.assertFalse(radar.digest(data, WATCH | dict(tags=["deepseek"]))["items"])
        with self.assertRaises(ValueError):
            radar.digest(data, WATCH | dict(tags=["typo"]))

    def test_pagination(self):
        from io import BytesIO
        pages = [BytesIO(json.dumps([p]).encode()) for p in
                 [POST, POST | dict(id="122", created_at="2026-12-01T10:00:00Z")]]
        with patch.object(radar, "urlopen", side_effect=pages) as get:
            self.assertEqual(list(radar.timeline(NOW.replace(day=10))), [POST])
            self.assertIn("max_id=123", get.call_args.args[0])

    def test_feeds_and_delivery(self):
        data = radar.snapshot([POST, POST | dict(id="122")], NOW)
        with TemporaryDirectory() as tmp, patch.object(radar, "DATA", Path(tmp)/"data.json"), \
                patch.object(radar, "FEEDS", Path(tmp)), patch.object(radar, "build_opener") as client:
            radar.publish(data)
            for key in radar.RULES:
                items = json.loads((Path(tmp)/f"{key}.json").read_text())["items"]
                xml = ET.parse(Path(tmp)/f"{key}.xml").findall("./channel/item")
                self.assertEqual(len(items), len(xml))
                if key in WATCH["sectors"]:
                    self.assertEqual(len(items), 1)
                    self.assertIn("gpu", items[0]["tags"])
                    self.assertIn("gpu", [x.text for x in xml[0].findall("category[@domain]")])
                    self.assertEqual(xml[0].findtext("title"), "AI & GPU")
            with patch.dict(os.environ, RADAR_WATCHLISTS=json.dumps([WATCH])):
                radar.deliver()
            payload = json.loads(client.return_value.open.call_args.args[0].data)
            self.assertEqual(len(payload["items"]), 1)
            self.assertIn("Check watts.", payload["memo_draft"])
            self.assertNotIn("Check watts.", radar.DATA.read_text())
            self.assertFalse(radar.digest(data, WATCH | dict(terms=["unmatched"]))["items"])
            data["as_of"] = "2026-12-15 07:00"
            self.assertNotIn("memo_draft", radar.digest(data, WATCH))
