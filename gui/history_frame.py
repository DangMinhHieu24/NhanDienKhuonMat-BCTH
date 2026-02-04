"""
Frame thống kê và lịch sử - Phiên bản nâng cao
Bao gồm: Xuất Excel, Đồ thị thống kê
"""
import customtkinter as ctk
from datetime import datetime, timedelta
import os
import subprocess
import sys
from config import COLORS, DATA_DIR
from .components import ModernLabel, ModernButton, CardFrame, StatCard, MessageDialog


class HistoryFrame(ctk.CTkFrame):
    """Giao diện thống kê và lịch sử"""
    
    def __init__(self, master, db_manager):
        super().__init__(master, fg_color="transparent")
        
        self.db = db_manager
        
        # Import Excel exporter
        from utils.excel_exporter import ExcelExporter
        self.exporter = ExcelExporter(db_manager)
        
        self.setup_ui()
        self.load_data()
    
    def setup_ui(self):
        """Thiết lập giao diện"""
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 20))
        
        title = ModernLabel(header, text="📊 Thống kê & Lịch sử", style="title")
        title.pack(side="left")
        
        btn_refresh = ModernButton(
            header, text="🔄 Làm mới",
            command=self.load_data,
            style="primary", width=120
        )
        btn_refresh.pack(side="right")
        
        # Stats cards row
        stats_row = ctk.CTkFrame(self, fg_color="transparent")
        stats_row.pack(fill="x", pady=(0, 20))
        
        # 4 stat cards - ý nghĩa hơn
        self.stat_users = StatCard(
            stats_row, "Tổng người dùng", 0, "👥", COLORS["primary"]
        )
        self.stat_users.pack(side="left", padx=10, fill="x", expand=True)
        
        self.stat_today_attendance = StatCard(
            stats_row, "Điểm danh hôm nay", "0/0", "✅", COLORS["success"]
        )
        self.stat_today_attendance.pack(side="left", padx=10, fill="x", expand=True)
        
        self.stat_absent = StatCard(
            stats_row, "Chưa điểm danh", 0, "❌", COLORS["danger"]
        )
        self.stat_absent.pack(side="left", padx=10, fill="x", expand=True)
        
        self.stat_first_checkin = StatCard(
            stats_row, "Check-in đầu tiên", "--:--", "⏰", COLORS["info"]
        )
        self.stat_first_checkin.pack(side="left", padx=10, fill="x", expand=True)
        
        # Main content - 2 columns
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True)
        content.grid_columnconfigure(0, weight=2)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)
        
        # Left column - History table
        left_frame = ctk.CTkFrame(content, fg_color="transparent")
        left_frame.grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        left_frame.grid_rowconfigure(1, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)
        
        # History table card
        history_card = CardFrame(left_frame, title="📋 Lịch sử nhận diện")
        history_card.grid(row=0, column=0, sticky="nsew", rowspan=2)
        
        # Table header
        header_frame = ctk.CTkFrame(history_card, fg_color=COLORS["dark"], corner_radius=0)
        header_frame.pack(fill="x", padx=15, pady=(10, 0))
        
        columns = [
            ("STT", 50),
            ("Tên", 150),
            ("Mã NV", 100),
            ("Độ tin cậy", 100),
            ("Thời gian", 150),
            ("Trạng thái", 100)
        ]
        
        for col_name, width in columns:
            lbl = ctk.CTkLabel(
                header_frame, text=col_name,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["text"],
                width=width
            )
            lbl.pack(side="left", padx=5, pady=8)
        
        # Table body
        self.history_table = ctk.CTkScrollableFrame(
            history_card, fg_color="transparent"
        )
        self.history_table.pack(fill="both", expand=True, padx=15, pady=10)
        
        # Right column
        right_frame = ctk.CTkFrame(content, fg_color="transparent")
        right_frame.grid(row=0, column=1, padx=(10, 0), sticky="nsew")
        right_frame.grid_rowconfigure(2, weight=1)
        right_frame.grid_columnconfigure(0, weight=1)
        
        # ===== EXPORT EXCEL SECTION =====
        export_card = CardFrame(right_frame, title="📥 Xuất báo cáo Excel")
        export_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        export_container = ctk.CTkFrame(export_card, fg_color="transparent")
        export_container.pack(fill="x", padx=15, pady=10)
        
        # Export buttons
        btn_export_history = ModernButton(
            export_container, text="📋 Xuất lịch sử nhận diện",
            command=self.export_history_excel,
            style="success"
        )
        btn_export_history.pack(fill="x", pady=3)
        
        btn_export_users = ModernButton(
            export_container, text="👥 Xuất danh sách người dùng",
            command=self.export_users_excel,
            style="info"
        )
        btn_export_users.pack(fill="x", pady=3)
        
        btn_export_attendance = ModernButton(
            export_container, text="📅 Xuất điểm danh hôm nay",
            command=self.export_attendance_excel,
            style="primary"
        )
        btn_export_attendance.pack(fill="x", pady=3)
        
        btn_export_week = ModernButton(
            export_container, text="📆 Xuất điểm danh tuần",
            command=self.export_weekly_excel,
            style="warning"
        )
        btn_export_week.pack(fill="x", pady=3)
        
        btn_open_folder = ModernButton(
            export_container, text="📂 Mở thư mục xuất",
            command=self.open_export_folder,
            style="primary" 
        )
        btn_open_folder.pack(fill="x", pady=3)
        
        # ===== CHART SECTION =====
        chart_card = CardFrame(right_frame, title="📈 Đồ thị thống kê")
        chart_card.grid(row=1, column=0, sticky="nsew", pady=(0, 0))
        
        chart_container = ctk.CTkFrame(chart_card, fg_color="transparent")
        chart_container.pack(fill="x", padx=15, pady=10)
        
        btn_chart_daily = ModernButton(
            chart_container, text="📊 Biểu đồ theo ngày (7 ngày)",
            command=self.show_daily_chart,
            style="info"
        )
        btn_chart_daily.pack(fill="x", pady=3)
        
        btn_chart_user = ModernButton(
            chart_container, text="📉 Biểu đồ theo người dùng",
            command=self.show_user_chart,
            style="primary"
        )
        btn_chart_user.pack(fill="x", pady=3)
    
    def load_data(self):
        """Tải dữ liệu"""
        # Stats
        stats = self.db.get_statistics()
        self.stat_users.update_value(stats['total_users'])
        
        # Điểm danh hôm nay: X/Y người
        attendance_text = f"{stats['today_unique_users']}/{stats['total_users']}"
        self.stat_today_attendance.update_value(attendance_text)
        
        # Số người chưa điểm danh
        self.stat_absent.update_value(stats['absent_count'])
        
        # Thời gian check-in đầu tiên
        if stats['first_checkin']:
            # Parse datetime string và format lại chỉ lấy giờ:phút
            try:
                # Try ISO format first (from datetime.now())
                dt = datetime.fromisoformat(stats['first_checkin'])
                first_time = dt.strftime("%H:%M")
            except:
                try:
                    # Try SQLite format
                    dt = datetime.strptime(stats['first_checkin'], "%Y-%m-%d %H:%M:%S")
                    first_time = dt.strftime("%H:%M")
                except:
                    # Fallback: just take first 5 chars if it looks like time
                    time_str = str(stats['first_checkin'])
                    if ':' in time_str:
                        # Extract HH:MM if exists
                        parts = time_str.split()
                        for part in parts:
                            if ':' in part:
                                first_time = part[:5]
                                break
                        else:
                            first_time = "--:--"
                    else:
                        first_time = "--:--"
        else:
            first_time = "--:--"
        self.stat_first_checkin.update_value(first_time)
        
        # History
        self.load_history()
        
        # Recent users removed
        # self.load_recent_users()
    
    def load_history(self):
        """Tải lịch sử"""
        # Clear
        for widget in self.history_table.winfo_children():
            widget.destroy()
        
        history = self.db.get_recognition_history(limit=50)
        
        if not history:
            label = ctk.CTkLabel(
                self.history_table, text="Chưa có lịch sử nhận diện",
                text_color=COLORS["text_secondary"]
            )
            label.pack(pady=50)
            return
        
        for i, item in enumerate(history, 1):
            row = ctk.CTkFrame(self.history_table, fg_color="transparent")
            row.pack(fill="x", pady=1)
            
            # STT
            ctk.CTkLabel(
                row, text=str(i),
                width=50, font=ctk.CTkFont(size=12),
                text_color=COLORS["text_secondary"]
            ).pack(side="left", padx=5)
            
            # Name
            ctk.CTkLabel(
                row, text=item['user_name'] or '-',
                width=150, font=ctk.CTkFont(size=12),
                text_color=COLORS["text"], anchor="w"
            ).pack(side="left", padx=5)
            
            # ID
            ctk.CTkLabel(
                row, text=item['user_id'] or '-',
                width=100, font=ctk.CTkFont(size=12),
                text_color=COLORS["text_secondary"]
            ).pack(side="left", padx=5)
            
            # Confidence
            conf = item.get('confidence', 0)
            conf_color = COLORS["success"] if conf > 0.7 else COLORS["warning"]
            ctk.CTkLabel(
                row, text=f"{conf*100:.1f}%",
                width=100, font=ctk.CTkFont(size=12),
                text_color=conf_color
            ).pack(side="left", padx=5)
            
            # Time
            time_str = item.get('recognized_at', '-')
            if isinstance(time_str, str):
                try:
                    dt = datetime.fromisoformat(time_str)
                    time_str = dt.strftime("%H:%M:%S %d/%m")
                except:
                    pass
            
            ctk.CTkLabel(
                row, text=time_str,
                width=150, font=ctk.CTkFont(size=12),
                text_color=COLORS["text_secondary"]
            ).pack(side="left", padx=5)
            
            # Status
            status = item.get('status', 'success')
            status_text = "✅ OK" if status == 'success' else "❌ Lỗi"
            ctk.CTkLabel(
                row, text=status_text,
                width=100, font=ctk.CTkFont(size=12),
                text_color=COLORS["success"] if status == 'success' else COLORS["danger"]
            ).pack(side="left", padx=5)
            
            # Hover
            row.bind("<Enter>", lambda e, r=row: r.configure(fg_color=COLORS["dark"]))
            row.bind("<Leave>", lambda e, r=row: r.configure(fg_color="transparent"))
    
    def load_recent_users(self):
        """Tải người dùng gần đây"""
        # Clear
        for widget in self.recent_frame.winfo_children():
            widget.destroy()
        
        users = self.db.get_all_users()[:10]
        
        if not users:
            label = ctk.CTkLabel(
                self.recent_frame, text="Chưa có người dùng",
                text_color=COLORS["text_secondary"]
            )
            label.pack(pady=20)
            return
        
        for user in users:
            card = ctk.CTkFrame(
                self.recent_frame, fg_color=COLORS["dark"],
                corner_radius=8
            )
            card.pack(fill="x", pady=3)
            
            avatar = ctk.CTkLabel(
                card, text="👤",
                font=ctk.CTkFont(size=20)
            )
            avatar.pack(side="left", padx=10, pady=8)
            
            info = ctk.CTkFrame(card, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True)
            
            ctk.CTkLabel(
                info, text=user['name'],
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["text"], anchor="w"
            ).pack(fill="x")
            
            ctk.CTkLabel(
                info, text=user['user_id'],
                font=ctk.CTkFont(size=10),
                text_color=COLORS["text_secondary"], anchor="w"
            ).pack(fill="x")
    
    # ==================== EXPORT EXCEL ====================
    
    def export_history_excel(self):
        """Xuất lịch sử nhận diện ra Excel"""
        try:
            filepath = self.exporter.export_recognition_history()
            MessageDialog(
                self, "Thành công",
                f"Đã xuất file:\n{os.path.basename(filepath)}\n\nĐường dẫn: {filepath}",
                "success"
            )
        except Exception as e:
            MessageDialog(self, "Lỗi", f"Không thể xuất file: {e}", "error")
    
    def export_users_excel(self):
        """Xuất danh sách người dùng ra Excel"""
        try:
            filepath = self.exporter.export_users_list()
            MessageDialog(
                self, "Thành công",
                f"Đã xuất file:\n{os.path.basename(filepath)}\n\nĐường dẫn: {filepath}",
                "success"
            )
        except Exception as e:
            MessageDialog(self, "Lỗi", f"Không thể xuất file: {e}", "error")
    
    def export_attendance_excel(self):
        """Xuất báo cáo điểm danh hôm nay"""
        try:
            filepath = self.exporter.export_attendance_report()
            MessageDialog(
                self, "Thành công",
                f"Đã xuất file điểm danh:\n{os.path.basename(filepath)}\n\nĐường dẫn: {filepath}",
                "success"
            )
        except Exception as e:
            MessageDialog(self, "Lỗi", f"Không thể xuất file: {e}", "error")
    
    def export_weekly_excel(self):
        """Xuất báo cáo điểm danh tuần"""
        try:
            filepath = self.exporter.export_weekly_report()
            MessageDialog(
                self, "Thành công",
                f"Đã xuất file điểm danh tuần:\n{os.path.basename(filepath)}\n\nĐường dẫn: {filepath}",
                "success"
            )
        except Exception as e:
            MessageDialog(self, "Lỗi", f"Không thể xuất file: {e}", "error")
    
    def open_export_folder(self):
        """Mở thư mục chứa file xuất"""
        export_dir = os.path.join(DATA_DIR, "exports")
        os.makedirs(export_dir, exist_ok=True)
        
        # Mở thư mục bằng explorer
        if sys.platform == 'win32':
            os.startfile(export_dir)
        elif sys.platform == 'darwin':
            subprocess.run(['open', export_dir])
        else:
            subprocess.run(['xdg-open', export_dir])
    
    # ==================== CHARTS ====================
    
    def show_daily_chart(self):
        """Hiển thị biểu đồ thống kê theo ngày"""
        try:
            import matplotlib.pyplot as plt
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            import matplotlib
            matplotlib.use('TkAgg')
            
            # Lấy dữ liệu 7 ngày gần đây
            history = self.db.get_recognition_history(limit=10000)
            
            # Đếm theo ngày
            today = datetime.now().date()
            daily_counts = {}
            
            for i in range(7):
                date = today - timedelta(days=6-i)
                daily_counts[date] = 0
            
            for item in history:
                try:
                    dt = datetime.fromisoformat(item['recognized_at'])
                    item_date = dt.date()
                    if item_date in daily_counts:
                        daily_counts[item_date] += 1
                except:
                    pass
            
            # Tạo biểu đồ
            dates = list(daily_counts.keys())
            counts = list(daily_counts.values())
            date_labels = [d.strftime('%d/%m') for d in dates]
            
            # Tạo cửa sổ mới cho biểu đồ
            chart_window = ctk.CTkToplevel(self)
            chart_window.title("📊 Biểu đồ nhận diện 7 ngày gần đây")
            chart_window.geometry("800x500")
            chart_window.configure(fg_color=COLORS["background"])
            
            # Tạo figure
            fig, ax = plt.subplots(figsize=(10, 5), facecolor='#0f172a')
            ax.set_facecolor('#1e293b')
            
            # Vẽ biểu đồ cột
            bars = ax.bar(date_labels, counts, color='#2563eb', edgecolor='#1e40af', linewidth=2)
            
            # Thêm giá trị lên cột
            for bar, count in zip(bars, counts):
                height = bar.get_height()
                ax.annotate(f'{count}',
                           xy=(bar.get_x() + bar.get_width() / 2, height),
                           xytext=(0, 3),
                           textcoords="offset points",
                           ha='center', va='bottom',
                           color='white', fontsize=12, fontweight='bold')
            
            ax.set_xlabel('Ngày', color='white', fontsize=12)
            ax.set_ylabel('Số lượt nhận diện', color='white', fontsize=12)
            ax.set_title('Thống kê nhận diện 7 ngày gần đây', color='white', fontsize=14, fontweight='bold')
            ax.tick_params(colors='white')
            ax.spines['bottom'].set_color('white')
            ax.spines['left'].set_color('white')
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            
            plt.tight_layout()
            
            # Embed vào tkinter
            canvas = FigureCanvasTkAgg(fig, master=chart_window)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True, padx=20, pady=20)
            
            # Nút đóng
            btn_close = ModernButton(
                chart_window, text="Đóng",
                command=chart_window.destroy,
                style="danger", width=100
            )
            btn_close.pack(pady=10)
            
        except Exception as e:
            MessageDialog(self, "Lỗi", f"Không thể tạo biểu đồ: {e}", "error")
    
    def show_user_chart(self):
        """Hiển thị biểu đồ thống kê theo người dùng"""
        try:
            import matplotlib.pyplot as plt
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            import matplotlib
            matplotlib.use('TkAgg')
            
            # Lấy dữ liệu
            history = self.db.get_recognition_history(limit=10000)
            
            # Đếm theo người dùng
            user_counts = {}
            for item in history:
                name = item.get('user_name', 'Unknown')
                if name:
                    user_counts[name] = user_counts.get(name, 0) + 1
            
            if not user_counts:
                MessageDialog(self, "Thông báo", "Chưa có dữ liệu để hiển thị", "info")
                return
            
            # Sắp xếp và lấy top 10
            sorted_users = sorted(user_counts.items(), key=lambda x: x[1], reverse=True)[:10]
            names = [u[0] for u in sorted_users]
            counts = [u[1] for u in sorted_users]
            
            # Tạo cửa sổ
            chart_window = ctk.CTkToplevel(self)
            chart_window.title("📊 Biểu đồ theo người dùng")
            chart_window.geometry("900x600")
            chart_window.configure(fg_color=COLORS["background"])
            
            # Tạo figure
            fig, ax = plt.subplots(figsize=(12, 6), facecolor='#0f172a')
            ax.set_facecolor('#1e293b')
            
            # Màu sắc gradient
            colors = plt.cm.Blues([(i+3)/12 for i in range(len(names))])
            
            # Vẽ biểu đồ ngang
            bars = ax.barh(names, counts, color=colors, edgecolor='white', linewidth=1)
            
            # Thêm giá trị
            for bar, count in zip(bars, counts):
                width = bar.get_width()
                ax.annotate(f'{count}',
                           xy=(width, bar.get_y() + bar.get_height()/2),
                           xytext=(5, 0),
                           textcoords="offset points",
                           ha='left', va='center',
                           color='white', fontsize=11, fontweight='bold')
            
            ax.set_xlabel('Số lượt nhận diện', color='white', fontsize=12)
            ax.set_title('Top 10 người dùng được nhận diện nhiều nhất', color='white', fontsize=14, fontweight='bold')
            ax.tick_params(colors='white')
            ax.spines['bottom'].set_color('white')
            ax.spines['left'].set_color('white')
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            
            # Đảo ngược để người nhiều nhất ở trên
            ax.invert_yaxis()
            
            plt.tight_layout()
            
            # Embed
            canvas = FigureCanvasTkAgg(fig, master=chart_window)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True, padx=20, pady=20)
            
            btn_close = ModernButton(
                chart_window, text="Đóng",
                command=chart_window.destroy,
                style="danger", width=100
            )
            btn_close.pack(pady=10)
            
        except Exception as e:
            MessageDialog(self, "Lỗi", f"Không thể tạo biểu đồ: {e}", "error")
