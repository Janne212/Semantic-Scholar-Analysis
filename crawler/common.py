import json
import logging
import os
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

DATA = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parent / "data"))
RAW_S2 = DATA / "raw" / "s2"
RAW_ARXIV = DATA / "raw" / "arxiv"
RAW_ARXIV_S2 = DATA / "raw" / "arxiv_s2"
PROCESSED = DATA / "processed"
MANIFEST = DATA / "raw" / "manifest.json"

S2_API = "https://api.semanticscholar.org/graph/v1"
S2_FOS = "Computer Science,Engineering"
S2_MONTHS = ("2026-01", "2026-11")
S2_FIELDS = ",".join([
    "paperId", "externalIds", "url", "title", "abstract", "venue", "year",
    "publicationDate", "publicationTypes", "journal", "authors", "fieldsOfStudy",
    "s2FieldsOfStudy", "referenceCount", "citationCount", "influentialCitationCount",
    "isOpenAccess", "openAccessPdf",
])
S2_BATCH = 500
S2_STEP = 20000  # mỗi vòng nâng ngưỡng của từng tháng thêm chừng này bài
S2_RERUN_WAIT = 300  # giây nghỉ trước khi tự chạy lại khi lỗi 429/mạng kéo dài
S2_DENIED_MAX = 24  # số lần 403 liên tiếp (8 lần/lượt) thì dừng hẳn, vì có thể API key hỏng

ARXIV_API = "https://export.arxiv.org/api/query"
ARXIV_MONTHS = ("2026-05", "2026-11")
ARXIV_QUERY = "(cat:cs* OR cat:eess*)"
ARXIV_PRIMARY = ("cs.", "eess.")
ARXIV_PAGE = 1000
ARXIV_WINDOW_MAX = 10000

TECH = {"Computer Science", "Engineering"}
DATE_MIN, DATE_MAX = "2026-01-01", "2026-11-30"
SAMPLE_PER_MONTH = 15000
SEED = 42

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("crawler")


class RetryExhausted(RuntimeError):
    """Đã thử lại nhiều lần mà vẫn lỗi 403, 429, 5xx hoặc lỗi mạng."""


class Client:
    def __init__(self, interval, headers):
        self.session = requests.Session()
        self.session.headers.update(headers)
        self.interval = interval
        self.last = 0.0
        self.denied = 0  # số lần 403 kể từ request thành công gần nhất

    def request(self, method, url, **kwargs):
        for attempt in range(8):
            wait = self.interval - (time.monotonic() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.monotonic()
            try:
                res = self.session.request(method, url, timeout=120, **kwargs)
            except requests.RequestException as e:
                log.warning("network error: %s (retry %d)", e, attempt + 1)
                time.sleep(min(2 ** attempt, 60))
                continue
            # 403 có thể chỉ là từ chối tạm thời của máy chủ nên cũng thử lại.
            if res.status_code in (403, 429) or res.status_code >= 500:
                self.denied += res.status_code == 403
                retry = res.headers.get("Retry-After", "")
                delay = float(retry) if retry.isdigit() else min(2 ** attempt, 60)
                log.warning("HTTP %d, wait %.0fs", res.status_code, delay)
                time.sleep(delay)
                continue
            if res.status_code >= 400:
                raise RuntimeError(f"HTTP {res.status_code}: {res.text[:500]}")
            self.denied = 0
            return res
        raise RetryExhausted(f"failed after retries: {url}")


def s2_client():
    key = os.getenv("SemanticScholar_API_KEY")
    if not key:
        raise SystemExit("Missing SemanticScholar_API_KEY in .env")
    return Client(1.1, {"x-api-key": key})


def arxiv_client():
    contact = os.getenv("ARXIV_CONTACT", "unknown")
    return Client(3.1, {"User-Agent": f"IE313-trend-crawler/1.0 (mailto:{contact})"})


def months(first, last):
    y, m = map(int, first.split("-"))
    end = tuple(map(int, last.split("-")))
    while (y, m) <= end:
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def month_bounds(month):
    y, m = map(int, month.split("-"))
    first = date(y, m, 1)
    last = date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1)
    return first, last


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def record(key, **info):
    data = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    data[key] = {**info, "crawled_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")


def flat_tldr(paper):
    paper["tldr"] = (paper.get("tldr") or {}).get("text")
    return paper


def s2_lookup(client, ids, fields):
    found = []
    for i in range(0, len(ids), S2_BATCH):
        batch = ids[i:i + S2_BATCH]
        found += client.request("POST", f"{S2_API}/paper/batch", params={"fields": fields}, json={"ids": batch}).json()
        log.info("S2 lookup %d/%d", min(i + S2_BATCH, len(ids)), len(ids))
    return found
