"""
Frame nhận diện khuôn mặt
Với tính năng thông báo âm thanh
"""
import customtkinter as ctk
import cv2
from PIL import Image
import threading
import time
from datetime import datetime
from config import COLORS, CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT
from .components import ModernButton, ModernLabel, CardFrame, StatCard
from utils.helpers import cv2_to_pil
from utils.sound_manager import get_sound_manager


class RecognitionFrame(ctk.CTkFrame):
    """Giao diện nhận diện khuôn mặt với thông báo âm thanh"""
    
    def __init__(self, master, face_model, db_manager):
        super().__init__(master, fg_color="transparent")
        
        self.face_model = face_model
        self.db = db_manager
        self.cap = None
        self.is_camera_running = False
        self.is_recognizing = False
        self.last_recognized = {}
        self.recognition_cooldown = 3  # Giây giữa các lần ghi nhận
        
        # Sound manager
        self.sound = get_sound_manager()
        self.sound_enabled = True
        
        # Anti-spoofing
        self.anti_spoofing_enabled = True
        
        # Cooldown cho cảnh báo giả mạo (tránh spam âm thanh)
        self.last_spoof_warning = 0
        self.spoof_warning_cooldown = 3  # Giây
        
        self.setup_ui()
    
    def setup_ui(self):
        """Thiết lập giao diện"""
        # Layout 2 cột
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # ===== CỘT TRÁI: CAMERA =====
        left_frame = ctk.CTkFrame(self, fg_color="transparent")
        left_frame.grid(row=0, column=0, padx=(0, 10), pady=0, sticky="nsew")
        left_frame.grid_rowconfigure(1, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)
        
        # Camera card
        camera_card = CardFrame(left_frame, title="🔍 Nhận diện khuôn mặt (Có Anti-Spoofing)")
        camera_card.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        
        # Video frame - lớn hơn
        self.video_label = ctk.CTkLabel(
            camera_card, text="Nhấn 'Bắt đầu nhận diện' để khởi động",
            width=640, height=480,
            fg_color=COLORS["dark"],
            corner_radius=10,
            font=ctk.CTkFont(size=16)
        )
        self.video_label.pack(padx=20, pady=10)
        
        # Controls row 1
        controls = ctk.CTkFrame(camera_card, fg_color="transparent")
        controls.pack(fill="x", padx=20, pady=(0, 5))
        
        self.btn_start = ModernButton(
            controls, text="▶️ Bắt đầu nhận diện",
            command=self.toggle_recognition,
            style="success", width=170
        )
        self.btn_start.pack(side="left", padx=3)
        
        self.btn_refresh = ModernButton(
            controls, text="🔄 Tải lại",
            command=self.refresh_data,
            style="info", width=100
        )
        self.btn_refresh.pack(side="left", padx=3)
        
        # Nút bật/tắt âm thanh
        self.btn_sound = ModernButton(
            controls, text="🔊 Âm thanh",
            command=self.toggle_sound,
            style="secondary", width=110
        )
        self.btn_sound.pack(side="left", padx=3)
        
        # Nút bật/tắt Anti-Spoofing
        self.btn_anti_spoof = ModernButton(
            controls, text="🛡️ Anti-Spoof: BẬT",
            command=self.toggle_anti_spoofing,
            style="warning", width=140
        )
        self.btn_anti_spoof.pack(side="left", padx=3)
        
        # Status
        self.status_label = ModernLabel(
            controls, text="⚪ Sẵn sàng",
            style="normal",
            text_color=COLORS["text_secondary"]
        )
        self.status_label.pack(side="right", padx=10)
        
        # ===== CỘT PHẢI: THÔNG TIN =====
        right_frame = ctk.CTkFrame(self, fg_color="transparent")
        right_frame.grid(row=0, column=1, padx=(10, 0), pady=0, sticky="nsew")
        right_frame.grid_rowconfigure(2, weight=1)
        right_frame.grid_columnconfigure(0, weight=1)
        
        # Stats cards
        stats_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        stats_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        stats = self.db.get_statistics()
        
        self.stat_users = StatCard(
            stats_frame, "Người dùng",
            stats['total_users'], "👥",
            COLORS["primary"]
        )
        self.stat_users.pack(fill="x", pady=5)
        
        # Hiển thị số người điểm danh / tổng số người
        attendance_text = f"{stats['today_unique_users']}/{stats['total_users']}"
        self.stat_today = StatCard(
            stats_frame, "Điểm danh hôm nay",
            attendance_text, "✅",
            COLORS["success"]
        )
        self.stat_today.pack(fill="x", pady=5)
        
        # Người được nhận diện
        recognized_card = CardFrame(right_frame, title="✅ Người vừa nhận diện")
        recognized_card.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        
        self.recognized_frame = ctk.CTkFrame(recognized_card, fg_color="transparent")
        self.recognized_frame.pack(fill="both", expand=True, padx=15, pady=10)
        
        # Avatar
        self.avatar_label = ctk.CTkLabel(
            self.recognized_frame, text="👤",
            width=100, height=100,
            fg_color=COLORS["dark"],
            corner_radius=50,
            font=ctk.CTkFont(size=48)
        )
        self.avatar_label.pack(pady=10)
        
        self.name_label = ctk.CTkLabel(
            self.recognized_frame, text="Chưa nhận diện",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLORS["text"]
        )
        self.name_label.pack(pady=5)
        
        self.id_label = ctk.CTkLabel(
            self.recognized_frame, text="",
            font=ctk.CTkFont(size=14),
            text_color=COLORS["text_secondary"]
        )
        self.id_label.pack()
        
        self.confidence_label = ctk.CTkLabel(
            self.recognized_frame, text="",
            font=ctk.CTkFont(size=14),
            text_color=COLORS["success"]
        )
        self.confidence_label.pack(pady=5)
        
        self.time_label = ctk.CTkLabel(
            self.recognized_frame, text="",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"]
        )
        self.time_label.pack()
        
        # Lịch sử gần đây
        history_card = CardFrame(right_frame, title="📋 Lịch sử gần đây")
        history_card.grid(row=2, column=0, sticky="nsew")
        
        self.history_frame = ctk.CTkScrollableFrame(
            history_card, fg_color="transparent", height=200
        )
        self.history_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.load_history()
    
    def toggle_recognition(self):
        """Bật/tắt nhận diện"""
        if self.is_camera_running:
            self.stop_recognition()
        else:
            self.start_recognition()
    
    def start_recognition(self):
        """Bắt đầu nhận diện"""
        # Sử dụng DirectShow backend (ổn định hơn trên Windows)
        self.cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        
        if self.cap.isOpened():
            # Cấu hình camera
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Giảm buffer để giảm lag
        
        if not self.cap.isOpened():
            self.status_label.configure(text="❌ Lỗi camera", text_color=COLORS["danger"])
            if self.sound_enabled:
                self.sound.play_error()
            return
        
        self.is_camera_running = True
        self.is_recognizing = True
        
        self.btn_start.configure(text="⏹️ Dừng nhận diện", fg_color=COLORS["danger"])
        self.status_label.configure(text="🟢 Đang nhận diện...", text_color=COLORS["success"])
        
        # Phát âm thanh bật camera
        if self.sound_enabled:
            self.sound.play_camera_on()
        
        # Start thread
        self.video_thread = threading.Thread(target=self.recognition_loop, daemon=True)
        self.video_thread.start()
    
    def stop_recognition(self):
        """Dừng nhận diện"""
        self.is_camera_running = False
        self.is_recognizing = False
        
        if self.cap:
            self.cap.release()
            self.cap = None
        
        self.btn_start.configure(text="▶️ Bắt đầu nhận diện", fg_color=COLORS["success"])
        self.status_label.configure(text="⚪ Đã dừng", text_color=COLORS["text_secondary"])
        self.video_label.configure(image=None, text="Nhấn 'Bắt đầu nhận diện' để khởi động")
        
        # Phát âm thanh tắt camera
        if self.sound_enabled:
            self.sound.play_camera_off()
    
    def recognition_loop(self):
        """Vòng lặp nhận diện"""
        frame_skip = 0  # Bộ đếm để giảm tần suất xử lý anti-spoofing
        cached_results = []  # Cache kết quả để giảm lag
        retry_count = 0  # Đếm số lần thử lại khi camera fail
        
        while self.is_camera_running:
            if self.cap:
                ret, frame = self.cap.read()
                
                if not ret:
                    retry_count += 1
                    if retry_count > 30:  # Sau 30 lần thử (~3 giây)
                        # Thử mở lại camera
                        self.cap.release()
                        self.cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
                        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
                        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
                        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                        retry_count = 0
                    time.sleep(0.1)
                    continue
                
                retry_count = 0  # Reset counter khi đọc được frame
                if ret:
                    # Flip frame TRƯỚC để chữ hiển thị đúng chiều
                    frame = cv2.flip(frame, 1)
                    
                    # Chỉ chạy nhận diện mỗi 3 frame để giảm lag
                    frame_skip += 1
                    if frame_skip >= 3:
                        frame_skip = 0
                        
                        # Nhận diện với anti-spoofing
                        cached_results = self.face_model.recognize_faces(
                            frame, 
                            check_liveness=self.anti_spoofing_enabled
                        )
                        
                        # Xử lý kết quả
                        for result in cached_results:
                            # Chỉ xử lý nếu là khuôn mặt thật (hoặc anti-spoof tắt)
                            if result['user_id'] is not None:
                                is_real = result.get('is_real', True)
                                if is_real or not self.anti_spoofing_enabled:
                                    self.process_recognition(result)
                                else:
                                    # Phát âm thanh cảnh báo nếu phát hiện giả mạo (có cooldown)
                                    current_time = time.time()
                                    if self.sound_enabled and (current_time - self.last_spoof_warning) > self.spoof_warning_cooldown:
                                        self.sound.play_warning()
                                        self.last_spoof_warning = current_time
                    
                    # Vẽ khung với kết quả đã cache (SAU khi flip)
                    frame = self.face_model.draw_face_boxes(
                        frame, cached_results, 
                        show_liveness=self.anti_spoofing_enabled
                    )
                    
                    # Resize
                    frame = cv2.resize(frame, (640, 480))
                    
                    # Hiển thị
                    pil_image = cv2_to_pil(frame)
                    photo = ctk.CTkImage(pil_image, size=(640, 480))
                    
                    self.video_label.configure(image=photo, text="")
                    self.video_label.image = photo
            
            time.sleep(0.01)  # ~100 FPS display, nhận diện mỗi 3 frame
    
    def process_recognition(self, result):
        """Xử lý khi nhận diện được người"""
        user_id = result['user_id']
        current_time = time.time()
        
        # Check cooldown
        if user_id in self.last_recognized:
            if current_time - self.last_recognized[user_id] < self.recognition_cooldown:
                return
        
        self.last_recognized[user_id] = current_time
        
        # Lấy thông tin user
        user = self.db.get_user(user_id)
        if user:
            # Cập nhật UI
            self.name_label.configure(text=user['name'])
            self.id_label.configure(text=f"ID: {user_id}")
            self.confidence_label.configure(
                text=f"Độ tin cậy: {result['confidence']*100:.1f}%"
            )
            self.time_label.configure(
                text=datetime.now().strftime("%H:%M:%S - %d/%m/%Y")
            )
            
            # Avatar
            self.avatar_label.configure(text="✅", fg_color=COLORS["success"])
            
            # Lưu lịch sử
            self.db.add_recognition_history(
                user_id, user['name'],
                result['confidence'], "success"
            )
            
            # Phát âm thanh nhận diện thành công
            if self.sound_enabled:
                self.sound.play_recognized(user['name'])
            
            # Refresh (kiểm tra widget còn tồn tại)
            if self.winfo_exists():
                self.after(100, self.safe_load_history)
                self.after(100, self.update_stats)
    
    def safe_load_history(self):
        """Tải lịch sử an toàn (kiểm tra widget)"""
        if self.winfo_exists():
            self.load_history()
    
    def load_history(self):
        """Tải lịch sử nhận diện"""
        # Kiểm tra widget còn tồn tại
        if not self.winfo_exists():
            return
            
        # Clear
        for widget in self.history_frame.winfo_children():
            widget.destroy()
        
        history = self.db.get_recognition_history(limit=10)
        
        if not history:
            label = ctk.CTkLabel(
                self.history_frame, text="Chưa có lịch sử",
                text_color=COLORS["text_secondary"]
            )
            label.pack(pady=20)
            return
        
        for item in history:
            frame = ctk.CTkFrame(
                self.history_frame, fg_color=COLORS["dark"],
                corner_radius=8, height=50
            )
            frame.pack(fill="x", pady=2)
            frame.pack_propagate(False)
            
            # Name
            name_lbl = ctk.CTkLabel(
                frame, text=item['user_name'],
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=COLORS["text"]
            )
            name_lbl.pack(side="left", padx=10, pady=10)
            
            # Time
            time_str = item['recognized_at']
            if isinstance(time_str, str):
                try:
                    dt = datetime.fromisoformat(time_str)
                    time_str = dt.strftime("%H:%M")
                except:
                    pass
            
            time_lbl = ctk.CTkLabel(
                frame, text=time_str,
                font=ctk.CTkFont(size=11),
                text_color=COLORS["text_secondary"]
            )
            time_lbl.pack(side="right", padx=10)
    
    def update_stats(self):
        """Cập nhật thống kê"""
        stats = self.db.get_statistics()
        self.stat_users.update_value(stats['total_users'])
        attendance_text = f"{stats['today_unique_users']}/{stats['total_users']}"
        self.stat_today.update_value(attendance_text)
    
    def refresh_data(self):
        """Tải lại dữ liệu khuôn mặt"""
        self.face_model.load_known_faces()
        self.update_stats()
        self.load_history()
        self.status_label.configure(
            text="✅ Đã tải lại dữ liệu",
            text_color=COLORS["success"]
        )
        if self.sound_enabled:
            self.sound.play_success()
    
    def toggle_sound(self):
        """Bật/tắt âm thanh thông báo"""
        self.sound_enabled = not self.sound_enabled
        self.sound.set_enabled(self.sound_enabled)
        
        if self.sound_enabled:
            self.btn_sound.configure(text="🔊 Âm thanh", fg_color=COLORS["secondary"])
        else:
            self.btn_sound.configure(text="🔇 Tắt tiếng", fg_color=COLORS["dark"])
    
    def toggle_anti_spoofing(self):
        """Bật/tắt tính năng Anti-Spoofing"""
        self.anti_spoofing_enabled = not self.anti_spoofing_enabled
        
        if self.anti_spoofing_enabled:
            self.btn_anti_spoof.configure(
                text="🛡️ Anti-Spoof: BẬT", 
                fg_color=COLORS["warning"]
            )
            self.status_label.configure(
                text="🛡️ Anti-Spoofing đã bật",
                text_color=COLORS["success"]
            )
        else:
            self.btn_anti_spoof.configure(
                text="🛡️ Anti-Spoof: TẮT", 
                fg_color=COLORS["dark"]
            )
            self.status_label.configure(
                text="⚠️ Anti-Spoofing đã tắt",
                text_color=COLORS["warning"]
            )
    
    def cleanup(self):
        """Dọn dẹp"""
        self.stop_recognition()
