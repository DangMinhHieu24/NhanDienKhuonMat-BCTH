"""
Frame quản lý người dùng
"""
import customtkinter as ctk
import os
from PIL import Image
from config import COLORS, FACES_DIR
from .components import (
    ModernButton, ModernEntry, ModernLabel, CardFrame, 
    MessageDialog, ConfirmDialog, DataTable
)
from utils.helpers import format_datetime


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
            style="secondary", width=50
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
        
        MessageDialog(
            self, "Thông báo",
            "Vui lòng vào tab 'Đăng ký' để thêm ảnh khuôn mặt cho người dùng này.",
            "info"
        )
    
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
        self.geometry("450x400")
        self.resizable(False, False)
        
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
        btn_frame.pack(pady=20)
        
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
