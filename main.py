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
import customtkinter as ctk
from config import APP_NAME, APP_VERSION, create_directories
from database.db_manager import DatabaseManager
from models.face_recognition_model import FaceRecognitionModel
from gui.main_window import MainWindow
from gui.login_frame import LoginFrame


def main():
    """Hàm chính chạy ứng dụng"""
    print(f"╔{'═'*50}╗")
    print(f"║{APP_NAME:^50}║")
    print(f"║{f'Version {APP_VERSION}':^50}║")
    print(f"╚{'═'*50}╝")
    
    # Tạo thư mục cần thiết
    create_directories()
    
    # Khởi tạo database
    db_manager = DatabaseManager()
    
    # Khởi tạo model
    try:
        face_model = FaceRecognitionModel()
    except Exception as e:
        print(f"❌ Critical Error: Cannot initialize Face Model: {e}")
        # Show error dialog (requires a root window, but we are in console mostly here before UI)
        # We will try to continue with a degraded model or exit
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")
        return
    
    # --- LOGIN FLOW ---
    # Launch Login Window
    login_app = ctk.CTk()
    login_app.title(f"Đăng nhập - {APP_NAME}")
    login_app.geometry("500x600")
    
    # Center on screen
    w, h = 500, 600
    ws = login_app.winfo_screenwidth()
    hs = login_app.winfo_screenheight()
    x = (ws/2) - (w/2)
    y = (hs/2) - (h/2)
    login_app.geometry('%dx%d+%d+%d' % (w, h, x, y))
    
    def on_login_success():
        print("✅ Logged in successfully!")
        login_app.destroy()
        
        # Launch Main Window
        app = MainWindow(face_model, db_manager)
        app.mainloop()
        
    login_frame = LoginFrame(login_app, on_login_success)
    login_frame.pack(fill="both", expand=True)
    
    login_app.mainloop()




if __name__ == "__main__":
    main()
