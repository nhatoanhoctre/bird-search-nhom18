# Các giai đoạn dữ liệu ảnh

| Thư mục | Nội dung |
|---|---|
| raw | 11.788 ảnh gốc CUB-200-2011, 200 nhãn, chưa lọc |
| cropped | 11.774 ảnh sau crop, trước khi lọc và thống nhất hướng |
| result_grabcut | Ảnh kiểm tra GrabCut đã lưu trong quá trình xử lý, gồm ảnh gốc, mặt nạ và vùng tiền cảnh ghép cạnh nhau |
| background_removed | Toàn bộ ảnh dataset cuối được xuất PNG nền trong suốt; gồm foreground, masks, previews và manifest.json |
| annotations | Chú thích CUB để ghép image_id với đường dẫn ảnh và bounding box |
| demo_queries | Bốn ảnh chọn sẵn để trình bày nhanh |
| ../dataset | 1.016 ảnh cuối JPEG RGB 300 × 300, thuộc 117 nhãn, dùng để xây dựng CSDL |

Luồng dữ liệu: **raw → cropped → lọc và thống nhất hướng → dataset → trích xuất đặc trưng**. Các thư mục ảnh giữ cách chia theo nhãn loài để dễ đối chiếu giữa các giai đoạn.

`result_grabcut` là các ảnh trung gian kiểm tra đã lưu, nên số lượng không nhất thiết bằng dataset cuối. Mặt nạ nhị phân và metadata mà mã trích xuất dùng vẫn ở `../preprocess_output`; các thuật toán và vector trong CSDL được giữ nguyên.

Nguồn dữ liệu: [Caltech–UCSD Birds–200–2011](https://www.vision.caltech.edu/datasets/cub_200_2011/). `0_prepare_dataset.py` mặc định đọc `raw` và xuất lần chạy mới vào `runtime/crop_demo`, không ghi đè `cropped`.
