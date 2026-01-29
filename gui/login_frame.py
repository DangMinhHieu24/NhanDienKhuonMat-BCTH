import customtkinter as ctk
from PIL import Image
import os
from config import COLORS

class LoginFrame(ctk.CTkFrame):
    """Màn hình Đăng nhập"""
    
    def __init__(self, master, on_login_success):
        super().__init__(master, fg_color=COLORS["background"][1])  # Dark mode
        self.on_login_success = on_login_success
        
        self.setup_ui()
        
    def setup_ui(self):
        """Thiết lập giao diện đăng nhập"""
        # Center container
        self.place(relx=0.5, rely=0.5, anchor="center")
        
        # Main Card
        self.card = ctk.CTkFrame(
            self, width=400, height=500,
            fg_color=COLORS["dark"][1],
            corner_radius=20,
            border_width=1,
            border_color=COLORS["primary"][1]
        )
        self.card.pack(padx=20, pady=20)
        self.card.pack_propagate(False) # Fixed size
        
        # Logo / Icon (Placeholder text for now)
        ctk.CTkLabel(
            self.card, 
            text="🔐", 
            font=ctk.CTkFont(size=60)
        ).pack(pady=(50, 20))
        
        # Title
        ctk.CTkLabel(
            self.card,
            text="ĐĂNG NHẬP HỆ THỐNG",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLORS["text"][1]
        ).pack(pady=(0, 30))
        
        # Username Input
        self.username_entry = ctk.CTkEntry(
            self.card,
            placeholder_text="Tên đăng nhập",
            width=300,
            height=45,
            fg_color=COLORS["secondary"][1],
            border_width=0,
            corner_radius=10
        )
        self.username_entry.pack(pady=(0, 15))
        
        # Password Input
        self.password_entry = ctk.CTkEntry(
            self.card,
            placeholder_text="Mật khẩu",
            width=300,
            height=45,
            fg_color=COLORS["secondary"][1],
            border_width=0,
            corner_radius=10,
            show="*"
        )
        self.password_entry.pack(pady=(0, 20))
        # Bind Enter key
        self.password_entry.bind("<Return>", lambda e: self.check_login())
        
        # Login Button
        self.btn_login = ctk.CTkButton(
            self.card,
            text="ĐĂNG NHẬP",
            width=300,
            height=45,
            fg_color=COLORS["primary"][1],
            hover_color=COLORS["secondary"][1],  # Use secondary as hover
            corner_radius=10,
            font=ctk.CTkFont(weight="bold"),
            command=self.check_login
        )
        self.btn_login.pack(pady=(0, 20))
        
        # Error Label
        self.error_label = ctk.CTkLabel(
            self.card,
            text="",
            text_color=COLORS["danger"][1],
            font=ctk.CTkFont(size=12)
        )
        self.error_label.pack()
        
        # Footer
        ctk.CTkLabel(
            self.card,
            text="Face ID Attendance System v2.0",
            text_color=COLORS["text_secondary"][1],
            font=ctk.CTkFont(size=10)
        ).pack(side="bottom", pady=20)
        
    def check_login(self):
        """Kiểm tra đăng nhập"""
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        # Hardcoded credentials for Demo
        # In real world, check against database or file
        if username == "admin" and password == "admin":
            self.error_label.configure(text="✅ Đăng nhập thành công!", text_color=COLORS["success"][1])
            self.after(500, self.on_login_success) # Delay slightly for UX
        else:
            self.error_label.configure(text="❌ Sai tài khoản hoặc mật khẩu!", text_color=COLORS["danger"][1])
            self.password_entry.delete(0, 'end') # Clear password
            self.password_entry.focus()
