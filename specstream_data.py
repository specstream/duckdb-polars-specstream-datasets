"""SpecStream's ready lists for analysis, standard library only.

    catalog()                        no key: every family of lists, with its list and row counts
    family("funders")                no key: every list in one family, with rows, price and period
    sample_csv("/data/grants")       no key: the 10 newest rows of a list as CSV bytes
    rows("/data/grants", max_cents=0)               key: prices the rows waiting, charges nothing
    rows("/data/grants", max_cents=300, since="2026-11-01")   key: rows as dicts, up to $3

`rows` reads SPECSTREAM_API_KEY (Agents & API at https://specstream.ai/workspace) and never spends more than
max_cents. A row costs 5 cents the first time your account takes it; a row it had comes again free.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

SITE = "https://specstream.ai"
API = "https://api.specstream.ai"
USER_AGENT = "duckdb-polars-specstream-datasets/1.0"


class SpecStreamError(RuntimeError):
    def __init__(self, status: int, message: str):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status


def _get(url: str, params: dict | None = None, key: str | None = None, accept: str = "application/json") -> bytes:
    query = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v not in (None, "", False)})
    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    request = urllib.request.Request(f"{url}{'?' + query if query else ''}", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=90) as reply:
            return reply.read()
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        try:
            detail = json.loads(body).get("error")
            message = detail.get("message") if isinstance(detail, dict) else detail
        except (ValueError, AttributeError):
            message = None
        raise SpecStreamError(error.code, message or body[:200] or error.reason) from None


def catalog() -> list[dict]:
    """Every family of ready lists: family, name, path, lists, rows, min_price_usd, max_price_usd. Free."""
    return json.loads(_get(f"{SITE}/data/lists.json"))["families"]


def family(name: str) -> list[dict]:
    """Every list in one family: title, page, rows, price_usd, period, updated, feed_usd_month. Free."""
    lists = json.loads(_get(f"{SITE}/data/lists/{name}.json"))["lists"]
    for item in lists:
        item.pop("columns", None)
        item.pop("checkout", None)
        item["page"] = (item.get("page") or "").replace(SITE, "")
    return lists


def sample_csv(page: str) -> bytes:
    """The 10 newest rows of a list as CSV, with the list's own column names. Free, no key."""
    return _get(f"{API}/v1/data/lists/sample", {"page": page, "format": "csv"}, accept="text/csv")


def rows(page: str, max_cents: int, since: str = "", new_only: bool = False, limit: int = 100) -> list[dict] | dict:
    """Rows dated on or after `since`, oldest first, following the cursor until max_cents is spent.
    With max_cents=0 nothing is charged and the reply prices what waits (rows_waiting, price_cents_all)."""
    key = os.environ.get("SPECSTREAM_API_KEY", "")
    if not key:
        raise SystemExit("Set SPECSTREAM_API_KEY. Create a key under Agents & API at https://specstream.ai/workspace")
    params = {"page": page, "since": since, "limit": limit, "new_only": "true" if new_only else ""}
    if max_cents == 0:
        return json.loads(_get(f"{API}/v1/data/lists/rows", {**params, "max_cents": 0}, key))
    out: list[dict] = []
    spent, cursor = 0, ""
    while spent < max_cents:
        try:
            reply = json.loads(_get(f"{API}/v1/data/lists/rows", {**params, "max_cents": max_cents - spent, "cursor": cursor}, key))
        except SpecStreamError as error:
            if error.status == 402 and out:  # the next page costs more than what is left of max_cents
                break
            raise
        columns = reply.get("columns") or []
        for row in reply.get("rows") or []:
            row = dict(zip(columns, row)) if isinstance(row, list) else row
            out.append({k: v for k, v in row.items() if not k.startswith("_")})
        spent += reply.get("price_cents") or 0
        cursor = reply.get("next_cursor") or ""
        if not cursor:
            break
    return out
