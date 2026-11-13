# Kết quả đánh giá truy hồi

Số liệu của lần đánh giá gốc: 1.008 vector hợp lệ, 117 query giữ riêng, gallery 891 ảnh, seed 42. Nhãn thư mục chỉ dùng để tính chỉ số, không dùng để xếp hạng.

| Chỉ số | Giá trị |
|---|---:|
| P1 | 4.27% |
| P5 | 4.79% |
| R5 | 3.33% |
| AP5 | 2.68% |

Trung vị so khớp và xếp hạng: 2.022 ms. Phân vị 95% trên 30 lượt: 2.229 ms. Phép đo này không bao gồm trích xuất ảnh mới.

Các ca tốt, trung gian và khó được chọn sau khi chạy toàn bộ tập đánh giá. Ca Crested Auklet thuộc loài không có trong dataset tìm kiếm. Điểm cosine không phải xác suất cùng loài. Chất lượng truy hồi theo nhãn còn thấp và được trình bày đầy đủ trong báo cáo.

Giao diện demo hiện tìm trên toàn bộ 1.008 vector; ảnh đầu vào có kích thước bất kỳ được fit và đệm nền về 300 × 300. Quy trình đánh giá gốc sử dụng ảnh giữ riêng đã chuẩn hóa theo dữ liệu của nhóm, nên không đồng nhất với mọi ảnh tải lên mới.
