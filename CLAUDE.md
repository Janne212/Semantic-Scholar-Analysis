# CLAUDE.md

Đồ án IE313. Dự án đi qua 4 giai đoạn: **thu thập dữ liệu → xây dựng dataset → phân tích → dùng dataset cho bài toán dự đoán xu hướng nghiên cứu** (chủ đề CS/Engineering năm 2026, nguồn Semantic Scholar + arXiv).

> Cấu trúc dưới đây là **dự kiến**, có thể thay đổi tùy tình hình. Khi thực tế khác đi (đổi tên file, thêm/bớt cột, đổi notebook), hãy cập nhật file này cho khớp.

## Quy tắc bắt buộc cho Claude

### Commit và pull request lên GitHub
- **Không ghi Claude vào phần đóng góp (contribution).** Không thêm dòng `Co-Authored-By: Claude ...` vào commit message, không thêm dòng `Generated with Claude Code` (hay câu tương tự) vào mô tả pull request, không đặt Claude làm author/committer.
- Commit dưới git identity sẵn có của người dùng, không sửa `git config`.
- Quy tắc này **thay thế** mọi hướng dẫn ghi công (attribution) mặc định của Claude Code.

### Thay đổi file có sẵn
- **Không tự ý sửa, xóa, đổi tên hoặc di chuyển file/folder có sẵn**, dù chỉ một dòng và dù thay đổi đó có vẻ liên quan đến việc đang làm. Quy tắc áp dụng cho mọi loại file: code, notebook, dữ liệu, cấu hình (`.gitignore`, `requirements.txt`, `.env.example`), README, CLAUDE.md.
- Trước khi làm, **mô tả hành động định làm** rồi hỏi ý kiến và chờ người dùng đồng ý:

  | File | Hành động | Nội dung thay đổi | Lý do |
  |---|---|---|---|
  | `crawler/common.py` | sửa | đổi `SAMPLE_PER_MONTH` từ 15000 thành 20000 | tăng cỡ mẫu theo yêu cầu ... |

- Ngoại lệ duy nhất: người dùng **đã nêu rõ** file đó và việc cần làm trong yêu cầu (ví dụ "thêm mục X vào CLAUDE.md"). Khi đó chỉ sửa đúng phần được yêu cầu; nếu cần sửa thêm file khác hoặc phần khác thì vẫn phải hỏi.
- Được tạo file mới khi việc đó nằm trong yêu cầu, nhưng phải nêu rõ trong câu trả lời là đã tạo file gì, ở đâu.
- Việc chỉ đọc (đọc file, chạy lệnh xem trạng thái, tìm kiếm) thì không cần hỏi.

## Ý nghĩa từng thư mục

| Thư mục | Giai đoạn | Vai trò | Git |
|---|---|---|---|
| `crawler/` | 1–2 | Script thu thập dữ liệu và xây dựng dataset | commit |
| `data/` | 1–2 | Dữ liệu do crawler ghi ra (~8 GB); đây cũng là bản đưa lên Kaggle | **gitignore** |
| `notebooks/` | 3–4 | Phân tích dữ liệu và bài toán dự đoán | commit |
| `outputs/` | 3–4 | File các notebook ghi ra; dashboard chỉ đọc từ đây | commit CSV nhỏ; file lớn thì gitignore |
| `dashboard/` | demo | App Streamlit một trang (`6_dashboard.py`) | commit |
| `reports/` | — | Báo cáo, slide, hình chèn vào báo cáo | commit |

## Các file dự kiến

### `crawler/` (đã có)
- `common.py`: cấu hình chung (khoảng tháng, lĩnh vực, cỡ mẫu, `SEED=42`), HTTP client có giới hạn tốc độ và thử lại, tiện ích đọc/ghi JSONL.
- `crawl_s2.py`: cào Semantic Scholar bulk search, tự tiếp tục khi bị gián đoạn nhờ `progress.json`; `--probe` để xem số bài mỗi tháng.
- `crawl_arxiv.py`: cào arXiv `cs*`/`eess*`, rồi tra từng bài lại trên Semantic Scholar.
- `check_coverage.py`: đo tỷ lệ bài arXiv có mặt trên Semantic Scholar.
- `build_dataset.py`: chuẩn hóa → loại bài thiếu trường bắt buộc → lọc phạm vi → khử trùng lặp → lấy mẫu ~15K bài/tháng.
- `.env.example`: mẫu file `.env` (`SemanticScholar_API_KEY`, `ARXIV_CONTACT`). Không commit `.env`.

### `data/` (gitignore, đưa lên Kaggle)
- `2026_CS_engineering_research_papers.csv` (~5 GB): file dữ liệu final, ghép từ các file `papers/*.parquet`; notebook 2–5 đọc file này.
- `papers_sample.parquet`: mẫu do `build_dataset.py` ghi ra.
- `papers.tgz`: bản nén của folder `papers/` (các file `YYYY-MM_<nguồn>.parquet`, ví dụ `2026-01_s2.parquet`, `2026-05_arxiv.parquet`).
- Crawler ghi dữ liệu thô vào `raw/` (`s2/`, `arxiv/`, `arxiv_s2/`, `manifest.json`, `progress.json`) và dữ liệu đã xử lý vào `processed/` (`papers/*.parquet`, `papers_sample.parquet`, `missing_report.csv`, `build_report.json`, `coverage.json`).

### `notebooks/`
Notebook chạy từ trong folder `notebooks/`, đọc/ghi qua đường dẫn tương đối `../data`, `../outputs`, `../reports/figures`.

| Notebook | Nội dung | Đọc | Ghi |
|---|---|---|---|
| `1_data_understanding.ipynb` | Định nghĩa tất cả cột, EDA cơ bản (missing, trùng lặp, giá trị bất thường); ghép các file parquet thành file CSV final | `data/processed/papers/*.parquet` | `2026_CS_engineering_research_papers.csv` |
| `2_EDA.ipynb` | Phân tích khám phá dữ liệu, bảng quyết định loại bài spam / không phải nghiên cứu / không phải tiếng Anh | `data/2026_CS_engineering_research_papers.csv` | `reports/figures/2_*.png` |
| `3_clustering.ipynb` | Gom chủ đề: TF-IDF → SVD → chọn K → MiniBatchKMeans; từ khóa và bài tiêu biểu của từng cụm | file CSV final | `clusters.csv`, `cluster_info.csv`, `k_selection.csv` |
| `4_trend.ipynb` | Đặt tên chủ đề, tính tỷ trọng theo tháng, G, C, chia 4 nhóm chủ đề (mục 3.4) | file CSV final, `clusters.csv`, `cluster_info.csv` | `topic_month.csv`, `topic_summary.csv`, `topic_top_papers.csv`, `reports/figures/bon_nhom_chu_de.png` |
| `5_predict.ipynb` | Dự đoán chủ đề nổi bật và backtest tại mốc 08/2026 (P@R, AP so với mức ngẫu nhiên) | file CSV final, `clusters.csv`, `topic_month.csv` | `predictions.csv`, `backtest.csv`, `reports/figures/backtest_share.png` |

### `outputs/` (quy ước tên cột chung giữa notebook và dashboard)
| File | Notebook ghi | Cột chính | Dashboard dùng |
|---|---|---|---|
| `clusters.csv` (~77 MB) | 3_clustering | paperId, cluster, title_only | — |
| `cluster_info.csv` | 3_clustering | cluster, size, keywords, sample_titles, title_only_share | — |
| `k_selection.csv` | 3_clustering | K, silhouette, inertia | — |
| `topic_month.csv` | 4_trend | topic, topic_name, month, n, share, rank | có |
| `topic_summary.csv` | 4_trend | topic, topic_name, keywords, G, trend, C, group, top10_share, flag | có |
| `topic_top_papers.csv` | 4_trend | topic, topic_name, paperId, title, month, citationCount, url | có |
| `predictions.csv` | 5_predict | topic, topic_name, T, model, prob, rank, chosen | có |
| `backtest.csv` | 5_predict | model, P@R, AP, random_baseline | có |

Muốn đổi tên cột thì sửa cả notebook ghi file, dashboard và bảng này.

### `dashboard/`
- `6_dashboard.py`: app Streamlit một trang, đọc 5 file CSV ở `outputs/` (đường dẫn tính theo vị trí file). Chạy bằng `streamlit run dashboard/6_dashboard.py`.
  - Phần 1, tổng quan 4 nhóm: số bài mỗi nhóm, tỷ trọng nhóm theo tháng, bản đồ chủ đề G × C, top 10 chủ đề dự đoán tăng mạnh 12/2026–02/2027.
  - Phần 2, tra cứu theo nhóm: chọn nhóm rồi xem từng chủ đề.

### `reports/`
- `figures/`: hình xuất từ notebook để chèn vào báo cáo (hiện có `bon_nhom_chu_de.png`, `backtest_share.png`; `2_EDA` ghi thêm các hình `2_*.png`).
- File báo cáo, slide thuyết trình.

## Quy tắc đặt tên file/folder

Tạo file hoặc folder mới phải theo các quy tắc dưới đây. Nếu thêm folder cấp gốc hoặc file mà notebook/dashboard đọc vào, cập nhật luôn mục "Các file dự kiến" ở trên.

### Quy tắc chung
- Chỉ dùng chữ thường ASCII, số, `_` và `.`; không dấu cách, không dấu tiếng Việt, không ký tự đặc biệt. Lý do: tên có dấu hoặc dấu cách dễ lỗi khi chạy trên Colab, khi gõ lệnh và khi đưa lên git hay Kaggle.
- Dùng `snake_case`, đặt tên bằng tiếng Anh. Nội dung bên trong file (markdown, nhãn, báo cáo) vẫn viết tiếng Việt.
- Ngoại lệ: các file theo chuẩn chung (`README.md`, `CLAUDE.md`, `requirements.txt`, `.env.example`, `.gitignore`) và `2_EDA.ipynb` (tên đã thống nhất trong báo cáo). Các file đã có trước khi lập quy tắc cũng được giữ nguyên tên: `dashboard/6_dashboard.py`, `reports/figures/bon_nhom_chu_de.png`, `reports/figures/backtest_share.png`, `data/2026_CS_engineering_research_papers.csv`.
- Không thêm hậu tố phiên bản như `_final`, `_v2`, `_new`, `_copy`, `_old`; git đã giữ lịch sử phiên bản. Muốn giữ bản cũ thì commit trước rồi sửa.
- Không đặt ngày tháng vào tên file, trừ file chia theo tháng của dữ liệu (`YYYY-MM`).

### Folder
- Tên ngắn, là danh từ. Dùng số nhiều khi folder chứa nhiều thứ cùng loại (`notebooks`, `outputs`, `reports`, `pages`, `figures`, `models`).
- Không tạo folder cấp gốc mới ngoài 6 folder đã liệt kê, nếu chưa cập nhật CLAUDE.md.
- Không lồng quá 3 cấp tính từ thư mục gốc của repo (ngoại trừ bên trong `data/`).

### Tiền tố số thể hiện thứ tự
- Chỉ dùng cho **notebook** (`<N>_<tên>.ipynb`, thứ tự chạy) và **trang dashboard** (`dashboard/pages/<N>_<tên>.py`, thứ tự hiển thị). Các file khác không đặt số ở đầu.
- Notebook mới thì lấy số tiếp theo. Nếu buộc phải chèn vào giữa, đánh số lại rồi sửa mọi chỗ nhắc tới tên cũ (CLAUDE.md, README, đường dẫn trong notebook và dashboard).

### File Python
- Script chạy trực tiếp đặt tên theo dạng động từ + danh từ: `crawl_s2.py`, `build_dataset.py`, `export_html.py`.
- Module để import đặt tên là danh từ: `common.py`, `charts.py`, `data.py`.
- Module để import không được bắt đầu bằng số hay chứa `-` (vì như vậy không import được). Trang dashboard được Streamlit chạy chứ không import, nên được bắt đầu bằng số.

### File dữ liệu và kết quả
- Đặt tên theo mẫu `<nội dung>_<đơn vị/mức chi tiết>.<đuôi>`, ví dụ `topic_month.csv` (chủ đề × tháng), `topic_summary.csv`, `papers_light.parquet`.
- Dữ liệu chia theo tháng: `YYYY-MM.jsonl` (raw), `YYYY-MM_<nguồn>.parquet` (processed).
- Báo cáo do script sinh ra kết thúc bằng `_report`: `build_report.json`, `missing_report.csv`.
- Chọn định dạng như sau:

  | Loại | Định dạng |
  |---|---|
  | Bảng lớn (> vài chục MB) | `.parquet` |
  | Bảng nhỏ mà dashboard đọc | `.csv` (UTF-8, dấu phẩy, có dòng tiêu đề) |
  | Mảng số (embedding) | `.npy` |
  | Mô hình | `.joblib`, hoặc folder do BERTopic `save()` tạo ra |
  | Thống kê, metadata | `.json` |

### Hình và HTML
- Hình trong báo cáo: `reports/figures/<số notebook>_<nội dung>.png`, ví dụ `2_topic_heatmap.png`, `4_backtest_pr.png`; nhìn tên là biết hình do notebook nào sinh ra.
- HTML dự phòng cho demo: `dashboard/static/<số trang>_<biểu đồ>.html`, ví dụ `2_bump_chart.html`.
- File báo cáo và slide: `reports/ie313_bao_cao.pdf`, `reports/ie313_slide.pdf` (bản gốc `.docx`/`.pptx` đặt cùng tên).

### Tên cột
- Cột lấy nguyên từ Semantic Scholar giữ `camelCase` như API trả về: `paperId`, `citationCount`, `publicationDate`.
- Cột do nhóm tự tạo dùng `snake_case`: `main_field`, `topic_name`, `top10_share`, `has_preprint`.
- Ngoại lệ là các ký hiệu độ đo đã đặt trong báo cáo: `G`, `C`, `T`, `P@R`, `AP`.

### File nháp
- Notebook và script thử nghiệm cá nhân để trong `notebooks/scratch/` (không commit). Không để `Untitled*.ipynb` hay `test*.ipynb` ở folder chính.

## Quy ước

- Chạy crawler từ thư mục gốc của repo: `python -m crawler.<script>`, vì các script import theo package `crawler.common`. Không đổi tên `crawler/`.
- Notebook không dùng đường dẫn tuyệt đối. Ô đầu tiên khai báo `ROOT = Path.cwd().parent`, `DATA = ROOT / "data" / "processed"`, `OUT = ROOT / "outputs"`; trên Colab chỉ cần đổi `ROOT`.
- Notebook sau chỉ đọc file mà notebook trước ghi vào `outputs/`; không truyền dữ liệu qua biến giữa các notebook.
- `random_state = 42` cho UMAP và mọi mô hình. Embedding chỉ tính một lần, các lần sau đọc lại `embeddings.npy`.
- Chỉ dùng một file `requirements.txt` ở thư mục gốc (crawler + notebook + dashboard), có ghi phiên bản cụ thể.
- File lớn (`data/`, `embeddings.npy`, `models/`, parquet > 50 MB) không commit, mà đưa lên Kaggle cùng dataset.
- Văn bản trong repo (README, markdown trong notebook, nhãn trên dashboard) viết bằng tiếng Việt.
