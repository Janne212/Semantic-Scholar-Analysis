import argparse
import json
import random

from crawler.common import PROCESSED, SEED, TECH, arxiv_client, log, s2_client, s2_lookup
from crawler.crawl_arxiv import crawl_month


def coverage(ax, s2, month, n):
    rows = crawl_month(ax, month)
    sample = random.Random(SEED).sample(rows, min(n, len(rows)))
    found = [p for p in s2_lookup(s2, [f"ARXIV:{r['arxiv_id']}" for r in sample], "paperId,s2FieldsOfStudy") if p]
    tech = [p for p in found if TECH & {f["category"] for f in p.get("s2FieldsOfStudy") or []}]
    return {
        "arxiv_primary_cs_eess": len(rows),
        "sample": len(sample),
        "found_in_s2": len(found),
        "found_with_tech_label": len(tech),
        "coverage": round(len(found) / len(sample), 4) if sample else None,
        "coverage_tech_label": round(len(tech) / len(sample), 4) if sample else None,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("months", nargs="+")
    parser.add_argument("--n", type=int, default=500)
    args = parser.parse_args()
    ax, s2 = arxiv_client(), s2_client()
    report = {}
    for month in args.months:
        report[month] = coverage(ax, s2, month, args.n)
        log.info("%s %s", month, report[month])
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out = PROCESSED / "coverage.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    log.info("saved %s", out)


if __name__ == "__main__":
    main()
