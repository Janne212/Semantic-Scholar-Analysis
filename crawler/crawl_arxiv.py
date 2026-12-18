import re
import xml.etree.ElementTree as ET
from datetime import timedelta

from crawler.common import (
    ARXIV_API, ARXIV_MONTHS, ARXIV_PAGE, ARXIV_PRIMARY, ARXIV_QUERY, ARXIV_WINDOW_MAX,
    RAW_ARXIV, RAW_ARXIV_S2, S2_FIELDS,
    arxiv_client, flat_tldr, log, month_bounds, months, read_jsonl, record, s2_client, s2_lookup, write_jsonl,
)

NS = {
    "a": "http://www.w3.org/2005/Atom",
    "x": "http://arxiv.org/schemas/atom",
    "o": "http://a9.com/-/spec/opensearch/1.1/",
}


def clean(text):
    return " ".join((text or "").split())


def parse(entry):
    raw_id = entry.findtext("a:id", "", NS).rsplit("/abs/", 1)[-1]
    primary = entry.find("x:primary_category", NS)
    return {
        "arxiv_id": re.sub(r"v\d+$", "", raw_id),
        "title": clean(entry.findtext("a:title", "", NS)),
        "abstract": clean(entry.findtext("a:summary", "", NS)),
        "published": entry.findtext("a:published", "", NS),
        "updated": entry.findtext("a:updated", "", NS),
        "authors": [clean(a.findtext("a:name", "", NS)) for a in entry.findall("a:author", NS)],
        "primary_category": primary.get("term") if primary is not None else None,
        "categories": [c.get("term") for c in entry.findall("a:category", NS)],
        "doi": clean(entry.findtext("x:doi", "", NS)) or None,
        "journal_ref": clean(entry.findtext("x:journal_ref", "", NS)) or None,
    }


def fetch(client, query, start):
    params = {"search_query": query, "start": start, "max_results": ARXIV_PAGE,
              "sortBy": "submittedDate", "sortOrder": "ascending"}
    for _ in range(5):
        root = ET.fromstring(client.request("GET", ARXIV_API, params=params).content)
        total = int(root.findtext("o:totalResults", "0", NS))
        entries = [parse(e) for e in root.findall("a:entry", NS)]
        if any(e["title"] == "Error" for e in entries):
            raise RuntimeError(f"arXiv error: {entries[0]['abstract']}")
        if entries or start >= total:
            return total, entries
        log.warning("empty page at start=%d, retry", start)
    raise RuntimeError(f"arXiv kept returning empty pages: {query} start={start}")


def crawl_window(client, first, last):
    query = f"{ARXIV_QUERY} AND submittedDate:[{first:%Y%m%d}0000 TO {last:%Y%m%d}2359]"
    total, rows = fetch(client, query, 0)
    if total > ARXIV_WINDOW_MAX and first < last:
        mid = first + (last - first) // 2
        return crawl_window(client, first, mid) + crawl_window(client, mid + timedelta(days=1), last)
    while len(rows) < total:
        _, page = fetch(client, query, len(rows))
        if not page:
            break
        rows += page
    log.info("arXiv %s..%s %d/%d", first, last, len(rows), total)
    return rows


def crawl_month(client, month):
    rows = {r["arxiv_id"]: r for r in crawl_window(client, *month_bounds(month))}
    keep = [r for r in rows.values() if (r["primary_category"] or "").startswith(ARXIV_PRIMARY)]
    return sorted(keep, key=lambda r: r["arxiv_id"])


def main():
    ax, s2 = arxiv_client(), s2_client()
    for month in months(*ARXIV_MONTHS):
        path, s2_path = RAW_ARXIV / f"{month}.jsonl", RAW_ARXIV_S2 / f"{month}.jsonl"
        if path.exists() and s2_path.exists():
            log.info("%s done, skip", month)
            continue
        if path.exists():
            rows = list(read_jsonl(path))
        else:
            rows = crawl_month(ax, month)
            write_jsonl(path, rows)
        found = s2_lookup(s2, [f"ARXIV:{r['arxiv_id']}" for r in rows], f"{S2_FIELDS},tldr")
        matched = sorted((flat_tldr(p) for p in found if p), key=lambda p: p["paperId"])
        write_jsonl(s2_path, matched)
        record(f"arxiv/{month}", rows=len(rows), in_s2=len(matched), query=ARXIV_QUERY, primary=list(ARXIV_PRIMARY))


if __name__ == "__main__":
    main()
