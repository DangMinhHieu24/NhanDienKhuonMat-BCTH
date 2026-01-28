"""
Cấu hình cho ứng dụng Nhận diện Khuôn mặt
"""
import os

# Đường dẫn gốc của dự án
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Đường dẫn thư mục data
DATA_DIR = os.path.join(BASE_DIR, "data")
FACES_DIR = os.path.join(DATA_DIR, "faces")
DATABASE_PATH = os.path.join(DATA_DIR, "database.db")

# Cấu hình camera
CAMERA_INDEX = 0  # Camera laptop
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_BACKEND = 700  # cv2.CAP_DSHOW (DirectShow) - ổn định hơn trên Windows

# Cấu hình nhận diện
FACE_RECOGNITION_TOLERANCE = 0.6  # Ngưỡng nhận diện (càng thấp càng chính xác)
FACE_DETECTION_MODEL = "hog"  # "hog" (nhanh) hoặc "cnn" (chính xác hơn)

# Cấu hình điểm danh
ATTENDANCE_START_TIME = "08:00"  # Giờ bắt đầu làm việc
ATTENDANCE_LATE_THRESHOLD = 15   # Cho phép đi muộn (phút) trước khi tính là muộn


# Cấu hình giao diện
APP_NAME = "Hệ Thống Nhận Diện Khuôn Mặt"
APP_VERSION = "2.0.0"  # Phiên bản với 5 tính năng nâng cao
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 700

# Màu sắc giao diện
COLORS = {
    # Format: (Light Mode, Dark Mode)
    "primary": ("#3b82f6", "#2563eb"),      # Xanh dương
    "secondary": ("#60a5fa", "#1e40af"),    # Xanh dương nhạt/đậm
    "success": ("#22c55e", "#16a34a"),      # Xanh lá
    "danger": ("#ef4444", "#dc2626"),       # Đỏ
    "warning": ("#f59e0b", "#d97706"),      # Vàng cam
    "info": ("#38bdf8", "#0ea5e9"),         # Xanh nhạt
    "light": ("#f1f5f9", "#f8fafc"),        # Trắng nhạt
    "dark": ("#cbd5e1", "#1e293b"),         # Xám
    "background": ("#f8fafc", "#0f172a"),   # Nền: Trắng / Tối
    "card": ("#ffffff", "#1e293b"),         # Card: Trắng / Tối
    "text": ("#0f172a", "#f1f5f9"),         # Chữ: Đen / Trắng
    "text_secondary": ("#475569", "#94a3b8") # Chữ phụ: Xám đậm / Xám nhạt
}

# Tạo thư mục nếu chưa tồn tại
def create_directories():
    """Tạo các thư mục cần thiết"""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(FACES_DIR, exist_ok=True)

create_directories()
