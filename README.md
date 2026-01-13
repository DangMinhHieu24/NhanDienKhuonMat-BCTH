# 🎯 HỆ THỐNG NHẬN DIỆN KHUÔN MẶT
## Face Recognition System v2.0

---

### 📋 Mô tả dự án
Hệ thống nhận diện khuôn mặt sử dụng trí tuệ nhân tạo (AI) và thị giác máy tính (Computer Vision) để nhận dạng và xác thực danh tính người dùng thông qua khuôn mặt. Ứng dụng được phát triển bằng Python với giao diện đẹp mắt, hiện đại.

---

### ✨ Tính năng chính

#### 🔹 Tính năng cơ bản:
- 📸 **Đăng ký khuôn mặt**: Chụp và lưu trữ khuôn mặt người dùng
- 🔍 **Nhận diện khuôn mặt**: Nhận diện người dùng qua camera realtime
- 👥 **Quản lý người dùng**: Thêm, sửa, xóa thông tin người dùng
- 📊 **Thống kê**: Xem lịch sử nhận diện và thống kê
- 🎨 **Giao diện đẹp**: Giao diện hiện đại với dark theme

#### 🔹 Tính năng nâng cao (5 tính năng):
| # | Tính năng | Mô tả |
|---|-----------|-------|
| 1 | 📥 **Xuất báo cáo Excel** | Xuất lịch sử, danh sách người dùng, báo cáo điểm danh |
| 2 | 📸 **Đăng ký nhiều ảnh** | Chụp 5-10 ảnh với các góc khác nhau để tăng độ chính xác |
| 3 | 🔊 **Thông báo âm thanh** | Âm thanh khi nhận diện thành công, lỗi, cảnh báo |
| 4 | 📈 **Đồ thị thống kê** | Biểu đồ cột theo ngày, biểu đồ theo người dùng |
| 5 | 🛡️ **Anti-Spoofing** | Chống giả mạo bằng phân tích texture, blur, màu sắc |

### 🛠️ Công nghệ sử dụng
| Thành phần | Công nghệ |
|------------|-----------|
| Ngôn ngữ | Python 3.11 |
| Nhận diện | OpenCV LBPH Face Recognizer |
| Phát hiện | Haar Cascade Classifier |
| Giao diện | CustomTkinter (Dark Theme) |
| CSDL | SQLite |
| Export | openpyxl, matplotlib |

### 📦 Cài đặt

1. **Clone hoặc tải dự án về máy**

2. **Cài đặt các thư viện cần thiết**:
```bash
pip install -r requirements.txt
```

3. **Chạy ứng dụng**:
```bash
python main.py
```

### 📁 Cấu trúc thư mục
```
BaoCaoThayHung/
├── main.py                 # File chính
├── config.py               # Cấu hình
├── requirements.txt        # Thư viện
├── README.md               # Hướng dẫn
├── database/
│   └── db_manager.py       # Quản lý SQLite
├── models/
│   └── face_recognition_model.py  # Model + Anti-Spoofing
├── gui/
│   ├── main_window.py      # Cửa sổ chính
│   ├── register_frame.py   # Đăng ký nhiều ảnh
│   ├── recognition_frame.py # Nhận diện + Anti-Spoof
│   ├── manage_frame.py     # Quản lý người dùng
│   ├── history_frame.py    # Lịch sử + Export + Đồ thị
│   └── components.py       # UI components
├── utils/
│   ├── helpers.py          # Hàm tiện ích
│   ├── excel_exporter.py   # Xuất Excel
│   └── sound_manager.py    # Âm thanh
└── data/
    ├── faces/              # Ảnh khuôn mặt + Model
    ├── exports/            # File Excel xuất
    └── database.db         # Database
```

### 🛡️ Chi tiết Anti-Spoofing
Hệ thống sử dụng 4 phương pháp phát hiện khuôn mặt giả:
1. **Blur Detection**: Laplacian variance
2. **Texture Analysis**: LBP (Local Binary Pattern)
3. **Color Analysis**: Phân bố màu HSV
4. **Edge Analysis**: Sobel gradient

### 📊 Báo cáo Excel
1. Lịch sử nhận diện
2. Danh sách người dùng
3. Điểm danh hôm nay
4. Điểm danh tuần

### 👨‍💻 Tác giả
- Sinh viên: [Tên sinh viên]
- MSSV: [Mã số sinh viên]
- Lớp: [Tên lớp]

### 📝 Giấy phép
Dự án được phát triển cho mục đích học tập.

---
© 2026 - Đồ án môn học
