"""
Cửa sổ chính của ứng dụng
"""
import customtkinter as ctk
from config import COLORS, APP_NAME, APP_VERSION, WINDOW_WIDTH, WINDOW_HEIGHT
from .components import ModernLabel, ModernButton
from .register_frame import RegisterFrame
from .recognition_frame import RecognitionFrame
from .manage_frame import ManageFrame
from .history_frame import HistoryFrame


class MainWindow(ctk.CTk):
    """Cửa sổ chính"""
    
    def __init__(self, face_model, db_manager):
        super().__init__()
        
        self.face_model = face_model
        self.db = db_manager
        
        # Cấu hình cửa sổ
        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(1000, 600)
        
        # Theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Configure colors
        self.configure(fg_color=COLORS["background"])
        
        self.setup_ui()
        
        # Bind close event
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_ui(self):
        """Thiết lập giao diện"""
        # Layout chính
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # ===== SIDEBAR =====
        self.sidebar = ctk.CTkFrame(
            self, width=250, corner_radius=0,
            fg_color=COLORS["card"]
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        
        # Logo/Title
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", pady=30, padx=20)
        
        logo_icon = ctk.CTkLabel(
            logo_frame, text="👤",
            font=ctk.CTkFont(size=48)
        )
        logo_icon.pack()
        
        app_name = ctk.CTkLabel(
            logo_frame, text="Face Recognition",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["primary"]
        )
        app_name.pack(pady=(10, 0))
        
        version_lbl = ctk.CTkLabel(
            logo_frame, text=f"v{APP_VERSION}",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_secondary"]
        )
        version_lbl.pack()
        
        # Separator
        separator = ctk.CTkFrame(self.sidebar, height=2, fg_color=COLORS["dark"])
        separator.pack(fill="x", padx=20, pady=10)
        
        # Menu buttons
        self.menu_buttons = []
        menu_items = [
            ("🏠", "Trang chủ", "home"),
            ("📷", "Đăng ký khuôn mặt", "register"),
            ("🔍", "Nhận diện", "recognition"),
            ("👥", "Quản lý", "manage"),
            ("📊", "Thống kê", "history"),
        ]
        
        for icon, text, name in menu_items:
            btn = self.create_menu_button(icon, text, name)
            self.menu_buttons.append((btn, name))
        
        # Spacer
        spacer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        spacer.pack(fill="both", expand=True)
        
        # Footer
        footer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        footer.pack(fill="x", pady=20, padx=20)
        
        footer_text = ctk.CTkLabel(
            footer, text="© 2026 - Đồ án môn học",
            font=ctk.CTkFont(size=10),
            text_color=COLORS["text_secondary"]
        )
        footer_text.pack()
        
        # ===== MAIN CONTENT =====
        self.main_content = ctk.CTkFrame(
            self, corner_radius=0,
            fg_color=COLORS["background"]
        )
        self.main_content.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_content.grid_columnconfigure(0, weight=1)
        self.main_content.grid_rowconfigure(0, weight=1)
        
        # Create frames
        self.frames = {}
        self.create_frames()
        
        # Show home by default
        self.show_frame("home")
    
    def create_menu_button(self, icon, text, name):
        """Tạo nút menu"""
        btn_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=3)
        
        btn = ctk.CTkButton(
            btn_frame,
            text=f"{icon}  {text}",
            font=ctk.CTkFont(size=14),
            fg_color="transparent",
            hover_color=COLORS["dark"],
            anchor="w",
            height=45,
            corner_radius=10,
            command=lambda: self.show_frame(name)
        )
        btn.pack(fill="x")
        
        return btn
    
    def create_frames(self):
        """Tạo các frame nội dung"""
        # Home frame
        self.frames["home"] = self.create_home_frame()
        
        # Register frame
        self.frames["register"] = RegisterFrame(self.main_content, self.face_model)
        
        # Recognition frame
        self.frames["recognition"] = RecognitionFrame(
            self.main_content, self.face_model, self.db
        )
        
        # Manage frame
        self.frames["manage"] = ManageFrame(
            self.main_content, self.face_model, self.db
        )
        
        # History frame
        self.frames["history"] = HistoryFrame(self.main_content, self.db)
        
        # Grid all frames
        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")
    
    def create_home_frame(self):
        """Tạo trang chủ"""
        frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        
        # Welcome section
        welcome = ctk.CTkFrame(frame, fg_color="transparent")
        welcome.pack(fill="x", pady=(0, 30))
        
        title = ctk.CTkLabel(
            welcome, text="🎯 Hệ Thống Nhận Diện Khuôn Mặt",
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color=COLORS["text"]
        )
        title.pack(pady=(20, 10))
        
        subtitle = ctk.CTkLabel(
            welcome, 
            text="Ứng dụng nhận diện khuôn mặt sử dụng AI và Computer Vision",
            font=ctk.CTkFont(size=16),
            text_color=COLORS["text_secondary"]
        )
        subtitle.pack()
        
        # Feature cards
        features_frame = ctk.CTkFrame(frame, fg_color="transparent")
        features_frame.pack(fill="both", expand=True)
        features_frame.grid_columnconfigure((0, 1, 2), weight=1)
        features_frame.grid_rowconfigure((0, 1), weight=1)
        
        features = [
            ("📷", "Đăng ký khuôn mặt", 
             "Chụp và lưu trữ khuôn mặt người dùng vào hệ thống", 
             "register", COLORS["primary"]),
            ("🔍", "Nhận diện realtime", 
             "Nhận diện khuôn mặt trực tiếp qua camera với độ chính xác cao", 
             "recognition", COLORS["success"]),
            ("👥", "Quản lý người dùng", 
             "Thêm, sửa, xóa và tìm kiếm thông tin người dùng", 
             "manage", COLORS["info"]),
            ("📊", "Thống kê & Lịch sử", 
             "Xem thống kê và lịch sử nhận diện chi tiết", 
             "history", COLORS["warning"]),
            ("🎨", "Giao diện hiện đại", 
             "Thiết kế UI/UX đẹp mắt, dễ sử dụng", 
             None, COLORS["danger"]),
            ("⚡", "Xử lý nhanh", 
             "Sử dụng thuật toán tối ưu cho tốc độ nhận diện", 
             None, "#8b5cf6"),
        ]
        
        for i, (icon, title, desc, target, color) in enumerate(features):
            row = i // 3
            col = i % 3
            
            card = self.create_feature_card(
                features_frame, icon, title, desc, target, color
            )
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
        
        # Info section
        info_frame = ctk.CTkFrame(frame, fg_color=COLORS["card"], corner_radius=15)
        info_frame.pack(fill="x", pady=20)
        
        info_text = """
💡 Hướng dẫn sử dụng:
   1. Đăng ký khuôn mặt mới tại tab "Đăng ký khuôn mặt"
   2. Bắt đầu nhận diện tại tab "Nhận diện"  
   3. Quản lý người dùng tại tab "Quản lý"
   4. Xem thống kê tại tab "Thống kê"
        """
        
        info_label = ctk.CTkLabel(
            info_frame, text=info_text,
            font=ctk.CTkFont(size=13),
            text_color=COLORS["text_secondary"],
            justify="left"
        )
        info_label.pack(padx=20, pady=15, anchor="w")
        
        return frame
    
    def create_feature_card(self, parent, icon, title, description, target, color):
        """Tạo card tính năng"""
        card = ctk.CTkFrame(
            parent, fg_color=COLORS["card"],
            corner_radius=15, border_width=2,
            border_color=COLORS["dark"]
        )
        
        # Icon
        icon_lbl = ctk.CTkLabel(
            card, text=icon,
            font=ctk.CTkFont(size=48)
        )
        icon_lbl.pack(pady=(25, 10))
        
        # Title
        title_lbl = ctk.CTkLabel(
            card, text=title,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=color
        )
        title_lbl.pack(pady=5)
        
        # Description
        desc_lbl = ctk.CTkLabel(
            card, text=description,
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"],
            wraplength=200
        )
        desc_lbl.pack(pady=(5, 15), padx=15)
        
        # Button
        if target:
            btn = ctk.CTkButton(
                card, text="Truy cập →",
                font=ctk.CTkFont(size=12),
                fg_color=color,
                hover_color=COLORS["dark"],
                height=32,
                corner_radius=8,
                command=lambda: self.show_frame(target)
            )
            btn.pack(pady=(0, 20))
        else:
            # Spacer
            spacer = ctk.CTkFrame(card, fg_color="transparent", height=52)
            spacer.pack()
        
        # Hover effect
        def on_enter(e):
            card.configure(border_color=color)
        
        def on_leave(e):
            card.configure(border_color=COLORS["dark"])
        
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
        
        return card
    
    def show_frame(self, name):
        """Hiển thị frame theo tên"""
        # Hide all frames
        for frame in self.frames.values():
            frame.grid_remove()
        
        # Show selected frame
        if name in self.frames:
            self.frames[name].grid()
        
        # Update menu button states
        for btn, btn_name in self.menu_buttons:
            if btn_name == name:
                btn.configure(fg_color=COLORS["primary"])
            else:
                btn.configure(fg_color="transparent")
    
    def on_closing(self):
        """Xử lý khi đóng ứng dụng"""
        # Cleanup
        if hasattr(self.frames.get("register"), "cleanup"):
            self.frames["register"].cleanup()
        if hasattr(self.frames.get("recognition"), "cleanup"):
            self.frames["recognition"].cleanup()
        
        self.destroy()
