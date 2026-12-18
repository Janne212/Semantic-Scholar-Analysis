import argparse
import json
import os
import time

from crawler.common import (
    RAW_S2, S2_API, S2_DENIED_MAX, S2_FIELDS, S2_FOS, S2_MONTHS, S2_RERUN_WAIT, S2_STEP,
    RetryExhausted, flat_tldr, log, month_bounds, months, record, s2_client, s2_lookup,
)

PROGRESS = RAW_S2 / "progress.json"


def fetch(client, month, fields, token=None):
    first, last = month_bounds(month)
    params = {"fields": fields, "fieldsOfStudy": S2_FOS, "publicationDateOrYear": f"{first}:{last}",
              "sort": "paperId:asc"}
    if token:
        params["token"] = token
    return client.request("GET", f"{S2_API}/paper/search/bulk", params=params).json()


def in_month(paper, month):
    day = paper.get("publicationDate")
    if day:
        return day[:7] == month
    return str(paper.get("year")) == month[:4] and month.endswith("-01")


def add_tldr(client, papers):
    ids = [p["paperId"] for p in papers if not p.get("abstract")]
    found = {p["paperId"]: flat_tldr(p)["tldr"] for p in s2_lookup(client, ids, "tldr") if p}
    for p in papers:
        p["tldr"] = found.get(p["paperId"])
    return papers


def probe(client):
    total = 0
    for month in months(*S2_MONTHS):
        n = fetch(client, month, "paperId").get("total", 0)
        total += n
        log.info("%s total=%s", month, f"{n:,}")
    log.info("ALL total=%s", f"{total:,}")


def saved_ids(path, limit=float("inf")):
    """Đọc mã các bài đã lưu trong limit byte đầu, dừng ở dòng ghi dở; trả về (tập mã, số byte hợp lệ)."""
    ids, size = set(), 0
    if path.exists():
        with open(path, "rb") as f:
            for line in f:
                if size >= limit or not line.endswith(b"\n"):
                    break
                ids.add(json.loads(line)["paperId"])
                size += len(line)
    return ids, size


def scan(path):
    """Dựng lại tiến độ từ file dữ liệu."""
    ids, size = saved_ids(path)
    return {"rows": len(ids), "token": None, "done": False, "total": None, "size": size}


def load_progress():
    saved = json.loads(PROGRESS.read_text(encoding="utf-8")) if PROGRESS.exists() else {}
    progress = dict(saved)  # giữ tiến độ của các tháng nằm ngoài S2_MONTHS
    for month in months(*S2_MONTHS):
        path = RAW_S2 / f"{month}.jsonl"
        size = path.stat().st_size if path.exists() else 0
        # Chưa có tiến độ, hoặc file ngắn hơn tiến độ đã ghi (bị xóa/sửa tay): tin vào file.
        valid = month in saved and 0 < saved[month]["size"] <= size
        progress[month] = saved[month] if valid else scan(path)
    return progress


def save_progress(progress):
    tmp = PROGRESS.with_suffix(".tmp")
    tmp.write_text(json.dumps(progress, indent=2), encoding="utf-8")
    os.replace(tmp, PROGRESS)


def append_page(path, size, rows):
    """Ghi nối tiếp từ vị trí size, bỏ phần ghi dở của lần chạy trước; trả về kích thước mới."""
    with open(path, "ab") as f:
        f.truncate(size)
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))
    return path.stat().st_size


def crawl_month(client, month, target, progress):
    state, path = progress[month], RAW_S2 / f"{month}.jsonl"
    seen, _ = saved_ids(path, state["size"])
    while not state["done"] and state["rows"] < target:
        try:
            page = fetch(client, month, S2_FIELDS, state["token"])
        except RetryExhausted:
            raise
        except RuntimeError as e:
            if not state["token"]:
                raise
            log.warning("%s token không dùng được (%s), dò lại từ đầu", month, e)
            state["token"] = None
            continue
        # So với tập mã đã lưu, không dựa vào thứ tự: API đôi khi trả lẫn bài lạc thứ tự.
        papers = {p["paperId"]: p for p in page.get("data") or [] if p["paperId"] not in seen and in_month(p, month)}
        rows = add_tldr(client, list(papers.values()))
        state["size"] = append_page(path, state["size"], rows)
        state["rows"] += len(rows)
        seen.update(papers)
        state["token"] = page.get("token")
        state["done"] = not state["token"]
        state["total"] = page.get("total", state["total"])
        save_progress(progress)
        log.info("%s %s/%s bài (tổng ~%s)%s", month, f"{state['rows']:,}", f"{target:,}", state["total"],
                 " - hết dữ liệu" if state["done"] else "" if rows else " - bỏ qua trang đã có")
    record(f"s2/{month}", total=state["total"], rows=state["rows"], done=state["done"], fields=S2_FIELDS, fos=S2_FOS)


def crawl(client):
    RAW_S2.mkdir(parents=True, exist_ok=True)
    progress = load_progress()
    save_progress(progress)
    wanted = list(months(*S2_MONTHS))
    while pending := [m for m in wanted if not progress[m]["done"]]:
        # Ngưỡng của vòng này do tháng ít bài nhất quyết định; tháng đã đạt thì chờ vòng sau.
        target = (min(progress[m]["rows"] for m in pending) // S2_STEP + 1) * S2_STEP
        todo = [m for m in pending if progress[m]["rows"] < target]
        log.info("=== Ngưỡng %s: còn %d tháng chưa đạt, %d/%d tháng đã cào hết ===",
                 f"{target:,}", len(todo), len(wanted) - len(pending), len(wanted))
        for month in todo:
            crawl_month(client, month, target, progress)
    rows = sum(progress[m]["rows"] for m in wanted)
    print(f"Cào Semantic Scholar hoàn tất: đủ {len(wanted)}/{len(wanted)} tháng, {rows:,} bài.")


def run(client):
    while True:
        try:
            return crawl(client)
        except RetryExhausted as e:
            if client.denied >= S2_DENIED_MAX:
                raise SystemExit(f"Bị từ chối (HTTP 403) {client.denied} lần liên tiếp: "
                                 "kiểm tra SemanticScholar_API_KEY trong .env rồi chạy lại. Tiến độ đã được lưu.")
            log.warning("%s; tự chạy lại sau %ds", e, S2_RERUN_WAIT)
            time.sleep(S2_RERUN_WAIT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    client = s2_client()
    probe(client) if args.probe else run(client)
