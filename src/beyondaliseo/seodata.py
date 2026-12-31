"""Optional measured data from DataForSEO. Paid, opt-in, and one request per command."""

from __future__ import annotations

import base64
import http.client
import json
import os
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from .engine import write_csv, write_json
from .network import normalize_url, utcnow

LIVE = "https://api.dataforseo.com/v3/"
SANDBOX = "https://sandbox.dataforseo.com/v3/"
MAX_RESPONSE = 20_000_000
ENDPOINTS = {
    "keywords": "keywords_data/google_ads/search_volume/live",
    "rankings": "dataforseo_labs/google/ranked_keywords/live",
    "backlinks": "backlinks/summary/live",
}
NOTES = {
    "keywords": "Google Ads monthly averages. Similar keywords can share one combined volume.",
    "rankings": "Positions from the provider's stored results, not a live search. "
    "Estimated visits are modelled, not analytics data.",
    "backlinks": "Counts cover the provider's own link index. Its rank is not DA or DR.",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward the account credentials to another address."""

    def redirect_request(self, *args, **kwargs):
        return None


def bare_domain(value):
    url = normalize_url(value if "://" in value else "https://" + value)
    if not url:
        raise ValueError("Provide a valid domain or page URL.")
    return urlsplit(url).hostname.removeprefix("www.")


def build_task(kind, keywords=(), target="", location="", language="", limit=100):
    if kind == "keywords":
        words = list(dict.fromkeys(k.strip().lower() for k in keywords if k.strip()))
        if not 1 <= len(words) <= 1000:
            raise ValueError("Supply between 1 and 1000 keywords.")
        bad = [k for k in words if len(k) > 80 or len(k.split()) > 10]
        if bad:
            raise ValueError("Keywords allow 80 characters and 10 words: " + bad[0][:80])
        task = {"keywords": words}
    elif kind == "rankings":
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Choose a limit between 1 and 1000.")
        task = {"target": bare_domain(target), "limit": limit, "item_types": ["organic"]}
    elif kind == "backlinks":
        if location or language:
            raise ValueError("Backlink summaries do not use a location or language.")
        return {"target": bare_domain(target), "rank_scale": "one_hundred"}
    else:
        raise ValueError("Unknown data request.")
    if location:
        task["location_name"] = location
    if language:
        task["language_name"] = language
    return task


def request(url, task, login, password, timeout=60):
    token = base64.b64encode(f"{login}:{password}".encode()).decode()
    req = urllib.request.Request(
        url,
        data=json.dumps([task]).encode(),
        headers={"Authorization": "Basic " + token, "Content-Type": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(
        NoRedirect, urllib.request.HTTPSHandler(context=ssl.create_default_context())
    )
    try:
        with opener.open(req, timeout=timeout) as response:
            body = response.read(MAX_RESPONSE + 1)
    except urllib.error.HTTPError as exc:
        reason = "Check the login and password." if exc.code == 401 else "No data was returned."
        raise ValueError(f"DataForSEO answered HTTP {exc.code}. {reason}") from None
    except (OSError, http.client.HTTPException) as exc:
        # The provider may have accepted the request, so never repeat it automatically.
        raise ValueError(
            f"DataForSEO connection failed ({type(exc).__name__}). It was not retried; "
            "check your account before running it again."
        ) from None
    if len(body) > MAX_RESPONSE:
        raise ValueError("DataForSEO response is too large.")
    try:
        return json.loads(body)
    except ValueError:
        raise ValueError("DataForSEO returned something other than JSON.") from None


def parse(kind, payload):
    """Return rows, the recorded cost and the total available, or raise the provider's error."""
    if not isinstance(payload, dict):
        raise ValueError("Unexpected DataForSEO response.")
    task = (payload.get("tasks") or [{}])[0]
    for level in (payload, task):
        if level.get("status_code") != 20000:
            raise ValueError(
                f"DataForSEO error {level.get('status_code')}: {level.get('status_message')}"
            )
    results = [r for r in task.get("result") or [] if r]
    total = None
    if kind == "keywords":
        fields = ("keyword", "search_volume", "competition", "competition_index", "cpc")
        rows = [{k: r.get(k) for k in fields} for r in results]
    elif kind == "rankings":
        total = results[0].get("total_count") if results else 0
        rows = []
        for item in (results[0].get("items") or []) if results else []:
            data = item.get("keyword_data") or {}
            info = data.get("keyword_info") or {}
            hit = (item.get("ranked_serp_element") or {}).get("serp_item") or {}
            rows.append(
                {
                    "keyword": data.get("keyword"),
                    "position": hit.get("rank_group"),
                    "search_volume": info.get("search_volume"),
                    "estimated_visits": hit.get("etv"),
                    "url": hit.get("url"),
                }
            )
    else:
        fields = (
            "target",
            "backlinks",
            "referring_main_domains",
            "referring_domains",
            "broken_backlinks",
            "rank",
            "backlinks_spam_score",
        )
        rows = [{k: r.get(k) for k in fields} for r in results]
    return rows, payload.get("cost"), total


def fetch(kind, out, confirm_paid=False, sandbox=False, send=request, **options):
    task = build_task(kind, **options)
    url = (SANDBOX if sandbox else LIVE) + ENDPOINTS[kind]
    if not (confirm_paid or sandbox):
        return {
            "status": "preview",
            "would_send": task,
            "endpoint": url,
            "note": "Nothing was sent. This request is billed to your DataForSEO account. "
            "Add --confirm-paid to send it, or --sandbox for free dummy data.",
        }
    login, password = os.getenv("DATAFORSEO_LOGIN"), os.getenv("DATAFORSEO_PASSWORD")
    if not login or not password:
        raise ValueError("Set DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD in your environment.")
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Choose a new output folder.")
    # Prepare the folder first: a paid answer must not be lost to a write error.
    out.mkdir(parents=True, exist_ok=True)
    payload = send(url, task, login, password)
    write_json(out / "response.json", payload)
    rows, cost, total = parse(kind, payload)
    result = {
        "status": "completed",
        "kind": kind,
        "source": "DataForSEO sandbox (dummy data)" if sandbox else "DataForSEO",
        "dummy_data": sandbox,
        "captured_at": utcnow(),
        "request": task,
        "cost_usd": cost,
        "rows": len(rows),
        "total_available": total,
        "note": ("DUMMY DATA. Do not report these numbers. " if sandbox else "") + NOTES[kind],
    }
    write_json(out / "data.json", {**result, "data": rows})
    write_csv(out / "data.csv", list(rows[0]) if rows else ["no_results"], rows)
    return {**result, "out": str(out)}


def add_command(sub):
    p = sub.add_parser(
        "data", help="Optional paid DataForSEO lookup: search volumes, rankings or backlinks."
    )
    p.add_argument("kind", choices=sorted(ENDPOINTS))
    p.add_argument("--keyword", action="append", default=[])
    p.add_argument("--keywords-file", type=Path, help="Text file with one keyword per line.")
    p.add_argument("--target", default="", help="Domain for rankings or backlinks.")
    p.add_argument("--location", default="", help='For example "United Kingdom". Default: all.')
    p.add_argument("--language", default="", help='For example "English".')
    p.add_argument("--limit", type=int, default=100, help="Maximum ranking rows.")
    p.add_argument("--confirm-paid", action="store_true", help="Send one billed request.")
    p.add_argument("--sandbox", action="store_true", help="Free dummy data for testing.")
    p.add_argument("--out", type=Path, required=True)


def execute(args):
    if args.confirm_paid and args.sandbox:
        raise ValueError("Choose --confirm-paid or --sandbox, not both.")
    keywords = list(args.keyword)
    if args.keywords_file:
        keywords += args.keywords_file.read_text(encoding="utf-8-sig").splitlines()
    if args.kind == "keywords" and args.target:
        raise ValueError("Search volumes use --keyword, not --target.")
    if args.kind != "keywords" and (keywords or not args.target):
        raise ValueError(f"The {args.kind} lookup needs --target only.")
    return fetch(
        args.kind,
        args.out,
        args.confirm_paid,
        args.sandbox,
        keywords=keywords,
        target=args.target,
        location=args.location,
        language=args.language,
        limit=args.limit,
    )
