"""
Frame quản lý người dùng
"""
import customtkinter as ctk
import os
import cv2
import threading
import time
from PIL import Image
from config import COLORS, FACES_DIR, CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT
from .components import (
    ModernButton, ModernEntry, ModernLabel, CardFrame, 
    MessageDialog, ConfirmDialog, DataTable
)
from utils.helpers import format_datetime, cv2_to_pil


class ManageFrame(ctk.CTkFrame):
    """Giao diện quản lý người dùng"""
    
    def __init__(self, master, face_model, db_manager):
        super().__init__(master, fg_color="transparent")
        
        self.face_model = face_model
        self.db = db_manager
        self.selected_user = None
        
        self.setup_ui()
        self.load_users()
    
    def setup_ui(self):
        """Thiết lập giao diện"""
        # Layout 2 cột
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # ===== CỘT TRÁI: DANH SÁCH =====
        list_card = CardFrame(self, title="👥 Danh sách người dùng")
        list_card.grid(row=0, column=0, padx=(0, 10), pady=0, sticky="nsew")
        
        # Search bar
        search_frame = ctk.CTkFrame(list_card, fg_color="transparent")
        search_frame.pack(fill="x", padx=20, pady=10)
        
        self.search_entry = ModernEntry(search_frame, placeholder="🔍 Tìm kiếm...")
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", self.on_search)
        
        btn_refresh = ModernButton(
            search_frame, text="🔄",
            command=self.load_users,
            style="info", width=50
        )
        btn_refresh.pack(side="right")
        
        # Users list
        self.users_frame = ctk.CTkScrollableFrame(
            list_card, fg_color="transparent"
        )
        self.users_frame.pack(fill="both", expand=True, padx=15, pady=10)
        
        # Stats
        self.stats_label = ModernLabel(
            list_card, text="Tổng: 0 người dùng",
            style="small",
            text_color=COLORS["text_secondary"]
        )
        self.stats_label.pack(pady=10)
        
        # ===== CỘT PHẢI: CHI TIẾT =====
        detail_card = CardFrame(self, title="📋 Chi tiết người dùng")
        detail_card.grid(row=0, column=1, padx=(10, 0), pady=0, sticky="nsew")
        
        detail_container = ctk.CTkFrame(detail_card, fg_color="transparent")
        detail_container.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Avatar
        self.avatar_frame = ctk.CTkFrame(
            detail_container, fg_color=COLORS["dark"],
            width=150, height=150, corner_radius=75
        )
        self.avatar_frame.pack(pady=20)
        self.avatar_frame.pack_propagate(False)
        
        self.avatar_label = ctk.CTkLabel(
            self.avatar_frame, text="👤",
            font=ctk.CTkFont(size=64)
        )
        self.avatar_label.place(relx=0.5, rely=0.5, anchor="center")
        
        # Info fields
        fields = [
            ("Mã người dùng", "user_id"),
            ("Họ và tên", "name"),
            ("Email", "email"),
            ("Số điện thoại", "phone"),
            ("Phòng ban/Lớp", "department"),
            ("Số ảnh khuôn mặt", "face_count"),
            ("Ngày tạo", "created_at"),
        ]
        
        self.detail_labels = {}
        
        for label_text, key in fields:
            frame = ctk.CTkFrame(detail_container, fg_color="transparent")
            frame.pack(fill="x", pady=5)
            
            lbl = ctk.CTkLabel(
                frame, text=f"{label_text}:",
                font=ctk.CTkFont(size=12),
                text_color=COLORS["text_secondary"],
                width=120, anchor="w"
            )
            lbl.pack(side="left")
            
            value_lbl = ctk.CTkLabel(
                frame, text="-",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=COLORS["text"],
                anchor="w"
            )
            value_lbl.pack(side="left", fill="x", expand=True)
            
            self.detail_labels[key] = value_lbl
        
        # Action buttons
        action_frame = ctk.CTkFrame(detail_container, fg_color="transparent")
        action_frame.pack(fill="x", pady=20)
        
        self.btn_edit = ModernButton(
            action_frame, text="✏️ Sửa",
            command=self.edit_user,
            style="primary", width=100
        )
        self.btn_edit.pack(side="left", padx=5)
        self.btn_edit.configure(state="disabled")
        
        self.btn_add_face = ModernButton(
            action_frame, text="📸 Thêm ảnh",
            command=self.add_face,
            style="info", width=100
        )
        self.btn_add_face.pack(side="left", padx=5)
        self.btn_add_face.configure(state="disabled")
        
        self.btn_delete = ModernButton(
            action_frame, text="🗑️ Xóa",
            command=self.delete_user,
            style="danger", width=100
        )
        self.btn_delete.pack(side="left", padx=5)
        self.btn_delete.configure(state="disabled")
        
        # Face images
        faces_label = ModernLabel(
            detail_container, text="Ảnh khuôn mặt đã đăng ký:",
            style="heading"
        )
        faces_label.pack(anchor="w", pady=(20, 10))
        
        self.faces_frame = ctk.CTkScrollableFrame(
            detail_container, fg_color=COLORS["dark"],
            height=120, orientation="horizontal"
        )
        self.faces_frame.pack(fill="x")
    
    def load_users(self):
        """Tải danh sách người dùng"""
        # Clear
        for widget in self.users_frame.winfo_children():
            widget.destroy()
        
        users = self.db.get_all_users()
        self.stats_label.configure(text=f"Tổng: {len(users)} người dùng")
        
        if not users:
            label = ctk.CTkLabel(
                self.users_frame, text="Chưa có người dùng nào",
                text_color=COLORS["text_secondary"]
            )
            label.pack(pady=50)
            return
        
        for user in users:
            self.create_user_card(user)
    
    def create_user_card(self, user):
        """Tạo card cho một người dùng"""
        card = ctk.CTkFrame(
            self.users_frame, fg_color=COLORS["dark"],
            corner_radius=10, height=70
        )
        card.pack(fill="x", pady=3)
        card.pack_propagate(False)
        
        # Bind click
        card.bind("<Button-1>", lambda e, u=user: self.select_user(u))
        
        # Avatar nhỏ
        avatar = ctk.CTkLabel(
            card, text="👤",
            font=ctk.CTkFont(size=28),
            width=50
        )
        avatar.pack(side="left", padx=10)
        avatar.bind("<Button-1>", lambda e, u=user: self.select_user(u))
        
        # Info
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(side="left", fill="both", expand=True, pady=10)
        info_frame.bind("<Button-1>", lambda e, u=user: self.select_user(u))
        
        name_lbl = ctk.CTkLabel(
            info_frame, text=user['name'],
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["text"], anchor="w"
        )
        name_lbl.pack(fill="x")
        name_lbl.bind("<Button-1>", lambda e, u=user: self.select_user(u))
        
        id_lbl = ctk.CTkLabel(
            info_frame, text=f"ID: {user['user_id']}",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_secondary"], anchor="w"
        )
        id_lbl.pack(fill="x")
        id_lbl.bind("<Button-1>", lambda e, u=user: self.select_user(u))
        
        # Department badge
        if user.get('department'):
            dept_lbl = ctk.CTkLabel(
                card, text=user['department'],
                font=ctk.CTkFont(size=10),
                fg_color=COLORS["primary"],
                corner_radius=5,
                padx=8, pady=2
            )
            dept_lbl.pack(side="right", padx=15)
        
        # Hover effect
        def on_enter(e):
            card.configure(fg_color=COLORS["card"])
        
        def on_leave(e):
            if self.selected_user != user:
                card.configure(fg_color=COLORS["dark"])
        
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
        
        # Store reference
        card.user_data = user
    
    def select_user(self, user):
        """Chọn người dùng"""
        self.selected_user = user
        
        # Update detail
        self.detail_labels['user_id'].configure(text=user['user_id'])
        self.detail_labels['name'].configure(text=user['name'])
        self.detail_labels['email'].configure(text=user.get('email') or '-')
        self.detail_labels['phone'].configure(text=user.get('phone') or '-')
        self.detail_labels['department'].configure(text=user.get('department') or '-')
        
        # Face count
        face_count = self.face_model.get_face_count(user['user_id'])
        self.detail_labels['face_count'].configure(text=str(face_count))
        
        # Created at
        created = format_datetime(user.get('created_at', '-'))
        self.detail_labels['created_at'].configure(text=created)
        
        # Enable buttons
        self.btn_edit.configure(state="normal")
        self.btn_add_face.configure(state="normal")
        self.btn_delete.configure(state="normal")
        
        # Load face images
        self.load_face_images(user['user_id'])
    
    def load_face_images(self, user_id):
        """Tải ảnh khuôn mặt"""
        # Clear
        for widget in self.faces_frame.winfo_children():
            widget.destroy()
        
        encodings = self.db.get_user_encodings(user_id)
        
        if not encodings:
            label = ctk.CTkLabel(
                self.faces_frame, text="Chưa có ảnh",
                text_color=COLORS["text_secondary"]
            )
            label.pack(pady=30, padx=50)
            return
        
        for enc in encodings:
            image_path = enc.get('image_path', '')
            if image_path and os.path.exists(image_path):
                try:
                    img = Image.open(image_path)
                    img = img.resize((80, 80))
                    photo = ctk.CTkImage(img, size=(80, 80))
                    
                    img_label = ctk.CTkLabel(
                        self.faces_frame, image=photo, text="",
                        fg_color=COLORS["card"], corner_radius=8
                    )
                    img_label.pack(side="left", padx=5, pady=10)
                    img_label.image = photo
                except Exception as e:
                    print(f"Error loading image: {e}")
    
    def on_search(self, event):
        """Xử lý tìm kiếm"""
        keyword = self.search_entry.get().strip()
        
        # Clear
        for widget in self.users_frame.winfo_children():
            widget.destroy()
        
        if keyword:
            users = self.db.search_users(keyword)
        else:
            users = self.db.get_all_users()
        
        self.stats_label.configure(text=f"Tìm thấy: {len(users)} người dùng")
        
        for user in users:
            self.create_user_card(user)
    
    def edit_user(self):
        """Sửa thông tin người dùng"""
        if not self.selected_user:
            return
        
        # Tạo dialog edit
        EditUserDialog(self, self.selected_user, self.db, self.on_user_updated)
    
    def on_user_updated(self):
        """Callback khi user được cập nhật"""
        self.load_users()
        if self.selected_user:
            user = self.db.get_user(self.selected_user['user_id'])
            if user:
                self.select_user(user)
    
    def add_face(self):
        """Thêm ảnh khuôn mặt"""
        if not self.selected_user:
            return
        
        # Mở dialog chụp ảnh
        AddFaceDialog(self, self.selected_user, self.face_model, self.on_user_updated)
    
    def delete_user(self):
        """Xóa người dùng"""
        if not self.selected_user:
            return
        
        def confirm_delete():
            success = self.face_model.delete_user_faces(self.selected_user['user_id'])
            if success:
                MessageDialog(self, "Thành công", "Đã xóa người dùng!", "success")
                self.selected_user = None
                self.load_users()
                self.clear_detail()
            else:
                MessageDialog(self, "Lỗi", "Không thể xóa người dùng!", "error")
        
        ConfirmDialog(
            self, "Xác nhận xóa",
            f"Bạn có chắc muốn xóa người dùng '{self.selected_user['name']}'?\n"
            "Tất cả dữ liệu khuôn mặt cũng sẽ bị xóa.",
            on_confirm=confirm_delete
        )
    
    def clear_detail(self):
        """Xóa thông tin chi tiết"""
        for key in self.detail_labels:
            self.detail_labels[key].configure(text="-")
        
        self.btn_edit.configure(state="disabled")
        self.btn_add_face.configure(state="disabled")
        self.btn_delete.configure(state="disabled")
        
        for widget in self.faces_frame.winfo_children():
            widget.destroy()


class EditUserDialog(ctk.CTkToplevel):
    """Dialog sửa thông tin người dùng"""
    
    def __init__(self, parent, user, db, on_save=None):
        super().__init__(parent)
        
        self.user = user
        self.db = db
        self.on_save = on_save
        
        self.title(f"Sửa thông tin - {user['name']}")
        self.geometry("450x550")
        self.resizable(True, True)
        
        self.transient(parent)
        self.grab_set()
        
        self.configure(fg_color=COLORS["background"])
        
        self.setup_ui()
    
    def setup_ui(self):
        """Thiết lập giao diện"""
        # Title
        title = ModernLabel(self, text=f"✏️ Sửa thông tin", style="subtitle")
        title.pack(pady=20)
        
        # Form
        form = ctk.CTkFrame(self, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=30)
        
        # Họ tên
        ModernLabel(form, text="Họ và tên", style="heading").pack(anchor="w", pady=(10, 5))
        self.entry_name = ModernEntry(form)
        self.entry_name.insert(0, self.user['name'])
        self.entry_name.pack(fill="x")
        
        # Email
        ModernLabel(form, text="Email", style="heading").pack(anchor="w", pady=(10, 5))
        self.entry_email = ModernEntry(form)
        self.entry_email.insert(0, self.user.get('email') or '')
        self.entry_email.pack(fill="x")
        
        # Phone
        ModernLabel(form, text="Số điện thoại", style="heading").pack(anchor="w", pady=(10, 5))
        self.entry_phone = ModernEntry(form)
        self.entry_phone.insert(0, self.user.get('phone') or '')
        self.entry_phone.pack(fill="x")
        
        # Department
        ModernLabel(form, text="Phòng ban/Lớp", style="heading").pack(anchor="w", pady=(10, 5))
        self.entry_department = ModernEntry(form)
        self.entry_department.insert(0, self.user.get('department') or '')
        self.entry_department.pack(fill="x")
        
        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(side="bottom", pady=20)
        
        btn_cancel = ModernButton(
            btn_frame, text="Hủy",
            command=self.destroy,
            style="secondary", width=120
        )
        btn_cancel.pack(side="left", padx=10)
        
        btn_save = ModernButton(
            btn_frame, text="💾 Lưu",
            command=self.save,
            style="success", width=120
        )
        btn_save.pack(side="left", padx=10)
    
    def save(self):
        """Lưu thay đổi"""
        name = self.entry_name.get().strip()
        email = self.entry_email.get().strip()
        phone = self.entry_phone.get().strip()
        department = self.entry_department.get().strip()
        
        if not name:
            MessageDialog(self, "Lỗi", "Vui lòng nhập họ tên!", "error")
            return
        
        success = self.db.update_user(
            self.user['user_id'],
            name=name,
            email=email,
            phone=phone,
            department=department
        )
        
        if success:
            if self.on_save:
                self.on_save()
            self.destroy()
        else:
            MessageDialog(self, "Lỗi", "Không thể cập nhật!", "error")


class AddFaceDialog(ctk.CTkToplevel):
    """Dialog thêm ảnh khuôn mặt cho user đã có"""
    
    MIN_PHOTOS = 1
    MAX_PHOTOS = 5
    
    def __init__(self, parent, user, face_model, on_complete=None):
        super().__init__(parent)
        
        self.user = user
        self.face_model = face_model
        self.on_complete = on_complete
        
        self.title(f"Thêm ảnh - {user['name']}")
        self.geometry("800x600")
        self.resizable(False, False)
        
        self.transient(parent)
        self.grab_set()
        
        self.configure(fg_color=COLORS["background"])
        
        # Camera state
        self.cap = None
        self.is_camera_running = False
        self.current_frame = None
        self.captured_frames = []
        self.is_auto_capture = False
        
        self.setup_ui()
        
        # Tự động bật camera
        self.after(300, self.start_camera)
    
    def setup_ui(self):
        """Thiết lập giao diện"""
        # Title
        title = ModernLabel(self, text=f"📸 Thêm ảnh cho {self.user['name']}", style="subtitle")
        title.pack(pady=15)
        
        # Main container
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=0)
        
        # LEFT: Video
        video_card = CardFrame(main_frame, title="📹 Camera")
        video_card.grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        
        self.video_label = ctk.CTkLabel(
            video_card, text="Đang khởi động camera...",
            fg_color=COLORS["dark"],
            width=480, height=360
        )
        self.video_label.pack(padx=15, pady=15)
        
        # Camera controls
        cam_controls = ctk.CTkFrame(video_card, fg_color="transparent")
        cam_controls.pack(pady=(0, 15))
        
        self.btn_capture = ModernButton(
            cam_controls, text="📸 Chụp",
            command=self.capture_photo,
            style="success", width=120
        )
        self.btn_capture.pack(side="left", padx=5)
        self.btn_capture.configure(state="disabled")
        
        self.btn_auto = ModernButton(
            cam_controls, text="🔄 Tự động",
            command=self.toggle_auto_capture,
            style="info", width=120
        )
        self.btn_auto.pack(side="left", padx=5)
        self.btn_auto.configure(state="disabled")
        
        # RIGHT: Preview và controls
        right_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        right_frame.grid(row=0, column=1, sticky="nsew")
        
        preview_card = CardFrame(right_frame, title="✅ Đã chụp")
        preview_card.pack(fill="both", expand=True)
        
        self.preview_frame = ctk.CTkScrollableFrame(
            preview_card, fg_color="transparent",
            width=200, height=300
        )
        self.preview_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Count label
        self.count_label = ModernLabel(
            preview_card, text=f"0/{self.MAX_PHOTOS} ảnh",
            style="small"
        )
        self.count_label.pack(pady=5)
        
        # Action buttons
        btn_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        btn_frame.pack(pady=15)
        
        self.btn_save = ModernButton(
            btn_frame, text="💾 Lưu",
            command=self.save_photos,
            style="success", width=180
        )
        self.btn_save.pack(pady=5)
        self.btn_save.configure(state="disabled")
        
        btn_cancel = ModernButton(
            btn_frame, text="❌ Hủy",
            command=self.close_dialog,
            style="danger", width=180
        )
        btn_cancel.pack(pady=5)
        
        # Guide
        guide = ctk.CTkLabel(
            right_frame,
            text=f"💡 Chụp {self.MIN_PHOTOS}-{self.MAX_PHOTOS} ảnh\nvới góc độ khác nhau",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_secondary"],
            justify="center"
        )
        guide.pack(pady=10)
        
        # Bind close
        self.protocol("WM_DELETE_WINDOW", self.close_dialog)
    
    def start_camera(self):
        """Bật camera"""
        self.cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        
        if self.cap.isOpened():
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        if not self.cap.isOpened():
            MessageDialog(self, "Lỗi", "Không thể mở camera!", "error")
            self.destroy()
            return
        
        self.is_camera_running = True
        self.btn_capture.configure(state="normal")
        self.btn_auto.configure(state="normal")
        
        # Start video thread
        threading.Thread(target=self.update_video, daemon=True).start()
    
    def update_video(self):
        """Cập nhật video"""
        frame_skip = 0
        auto_capture_counter = 0
        
        while self.is_camera_running:
            if self.cap:
                ret, frame = self.cap.read()
                if ret:
                    frame = cv2.flip(frame, 1)
                    self.current_frame = frame.copy()
                    
                    # Face detection (mỗi 3 frame)
                    frame_skip += 1
                    if frame_skip >= 3:
                        frame_skip = 0
                        faces = self.face_model.detect_faces(frame)
                        
                        for (x, y, w, h) in faces:
                            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 255), 2)
                        
                        # Auto capture logic
                        if self.is_auto_capture and len(faces) > 0:
                            auto_capture_counter += 1
                            if auto_capture_counter >= 15:  # Mỗi ~0.5s (15 frames)
                                auto_capture_counter = 0
                                self.capture_photo()
                    
                    # Display info
                    count = len(self.captured_frames)
                    cv2.putText(frame, f"Da chup: {count}/{self.MAX_PHOTOS}", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                    
                    if self.is_auto_capture:
                        cv2.putText(frame, "TU DONG CHUP...", (10, 60),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    # Resize và hiển thị
                    frame = cv2.resize(frame, (480, 360))
                    pil_image = cv2_to_pil(frame)
                    photo = ctk.CTkImage(pil_image, size=(480, 360))
                    
                    # Chỉ update nếu widget vẫn còn tồn tại
                    try:
                        if self.video_label.winfo_exists():
                            self.video_label.configure(image=photo, text="")
                            self.video_label.image = photo
                    except:
                        # Widget đã bị destroy, dừng loop
                        break
            
            time.sleep(0.02)
    
    def capture_photo(self):
        """Chụp ảnh"""
        if self.current_frame is None:
            return
        
        if len(self.captured_frames) >= self.MAX_PHOTOS:
            self.is_auto_capture = False
            self.btn_auto.configure(text="🔄 Tự động", fg_color=COLORS["info"])
            return
        
        # Kiểm tra có khuôn mặt
        faces = self.face_model.detect_faces(self.current_frame)
        if len(faces) == 0:
            return
        
        # Thêm vào danh sách
        self.captured_frames.append(self.current_frame.copy())
        self.update_preview()
        
        # Enable save button
        if len(self.captured_frames) >= self.MIN_PHOTOS:
            self.btn_save.configure(state="normal")
        
        # Stop auto nếu đủ
        if len(self.captured_frames) >= self.MAX_PHOTOS:
            self.is_auto_capture = False
            self.btn_auto.configure(text="🔄 Tự động", fg_color=COLORS["info"])
    
    def toggle_auto_capture(self):
        """Bật/tắt chụp tự động"""
        self.is_auto_capture = not self.is_auto_capture
        
        if self.is_auto_capture:
            self.btn_auto.configure(text="⏹️ Dừng", fg_color=COLORS["danger"])
        else:
            self.btn_auto.configure(text="🔄 Tự động", fg_color=COLORS["info"])
    
    def update_preview(self):
        """Cập nhật preview"""
        # Clear
        for widget in self.preview_frame.winfo_children():
            widget.destroy()
        
        # Update count
        self.count_label.configure(text=f"{len(self.captured_frames)}/{self.MAX_PHOTOS} ảnh")
        
        # Show thumbnails
        for i, frame in enumerate(self.captured_frames):
            img = cv2_to_pil(cv2.resize(frame, (80, 80)))
            photo = ctk.CTkImage(img, size=(80, 80))
            
            lbl = ctk.CTkLabel(
                self.preview_frame, image=photo, text="",
                fg_color=COLORS["card"], corner_radius=8
            )
            lbl.pack(pady=5)
            lbl.image = photo
    
    def save_photos(self):
        """Lưu ảnh và train lại model"""
        if len(self.captured_frames) < self.MIN_PHOTOS:
            MessageDialog(self, "Lỗi", f"Cần ít nhất {self.MIN_PHOTOS} ảnh!", "error")
            return
        
        # Stop camera
        self.is_camera_running = False
        if self.cap:
            self.cap.release()
        
        # Đợi thread dừng hoàn toàn (tăng delay lên)
        time.sleep(0.3)
        
        # Disable buttons
        self.btn_save.configure(state="disabled", text="Đang xử lý...")
        
        try:
            # Save frames
            user_id = self.user['user_id']
            print(f"[AddFace] Saving {len(self.captured_frames)} frames for user {user_id}")
            success = self.face_model.add_user_faces(user_id, self.captured_frames)
            
            if success:
                print("[AddFace] Save successful, showing success dialog")
                
                # Call callback trong try-except riêng
                try:
                    if self.on_complete:
                        print("[AddFace] Calling on_complete callback")
                        self.on_complete()
                        print("[AddFace] Callback completed")
                except Exception as callback_error:
                    print(f"[AddFace] Error in on_complete callback: {callback_error}")
                    import traceback
                    traceback.print_exc()
                
                # Hiển thị thông báo
                MessageDialog(self, "Thành công", 
                            f"Đã thêm {len(self.captured_frames)} ảnh và train lại model!",
                            "success")
                
                # Schedule destroy SAU KHI MessageDialog đóng (dùng after)
                print("[AddFace] Scheduling dialog destruction...")
                self.after(500, self._safe_destroy)
            else:
                print("[AddFace] Save failed")
                MessageDialog(self, "Lỗi", "Không thể lưu ảnh!", "error")
                self.btn_save.configure(state="normal", text="💾 Lưu")
                
        except Exception as e:
            print(f"[AddFace] Error saving photos: {e}")
            import traceback
            traceback.print_exc()
            MessageDialog(self, "Lỗi", f"Lỗi: {str(e)}", "error")
            self.btn_save.configure(state="normal", text="💾 Lưu")
    
    def _safe_destroy(self):
        """Destroy dialog một cách an toàn"""
        print("[AddFace] _safe_destroy called")
        try:
            self.close_dialog()
        except Exception as e:
            print(f"[AddFace] Error in _safe_destroy: {e}")
    
    def close_dialog(self):
        """Đóng dialog"""
        self.is_camera_running = False
        if self.cap:
            self.cap.release()
        self.destroy()
