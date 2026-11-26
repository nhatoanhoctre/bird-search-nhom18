# Kết quả đánh giá tổng hợp

1016 ảnh quản lý; 1008 vector hợp lệ; 8 ảnh bị từ chối.
117 query / 891 ảnh gallery / seed 42.
Mỗi loài lấy một query có vector sẵn; loại toàn bộ query khỏi gallery.
Ảnh liên quan được xác định bằng cùng nhãn thư mục; lấy trung bình theo query.
AP@5 chia cho min(5, số ảnh liên quan trong gallery).

| Chỉ số | Kết quả |
| --- | ---: |
| P@1 | 4.27% |
| P@5 | 4.79% |
| R@5 | 3.33% |
| mAP@5 | 2.68% |

Đúng hạng 1: 5/117; tổng ảnh cùng nhãn trong Top 5: 28/585.
Query không có ảnh cùng nhãn trong Top 5: 92.

Đây là phép so khớp vector đã lưu; chưa bao gồm thời gian chuẩn hóa và trích xuất ảnh tải mới.
Điểm cosine không phải xác suất cùng loài. Đánh giá nhãn loài chỉ là chỉ báo thay thế cho tương đồng thị giác.
Các ca tốt/trung gian/khó được chọn sau đánh giá để minh họa, không phải ba query dùng tính trung bình.
