"""
Các hàm tiện ích
"""
import cv2
import numpy as np
from PIL import Image, ImageTk
from datetime import datetime
import re


def cv2_to_pil(cv2_image):
    """Chuyển ảnh OpenCV (BGR) sang PIL Image (RGB)"""
    rgb_image = cv2.cvtColor(cv2_image, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb_image)


def pil_to_cv2(pil_image):
    """Chuyển ảnh PIL sang OpenCV"""
    numpy_image = np.array(pil_image)
    return cv2.cvtColor(numpy_image, cv2.COLOR_RGB2BGR)


def resize_image(image, width=None, height=None):
    """
    Resize ảnh giữ tỷ lệ
    
    Args:
        image: Ảnh OpenCV
        width: Chiều rộng mới
        height: Chiều cao mới
    """
    h, w = image.shape[:2]
    
    if width is None and height is None:
        return image
    
    if width is None:
        ratio = height / h
        new_size = (int(w * ratio), height)
    elif height is None:
        ratio = width / w
        new_size = (width, int(h * ratio))
    else:
        new_size = (width, height)
    
    return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)


def format_datetime(dt_string):
    """Format datetime string sang dạng đẹp"""
    try:
        if isinstance(dt_string, str):
            dt = datetime.fromisoformat(dt_string)
        else:
            dt = dt_string
        return dt.strftime("%d/%m/%Y %H:%M:%S")
    except:
        return dt_string


def validate_email(email):
    """Kiểm tra email hợp lệ"""
    if not email:
        return True  # Email không bắt buộc
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_phone(phone):
    """Kiểm tra số điện thoại hợp lệ"""
    if not phone:
        return True  # Phone không bắt buộc
    pattern = r'^[0-9]{10,11}$'
    return re.match(pattern, phone) is not None


def validate_user_id(user_id):
    """Kiểm tra mã người dùng hợp lệ"""
    if not user_id:
        return False
    # Chỉ chấp nhận chữ, số và gạch dưới
    pattern = r'^[a-zA-Z0-9_]+$'
    return re.match(pattern, user_id) is not None


def generate_user_id():
    """Tạo mã người dùng tự động"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"USER_{timestamp}"


def get_confidence_color(confidence):
    """Lấy màu dựa trên độ tin cậy"""
    if confidence >= 0.8:
        return "#16a34a"  # Xanh lá
    elif confidence >= 0.6:
        return "#f59e0b"  # Vàng cam
    else:
        return "#dc2626"  # Đỏ


def truncate_text(text, max_length=20):
    """Cắt ngắn text nếu quá dài"""
    if len(text) > max_length:
        return text[:max_length-3] + "..."
    return text


class VideoCapture:
    """Wrapper cho cv2.VideoCapture với các tiện ích"""
    
    def __init__(self, source=0):
        self.source = source
        self.cap = None
        self.is_running = False
    
    def start(self):
        """Bắt đầu capture"""
        self.cap = cv2.VideoCapture(self.source)
        if self.cap.isOpened():
            self.is_running = True
            return True
        return False
    
    def stop(self):
        """Dừng capture"""
        self.is_running = False
        if self.cap:
            self.cap.release()
            self.cap = None
    
    def read(self):
        """Đọc frame"""
        if self.cap and self.is_running:
            ret, frame = self.cap.read()
            if ret:
                return frame
        return None
    
    def set_resolution(self, width, height):
        """Đặt độ phân giải"""
        if self.cap:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    
    def get_resolution(self):
        """Lấy độ phân giải hiện tại"""
        if self.cap:
            width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            return width, height
        return None, None
    
    def __del__(self):
        self.stop()
