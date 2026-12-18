import hashlib
import json
import re
from collections import Counter, defaultdict

import pandas as pd

from crawler.common import (
    DATE_MAX, DATE_MIN, PROCESSED, RAW_ARXIV, RAW_ARXIV_S2, RAW_S2, SAMPLE_PER_MONTH, SEED, TECH,
    log, read_jsonl,
)

COLUMNS = [
    "paperId", "source", "title", "abstract", "tldr", "text", "text_source", "venue", "year",
    "publicationDate", "month", "publicationTypes", "journal", "authors", "fieldsOfStudy",
    "s2FieldsOfStudy", "externalIds", "arxiv_id", "has_preprint", "preprint_month", "url",
    "referenceCount", "citationCount", "influentialCitationCount", "isOpenAccess", "openAccessPdf",
]
JSON_COLUMNS = ["publicationTypes", "journal", "authors", "fieldsOfStudy", "s2FieldsOfStudy", "externalIds", "openAccessPdf"]
INT_COLUMNS = ["year", "referenceCount", "citationCount", "influentialCitationCount"]
BOOL_COLUMNS = ["has_preprint", "isOpenAccess"]
REQUIRED = ["paperId", "title", "publicationDate", "authors", "s2FieldsOfStudy"]
ARXIV_FIELD = {"cs": "Computer Science", "eess": "Engineering"}
ARXIV_DOI = "10.48550"
PREPRINT_VENUE = re.compile(r"arxiv|rxiv", re.I)
NEW_ARXIV_ID = re.compile(r"^(\d{2})(\d{2})\.\d{4,5}$")


def from_arxiv(r):
    field = ARXIV_FIELD[r["primary_category"].split(".")[0]]
    doi = r.get("doi") if r.get("doi") and not r["doi"].startswith(ARXIV_DOI) else None
    return {
        "paperId": f"arXiv:{r['arxiv_id']}",
        "title": r["title"],
        "abstract": r["abstract"] or None,
        "venue": "arXiv.org",
        "year": int(r["published"][:4]),
        "publicationDate": r["published"][:10],
        "journal": {"name": r["journal_ref"]} if r.get("journal_ref") else None,
        "authors": [{"authorId": None, "name": name} for name in r["authors"]],
        "fieldsOfStudy": [field],
        "s2FieldsOfStudy": [{"category": field, "source": "arxiv"}],
        "externalIds": {"ArXiv": r["arxiv_id"], **({"DOI": doi} if doi else {})},
        "url": f"https://arxiv.org/abs/{r['arxiv_id']}",
    }


def enrich(paper, source):
    arxiv_id = (paper.get("externalIds") or {}).get("ArXiv")
    new_id = NEW_ARXIV_ID.match(arxiv_id or "")
    text_source = next((k for k in ("abstract", "tldr", "title") if paper.get(k)), None)
    day = paper.get("publicationDate")
    return {
        **{c: paper.get(c) for c in COLUMNS},
        "source": source,
        "arxiv_id": arxiv_id,
        "month": day[:7] if day else None,
        "has_preprint": bool(arxiv_id) or bool(PREPRINT_VENUE.search(paper.get("venue") or "")),
        "preprint_month": f"20{new_id[1]}-{new_id[2]}" if new_id else None,
        "text": paper.get(text_source) if text_source else None,
        "text_source": text_source,
    }


def missing_required(r):
    return any(not r.get(c) for c in REQUIRED) or not DATE_MIN <= r["publicationDate"] <= DATE_MAX


def in_scope(r):
    labels = r["s2FieldsOfStudy"]
    external = {f["category"] for f in labels if f.get("source") == "external"}
    return bool(TECH & {f["category"] for f in labels}) and (not external or bool(TECH & external))


def digest(text):
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:8], "big")


def keys(r):
    out = [("paperId", digest(r["paperId"]))]
    if r["arxiv_id"]:
        out.append(("arxiv", digest(r["arxiv_id"])))
    doi = ((r["externalIds"] or {}).get("DOI") or "").lower()
    if doi and not doi.startswith(ARXIV_DOI):
        out.append(("doi", digest(doi)))
    title = re.sub(r"[^a-z0-9]+", " ", r["title"].lower()).strip()
    first_author = ((r["authors"][0].get("name") or "").split() or [""])[-1].lower()
    if len(title) >= 30:
        out.append(("title", digest(f"{title}|{first_author}|{r['year']}")))
    return out


def sources():
    for path in sorted(RAW_S2.glob("*.jsonl")):
        yield path.stem, "s2", read_jsonl(path)
    for path in sorted(RAW_ARXIV_S2.glob("*.jsonl")):
        yield path.stem, "s2_arxiv", read_jsonl(path)
    for path in sorted(RAW_ARXIV.glob("*.jsonl")):
        yield path.stem, "arxiv", map(from_arxiv, read_jsonl(path))


def to_frame(rows):
    df = pd.DataFrame(rows, columns=COLUMNS)
    for c in JSON_COLUMNS:
        df[c] = df[c].map(lambda v: None if v is None else json.dumps(v, ensure_ascii=False))
    for c in COLUMNS:
        df[c] = df[c].astype("Int64" if c in INT_COLUMNS else "boolean" if c in BOOL_COLUMNS else "string")
    return df


def filled(value):
    return value not in (None, "", [], {})


def unit(paper_id):
    return int(hashlib.md5(f"{SEED}:{paper_id}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def build():
    parts = PROCESSED / "papers"
    parts.mkdir(parents=True, exist_ok=True)
    for old in parts.glob("*.parquet"):
        old.unlink()
    seen, stats = set(), Counter()
    per_month, filled_cells = Counter(), defaultdict(Counter)
    for name, source, papers in sources():
        kept = []
        for paper in papers:
            stats[f"{source}.raw"] += 1
            r = enrich(paper, source)
            if missing_required(r):
                stats[f"{source}.drop_missing"] += 1
                continue
            if not in_scope(r):
                stats[f"{source}.drop_scope"] += 1
                continue
            ks = keys(r)
            hit = next((kind for kind, k in ks if k in seen), None)
            if hit:
                stats[f"{source}.dup_{hit}"] += 1
                continue
            seen.update(k for _, k in ks)
            kept.append(r)
            per_month[r["month"]] += 1
            filled_cells[r["month"]].update(c for c in COLUMNS if filled(r[c]))
        stats[f"{source}.kept"] += len(kept)
        if kept:
            to_frame(kept).to_parquet(parts / f"{name}_{source}.parquet", index=False)
        log.info("%s %s kept=%d", name, source, len(kept))
    return parts, stats, per_month, filled_cells


def sample(parts, per_month):
    rate = {m: min(1.0, SAMPLE_PER_MONTH / n) for m, n in per_month.items()}
    frames = []
    for path in sorted(parts.glob("*.parquet")):
        df = pd.read_parquet(path)
        frames.append(df[df["paperId"].map(unit) < df["month"].map(rate)])
    out = pd.concat(frames).sort_values(["month", "paperId"]).reset_index(drop=True)
    out.to_parquet(PROCESSED / "papers_sample.parquet", index=False)
    return len(out)


def main():
    parts, stats, per_month, filled_cells = build()
    stats["final.rows"] = sum(per_month.values())
    stats["final.sample_rows"] = sample(parts, per_month)
    report = pd.DataFrame(
        {m: {"rows": n, **{f"missing_{c}": round(1 - filled_cells[m][c] / n, 4) for c in COLUMNS}} for m, n in sorted(per_month.items())}
    ).T
    report.index.name = "month"
    report.to_csv(PROCESSED / "missing_report.csv")
    (PROCESSED / "build_report.json").write_text(json.dumps(dict(sorted(stats.items())), indent=2), encoding="utf-8")
    log.info("done: %s", dict(sorted(stats.items())))


if __name__ == "__main__":
    main()
