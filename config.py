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
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_BACKEND = 700  # cv2.CAP_DSHOW (DirectShow) - ổn định hơn trên Windows

# Cấu hình nhận diện
FACE_RECOGNITION_TOLERANCE = 0.6  # Ngưỡng nhận diện (càng thấp càng chính xác)
FACE_DETECTION_MODEL = "hog"  # "hog" (nhanh) hoặc "cnn" (chính xác hơn)

# Cấu hình giao diện
APP_NAME = "Hệ Thống Nhận Diện Khuôn Mặt"
APP_VERSION = "2.0.0"  # Phiên bản với 5 tính năng nâng cao
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 700

# Màu sắc giao diện
COLORS = {
    "primary": "#2563eb",      # Xanh dương chính
    "secondary": "#1e40af",    # Xanh dương đậm
    "success": "#16a34a",      # Xanh lá
    "danger": "#dc2626",       # Đỏ
    "warning": "#f59e0b",      # Vàng cam
    "info": "#0ea5e9",         # Xanh nhạt
    "light": "#f8fafc",        # Trắng nhạt
    "dark": "#1e293b",         # Xám đậm
    "background": "#0f172a",   # Nền tối
    "card": "#1e293b",         # Nền card
    "text": "#f1f5f9",         # Chữ sáng
    "text_secondary": "#94a3b8" # Chữ phụ
}

# Tạo thư mục nếu chưa tồn tại
def create_directories():
    """Tạo các thư mục cần thiết"""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(FACES_DIR, exist_ok=True)

create_directories()
