# Ảnh dataset đã tách nền

Bộ kết quả tương ứng với toàn bộ **1.016 ảnh đã chọn, 117 nhãn loài** trong `dataset`, không bao gồm bộ raw và cropped. Tên thư mục loài và tên ảnh được giữ như dataset, đuôi ảnh xuất đổi thành `.png` hoặc `.jpg`.

- `foreground/<loài>/<tên ảnh>.png`: ảnh chim có kênh alpha, nền trong suốt. Mở bằng Photos; màu nền hiển thị tùy ứng dụng.
- `previews/<loài>/<tên ảnh>.jpg`: ảnh đối chiếu ba phần **ảnh gốc → mặt nạ → kết quả trên nền xám**, dùng trình bày cho giảng viên.
- `masks/<loài>/<tên ảnh>.png`: mặt nạ nhị phân, trắng là vùng giữ lại, đen là vùng nền.
- `manifest.json`: danh sách đủ ảnh đầu vào/đầu ra, SHA-256, phương pháp tạo mặt nạ, cờ cần xem lại và thống kê xuất ảnh.
- `verification.json`: kết quả kiểm tra đủ số lượng, kích thước ảnh, kênh alpha khớp mặt nạ và ảnh nguồn không thay đổi.
- `tong_quan.jpg`: 12 ảnh đại diện để xem nhanh bộ kết quả.

Ví dụ mở ảnh: `foreground/017.Cardinal/Cardinal_0006_17684.png`. Để xem đối chiếu, mở `previews/017.Cardinal/Cardinal_0006_17684.jpg`.

## Chạy lại

Mở Terminal tại thư mục gốc `bird-search-nhom18`, dùng môi trường Python có `numpy` và `opencv-python-headless`:

```powershell
python -B 4_tach_nen_dataset.py
```

Nếu môi trường chưa có hai thư viện này, cài bằng `python -m pip install numpy opencv-python-headless`.

Mặc định chương trình xác minh mã băm ảnh trước khi dùng lại mặt nạ trong `preprocess_output`. Ảnh thiếu mặt nạ hợp lệ được chạy lại GrabCut. Một số ảnh cần vùng tiền cảnh chỉ định được khai báo riêng trong `scripts/background_seeds.json`; các vùng này luôn được dùng khi chạy lại. Tham số `--recompute` chạy lại GrabCut cho cả những ảnh có mặt nạ đã lưu. Chương trình chỉ ghi đè các file kết quả xuất cùng tên trong thư mục đích; có thể chọn thư mục mới bằng `--output`.

Mã thuật toán nằm trong `bird_preprocess.py`; file chạy riêng cho bước xuất bộ ảnh là `4_tach_nen_dataset.py`. Dữ liệu nguồn, mặt nạ cũ và cơ sở dữ liệu tìm kiếm không bị sửa.

## Chất lượng kết quả

Đây là kết quả GrabCut, không phải mặt nạ chuẩn được vẽ tay. Có thể còn sót cành cây hoặc mất một phần chi tiết ở ảnh khó. Cờ trong manifest là dấu hiệu cần kiểm tra, không phải điểm độ chính xác; `reviewed: false` nghĩa là chưa được duyệt thủ công toàn bộ.
