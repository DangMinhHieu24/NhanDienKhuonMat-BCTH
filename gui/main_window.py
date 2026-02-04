"""
Cửa sổ chính của ứng dụng
"""
import customtkinter as ctk
from datetime import datetime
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
        
        # Theme toggle
        self.theme_btn = ctk.CTkButton(
            self.sidebar,
            text="☀️  Giao diện Sáng",
            font=ctk.CTkFont(size=12),
            fg_color="transparent",
            hover_color=COLORS["dark"],
            height=30,
            command=self.toggle_theme
        )
        self.theme_btn.pack(side="bottom", pady=(0, 10))
        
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
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["text_secondary"],
            fg_color="transparent",
            hover_color=COLORS["dark"],
            anchor="w",
            height=45,
            corner_radius=10,
            command=lambda: self.show_frame(name)
        )
        btn.pack(fill="x")
        
        return btn
        
    def toggle_theme(self):
        """Chuyển đổi theme Sáng/Tối"""
        current = ctk.get_appearance_mode()
        if current == "Dark":
            ctk.set_appearance_mode("Light")
            self.theme_btn.configure(text="🌙  Giao diện Tối")
        else:
            ctk.set_appearance_mode("Dark")
            self.theme_btn.configure(text="☀️  Giao diện Sáng")
    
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
        """Tạo Dashboard (Trang chủ mới)"""
        frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        
        # 1. Header Section
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.pack(fill="x", pady=(0, 20))
        
        welcome_lbl = ctk.CTkLabel(
            header, text="👋 Xin chào, Admin",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLORS["text"]
        )
        welcome_lbl.pack(side="left")
        
        date_lbl = ctk.CTkLabel(
            header, text=datetime.now().strftime("%A, %d/%m/%Y"),
            font=ctk.CTkFont(size=14),
            text_color=COLORS["text_secondary"]
        )
        date_lbl.pack(side="right")
        
        # 2. Metric Cards Row
        metrics_frame = ctk.CTkFrame(frame, fg_color="transparent")
        metrics_frame.pack(fill="x", pady=(0, 20))
        
        # Get data
        stats = self.db.get_statistics()
        
        # Card 1: Total Users
        self.card_users = self.create_metric_card(
            metrics_frame, "Tổng người dùng", stats['total_users'], 
            "👥", COLORS["primary"]
        )
        self.card_users.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        # Card 2: Today Attendance
        attend_rate = f"{stats['today_unique_users']}/{stats['total_users']}"
        self.card_attend = self.create_metric_card(
            metrics_frame, "Điểm danh hôm nay", attend_rate, 
            "✅", COLORS["success"]
        )
        self.card_attend.pack(side="left", fill="x", expand=True, padx=5)
        
        # Card 3: System Status
        self.card_status = self.create_metric_card(
            metrics_frame, "Trạng thái hệ thống", "Hoạt động", 
            "⚡", COLORS["info"]
        )
        self.card_status.pack(side="left", fill="x", expand=True, padx=(10, 0))

        # 3. Main Content Area (Split 60/40)
        content_area = ctk.CTkFrame(frame, fg_color="transparent")
        content_area.pack(fill="both", expand=True)
        
        # Left: Live Feed (60%)
        left_col = ctk.CTkFrame(content_area, fg_color="transparent")
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        feed_header = ctk.CTkLabel(
            left_col, text="📡 Hoạt động gần đây",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text"]
        )
        feed_header.pack(anchor="w", pady=(0, 10))
        
        self.feed_container = ctk.CTkScrollableFrame(
            left_col, fg_color=COLORS["card"],
            corner_radius=15, height=300
        )
        self.feed_container.pack(fill="both", expand=True)
        
        self.update_live_feed()
        
        # Right: Quick Actions (40%)
        right_col = ctk.CTkFrame(content_area, fg_color="transparent")
        right_col.pack(side="left", fill="both", expand=True, padx=(10, 0))
        
        action_header = ctk.CTkLabel(
            right_col, text="⚡ Truy cập nhanh",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text"]
        )
        action_header.pack(anchor="w", pady=(0, 10))
        
        actions = [
            ("📸 Đăng ký", "Thêm nhân viên mới", "register", COLORS["primary"]),
            ("🔍 Nhận diện", "Bắt đầu điểm danh", "recognition", COLORS["success"]),
            ("📊 Báo cáo", "Xem thống kê", "history", COLORS["warning"]),
        ]
        
        for title, sub, target, color in actions:
            btn = ctk.CTkButton(
                right_col, text=f"{title}\n{sub}",
                font=ctk.CTkFont(size=14, weight="bold"),
                fg_color=color, hover_color=COLORS["dark"],
                height=80, corner_radius=15,
                anchor="w",
                command=lambda t=target: self.show_frame(t)
            )
            # Access internal text label to set wraplength
            if hasattr(btn, '_text_label'):
                btn._text_label.configure(wraplength=200, justify="left")
            
            btn.pack(fill="x", pady=(0, 10))
            
        return frame
    
    def create_metric_card(self, parent, title, value, icon, color):
        """Tạo card chỉ số đẹp mắt"""
        card = ctk.CTkFrame(parent, fg_color=COLORS["card"], corner_radius=15)
        
        icon_box = ctk.CTkFrame(
            card, width=50, height=50, 
            fg_color=color, corner_radius=12
        )
        icon_box.pack(side="left", padx=15, pady=15)
        icon_box.pack_propagate(False)
        
        ctk.CTkLabel(
            icon_box, text=icon, 
            font=ctk.CTkFont(size=24), text_color="white"
        ).place(relx=0.5, rely=0.5, anchor="center")
        
        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(side="left", pady=15)
        
        ctk.CTkLabel(
            info, text=title,
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w")
        
        self.val_label = ctk.CTkLabel(
            info, text=str(value),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLORS["text"]
        )
        self.val_label.pack(anchor="w")
        
        # Attach label to card for later update
        card.value_label = self.val_label
        
        return card

    def update_live_feed(self):
        """Cập nhật feed hoạt động"""
        # Xóa cũ
        for widget in self.feed_container.winfo_children():
            widget.destroy()
            
        # Lấy 10 hoạt động gần nhất
        history = self.db.get_recognition_history(limit=10)
        
        if not history:
            ctk.CTkLabel(
                self.feed_container, text="Chưa có hoạt động nào",
                text_color=COLORS["text_secondary"]
            ).pack(pady=20)
            return

        for item in history:
            row = ctk.CTkFrame(self.feed_container, fg_color="transparent")
            row.pack(fill="x", pady=5, padx=5)
            
            # Avatar circle
            avatar = ctk.CTkLabel(
                row, text="👤", 
                width=40, height=40,
                fg_color=COLORS["dark"], corner_radius=20
            )
            avatar.pack(side="left")
            
            # Info
            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", padx=10)
            
            name = item['user_name'] or "Unknown"
            ctk.CTkLabel(
                info, text=name,
                font=ctk.CTkFont(weight="bold"),
                text_color=COLORS["text"]
            ).pack(anchor="w")
            
            # Time parse
            time_str = item.get('recognized_at', '')
            try:
                dt = datetime.fromisoformat(time_str)
                time_display = dt.strftime("%H:%M")
            except:
                time_display = time_str
                
            ctk.CTkLabel(
                info, text=f"Đã check-in lúc {time_display}",
                font=ctk.CTkFont(size=11),
                text_color=COLORS["text_secondary"]
            ).pack(anchor="w")
            
            # Status badge
            status = item.get('status', 'success')
            color = COLORS["success"] if status == 'success' else COLORS["warning"]
            ctk.CTkLabel(
                row, text="●", text_color=color, font=ctk.CTkFont(size=12)
            ).pack(side="right", padx=15)

    def update_dashboard_stats(self):
        """Cập nhật số liệu trên dashboard"""
        stats = self.db.get_statistics()
        
        # Update Total Users
        if hasattr(self, 'card_users') and hasattr(self.card_users, 'value_label'):
            self.card_users.value_label.configure(text=str(stats['total_users']))
            
        # Update Attendance
        if hasattr(self, 'card_attend') and hasattr(self.card_attend, 'value_label'):
            attend_rate = f"{stats['today_unique_users']}/{stats['total_users']}"
            self.card_attend.value_label.configure(text=attend_rate)
    
    def show_frame(self, name):
        """Hiển thị frame theo tên"""
        # Hide all frames
        for frame in self.frames.values():
            frame.grid_remove()
        
        if name in self.frames:
            self.frames[name].grid()
            # Hook for home refresh
            if name == "home":
                if hasattr(self, 'update_live_feed'):
                    self.update_live_feed()
                if hasattr(self, 'update_dashboard_stats'):
                    self.update_dashboard_stats()
        
        # Update menu button states
        for btn, btn_name in self.menu_buttons:
            if btn_name == name:
                btn.configure(
                    fg_color=COLORS["primary"],
                    text_color="white"  # Luôn trắng khi active
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLORS["text_secondary"]
                )
    
    def on_closing(self):
        """Xử lý khi đóng ứng dụng"""
        # Cleanup
        if hasattr(self.frames.get("register"), "cleanup"):
            self.frames["register"].cleanup()
        if hasattr(self.frames.get("recognition"), "cleanup"):
            self.frames["recognition"].cleanup()
        
        self.destroy()
