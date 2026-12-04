# Tiệm Nhỏ · Lì Xì Xuân Đinh Mùi 2027

Mở `index.html` bằng trình duyệt là xem được, không cần cài đặt gì.
Khi đưa lên mạng, tải **cả thư mục** (giữ nguyên thư mục `assets/`).

```
tet-dinh-mui-2027/
├── index.html              nội dung trang (header, 4 cảnh, Premium, Teen, Liên hệ)
├── assets/
│   ├── css/
│   │   ├── main.css        giao diện chung, 4 cảnh, sản phẩm, liên hệ
│   │   └── header.css      thanh điều hướng + menu điện thoại
│   ├── js/
│   │   ├── main.js         hiệu ứng cuộn 4 cảnh, gấp bao, tải ảnh mẫu, đếm ngược
│   │   └── header.js       viên trượt, ẩn/hiện khi cuộn, vòng tiến độ, menu điện thoại
│   └── img/
│       └── logo-tiem-nho.jpg
└── ban-v1.html             bản đầu tiên (lưu lại để tham khảo)
```

## Chỗ cần sửa

Tìm trong `index.html` các ghi chú:

- `THAY LOGO SHOP TẠI ĐÂY`: chép logo mới vào `assets/img/` rồi đổi `src`.
- `THAY ẢNH BAO LÌ XÌ THIẾT KẾ CHÍNH THỨC TẠI ĐÂY`: ảnh thiết kế thật của từng mẫu.
- `ĐIỀN GIÁ BÁN TẠI ĐÂY`: giá bán của từng mẫu.
- Mục Liên hệ: số điện thoại, email, Zalo, Facebook (hiện là thông tin tạm).
