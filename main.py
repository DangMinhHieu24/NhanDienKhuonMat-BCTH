"""
Hệ Thống Nhận Diện Khuôn Mặt
Face Recognition System v2.0

Tính năng chính:
- Nhận diện khuôn mặt real-time bằng OpenCV LBPH
- Anti-Spoofing chống giả mạo
- Đăng ký nhiều ảnh để tăng độ chính xác
- Xuất báo cáo Excel (lịch sử, điểm danh, thống kê)
- Đồ thị thống kê trực quan
- Thông báo âm thanh

Tác giả: [Tên sinh viên]
MSSV: [Mã số sinh viên]
Môn học: [Tên môn học]
"""
import sys
import os

# Thêm thư mục gốc vào path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import APP_NAME, APP_VERSION, create_directories
from database.db_manager import DatabaseManager
from models.face_recognition_model import FaceRecognitionModel
from gui.main_window import MainWindow


def main():
    """Hàm chính chạy ứng dụng"""
    print(f"╔{'═'*50}╗")
    print(f"║{APP_NAME:^50}║")
    print(f"║{f'Version {APP_VERSION}':^50}║")
    print(f"╚{'═'*50}╝")
    print()
    
    # Tạo thư mục cần thiết
    print("📁 Đang khởi tạo thư mục...")
    create_directories()
    
    # Khởi tạo database
    print("📦 Đang kết nối database...")
    db_manager = DatabaseManager()
    
    # Khởi tạo model nhận diện
    print("🤖 Đang tải model nhận diện khuôn mặt...")
    try:
        face_model = FaceRecognitionModel()
        print(f"   ✓ Đã tải {len(face_model.label_to_user)} người dùng")
    except Exception as e:
        print(f"   ⚠ Lỗi tải model: {e}")
        face_model = FaceRecognitionModel.__new__(FaceRecognitionModel)
        face_model.db = db_manager
        face_model.label_to_user = {}
        face_model.user_to_label = {}
    
    # Khởi tạo giao diện
    print("🎨 Đang khởi tạo giao diện...")
    print()
    print("=" * 52)
    print("🚀 Ứng dụng đang chạy! Đóng cửa sổ để thoát.")
    print("=" * 52)
    
    # Chạy ứng dụng
    app = MainWindow(face_model, db_manager)
    app.mainloop()


if __name__ == "__main__":
    main()
