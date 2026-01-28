"""
Các thành phần UI tái sử dụng
"""
import customtkinter as ctk
from config import COLORS


class ModernButton(ctk.CTkButton):
    """Nút bấm hiện đại"""
    
    def __init__(self, master, text, command=None, style="primary", icon=None, **kwargs):
        # Màu sắc theo style
        colors = {
            "primary": (COLORS["primary"], COLORS["secondary"]),
            "success": (COLORS["success"], "#15803d"),
            "danger": (COLORS["danger"], "#b91c1c"),
            "warning": (COLORS["warning"], "#d97706"),
            "info": (COLORS["info"], "#0284c7"),
            "secondary": (COLORS["card"], COLORS["dark"])
        }
        
        fg_color, hover_color = colors.get(style, colors["primary"])
        
        super().__init__(
            master,
            text=text,
            command=command,
            fg_color=fg_color,
            hover_color=hover_color,
            corner_radius=8,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            **kwargs
        )
        
        # Micro-animations
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
    
    def on_enter(self, event):
        """Hiệu ứng khi di chuột vào"""
        # CTkButton đã có hover effect, nhưng ta có thể thêm logic 
        # Ví dụ: đổi con trỏ chuột
        self.configure(cursor="hand2")
    
    def on_leave(self, event):
        """Hiệu ứng khi di chuột ra"""
        self.configure(cursor="arrow")


class ModernEntry(ctk.CTkEntry):
    """Ô nhập liệu hiện đại"""
    
    def __init__(self, master, placeholder="", **kwargs):
        super().__init__(
            master,
            placeholder_text=placeholder,
            corner_radius=8,
            height=40,
            fg_color=COLORS["dark"],
            border_color=COLORS["primary"],
            font=ctk.CTkFont(size=14),
            **kwargs
        )


class ModernLabel(ctk.CTkLabel):
    """Label hiện đại"""
    
    def __init__(self, master, text, style="normal", **kwargs):
        # Font size theo style
        styles = {
            "title": (28, "bold"),
            "subtitle": (20, "bold"),
            "heading": (16, "bold"),
            "normal": (14, "normal"),
            "small": (12, "normal")
        }
        
        size, weight = styles.get(style, styles["normal"])
        
        # Màu chữ
        text_color = kwargs.pop("text_color", COLORS["text"])
        
        super().__init__(
            master,
            text=text,
            font=ctk.CTkFont(size=size, weight=weight),
            text_color=text_color,
            **kwargs
        )


class ModernFrame(ctk.CTkFrame):
    """Frame hiện đại"""
    
    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["card"],
            corner_radius=12,
            **kwargs
        )


class CardFrame(ctk.CTkFrame):
    """Card frame với shadow effect"""
    
    def __init__(self, master, title=None, **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["card"],
            corner_radius=15,
            border_width=1,
            border_color=COLORS["dark"],
            **kwargs
        )
        
        if title:
            self.title_label = ModernLabel(self, text=title, style="heading")
            self.title_label.pack(anchor="w", padx=20, pady=(15, 10))
            
            # Đường kẻ phân cách
            separator = ctk.CTkFrame(self, height=1, fg_color=COLORS["dark"])
            separator.pack(fill="x", padx=15, pady=(0, 10))


class StatCard(ctk.CTkFrame):
    """Card hiển thị thống kê"""
    
    def __init__(self, master, title, value, icon="📊", color=None, **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["card"],
            corner_radius=15,
            border_width=2,
            border_color=color or COLORS["primary"],
            **kwargs
        )
        
        self.configure(width=200, height=120)
        
        # Icon và title
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=15, pady=(15, 5))
        
        icon_label = ctk.CTkLabel(header, text=icon, font=ctk.CTkFont(size=24))
        icon_label.pack(side="left")
        
        title_label = ModernLabel(header, text=title, style="small", 
                                  text_color=COLORS["text_secondary"])
        title_label.pack(side="left", padx=10)
        
        # Value
        self.value_label = ctk.CTkLabel(
            self, text=str(value),
            font=ctk.CTkFont(size=36, weight="bold"),
            text_color=color or COLORS["primary"]
        )
        self.value_label.pack(pady=(5, 15))
    
    def update_value(self, value):
        """Cập nhật giá trị"""
        self.value_label.configure(text=str(value))


class DataTable(ctk.CTkScrollableFrame):
    """Bảng dữ liệu đơn giản"""
    
    def __init__(self, master, columns, **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["card"],
            corner_radius=10,
            **kwargs
        )
        
        self.columns = columns
        self.rows = []
        
        # Header
        self.header_frame = ctk.CTkFrame(self, fg_color=COLORS["dark"], corner_radius=0)
        self.header_frame.pack(fill="x", pady=(0, 5))
        
        for i, col in enumerate(columns):
            label = ctk.CTkLabel(
                self.header_frame,
                text=col["name"],
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=COLORS["text"],
                width=col.get("width", 100)
            )
            label.pack(side="left", padx=5, pady=8)
    
    def add_row(self, data, on_click=None):
        """Thêm một hàng dữ liệu"""
        row_frame = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        row_frame.pack(fill="x", pady=2)
        
        if on_click:
            row_frame.bind("<Button-1>", lambda e: on_click(data))
        
        for i, col in enumerate(self.columns):
            key = col.get("key", "")
            value = data.get(key, "")
            
            label = ctk.CTkLabel(
                row_frame,
                text=str(value),
                font=ctk.CTkFont(size=12),
                text_color=COLORS["text_secondary"],
                width=col.get("width", 100),
                anchor="w"
            )
            label.pack(side="left", padx=5, pady=5)
            
            if on_click:
                label.bind("<Button-1>", lambda e, d=data: on_click(d))
        
        self.rows.append(row_frame)
        
        # Hover effect
        row_frame.bind("<Enter>", lambda e: row_frame.configure(fg_color=COLORS["dark"]))
        row_frame.bind("<Leave>", lambda e: row_frame.configure(fg_color="transparent"))
    
    def clear(self):
        """Xóa tất cả hàng"""
        for row in self.rows:
            row.destroy()
        self.rows = []


class MessageDialog(ctk.CTkToplevel):
    """Dialog thông báo"""
    
    def __init__(self, parent, title, message, dialog_type="info"):
        super().__init__(parent)
        
        self.title(title)
        self.geometry("400x200")
        self.resizable(False, False)
        
        # Center dialog
        self.transient(parent)
        self.grab_set()
        
        # Colors based on type
        colors = {
            "info": (COLORS["info"], "ℹ️"),
            "success": (COLORS["success"], "✅"),
            "warning": (COLORS["warning"], "⚠️"),
            "error": (COLORS["danger"], "❌")
        }
        color, icon = colors.get(dialog_type, colors["info"])
        
        self.configure(fg_color=COLORS["background"])
        
        # Icon
        icon_label = ctk.CTkLabel(self, text=icon, font=ctk.CTkFont(size=48))
        icon_label.pack(pady=(20, 10))
        
        # Message
        msg_label = ctk.CTkLabel(
            self, text=message,
            font=ctk.CTkFont(size=14),
            text_color=COLORS["text"],
            wraplength=350
        )
        msg_label.pack(pady=10)
        
        # OK Button
        ok_btn = ModernButton(self, text="OK", command=self.destroy, style="primary", width=100)
        ok_btn.pack(pady=20)
        
        # Focus safely
        try:
            self.focus()
        except:
            pass


class ConfirmDialog(ctk.CTkToplevel):
    """Dialog xác nhận"""
    
    def __init__(self, parent, title, message, on_confirm=None, on_cancel=None):
        super().__init__(parent)
        
        self.title(title)
        self.geometry("420x220")
        self.resizable(False, False)
        
        self.transient(parent)
        self.grab_set()
        
        self.configure(fg_color=COLORS["background"])
        
        self.on_confirm = on_confirm
        self.on_cancel = on_cancel
        
        # Icon
        icon_label = ctk.CTkLabel(self, text="❓", font=ctk.CTkFont(size=48))
        icon_label.pack(pady=(20, 10))
        
        # Message
        msg_label = ctk.CTkLabel(
            self, text=message,
            font=ctk.CTkFont(size=14),
            text_color=COLORS["text"],
            wraplength=380
        )
        msg_label.pack(pady=10)
        
        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20)
        
        cancel_btn = ModernButton(
            btn_frame, text="Hủy", 
            command=self._cancel, 
            style="secondary", 
            width=120
        )
        cancel_btn.pack(side="left", padx=10)
        
        confirm_btn = ModernButton(
            btn_frame, text="Xác nhận", 
            command=self._confirm, 
            style="primary", 
            width=120
        )
        confirm_btn.pack(side="left", padx=10)
        
        # Focus safely
        try:
            self.focus()
        except:
            pass
    
    def _confirm(self):
        if self.on_confirm:
            self.on_confirm()
        self.destroy()
    
    def _cancel(self):
        if self.on_cancel:
            self.on_cancel()
        self.destroy()


class LoadingSpinner(ctk.CTkFrame):
    """Loading indicator"""
    
    def __init__(self, master, text="Đang xử lý...", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.label = ctk.CTkLabel(
            self, text=f"⏳ {text}",
            font=ctk.CTkFont(size=14),
            text_color=COLORS["text"]
        )
        self.label.pack()
    
    def update_text(self, text):
        self.label.configure(text=f"⏳ {text}")
