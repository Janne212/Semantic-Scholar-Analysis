# Semantic-Scholar-Analysis

Đồ án môn IE313: phân tích xu thế và dự đoán chủ đề nghiên cứu ngành Khoa học máy tính và Kỹ thuật (CS & Engineering) năm 2026, dựa trên dữ liệu bài báo thu thập từ Semantic Scholar và arXiv.

Dự án gồm 4 giai đoạn:

1. **Thu thập dữ liệu** từ Semantic Scholar (bulk search) và arXiv (`cs*`, `eess*`).
2. **Xây dựng dataset**: chuẩn hóa, loại bài thiếu trường bắt buộc, lọc phạm vi, khử trùng lặp.
3. **Phân tích**: khám phá dữ liệu, gom bài báo thành chủ đề, đo xu thế từng chủ đề và chia chủ đề thành 4 nhóm.
4. **Dự đoán** những chủ đề sẽ tăng mạnh trong 3 tháng tới (12/2026–02/2027), kèm kiểm tra lại (backtest) tại mốc 08/2026.

## Cấu trúc repo

```
├── crawler/            Script thu thập dữ liệu và xây dựng dataset
├── notebooks/          Notebook phân tích, dự đoán, demo và dashboard
├── outputs/            Kết quả các notebook ghi ra (dashboard đọc từ đây)
├── reports/figures/    Hình dùng trong báo cáo
├── data/               Dữ liệu (không có trên GitHub, xem mục Dữ liệu)
└── requirements.txt
```

### `crawler/`

| File | Việc làm |
|---|---|
| `common.py` | Cấu hình chung (khoảng tháng, lĩnh vực, cỡ mẫu, `SEED=42`), HTTP client có giới hạn tốc độ và tự thử lại, tiện ích đọc/ghi JSONL |
| `crawl_s2.py` | Cào Semantic Scholar bulk search; tự chạy tiếp khi bị gián đoạn; `--probe` để xem số bài mỗi tháng |
| `crawl_arxiv.py` | Cào arXiv `cs*`/`eess*`, rồi tra lại từng bài trên Semantic Scholar |
| `check_coverage.py` | Đo tỷ lệ bài arXiv có trên Semantic Scholar |
| `build_dataset.py` | Chuẩn hóa → loại bài thiếu trường → lọc phạm vi → khử trùng lặp → ghi parquet theo tháng |
| `.env.example` | Mẫu file `.env` (`SemanticScholar_API_KEY`, `ARXIV_CONTACT`) |

### `notebooks/`

| Notebook | Nội dung | Kết quả ghi ra |
|---|---|---|
| `1_data_understanding.ipynb` | Định nghĩa các cột, kiểm tra thiếu dữ liệu, trùng lặp, giá trị bất thường; ghép các file parquet thành file CSV final | `2026_CS_engineering_research_papers.csv` |
| `2_EDA.ipynb` | Phân tích khám phá; quy tắc loại bài spam, không phải nghiên cứu, không phải tiếng Anh | `reports/figures/2_*.png` |
| `3_clustering.ipynb` | Gom chủ đề: TF-IDF → SVD → chọn số cụm K → MiniBatchKMeans; từ khóa và bài tiêu biểu mỗi cụm | `clusters.csv`, `cluster_info.csv`, `k_selection.csv` |
| `4_trend.ipynb` | Đặt tên chủ đề, tính tỷ trọng theo tháng, độ tăng trưởng **G**, mức trích dẫn **C**, chia 4 nhóm | `topic_month.csv`, `topic_summary.csv`, `topic_top_papers.csv`, `bon_nhom_chu_de.png` |
| `5_predict.ipynb` | So sánh baseline với logistic regression, backtest tại 08/2026 (P@R, AP), dự đoán tại 11/2026 | `predictions.csv`, `backtest.csv`, `backtest_share.png` |
| `demo.ipynb` | Chạy lại notebook 3 → 4 → 5 trên một file CSV bất kỳ rồi mở dashboard với kết quả mới | `outputs/demo/` |
| `6_dashboard.py` | Dashboard Streamlit | — |

### `outputs/`

| File | Cột chính |
|---|---|
| `clusters.csv` | paperId, cluster, title_only |
| `cluster_info.csv` | cluster, size, keywords, sample_titles, title_only_share |
| `k_selection.csv` | K, silhouette, inertia |
| `topic_month.csv` | topic, topic_name, month, n, share, rank |
| `topic_summary.csv` | topic, topic_name, keywords, G, trend, C, group, top10_share, flag |
| `topic_top_papers.csv` | topic, topic_name, paperId, title, month, citationCount, url |
| `predictions.csv` | topic, topic_name, T, model, prob, rank, chosen |
| `backtest.csv` | model, P@R, AP, random_baseline |

## Phương pháp

**4 nhóm chủ đề.** Mỗi chủ đề có hai chỉ số:
- **G** (tăng trưởng): tỷ trọng bài của chủ đề ở giai đoạn gần đây so với giai đoạn đầu năm.
- **C** (chất lượng): mức được trích dẫn của chủ đề so với mức chung, chỉ tính trên bài tháng 01–04 để các bài đã có đủ thời gian được trích dẫn.

Chia theo trung vị của G và C thành 4 nhóm:

| | C cao | C thấp |
|---|---|---|
| **G cao** | Đang lên thật | Trào lưu |
| **G thấp** | Ngách chất lượng | Đang nguội |

**Dự đoán.** Tại mỗi mốc T chỉ dùng dữ liệu đến tháng T. Đặc trưng tính trên 3 tháng T−2..T; nhãn là 20% chủ đề có tăng trưởng thật cao nhất trong 3 tháng T+1..T+3. Mô hình học ở T = 03, 04, 05, được kiểm tra ở T = 08 (nhãn 09–11) và đưa ra dự đoán thật ở T = 11. Luật chọn mô hình được đặt trước khi chạy: chỉ dùng logistic regression nếu nó thắng baseline ở mốc kiểm tra, nếu không thì dùng baseline.

## Cài đặt

Cần Python 3.11 trở lên.

```bash
pip install -r requirements.txt
```

Muốn chạy crawler thì chép `crawler/.env.example` thành `.env` rồi điền API key Semantic Scholar và email liên hệ cho arXiv.

## Dữ liệu

Dữ liệu (~8 GB) không đưa lên GitHub mà được đưa lên Kaggle, gồm 2 bộ:

| Bộ dữ liệu | Nội dung |
|---|---|
| [2026 CS and Engineering Research Papers Dataset](https://www.kaggle.com/datasets/ththuytrangphan/2026-cs-and-engineering-research-papers-dataset) | Dữ liệu đã xử lý và ghép thành file final; notebook và dashboard dùng bộ này |
| [Semantic Scholar and arXiv](https://www.kaggle.com/datasets/ththuytrangphan/semantic-scholar-and-arxiv) | Dữ liệu thô vừa cào từ Semantic Scholar và arXiv, chưa ghép và chưa xử lý |

Để chạy notebook và dashboard, tải bộ đã xử lý về rồi đặt vào thư mục `data/`:

```
data/
├── 2026_CS_engineering_research_papers.csv   File final mà notebook 2–5 và dashboard đọc
├── papers_sample.parquet
└── papers.tgz                                Bản nén các file parquet theo tháng (YYYY-MM_<nguồn>.parquet)
```

Muốn tự xử lý lại từ dữ liệu thô thì tải bộ dữ liệu thô, hoặc cào lại từ đầu bằng crawler (chạy từ thư mục gốc của repo):

```bash
python -m crawler.crawl_s2
python -m crawler.crawl_arxiv
python -m crawler.build_dataset
```

## Cách chạy

**Notebook.** Mở từ trong thư mục `notebooks/` và chạy theo thứ tự 1 → 5. Notebook đọc và ghi qua đường dẫn tương đối `../data`, `../outputs`, `../reports/figures`. Notebook sau chỉ đọc file mà notebook trước đã ghi vào `outputs/`. Mọi mô hình dùng `random_state = 42`.

**Dashboard** với kết quả có sẵn trong `outputs/`, chạy từ thư mục gốc của repo:

```bash
streamlit run notebooks/6_dashboard.py
```

Dashboard gồm: các số liệu chính (số bài, số chủ đề, số bài đã publish và preprint, tỷ lệ dự đoán đúng), số bài theo tháng, xu hướng 4 nhóm, bản đồ chủ đề G × C, top 10 chủ đề dự đoán tăng mạnh, heatmap tỷ trọng của các chủ đề tăng nhanh nhất, kết quả kiểm tra dự đoán và phần tra cứu bài báo theo nhóm, theo chủ đề.

**Demo với dữ liệu mới.** Mở `notebooks/demo.ipynb`, sửa `INPUT_CSV` thành file CSV mới rồi chạy toàn bộ (Run All). Notebook dùng `papermill` để chạy lại notebook 3 → 4 → 5, ghi kết quả vào `outputs/demo/` mà không ghi đè kết quả gốc, rồi mở dashboard ở cổng 8502. File đầu vào phải có cùng cấu trúc cột với `2026_CS_engineering_research_papers.csv`, chỉ gồm bài công bố năm 2026 và có ít nhất 9 tháng liên tiếp. Lệnh tương đương:

```bash
streamlit run notebooks/6_dashboard.py --server.port 8502 -- outputs/demo
```
