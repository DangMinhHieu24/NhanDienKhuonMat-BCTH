# MỤC LỤC BÁO CÁO ĐỒ ÁN MÔN HỌC
**ĐỀ TÀI: XÂY DỰNG HỆ THỐNG ĐIỂM DANH NHẬN DIỆN KHUÔN MẶT CÓ TÍCH HỢP CHỐNG GIẢ MẠO**

---

## CHƯƠNG 1: TỔNG QUAN
### 1.1 Đặt vấn đề
### 1.2 Mục tiêu đề tài
### 1.3 Phạm vi đề tài
### 1.4 Ý nghĩa thực tiễn

---

## CHƯƠNG 2: NGHIÊN CỨU LÝ THUYẾT
### 2.1 Tổng quan về công nghệ Nhận diện khuôn mặt
#### 2.1.1 Quy trình nhận diện cơ bản
> **[HÌNH 2.1] Sơ đồ khối quy trình nhận diện khuôn mặt cơ bản**
> *(Gợi ý: Thu thập ảnh -> Tiền xử lý -> Trích xuất đặc trưng -> Nhận diện)*

#### 2.1.2 Các thách thức và giải pháp
### 2.2 Các thuật toán và kỹ thuật sử dụng
#### 2.2.1 Phát hiện khuôn mặt (Face Detection) - SSD ResNet-10
#### 2.2.2 Trích xuất đặc trưng và Nhận diện - LBPH
#### 2.2.3 Kỹ thuật Chống giả mạo (Anti-Spoofing / Liveness Detection)
> **[HÌNH 2.2] Minh họa các hình thức giả mạo khuôn mặt**
> *(Gợi ý: Hình ảnh minh họa việc dùng ảnh in hoặc màn hình điện thoại để giả mạo)*

### 2.3 Công cụ và Môi trường phát triển
#### 2.3.1 Ngôn ngữ Python và thư viện OpenCV
#### 2.3.2 Cơ sở dữ liệu SQLite
#### 2.3.3 Công nghệ Text-to-Speech (Google TTS & pyttsx3)

---

## CHƯƠNG 3: HIỆN THỰC HÓA NGHIÊN CỨU
### 3.1 Phân tích yêu cầu hệ thống
#### 3.1.1 Yêu cầu chức năng
#### 3.1.2 Yêu cầu phi chức năng
#### 3.1.3 Sơ đồ Use Case
> **[HÌNH 3.1] Sơ đồ Use Case Tổng quát của hệ thống**
> *(Mô tả: Admin có quyền Quản lý User, Xem báo cáo; User thực hiện Điểm danh)*

### 3.2 Thiết kế hệ thống
#### 3.2.1 Kiến trúc tổng quan
Hệ thống “Điểm danh Nhận diện Khuôn mặt có Tích hợp Chống giả mạo” được thiết kế theo mô hình kiến trúc client–server đơn máy (standalone desktop application), trong đó toàn bộ các thành phần xử lý, lưu trữ và giao diện đều được triển khai trên cùng một thiết bị. Kiến trúc này phù hợp với môi trường lớp học và tổ chức quy mô nhỏ đến trung bình, đảm bảo tính đơn giản, dễ triển khai và chi phí thấp.

Hệ thống được chia thành các lớp chính như sau:

1. **Lớp giao diện người dùng (Presentation Layer):**
   Cung cấp giao diện đồ họa cho người dùng thông qua thư viện CustomTkinter. Lớp này cho phép người dùng thực hiện các chức năng như đăng nhập, đăng ký khuôn mặt, điểm danh, quản lý danh sách người dùng, xem lịch sử và xuất báo cáo. Giao diện hiển thị hình ảnh camera theo thời gian thực và phản hồi kết quả xử lý trực quan.

2. **Lớp xử lý nghiệp vụ (Business Logic Layer):**
   Thực hiện các chức năng cốt lõi của hệ thống, bao gồm:
   - Phát hiện khuôn mặt.
   - Trích xuất đặc trưng và nhận diện khuôn mặt.
   - Kiểm tra chống giả mạo (Anti-Spoofing).
   - Xử lý logic điểm danh và quản lý người dùng.
   Lớp này đóng vai trò trung tâm, kết nối giữa giao diện và dữ liệu.

3. **Lớp xử lý AI và thị giác máy tính (AI & Computer Vision Layer):**
   Sử dụng các mô hình và thuật toán như SSD ResNet-10 cho phát hiện khuôn mặt, LBPH cho nhận diện, cùng các kỹ thuật phân tích ảnh để phát hiện giả mạo. Lớp này đảm nhiệm việc xử lý hình ảnh từ camera và đưa ra kết quả nhận diện.

4. **Lớp dữ liệu (Data Layer):**
   Sử dụng cơ sở dữ liệu SQLite để lưu trữ thông tin người dùng, dữ liệu khuôn mặt, lịch sử điểm danh và kết quả thống kê. Dữ liệu được quản lý cục bộ, đảm bảo tính bảo mật và không phụ thuộc vào kết nối mạng.

> **[HÌNH 3.2] Sơ đồ Kiến trúc Hệ thống (4-Layer Model)**

#### 3.2.2 Quy trình nghiệp vụ (Activity Diagram)
Phần này trình bày các quy trình xử lý chính dưới dạng biểu đồ hoạt động (Activity Diagram).

**a) Quy trình Đăng nhập**
> **[HÌNH 3.3] Sơ đồ hoạt động - Quy trình Đăng nhập hệ thống**
> *(Nguồn: File ActivityDiagram_DuAn.drawio - Tab 1)*

**b) Quy trình Đăng ký khuôn mặt**
> **[HÌNH 3.4] Sơ đồ hoạt động - Quy trình Đăng ký & Huấn luyện mô hình**
> *(Nguồn: File ActivityDiagram_DuAn.drawio - Tab 2)*

**c) Quy trình Nhận diện và Chống giả mạo**
> **[HÌNH 3.5] Sơ đồ hoạt động - Quy trình Nhận diện & Anti-Spoofing**
> *(Nguồn: File ActivityDiagram_DuAn.drawio - Tab 3)*

#### 3.2.3 Thiết kế Cơ sở dữ liệu (Database Schema)
Hệ thống sử dụng SQLite với 3 bảng chính.

**a) Sơ đồ Quan hệ Thực thể (ERD)**
> **[HÌNH 3.6] Sơ đồ Quan hệ Thực thể (ER Diagram)**
> *(Nguồn: File ERD_DuAn.drawio)*

**b) Chi tiết các bảng dữ liệu**

**Bảng 3.1: Chi tiết bảng `users` (Thông tin người dùng)**
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK, AI | ID nội bộ |
| `user_id` | TEXT | UNIQUE | Mã nhân viên/SV |
| `name` | TEXT | NOT NULL | Họ tên đầy đủ |
| `email` | TEXT | | Email liên hệ |
| `department` | TEXT | | Phòng ban/Lớp |
| `created_at` | TIMESTAMP | | Thời gian tạo |
| `updated_at` | TIMESTAMP | | Thời gian cập nhật |

**Bảng 3.2: Chi tiết bảng `face_encodings` (Dữ liệu khuôn mặt)**
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK, AI | ID nội bộ |
| `user_id` | TEXT | FK | Liên kết bảng users |
| `encoding` | BLOB | NOT NULL | Vector đặc trưng (Binary) |
| `created_at` | TIMESTAMP | | Thời gian thêm mẫu |

**Bảng 3.3: Chi tiết bảng `recognition_history` (Lịch sử điểm danh)**
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK, AI | ID nội bộ |
| `user_id` | TEXT | | Mã người dùng |
| `confidence` | REAL | | Độ tin cậy (%) |
| `recognized_at` | TIMESTAMP | | Thời gian điểm danh |

### 3.3 Xây dựng và Cài đặt
#### 3.3.1 Tổ chức mã nguồn
#### 3.3.2 Giao diện chức năng Đăng ký
> **[HÌNH 3.7] Giao diện chức năng Đăng ký khuôn mặt**
> *(Chụp ảnh màn hình giao diện khi đang thêm người mới)*

#### 3.3.3 Giao diện chức năng Nhận diện và Điểm danh
> **[HÌNH 3.8] Giao diện Điểm danh thành công**
> *(Chụp ảnh màn hình khi nhận diện đúng người dùng)*

> **[HÌNH 3.9] Cảnh báo chống giả mạo**
> *(Chụp ảnh màn hình khi hệ thống yêu cầu xoay đầu)*

#### 3.3.4 Xử lý các vấn đề kỹ thuật (Đa luồng, Tối ưu hóa)

---

## CHƯƠNG 4: KẾT QUẢ NGHIÊN CỨU
### 4.1 Môi trường và Kịch bản thử nghiệm
### 4.2 Kết quả đạt được
#### 4.2.1 Kết quả nhận diện khuôn mặt
> **[BẢNG 4.1] Thống kê kết quả thử nghiệm nhận diện**
> *(Ví dụ: Tổng số lần thử: 50, Thành công: 48, Tỉ lệ: 96%)*

#### 4.2.2 Kết quả phát hiện giả mạo
> **[BẢNG 4.2] Thống kê kết quả chống giả mạo**
> *(Thử nghiệm với ảnh điện thoại, ảnh in giấy...)*

#### 4.2.3 Kết quả các chức năng quản lý
### 4.3 Đánh giá hiệu năng và Độ chính xác

---

## CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
### 5.1 Kết luận chung
### 5.2 Các hạn chế còn tồn tại
### 5.3 Hướng phát triển trong tương lai

---

## DANH MỤC TÀI LIỆU THAM KHẢO

---

## PHỤ LỤC
### Phụ lục 1: Hướng dẫn cài đặt và sử dụng
### Phụ lục 2: Một số đoạn mã nguồn quan trọng
