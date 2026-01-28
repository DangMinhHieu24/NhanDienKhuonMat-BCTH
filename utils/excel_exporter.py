"""
Module xuất báo cáo Excel
Hỗ trợ xuất lịch sử điểm danh, danh sách người dùng ra file Excel
"""
import os
from datetime import datetime, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
from config import DATA_DIR, ATTENDANCE_START_TIME, ATTENDANCE_LATE_THRESHOLD


class ExcelExporter:
    """Lớp xuất báo cáo Excel"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        self.export_dir = os.path.join(DATA_DIR, "exports")
        os.makedirs(self.export_dir, exist_ok=True)
    
    def _create_header_style(self):
        """Tạo style cho header"""
        return {
            'font': Font(bold=True, color="FFFFFF", size=12),
            'fill': PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid"),
            'alignment': Alignment(horizontal="center", vertical="center"),
            'border': Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
        }
    
    def _create_cell_style(self):
        """Tạo style cho cell thường"""
        return {
            'alignment': Alignment(horizontal="left", vertical="center"),
            'border': Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
        }
    
    def _apply_style(self, cell, style_dict):
        """Áp dụng style cho cell"""
        for key, value in style_dict.items():
            setattr(cell, key, value)
    
    def _auto_adjust_column_width(self, worksheet):
        """Tự động điều chỉnh độ rộng cột"""
        for column in worksheet.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    def export_recognition_history(self, start_date=None, end_date=None, filename=None):
        """
        Xuất lịch sử nhận diện ra Excel
        
        Args:
            start_date: Ngày bắt đầu (datetime hoặc string YYYY-MM-DD)
            end_date: Ngày kết thúc
            filename: Tên file (không cần đuôi .xlsx)
            
        Returns:
            Đường dẫn file đã xuất
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Lịch sử nhận diện"
        
        # Tiêu đề báo cáo
        ws.merge_cells('A1:G1')
        title_cell = ws['A1']
        title_cell.value = "BÁO CÁO LỊCH SỬ NHẬN DIỆN KHUÔN MẶT"
        title_cell.font = Font(bold=True, size=16, color="2563EB")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30
        
        # Thông tin báo cáo
        ws['A2'] = f"Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
        ws['A2'].font = Font(italic=True, size=10)
        
        if start_date and end_date:
            ws['A3'] = f"Từ ngày: {start_date} đến ngày: {end_date}"
        else:
            ws['A3'] = "Toàn bộ lịch sử"
        ws['A3'].font = Font(italic=True, size=10)
        
        # Headers
        headers = ["STT", "Mã NV", "Họ và tên", "Độ tin cậy (%)", "Thời gian", "Ngày", "Trạng thái"]
        header_row = 5
        
        header_style = self._create_header_style()
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col, value=header)
            self._apply_style(cell, header_style)
        
        ws.row_dimensions[header_row].height = 25
        
        # Lấy dữ liệu
        history = self.db.get_recognition_history(limit=10000)
        
        # Lọc theo ngày nếu có
        if start_date or end_date:
            filtered_history = []
            for item in history:
                try:
                    item_date = datetime.fromisoformat(item['recognized_at']).date()
                    
                    if start_date:
                        if isinstance(start_date, str):
                            start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
                        if item_date < start_date:
                            continue
                    
                    if end_date:
                        if isinstance(end_date, str):
                            end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
                        if item_date > end_date:
                            continue
                    
                    filtered_history.append(item)
                except:
                    filtered_history.append(item)
            
            history = filtered_history
        
        # Điền dữ liệu
        cell_style = self._create_cell_style()
        
        for idx, item in enumerate(history, 1):
            row = header_row + idx
            
            # STT
            cell = ws.cell(row=row, column=1, value=idx)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Mã NV
            cell = ws.cell(row=row, column=2, value=item.get('user_id', ''))
            self._apply_style(cell, cell_style)
            
            # Họ tên
            cell = ws.cell(row=row, column=3, value=item.get('user_name', ''))
            self._apply_style(cell, cell_style)
            
            # Độ tin cậy
            confidence = item.get('confidence', 0) * 100
            cell = ws.cell(row=row, column=4, value=f"{confidence:.1f}%")
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Thời gian và ngày
            try:
                dt = datetime.fromisoformat(item['recognized_at'])
                time_str = dt.strftime('%H:%M:%S')
                date_str = dt.strftime('%d/%m/%Y')
            except:
                time_str = str(item.get('recognized_at', ''))
                date_str = ''
            
            cell = ws.cell(row=row, column=5, value=time_str)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
            cell = ws.cell(row=row, column=6, value=date_str)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Trạng thái
            status = "Thành công" if item.get('status') == 'success' else "Thất bại"
            cell = ws.cell(row=row, column=7, value=status)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
            if status == "Thành công":
                cell.font = Font(color="16A34A")
            else:
                cell.font = Font(color="DC2626")
        
        # Thống kê cuối báo cáo
        summary_row = header_row + len(history) + 2
        ws.cell(row=summary_row, column=1, value="TỔNG KẾT:").font = Font(bold=True)
        ws.cell(row=summary_row + 1, column=1, value=f"Tổng số lượt nhận diện: {len(history)}")
        
        success_count = sum(1 for h in history if h.get('status') == 'success')
        ws.cell(row=summary_row + 2, column=1, value=f"Thành công: {success_count}")
        ws.cell(row=summary_row + 3, column=1, value=f"Thất bại: {len(history) - success_count}")
        
        # Auto adjust
        self._auto_adjust_column_width(ws)
        
        # Lưu file
        if not filename:
            filename = f"lich_su_nhan_dien_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        filepath = os.path.join(self.export_dir, f"{filename}.xlsx")
        wb.save(filepath)
        
        return filepath
    
    def export_users_list(self, filename=None):
        """
        Xuất danh sách người dùng ra Excel
        
        Returns:
            Đường dẫn file đã xuất
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Danh sách người dùng"
        
        # Tiêu đề
        ws.merge_cells('A1:F1')
        title_cell = ws['A1']
        title_cell.value = "DANH SÁCH NGƯỜI DÙNG ĐĂNG KÝ"
        title_cell.font = Font(bold=True, size=16, color="2563EB")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30
        
        ws['A2'] = f"Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
        ws['A2'].font = Font(italic=True, size=10)
        
        # Headers
        headers = ["STT", "Mã NV", "Họ và tên", "Email", "Số điện thoại", "Phòng ban/Lớp", "Ngày đăng ký"]
        header_row = 4
        
        header_style = self._create_header_style()
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col, value=header)
            self._apply_style(cell, header_style)
        
        ws.row_dimensions[header_row].height = 25
        
        # Lấy dữ liệu
        users = self.db.get_all_users()
        
        # Điền dữ liệu
        cell_style = self._create_cell_style()
        
        for idx, user in enumerate(users, 1):
            row = header_row + idx
            
            cell = ws.cell(row=row, column=1, value=idx)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
            cell = ws.cell(row=row, column=2, value=user.get('user_id', ''))
            self._apply_style(cell, cell_style)
            
            cell = ws.cell(row=row, column=3, value=user.get('name', ''))
            self._apply_style(cell, cell_style)
            
            cell = ws.cell(row=row, column=4, value=user.get('email', ''))
            self._apply_style(cell, cell_style)
            
            cell = ws.cell(row=row, column=5, value=user.get('phone', ''))
            self._apply_style(cell, cell_style)
            
            cell = ws.cell(row=row, column=6, value=user.get('department', ''))
            self._apply_style(cell, cell_style)
            
            # Ngày đăng ký
            try:
                dt = datetime.fromisoformat(user['created_at'])
                date_str = dt.strftime('%d/%m/%Y')
            except:
                date_str = str(user.get('created_at', ''))
            
            cell = ws.cell(row=row, column=7, value=date_str)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Tổng kết
        summary_row = header_row + len(users) + 2
        ws.cell(row=summary_row, column=1, value=f"Tổng số người dùng: {len(users)}").font = Font(bold=True)
        
        # Auto adjust
        self._auto_adjust_column_width(ws)
        
        # Lưu file
        if not filename:
            filename = f"danh_sach_nguoi_dung_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        filepath = os.path.join(self.export_dir, f"{filename}.xlsx")
        wb.save(filepath)
        
        return filepath
    
    def export_attendance_report(self, date=None, filename=None):
        """
        Xuất báo cáo điểm danh theo ngày
        
        Args:
            date: Ngày cần xuất (mặc định là hôm nay)
            
        Returns:
            Đường dẫn file đã xuất
        """
        if date is None:
            date = datetime.now().date()
        elif isinstance(date, str):
            date = datetime.strptime(date, "%Y-%m-%d").date()
        
        wb = Workbook()
        ws = wb.active
        ws.title = "Điểm danh"
        
        # Tiêu đề
        ws.merge_cells('A1:F1')
        title_cell = ws['A1']
        title_cell.value = f"BÁO CÁO ĐIỂM DANH - NGÀY {date.strftime('%d/%m/%Y')}"
        title_cell.font = Font(bold=True, size=16, color="2563EB")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30
        
        ws['A2'] = f"Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
        ws['A2'].font = Font(italic=True, size=10)
        
        # Headers
        headers = ["STT", "Mã NV", "Họ và tên", "Phòng ban", "Giờ đến", "Trạng thái"]
        header_row = 4
        
        header_style = self._create_header_style()
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col, value=header)
            self._apply_style(cell, header_style)
        
        ws.row_dimensions[header_row].height = 25
        
        # Lấy tất cả người dùng
        users = self.db.get_all_users()
        
        # Lấy lịch sử nhận diện ngày hôm đó
        history = self.db.get_recognition_history(limit=10000)
        
        # Lọc theo ngày và tìm lần đầu tiên xuất hiện của mỗi người
        first_appearance = {}
        for item in history:
            try:
                dt = datetime.fromisoformat(item['recognized_at'])
                if dt.date() == date:
                    user_id = item.get('user_id')
                    if user_id and user_id not in first_appearance:
                        first_appearance[user_id] = dt
                    elif user_id and dt < first_appearance[user_id]:
                        first_appearance[user_id] = dt
            except:
                pass
        
        # Điền dữ liệu
        cell_style = self._create_cell_style()
        
        for idx, user in enumerate(users, 1):
            row = header_row + idx
            user_id = user.get('user_id')
            
            cell = ws.cell(row=row, column=1, value=idx)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
            cell = ws.cell(row=row, column=2, value=user_id)
            self._apply_style(cell, cell_style)
            
            cell = ws.cell(row=row, column=3, value=user.get('name', ''))
            self._apply_style(cell, cell_style)
            
            cell = ws.cell(row=row, column=4, value=user.get('department', ''))
            self._apply_style(cell, cell_style)
            
            # Giờ đến
            if user_id in first_appearance:
                time_str = first_appearance[user_id].strftime('%H:%M:%S')
                # Parse attendance time
                start_h, start_m = map(int, ATTENDANCE_START_TIME.split(':'))
                start_time = datetime.strptime(f"{start_h}:{start_m}", "%H:%M").time()
                
                checkin_time = first_appearance[user_id].time()
                checkin_dt = datetime.combine(datetime.today(), checkin_time)
                start_dt = datetime.combine(datetime.today(), start_time)
                
                diff_minutes = (checkin_dt - start_dt).total_seconds() / 60
                
                if diff_minutes <= ATTENDANCE_LATE_THRESHOLD:
                    status = "Đúng giờ"
                    status_color = "16A34A"
                else:
                    status = f"Muộn {int(diff_minutes)}p"
                    status_color = "F59E0B"  # Warning color
            else:
                time_str = "-"
                status = "Vắng"
                status_color = "DC2626"  # Red
            
            cell = ws.cell(row=row, column=5, value=time_str)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
            cell = ws.cell(row=row, column=6, value=status)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.font = Font(bold=True, color=status_color)
        
        # Thống kê
        summary_row = header_row + len(users) + 2
        present_count = len(first_appearance)
        absent_count = len(users) - present_count
        
        ws.cell(row=summary_row, column=1, value="THỐNG KÊ:").font = Font(bold=True)
        ws.cell(row=summary_row + 1, column=1, value=f"Tổng số người: {len(users)}")
        ws.cell(row=summary_row + 2, column=1, value=f"Có mặt: {present_count}")
        ws.cell(row=summary_row + 2, column=1).font = Font(color="16A34A")
        ws.cell(row=summary_row + 3, column=1, value=f"Vắng: {absent_count}")
        ws.cell(row=summary_row + 3, column=1).font = Font(color="DC2626")
        
        if len(users) > 0:
            rate = (present_count / len(users)) * 100
            ws.cell(row=summary_row + 4, column=1, value=f"Tỷ lệ có mặt: {rate:.1f}%")
        
        # Auto adjust
        self._auto_adjust_column_width(ws)
        
        # Lưu file
        if not filename:
            filename = f"diem_danh_{date.strftime('%Y%m%d')}"
        
        filepath = os.path.join(self.export_dir, f"{filename}.xlsx")
        wb.save(filepath)
        
        return filepath
    
    def export_weekly_report(self, start_date=None, filename=None):
        """
        Xuất báo cáo điểm danh tuần
        
        Args:
            start_date: Ngày bắt đầu tuần (mặc định là thứ 2 tuần này)
            
        Returns:
            Đường dẫn file đã xuất
        """
        if start_date is None:
            today = datetime.now().date()
            start_date = today - timedelta(days=today.weekday())  # Monday
        elif isinstance(start_date, str):
            start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        
        end_date = start_date + timedelta(days=6)  # Sunday
        
        wb = Workbook()
        ws = wb.active
        ws.title = "Điểm danh tuần"
        
        # Tiêu đề
        ws.merge_cells('A1:I1')
        title_cell = ws['A1']
        title_cell.value = f"BÁO CÁO ĐIỂM DANH TUẦN ({start_date.strftime('%d/%m')} - {end_date.strftime('%d/%m/%Y')})"
        title_cell.font = Font(bold=True, size=16, color="2563EB")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30
        
        # Headers
        days = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"]
        headers = ["STT", "Mã NV", "Họ và tên"] + days + ["Tổng"]
        header_row = 3
        
        header_style = self._create_header_style()
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col, value=header)
            self._apply_style(cell, header_style)
        
        # Lấy dữ liệu
        users = self.db.get_all_users()
        history = self.db.get_recognition_history(limit=50000)
        
        # Phân tích có mặt theo ngày
        attendance = {}  # {user_id: {date: True/False}}
        
        for item in history:
            try:
                dt = datetime.fromisoformat(item['recognized_at'])
                item_date = dt.date()
                
                if start_date <= item_date <= end_date:
                    user_id = item.get('user_id')
                    if user_id:
                        if user_id not in attendance:
                            attendance[user_id] = {}
                        attendance[user_id][item_date] = True
            except:
                pass
        
        # Điền dữ liệu
        cell_style = self._create_cell_style()
        
        for idx, user in enumerate(users, 1):
            row = header_row + idx
            user_id = user.get('user_id')
            
            cell = ws.cell(row=row, column=1, value=idx)
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center")
            
            cell = ws.cell(row=row, column=2, value=user_id)
            self._apply_style(cell, cell_style)
            
            cell = ws.cell(row=row, column=3, value=user.get('name', ''))
            self._apply_style(cell, cell_style)
            
            # Điền các ngày trong tuần
            total_present = 0
            for day_idx in range(7):
                current_date = start_date + timedelta(days=day_idx)
                col = 4 + day_idx
                
                if user_id in attendance and current_date in attendance[user_id]:
                    value = "✓"
                    color = "16A34A"
                    total_present += 1
                else:
                    value = "✗"
                    color = "DC2626"
                
                cell = ws.cell(row=row, column=col, value=value)
                self._apply_style(cell, cell_style)
                cell.alignment = Alignment(horizontal="center")
                cell.font = Font(color=color, bold=True)
            
            # Tổng
            cell = ws.cell(row=row, column=11, value=f"{total_present}/7")
            self._apply_style(cell, cell_style)
            cell.alignment = Alignment(horizontal="center")
        
        # Auto adjust
        self._auto_adjust_column_width(ws)
        
        # Lưu file
        if not filename:
            filename = f"diem_danh_tuan_{start_date.strftime('%Y%m%d')}"
        
        filepath = os.path.join(self.export_dir, f"{filename}.xlsx")
        wb.save(filepath)
        
        return filepath
