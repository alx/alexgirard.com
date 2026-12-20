# Research radar

The Pages workflow refreshes on pushes to main, manual runs and daily at 06:23 UTC.
A failed API request after retries stops publication, leaving the last deployment live.
Run with Python 3.11+ from the repository root.

    python3 -m unittest discover -s tests -p test_radar.py
    python3 scripts/radar.py build
    hugo --minify

Inspect /radar/ and /fr/radar/. Public feeds live at /radar/{infra,ai,hardware,policy}.{json,xml}.
The public 14-day window uses publication time. Only public, non-sensitive original
🔖 bookmarks by @alx qualify. We use the last external link, keep the newest
exact URL match and tag using English and French title keywords. Unmatched
posts are omitted. No linked articles are fetched. Check claims against primary
sources before using them in a client memo. Removal from the timeline takes
effect on the next successful build. Copies can remain in deployment history.

## Private pilot

Agree scope and payment directly with the customer. Public feeds are free.
Add an Actions repository secret named RADAR_WATCHLISTS containing a JSON
array like this, one entry per private HTTPS receiver you control.

    [{
      "url": "https://example.org/replace-with-private-receiver",
      "sectors": ["ai", "hardware"],
      "tags": ["gpu", "local-ai", "distributed-inference"],
      "notes": {
        "ai": "Compare offline latency on the target model before budgeting for hosted inference.",
        "hardware": "Ask for sustained power draw at the proposed batch size."
      }
    }]

Only scheduled runs send data. Without the secret there is no delivery.
Each receiver gets a rolling seven-day JSON snapshot with as_of (UTC),
window_days and items. Match any selected sector. Optional filters narrow those matches.
If tags are provided, at least one must match exactly. If terms are provided,
at least one must match a case-insensitive title substring. Both filters apply
when both are configured. Omit both to take all sector matches.
Topic IDs are the keys inside each sector in scripts/radar.py. JSON items
carry sectors and tags separately. RSS topic categories carry a domain attribute.
For example, selecting ai with the gpu tag finds AI bookmarks mentioning GPUs.
The public pages show three links per sector with the rest expandable.
Deduplicate on source
when ingesting. Empty arrays are valid. A failed receiver fails the delivery
step after deploy. Reruns can repeat requests, so honor Idempotency-Key.

Monday adds memo_draft with counts, leads and your sector notes. Update those
notes for each mandate. Review the draft privately, verify evidence, add
client-specific implications and send the finished memo manually. Keep URLs,
client names and notes out of Git. No billing, authentication portal or
automatic forwarding to clients is included.
