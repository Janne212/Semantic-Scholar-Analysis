# Semantic-Scholar-Analysis

Đồ án môn IE313: phân tích xu thế và dự đoán chủ đề nghiên cứu ngành Khoa học máy tính và Kỹ thuật (CS & Engineering) năm 2026, dựa trên dữ liệu bài báo thu thập từ Semantic Scholar và arXiv.

Dự án gồm 4 giai đoạn:

1. **Thu thập dữ liệu** từ Semantic Scholar (bulk search) và arXiv (`cs*`, `eess*`).
2. **Xây dựng dataset**: chuẩn hóa, loại bài thiếu trường bắt buộc, lọc phạm vi, khử trùng lặp.
3. **Phân tích**: khám phá dữ liệu, gom bài báo thành chủ đề, đo xu thế từng chủ đề và chia chủ đề thành 4 nhóm.
4. **Dự đoán** những chủ đề sẽ tăng mạnh trong 3 tháng tới (12/2026–02/2027), kèm kiểm tra lại (backtest) tại mốc 08/2026.

## Cấu trúc repo

```
Semantic-Scholar-Analysis/
├── crawler/                          Thu thập dữ liệu và xây dựng dataset
│   ├── common.py                     Cấu hình chung, HTTP client có giới hạn tốc độ, đọc/ghi JSONL
│   ├── crawl_s2.py                   Cào Semantic Scholar (bulk search), tự chạy tiếp khi bị gián đoạn
│   ├── crawl_arxiv.py                Cào arXiv cs*/eess*, rồi tra lại từng bài trên Semantic Scholar
│   ├── check_coverage.py             Đo tỷ lệ bài arXiv có trên Semantic Scholar
│   ├── build_dataset.py              Chuẩn hóa → loại bài thiếu trường → lọc phạm vi → khử trùng lặp
│   └── .env.example                  Mẫu file .env (API key Semantic Scholar, email liên hệ arXiv)
│
├── notebooks/
│   ├── 1_data_understanding.ipynb    Định nghĩa cột, kiểm tra dữ liệu; ghép parquet thành file CSV final
│   ├── 2_EDA.ipynb                   Phân tích khám phá; quy tắc loại bài spam / không phải nghiên cứu
│   ├── 3_clustering.ipynb            Gom chủ đề: TF-IDF → SVD → chọn K → MiniBatchKMeans
│   ├── 4_trend.ipynb                 Tỷ trọng theo tháng, tính G và C, chia 4 nhóm chủ đề
│   ├── 5_predict.ipynb               Baseline vs logistic regression, backtest 08/2026, dự đoán 11/2026
│   ├── demo.ipynb                    Chạy lại 3 → 4 → 5 trên file CSV mới rồi mở dashboard
│   └── 6_dashboard.py                Dashboard Streamlit
│
├── outputs/                          Kết quả notebook ghi ra, dashboard đọc từ đây
│   ├── clusters.csv                  Cụm của từng bài (3_clustering)
│   ├── cluster_info.csv              Kích thước, từ khóa, tiêu đề mẫu của từng cụm (3_clustering)
│   ├── k_selection.csv               Silhouette, inertia theo số cụm K (3_clustering)
│   ├── topic_month.csv               Số bài, tỷ trọng, thứ hạng của chủ đề theo tháng (4_trend)
│   ├── topic_summary.csv             Từ khóa, G, C, nhóm của từng chủ đề (4_trend)
│   ├── topic_top_papers.csv          10 bài được trích dẫn nhiều nhất mỗi chủ đề (4_trend)
│   ├── predictions.csv               Xác suất và thứ hạng dự đoán của từng chủ đề (5_predict)
│   ├── backtest.csv                  P@R, AP so với mức ngẫu nhiên (5_predict)
│   └── demo/                         Kết quả của demo.ipynb (không có trên GitHub)
│
├── reports/
│   └── figures/
│       ├── bon_nhom_chu_de.png       Biểu đồ 4 nhóm chủ đề (4_trend)
│       └── backtest_share.png        Tỷ trọng thật của các chủ đề được dự đoán (5_predict)
│
├── data/                             Dữ liệu (không có trên GitHub, xem mục Dữ liệu)
├── requirements.txt
└── README.md
```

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
