"""
Frame đăng ký khuôn mặt - Phiên bản nâng cao
Hỗ trợ chụp nhiều ảnh (5-10 ảnh) để tăng độ chính xác nhận diện
"""
import customtkinter as ctk
from customtkinter import filedialog # Add this
import cv2
import numpy as np # Add this for imdecode
from PIL import Image, ImageTk
import threading
import time
from config import COLORS, CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT
from .components import ModernButton, ModernEntry, ModernLabel, CardFrame, MessageDialog
from utils.helpers import cv2_to_pil, validate_user_id, validate_email, validate_phone


class RegisterFrame(ctk.CTkFrame):
    """Giao diện đăng ký khuôn mặt với chế độ chụp nhiều ảnh"""
    
    # Số ảnh tối thiểu và tối đa
    MIN_PHOTOS = 5
    MAX_PHOTOS = 10
    
    def __init__(self, master, face_model):
        super().__init__(master, fg_color="transparent")
        
        self.face_model = face_model
        self.cap = None
        self.is_camera_running = False
        self.current_frame = None
        
        # Danh sách các ảnh đã chụp
        self.captured_frames = []
        
        # Chế độ chụp tự động
        self.is_auto_capture = False
        self.auto_capture_count = 0
        
        self.setup_ui()
    
    def setup_ui(self):
        """Thiết lập giao diện"""
        # Container chính với 2 cột
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # ===== CỘT TRÁI: CAMERA =====
        camera_card = CardFrame(self, title="📷 Camera - Chụp nhiều ảnh")
        camera_card.grid(row=0, column=0, padx=(0, 10), pady=0, sticky="nsew")
        
        # Video frame
        self.video_label = ctk.CTkLabel(
            camera_card, text="Camera chưa bật",
            width=480, height=360,
            fg_color=COLORS["dark"],
            corner_radius=10
        )
        self.video_label.pack(padx=20, pady=10)
        
        # Camera controls
        cam_controls = ctk.CTkFrame(camera_card, fg_color="transparent")
        cam_controls.pack(fill="x", padx=20, pady=5)
        
        self.btn_start_cam = ModernButton(
            cam_controls, text="🎥 Bật Camera",
            command=self.toggle_camera,
            style="success", width=130
        )
        self.btn_start_cam.pack(side="left", padx=3)
        
        self.btn_capture = ModernButton(
            cam_controls, text="📸 Chụp 1 ảnh",
            command=self.capture_single_photo,
            style="primary", width=120
        )
        self.btn_capture.pack(side="left", padx=3)
        self.btn_capture.configure(state="disabled")
        
        self.btn_auto_capture = ModernButton(
            cam_controls, text="🔄 Chụp tự động",
            command=self.start_auto_capture,
            style="info", width=130
        )
        self.btn_auto_capture.pack(side="left", padx=3)
        self.btn_auto_capture.configure(state="disabled")

        self.btn_upload = ModernButton(
            cam_controls, text="📂 Chọn ảnh",
            command=self.choose_images,
            style="secondary", width=110
        )
        self.btn_upload.pack(side="left", padx=3)
        
        # Progress bar cho chế độ tự động
        progress_frame = ctk.CTkFrame(camera_card, fg_color="transparent")
        progress_frame.pack(fill="x", padx=20, pady=5)
        
        self.progress_label = ctk.CTkLabel(
            progress_frame, text=f"Số ảnh: 0/{self.MAX_PHOTOS}",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text"]
        )
        self.progress_label.pack(side="left")
        
        self.progress_bar = ctk.CTkProgressBar(
            progress_frame, width=200,
            progress_color=COLORS["primary"],
            fg_color=COLORS["dark"]
        )
        self.progress_bar.pack(side="left", padx=10, expand=True, fill="x")
        self.progress_bar.set(0)
        
        # Preview - Grid hiển thị các ảnh đã chụp
        preview_container = ctk.CTkFrame(camera_card, fg_color="transparent")
        preview_container.pack(fill="x", padx=20, pady=10)
        
        preview_title = ctk.CTkLabel(
            preview_container, text="📷 Ảnh đã chụp:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text"]
        )
        preview_title.pack(anchor="w")
        
        # Frame chứa các preview nhỏ (2 hàng x 5 cột)
        self.preview_grid = ctk.CTkFrame(preview_container, fg_color=COLORS["dark"], corner_radius=8)
        self.preview_grid.pack(fill="x", pady=5)
        
        self.preview_labels = []
        for row in range(2):
            for col in range(5):
                lbl = ctk.CTkLabel(
                    self.preview_grid, text="",
                    width=60, height=45,
                    fg_color=COLORS["secondary"],
                    corner_radius=5
                )
                lbl.grid(row=row, column=col, padx=5, pady=5)
                self.preview_labels.append(lbl)
        
        # Nút xóa ảnh cuối
        btn_controls = ctk.CTkFrame(camera_card, fg_color="transparent")
        btn_controls.pack(fill="x", padx=20, pady=5)
        
        self.btn_clear_last = ModernButton(
            btn_controls, text="↩️ Xóa ảnh cuối",
            command=self.remove_last_photo,
            style="warning", width=120
        )
        self.btn_clear_last.pack(side="left", padx=3)
        self.btn_clear_last.configure(state="disabled")
        
        self.btn_clear_all = ModernButton(
            btn_controls, text="🗑️ Xóa tất cả",
            command=self.clear_all_photos,
            style="danger", width=120
        )
        self.btn_clear_all.pack(side="left", padx=3)
        self.btn_clear_all.configure(state="disabled")
        
        # ===== CỘT PHẢI: FORM ĐĂNG KÝ =====
        form_card = CardFrame(self, title="📝 Thông tin đăng ký")
        form_card.grid(row=0, column=1, padx=(10, 0), pady=0, sticky="nsew")
        
        form_container = ctk.CTkFrame(form_card, fg_color="transparent")
        form_container.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Mã người dùng
        ModernLabel(form_container, text="Mã người dùng *", style="heading").pack(anchor="w", pady=(10, 5))
        self.entry_user_id = ModernEntry(form_container, placeholder="VD: NV001, SV2024001...")
        self.entry_user_id.pack(fill="x", pady=(0, 10))
        
        # Họ tên
        ModernLabel(form_container, text="Họ và tên *", style="heading").pack(anchor="w", pady=(10, 5))
        self.entry_name = ModernEntry(form_container, placeholder="Nhập họ và tên đầy đủ")
        self.entry_name.pack(fill="x", pady=(0, 10))
        
        # Email
        ModernLabel(form_container, text="Email", style="heading").pack(anchor="w", pady=(10, 5))
        self.entry_email = ModernEntry(form_container, placeholder="example@email.com")
        self.entry_email.pack(fill="x", pady=(0, 10))
        
        # Số điện thoại
        ModernLabel(form_container, text="Số điện thoại", style="heading").pack(anchor="w", pady=(10, 5))
        self.entry_phone = ModernEntry(form_container, placeholder="0123456789")
        self.entry_phone.pack(fill="x", pady=(0, 10))
        
        # Phòng ban / Lớp
        ModernLabel(form_container, text="Phòng ban / Lớp", style="heading").pack(anchor="w", pady=(10, 5))
        self.entry_department = ModernEntry(form_container, placeholder="VD: Phòng IT, Lớp 12A1...")
        self.entry_department.pack(fill="x", pady=(0, 10))
        
        # Status label
        self.status_label = ModernLabel(
            form_container, text="",
            style="normal",
            text_color=COLORS["text_secondary"]
        )
        self.status_label.pack(pady=10)
        
        # Buttons
        btn_frame = ctk.CTkFrame(form_container, fg_color="transparent")
        btn_frame.pack(fill="x", pady=20)
        
        self.btn_register = ModernButton(
            btn_frame, text="✅ Đăng ký",
            command=self.register_face,
            style="success", width=150
        )
        self.btn_register.pack(side="left", padx=5)
        self.btn_register.configure(state="disabled")
        
        self.btn_clear = ModernButton(
            btn_frame, text="🔄 Xóa form",
            command=self.clear_form,
            style="warning", width=150
        )
        self.btn_clear.pack(side="left", padx=5)
        
        # Hướng dẫn - Phiên bản mới
        guide_frame = ctk.CTkFrame(form_card, fg_color="transparent")
        guide_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        guide_text = f"""💡 Hướng dẫn:
• Chụp hoặc Tải lên tối thiểu {self.MIN_PHOTOS} ảnh các góc độ.
• Nhấn "Chụp tự động" để chụp nhanh.
• Tip: Đa dạng góc chụp + Ảnh upload chất lượng cao = Nhận diện chuẩn!"""
        
        guide_label = ctk.CTkLabel(
            guide_frame, text=guide_text,
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text"],
            justify="left"
        )
        guide_label.pack(anchor="w")
    
    def toggle_camera(self):
        """Bật/tắt camera"""
        if self.is_camera_running:
            self.stop_camera()
        else:
            self.start_camera()
    
    def start_camera(self):
        """Bật camera"""
        # Sử dụng DirectShow backend (ổn định hơn trên Windows)
        self.cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        
        if self.cap.isOpened():
            # Cấu hình camera
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        if not self.cap.isOpened():
            MessageDialog(self, "Lỗi", "Không thể mở camera!", "error")
            return
        
        self.is_camera_running = True
        self.btn_start_cam.configure(text="⏹️ Tắt Camera", fg_color=COLORS["danger"])
        self.btn_capture.configure(state="normal")
        self.btn_auto_capture.configure(state="normal")
        
        # Start video thread
        self.video_thread = threading.Thread(target=self.update_video, daemon=True)
        self.video_thread.start()
    
    def stop_camera(self):
        """Tắt camera"""
        self.is_camera_running = False
        self.is_auto_capture = False
        
        if self.cap:
            self.cap.release()
            self.cap = None
        
        self.btn_start_cam.configure(text="🎥 Bật Camera", fg_color=COLORS["success"])
        self.btn_capture.configure(state="disabled")
        self.btn_auto_capture.configure(state="disabled", text="🔄 Chụp tự động")
        self.video_label.configure(image=None, text="Camera đã tắt")
    
    def update_video(self):
        """Cập nhật video frame"""
        frame_skip = 0
        while self.is_camera_running:
            if self.cap:
                ret, frame = self.cap.read()
                if ret:
                    # Flip TRƯỚC để chữ hiển thị đúng chiều
                    frame = cv2.flip(frame, 1)
                    self.current_frame = frame.copy()
                    
                    # Chỉ detect mỗi 3 frame để giảm lag
                    frame_skip += 1
                    if frame_skip >= 3:
                        frame_skip = 0
                        # Detect faces ONLY (không nhận diện danh tính)
                        faces = self.face_model.detect_faces(frame)
                        
                        # Vẽ khung đơn giản
                        for (x, y, w, h) in faces:
                            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 255), 2)
                        
                        self.last_results = faces  # Cache results
                    elif hasattr(self, 'last_results'):
                        # Vẽ lại kết quả cũ
                        for (x, y, w, h) in self.last_results:
                            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 255), 2)
                    
                    # Hiển thị số ảnh đã chụp
                    photo_count = len(self.captured_frames)
                    status_text = f"Anh da chup: {photo_count}/{self.MAX_PHOTOS}"
                    cv2.putText(frame, status_text, (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                    
                    # Nếu đang chụp tự động, hiển thị thông báo
                    if self.is_auto_capture:
                        cv2.putText(frame, "TU DONG CHUP...", (10, 60),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    # Resize
                    frame = cv2.resize(frame, (480, 360))
                    
                    # Convert to PIL
                    pil_image = cv2_to_pil(frame)
                    photo = ctk.CTkImage(pil_image, size=(480, 360))
                    
                    # Update label
                    self.video_label.configure(image=photo, text="")
                    self.video_label.image = photo
            
            # Giảm tải CPU
            time.sleep(0.02)
    
    def capture_single_photo(self):
        """Chụp 1 ảnh"""
        if self.current_frame is None:
            return
        
        if len(self.captured_frames) >= self.MAX_PHOTOS:
            MessageDialog(self, "Thông báo", f"Đã đạt tối đa {self.MAX_PHOTOS} ảnh!", "info")
            return
        
        # current_frame đã được flip sẵn trong update_video
        captured = self.current_frame.copy()
        
        # Kiểm tra có khuôn mặt không
        faces = self.face_model.detect_faces(captured)
        if len(faces) == 0:
            self.status_label.configure(
                text="❌ Không phát hiện khuôn mặt! Hãy đối diện camera.",
                text_color=COLORS["danger"]
            )
            return
        
        # Thêm vào danh sách
        self.captured_frames.append(captured)
        self.update_preview_grid()
        
        # Cập nhật trạng thái
        count = len(self.captured_frames)
        self.progress_label.configure(text=f"Số ảnh: {count}/{self.MAX_PHOTOS}")
        self.progress_bar.set(count / self.MAX_PHOTOS)
        
        # Enable các nút
        self.btn_clear_last.configure(state="normal")
        self.btn_clear_all.configure(state="normal")
        
        if count >= self.MIN_PHOTOS:
            self.btn_register.configure(state="normal")
            self.status_label.configure(
                text=f"✅ Đã chụp {count} ảnh. Có thể đăng ký hoặc chụp thêm!",
                text_color=COLORS["success"]
            )
        else:
            remaining = self.MIN_PHOTOS - count
            self.status_label.configure(
                text=f"📷 Đã chụp {count} ảnh. Cần thêm {remaining} ảnh nữa.",
                text_color=COLORS["warning"]
            )
    
    def start_auto_capture(self):
        """Bắt đầu chế độ chụp tự động"""
        if self.is_auto_capture:
            # Dừng chụp tự động
            self.is_auto_capture = False
            self.btn_auto_capture.configure(text="🔄 Chụp tự động", fg_color=COLORS["info"])
            return
        
        if len(self.captured_frames) >= self.MAX_PHOTOS:
            MessageDialog(self, "Thông báo", f"Đã đạt tối đa {self.MAX_PHOTOS} ảnh!", "info")
            return
        
        self.is_auto_capture = True
        self.btn_auto_capture.configure(text="⏹️ Dừng chụp", fg_color=COLORS["danger"])
        
        # Bắt đầu thread chụp tự động
        threading.Thread(target=self.auto_capture_loop, daemon=True).start()
    
    def auto_capture_loop(self):
        """Đã flip sẵn trong update_video"""
        while self.is_auto_capture and len(self.captured_frames) < self.MAX_PHOTOS:
            if self.current_frame is not None:
                # current_frame đã được flip sẵn
                captured = self.current_frame.copy()
                
                # Kiểm tra khuôn mặt
                faces = self.face_model.detect_faces(captured)
                if len(faces) > 0:
                    self.captured_frames.append(captured)
                    
                    # Cập nhật UI (phải dùng after vì đang ở thread khác)
                    self.after(0, self.update_capture_ui)
            
            # Chờ 0.5 giây giữa các lần chụp
            time.sleep(0.5)
        
        # Kết thúc chụp tự động
        self.after(0, self.finish_auto_capture)
    
    def update_capture_ui(self):
        """Cập nhật UI sau khi chụp (gọi từ main thread)"""
        self.update_preview_grid()
        
        count = len(self.captured_frames)
        self.progress_label.configure(text=f"Số ảnh: {count}/{self.MAX_PHOTOS}")
        self.progress_bar.set(count / self.MAX_PHOTOS)
        
        self.btn_clear_last.configure(state="normal")
        self.btn_clear_all.configure(state="normal")
        
        if count >= self.MIN_PHOTOS:
            self.btn_register.configure(state="normal")
    
    def choose_images(self):
        """Chọn ảnh từ máy tính"""
        if len(self.captured_frames) >= self.MAX_PHOTOS:
            MessageDialog(self, "Thông báo", f"Đã đạt tối đa {self.MAX_PHOTOS} ảnh!", "info")
            return

        file_paths = filedialog.askopenfilenames(
            title="Chọn ảnh khuôn mặt",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp")]
        )
        
        if not file_paths:
            return
            
        success_count = 0
        
        for file_path in file_paths:
            if len(self.captured_frames) >= self.MAX_PHOTOS:
                break
                
            try:
                # Read image supporting unicode paths
                stream = open(file_path, "rb")
                bytes = bytearray(stream.read())
                numpyarray = np.asarray(bytes, dtype=np.uint8)
                img = cv2.imdecode(numpyarray, cv2.IMREAD_COLOR)
                stream.close()
                
                if img is None:
                    continue
                    
                # Resize if too big (maintain aspect ratio)
                h, w = img.shape[:2]
                if w > 800:
                    scale = 800 / w
                    img = cv2.resize(img, (0,0), fx=scale, fy=scale)
                
                # Detect face
                faces = self.face_model.detect_faces(img)
                
                if len(faces) == 1: # Only accept single face images
                    self.captured_frames.append(img)
                    success_count += 1
            except Exception as e:
                print(f"Error loading image {file_path}: {e}")
                
        self.update_preview_grid()
        
        # Update progress
        count = len(self.captured_frames)
        self.progress_label.configure(text=f"Số ảnh: {count}/{self.MAX_PHOTOS}")
        self.progress_bar.set(count / self.MAX_PHOTOS)
        
        # Enable buttons
        self.btn_clear_last.configure(state="normal")
        self.btn_clear_all.configure(state="normal")
        
        if count >= self.MIN_PHOTOS:
            self.btn_register.configure(state="normal")
            self.status_label.configure(
                text=f"✅ Đã thêm {success_count} ảnh hợp lệ.",
                text_color=COLORS["success"]
            )
        else:
             self.status_label.configure(
                text=f"📂 Đã thêm {success_count} ảnh. Cần đủ {self.MIN_PHOTOS} ảnh.",
                text_color=COLORS["warning"]
            )

    def finish_auto_capture(self):
        """Kết thúc chế độ chụp tự động"""
        self.is_auto_capture = False
        self.btn_auto_capture.configure(text="🔄 Chụp tự động", fg_color=COLORS["info"])
        
        count = len(self.captured_frames)
        if count >= self.MIN_PHOTOS:
            self.status_label.configure(
                text=f"✅ Đã chụp xong {count} ảnh! Điền thông tin và đăng ký.",
                text_color=COLORS["success"]
            )
        else:
            self.status_label.configure(
                text=f"⚠️ Chỉ chụp được {count} ảnh. Hãy chụp thêm!",
                text_color=COLORS["warning"]
            )
    
    def update_preview_grid(self):
        """Cập nhật grid preview các ảnh đã chụp"""
        # Reset tất cả
        for lbl in self.preview_labels:
            lbl.configure(image=None, text="", fg_color=COLORS["secondary"])
        
        # Hiển thị các ảnh đã chụp
        for i, frame in enumerate(self.captured_frames):
            if i < len(self.preview_labels):
                preview = cv2.resize(frame, (60, 45))
                pil = cv2_to_pil(preview)
                photo = ctk.CTkImage(pil, size=(60, 45))
                self.preview_labels[i].configure(
                    image=photo, text="",
                    fg_color=COLORS["dark"]
                )
                self.preview_labels[i].image = photo
    
    def remove_last_photo(self):
        """Xóa ảnh cuối cùng"""
        if self.captured_frames:
            self.captured_frames.pop()
            self.update_preview_grid()
            
            count = len(self.captured_frames)
            self.progress_label.configure(text=f"Số ảnh: {count}/{self.MAX_PHOTOS}")
            self.progress_bar.set(count / self.MAX_PHOTOS)
            
            if count == 0:
                self.btn_clear_last.configure(state="disabled")
                self.btn_clear_all.configure(state="disabled")
                self.btn_register.configure(state="disabled")
                self.status_label.configure(text="")
            elif count < self.MIN_PHOTOS:
                self.btn_register.configure(state="disabled")
                remaining = self.MIN_PHOTOS - count
                self.status_label.configure(
                    text=f"📷 Còn {count} ảnh. Cần thêm {remaining} ảnh nữa.",
                    text_color=COLORS["warning"]
                )
    
    def clear_all_photos(self):
        """Xóa tất cả ảnh đã chụp"""
        self.captured_frames = []
        self.update_preview_grid()
        
        self.progress_label.configure(text=f"Số ảnh: 0/{self.MAX_PHOTOS}")
        self.progress_bar.set(0)
        
        self.btn_clear_last.configure(state="disabled")
        self.btn_clear_all.configure(state="disabled")
        self.btn_register.configure(state="disabled")
        self.status_label.configure(text="🔄 Đã xóa tất cả ảnh.", text_color=COLORS["text_secondary"])
    
    def validate_form(self):
        """Kiểm tra form hợp lệ"""
        user_id = self.entry_user_id.get().strip()
        name = self.entry_name.get().strip()
        email = self.entry_email.get().strip()
        phone = self.entry_phone.get().strip()
        
        if not user_id:
            return False, "Vui lòng nhập mã người dùng"
        
        if not validate_user_id(user_id):
            return False, "Mã người dùng chỉ được chứa chữ, số và dấu gạch dưới"
        
        # Kiểm tra trùng mã số trong database
        existing_user = self.face_model.db.get_user(user_id)
        if existing_user:
            return False, f"⚠️ Mã '{user_id}' đã tồn tại! Vui lòng dùng mã khác."
        
        if not name:
            return False, "Vui lòng nhập họ tên"
        
        if email and not validate_email(email):
            return False, "Email không hợp lệ"
        
        if phone and not validate_phone(phone):
            return False, "Số điện thoại không hợp lệ (10-11 số)"
        
        if len(self.captured_frames) < self.MIN_PHOTOS:
            return False, f"Cần chụp ít nhất {self.MIN_PHOTOS} ảnh"
        
        return True, ""
    
    def register_face(self):
        """Đăng ký khuôn mặt với nhiều ảnh"""
        # Validate
        is_valid, error_msg = self.validate_form()
        if not is_valid:
            self.status_label.configure(text=f"❌ {error_msg}", text_color=COLORS["danger"])
            return
        
        # Get form data
        user_id = self.entry_user_id.get().strip()
        name = self.entry_name.get().strip()
        email = self.entry_email.get().strip()
        phone = self.entry_phone.get().strip()
        department = self.entry_department.get().strip()
        
        self.status_label.configure(
            text=f"⏳ Đang xử lý {len(self.captured_frames)} ảnh...",
            text_color=COLORS["warning"]
        )
        self.update()
        
        # Đăng ký với nhiều ảnh
        success, message = self.face_model.register_face_multi(
            user_id, name, self.captured_frames,
            email, phone, department
        )
        
        if success:
            self.status_label.configure(text=f"✅ {message}", text_color=COLORS["success"])
            MessageDialog(self, "Thành công", message, "success")
            self.clear_form()
        else:
            self.status_label.configure(text=f"❌ {message}", text_color=COLORS["danger"])
            MessageDialog(self, "Lỗi", message, "error")
    
    def clear_form(self):
        """Xóa form"""
        self.entry_user_id.delete(0, 'end')
        self.entry_name.delete(0, 'end')
        self.entry_email.delete(0, 'end')
        self.entry_phone.delete(0, 'end')
        self.entry_department.delete(0, 'end')
        
        self.clear_all_photos()
    
    def cleanup(self):
        """Dọn dẹp khi đóng"""
        self.is_auto_capture = False
        self.stop_camera()
