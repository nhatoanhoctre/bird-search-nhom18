# Tìm kiếm ảnh chim — Nhóm 18

## Chạy demo

Cần Python 3.12. Mở **CHAY_DEMO.bat**; nếu thiếu thư viện, lần đầu chương trình tự tạo `.venv` và cài `requirements.txt` qua Internet. Nếu demo của folder này đã chạy, nút này mở lại trang hiện có.

Địa chỉ: **http://127.0.0.1:8766/**.

- **Truy vấn:** chọn ảnh chim ở kích thước bất kỳ → hệ thống chuẩn hóa ngầm → trả Top 5.
- **Chuẩn hóa ảnh:** demo riêng khung bao, crop, resize và lật ngang, kèm ảnh trước/sau.
- **Cơ sở dữ liệu:** xem ảnh, vector và kiểm tra toàn vẹn.
- Có thể dùng các ảnh trong `data/demo_queries` để trình bày nhanh.

## Cấu trúc

```text
bird-search-nhom18/
├── 0_prepare_dataset.py       # Minh họa crop theo bounding box CUB
├── 1_extract_offline.py       # Xây dựng CSDL đặc trưng
├── 2_app.py                   # Khởi chạy demo
├── feature_extractors.py      # Bốn nhóm đặc trưng gốc
├── bird_preprocess.py         # GrabCut và mặt nạ gốc
├── config.py                 # Đường dẫn và cấu hình
├── bootstrap.py              # Nạp các module của dự án
├── src/                      # Giao diện, chuẩn hóa query, tìm kiếm
├── scripts/                  # Crop dữ liệu, trích xuất và đánh giá
├── dataset/                  # 1.016 ảnh 300 × 300 dùng tìm kiếm
├── database/                 # birds.sqlite3 và schema.sql
├── preprocess_output/        # Chỉ giữ masks và metadata để trích lại nhất quán
├── data/                     # Các giai đoạn dữ liệu
│   ├── raw/                  # 11.788 ảnh gốc CUB, chưa lọc
│   ├── cropped/              # 11.774 ảnh sau crop, trước lọc
│   ├── result_grabcut/       # Ảnh ghép kiểm tra GrabCut
│   ├── annotations/          # images.txt và bounding_boxes.txt của CUB
│   └── demo_queries/         # Ảnh chọn sẵn để trình bày
├── results/                  # Chỉ số đánh giá và các ca demo
├── docs/                     # Báo cáo Word hoàn chỉnh
├── CHAY_DEMO.bat
└── requirements.txt
```

## Mở code cho thầy xem

1. `src/app.py`: nhận ảnh và giao diện.
2. `src/prepare_query.py`: chuẩn hóa ngầm; demo crop và lật ngang.
3. `feature_extractors.py`, `bird_preprocess.py`: thuật toán của nhóm.
4. `src/search_engine.py`: nạp vector, cosine và Top 5.
5. `database/schema.sql`, `scripts/build_database.py`: quản trị CSDL.
6. `scripts/evaluate.py`, `results/per_query_metrics.csv`: đánh giá kết quả.

Ảnh vào bộ trích xuất được chuẩn hóa về 300 × 300. Vector gồm màu sắc 210, kết cấu 179, hình dạng 527, không gian 544 chiều; tổng 1.460 chiều, chuẩn hóa L2. Hai tệp thuật toán gốc được giữ nguyên. Dự án không sử dụng PCA, FAISS hay YOLO.

CSDL có 1.016 ảnh, 1.008 vector hợp lệ; tám ảnh bị từ chối có lý do trong bảng Images. SQLite lưu trực tiếp vector, nên không cần giữ thêm bản NPY/CSV trùng lặp.

## Lệnh chính

Sau khi kích hoạt môi trường Python đã cài thư viện:

```powershell
python 2_app.py
python 0_prepare_dataset.py --limit 1
python 1_extract_offline.py --database runtime/rebuilt/birds.sqlite3 --results runtime/rebuilt
python scripts/evaluate.py
```

`0_prepare_dataset.py` mặc định đọc `data/raw` và chú thích trong `data/annotations`. Ảnh crop chạy thử được ghi vào `runtime/crop_demo`; `data/cropped` giữ nguyên kết quả của lần xử lý gốc. Có thể dùng `--input` và `--output` để chọn thư mục khác. Lệnh xây dựng CSDL từ chối ghi đè tệp đang có.

Luồng dữ liệu: `data/raw` → `data/cropped` → lọc và thống nhất hướng → `dataset` → trích xuất đặc trưng và lưu CSDL. `data/result_grabcut` lưu các ảnh trung gian để kiểm tra; `preprocess_output/masks` và `metadata` là bộ mặt nạ và thông tin mà mã trích xuất sử dụng.

Các ca tốt, trung gian, khó và ngoài loài giữ kết quả thực nghiệm gốc. Xem `results/quantitative_summary.md`; điểm cosine không phải xác suất cùng loài. Ảnh tải lên mới có thể khác về vùng chim và nền so với ảnh đã crop của dataset.

## Kiểm chứng báo cáo ngày 25/11/2026

`results/report_verification.json` lưu kết quả đối chiếu mã nguồn, đường dẫn ảnh, cache, bốn lượt tải thật (QueryID 10–13), kiểm tra web và lần đánh giá chạy lại. Các chỉ số chất lượng vẫn là P@1 = 4,27%, P@5 = 4,79%, R@5 = 3,33%, mAP@5 = 2,68% trên 117 query giữ riêng và gallery 891 ảnh. Thời gian của lượt chạy mới được lưu riêng; các tệp tổng hợp cũ giữ thời gian của lần đo trước.

Trong dataset có 835 cache dùng được, 174 ảnh thiếu metadata tương ứng và 7 cache rỗng bị từ chối. Có thêm 176 cặp mask/metadata lịch sử không khớp tên ảnh hiện tại; chương trình không tự ghép chúng sang ảnh đã đổi tên hoặc lật. Tổng cộng vẫn có 1.008 vector hợp lệ và 8 ảnh bị từ chối. Không cần xóa các bản lịch sử để chạy demo.

QueryID 13 dùng ảnh đã có trong gallery để kiểm tra tìm lại chính ảnh đó; ca này không tham gia phép đánh giá giữ riêng. Bản báo cáo đã đối chiếu nằm trong `docs/Bao_cao_Nhom18_Chuong1_4.docx`.

Lần rà soát bổ sung được lưu ở `results/report_second_review.json`: tính lại 11 bảng số liệu, đối chiếu các kết quả với SQLite và kiểm tra xếp hạng khi bằng điểm. `results/build_summary.json` lưu bản ghi xây dựng CSDL ban đầu; 44.388,86 giây cộng dồn gồm 44.383,38 giây của ảnh hợp lệ và 5,48 giây của ảnh bị từ chối.

Lệnh dựng CSDL đã sửa cách truyền thư mục `--cache` tới worker trên Windows. Dựng thử với hai ảnh và hai worker tạo đủ hai vector trong thư mục checkpoint được chỉ định. Hai tệp thuật toán gốc và CSDL demo giữ nguyên.
