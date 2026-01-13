"""
Model nhận diện khuôn mặt
Sử dụng OpenCV LBPH Face Recognizer
"""
import cv2
import numpy as np
import os
import pickle
from datetime import datetime
from config import FACES_DIR
from database.db_manager import DatabaseManager


class FaceRecognitionModel:
    """Lớp xử lý nhận diện khuôn mặt sử dụng OpenCV"""
    
    def __init__(self):
        self.db = DatabaseManager()
        
        # Load Haar Cascade để phát hiện khuôn mặt
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        
        # LBPH Face Recognizer
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        
        # Mapping label -> user_id
        self.label_to_user = {}
        self.user_to_label = {}
        
        # Load model nếu có
        self.model_path = os.path.join(FACES_DIR, "trained_model.yml")
        self.mapping_path = os.path.join(FACES_DIR, "label_mapping.pkl")
        
        self.load_trained_model()
    
    def load_trained_model(self):
        """Load model đã train"""
        try:
            if os.path.exists(self.model_path) and os.path.exists(self.mapping_path):
                self.recognizer.read(self.model_path)
                with open(self.mapping_path, 'rb') as f:
                    mapping = pickle.load(f)
                    self.label_to_user = mapping.get('label_to_user', {})
                    self.user_to_label = mapping.get('user_to_label', {})
                print(f"✓ Đã tải model với {len(self.label_to_user)} người dùng")
            else:
                print("⚠ Chưa có model được train")
        except Exception as e:
            print(f"⚠ Lỗi tải model: {e}")
    
    def save_trained_model(self):
        """Lưu model đã train"""
        try:
            self.recognizer.write(self.model_path)
            with open(self.mapping_path, 'wb') as f:
                pickle.dump({
                    'label_to_user': self.label_to_user,
                    'user_to_label': self.user_to_label
                }, f)
            print("✓ Đã lưu model")
        except Exception as e:
            print(f"⚠ Lỗi lưu model: {e}")
    
    # ===================== ANTI-SPOOFING =====================
    
    def check_liveness(self, face_region, gray_face) -> tuple:
        """
        Kiểm tra khuôn mặt có phải là thật không (Anti-Spoofing)
        Sử dụng nhiều phương pháp:
        1. Phân tích texture (LBP)
        2. Kiểm tra độ sắc nét (blur detection)
        3. Phân tích màu sắc
        
        Args:
            face_region: Vùng khuôn mặt màu (BGR)
            gray_face: Vùng khuôn mặt grayscale
            
        Returns:
            Tuple (is_real: bool, confidence: float, reason: str)
        """
        scores = []
        reasons = []
        
        # 1. Blur Detection - Ảnh in thường bị blur
        blur_score = self._check_blur(gray_face)
        scores.append(blur_score)
        if blur_score < 0.5:
            reasons.append("Ảnh bị mờ")
        
        # 2. Texture Analysis - Ảnh in/màn hình có texture khác
        texture_score = self._check_texture(gray_face)
        scores.append(texture_score)
        if texture_score < 0.5:
            reasons.append("Texture bất thường")
        
        # 3. Color Analysis - Màu sắc ảnh in/màn hình khác
        color_score = self._check_color(face_region)
        scores.append(color_score)
        if color_score < 0.5:
            reasons.append("Màu sắc bất thường")
        
        # 4. Edge Analysis - Cạnh của khuôn mặt thật vs giả
        edge_score = self._check_edges(gray_face)
        scores.append(edge_score)
        if edge_score < 0.5:
            reasons.append("Cạnh bất thường")
        
        # Tính điểm trung bình
        avg_score = sum(scores) / len(scores)
        
        # Ngưỡng quyết định
        threshold = 0.45
        is_real = avg_score >= threshold
        
        reason = "Khuôn mặt thật" if is_real else "; ".join(reasons) if reasons else "Nghi ngờ giả mạo"
        
        return is_real, avg_score, reason
    
    def _check_blur(self, gray_face) -> float:
        """
        Kiểm tra độ mờ của ảnh bằng Laplacian variance
        Ảnh in thường bị mờ hơn khuôn mặt thật
        """
        try:
            # Resize để chuẩn hóa
            face = cv2.resize(gray_face, (128, 128))
            
            # Tính Laplacian variance
            laplacian = cv2.Laplacian(face, cv2.CV_64F)
            variance = laplacian.var()
            
            # Normalize score (variance < 100 là mờ, > 500 là rõ nét)
            score = min(1.0, max(0.0, (variance - 50) / 450))
            return score
        except:
            return 0.5
    
    def _check_texture(self, gray_face) -> float:
        """
        Phân tích texture bằng Local Binary Pattern (LBP)
        Ảnh in/màn hình có pattern khác khuôn mặt thật
        """
        try:
            face = cv2.resize(gray_face, (128, 128))
            
            # Tính LBP
            lbp = np.zeros_like(face)
            for i in range(1, face.shape[0]-1):
                for j in range(1, face.shape[1]-1):
                    center = face[i, j]
                    code = 0
                    code |= (face[i-1, j-1] >= center) << 7
                    code |= (face[i-1, j] >= center) << 6
                    code |= (face[i-1, j+1] >= center) << 5
                    code |= (face[i, j+1] >= center) << 4
                    code |= (face[i+1, j+1] >= center) << 3
                    code |= (face[i+1, j] >= center) << 2
                    code |= (face[i+1, j-1] >= center) << 1
                    code |= (face[i, j-1] >= center) << 0
                    lbp[i, j] = code
            
            # Tính histogram
            hist, _ = np.histogram(lbp.ravel(), bins=256, range=(0, 256))
            hist = hist.astype(float) / hist.sum()
            
            # Entropy của histogram - khuôn mặt thật có entropy cao hơn
            entropy = -np.sum(hist * np.log2(hist + 1e-10))
            
            # Normalize (entropy thấp < 5, cao > 7)
            score = min(1.0, max(0.0, (entropy - 4.5) / 3))
            return score
        except:
            return 0.5
    
    def _check_color(self, face_region) -> float:
        """
        Phân tích màu sắc trong không gian HSV
        Ảnh in/màn hình có phân bố màu khác
        """
        try:
            face = cv2.resize(face_region, (128, 128))
            hsv = cv2.cvtColor(face, cv2.COLOR_BGR2HSV)
            
            # Tính histogram cho kênh S và V
            s_hist = cv2.calcHist([hsv], [1], None, [32], [0, 256])
            v_hist = cv2.calcHist([hsv], [2], None, [32], [0, 256])
            
            # Normalize
            s_hist = s_hist.flatten() / s_hist.sum()
            v_hist = v_hist.flatten() / v_hist.sum()
            
            # Khuôn mặt thật có phân bố S và V đa dạng hơn
            s_std = np.std(s_hist)
            v_std = np.std(v_hist)
            
            # Tính mean saturation - khuôn mặt thật có saturation vừa phải
            mean_s = np.mean(hsv[:, :, 1])
            s_score = 1.0 - abs(mean_s - 80) / 80  # Optimal around 80
            s_score = max(0.0, s_score)
            
            # Combine scores
            score = (s_std * 10 + v_std * 5 + s_score) / 3
            score = min(1.0, max(0.0, score))
            return score
        except:
            return 0.5
    
    def _check_edges(self, gray_face) -> float:
        """
        Phân tích cạnh bằng Sobel
        Khuôn mặt thật có nhiều cạnh mềm mại hơn
        """
        try:
            face = cv2.resize(gray_face, (128, 128))
            
            # Tính gradient
            sobelx = cv2.Sobel(face, cv2.CV_64F, 1, 0, ksize=3)
            sobely = cv2.Sobel(face, cv2.CV_64F, 0, 1, ksize=3)
            
            # Magnitude
            magnitude = np.sqrt(sobelx**2 + sobely**2)
            
            # Mean và std của magnitude
            mean_mag = np.mean(magnitude)
            std_mag = np.std(magnitude)
            
            # Khuôn mặt thật có edge distribution đặc trưng
            # Không quá ít (ảnh mờ) cũng không quá nhiều (ảnh in sắc nét)
            edge_ratio = std_mag / (mean_mag + 1e-10)
            
            # Normalize
            score = min(1.0, max(0.0, edge_ratio / 2))
            return score
        except:
            return 0.5
    
    # ===================== END ANTI-SPOOFING =====================
    
    def detect_faces(self, frame):
        """
        Phát hiện khuôn mặt trong frame
        
        Args:
            frame: Ảnh BGR từ OpenCV
            
        Returns:
            List các vị trí khuôn mặt (x, y, w, h)
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )
        return faces
    
    def recognize_faces(self, frame, check_liveness=True):
        """
        Nhận diện khuôn mặt trong frame với Anti-Spoofing
        
        Args:
            frame: Ảnh BGR từ OpenCV
            check_liveness: Bật/tắt kiểm tra anti-spoofing
            
        Returns:
            List dict chứa thông tin nhận diện
        """
        results = []
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )
        
        for (x, y, w, h) in faces:
            name = "Không xác định"
            user_id = None
            confidence = 0.0
            is_real = True
            liveness_score = 1.0
            liveness_reason = ""
            
            # Lấy vùng khuôn mặt
            face_roi = gray[y:y+h, x:x+w]
            face_roi = cv2.resize(face_roi, (200, 200))
            face_color = frame[y:y+h, x:x+w]
            
            # Kiểm tra Anti-Spoofing
            if check_liveness:
                is_real, liveness_score, liveness_reason = self.check_liveness(face_color, face_roi)
            
            # Chỉ nhận diện nếu khuôn mặt thật
            if is_real and len(self.label_to_user) > 0:
                try:
                    label, conf = self.recognizer.predict(face_roi)
                    
                    # LBPH: conf càng thấp càng giống (0 = hoàn toàn giống)
                    # Chuyển thành confidence 0-1 (càng cao càng giống)
                    if conf < 100:  # Ngưỡng nhận diện
                        confidence = 1 - (conf / 100)
                        if label in self.label_to_user:
                            user_id = self.label_to_user[label]
                            user = self.db.get_user(user_id)
                            if user:
                                name = user['name']
                except Exception as e:
                    print(f"Lỗi nhận diện: {e}")
            elif not is_real:
                name = "⚠️ Nghi giả mạo"
            
            # Chuyển đổi location sang format (top, right, bottom, left)
            top, right, bottom, left = y, x + w, y + h, x
            
            results.append({
                'name': name,
                'user_id': user_id,
                'confidence': confidence,
                'location': (top, right, bottom, left),
                'is_real': is_real,
                'liveness_score': liveness_score,
                'liveness_reason': liveness_reason
            })
        
        return results
    
    def register_face(self, user_id: str, name: str, frame, 
                      email: str = "", phone: str = "", department: str = ""):
        """
        Đăng ký khuôn mặt mới
        
        Args:
            user_id: Mã người dùng
            name: Tên người dùng
            frame: Ảnh BGR chứa khuôn mặt
            
        Returns:
            Tuple (success: bool, message: str)
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100)
        )
        
        if len(faces) == 0:
            return False, "Không tìm thấy khuôn mặt trong ảnh"
        
        if len(faces) > 1:
            return False, "Phát hiện nhiều hơn 1 khuôn mặt. Vui lòng chỉ có 1 người trong ảnh"
        
        x, y, w, h = faces[0]
        face_roi = gray[y:y+h, x:x+w]
        face_roi = cv2.resize(face_roi, (200, 200))
        
        # Kiểm tra user đã tồn tại chưa
        existing_user = self.db.get_user(user_id)
        
        if existing_user is None:
            success = self.db.add_user(user_id, name, email, phone, department)
            if not success:
                return False, "Không thể thêm người dùng vào database"
        
        # Lưu ảnh khuôn mặt
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        image_filename = f"{user_id}_{timestamp}.jpg"
        image_path = os.path.join(FACES_DIR, image_filename)
        
        face_image = frame[y:y+h, x:x+w]
        cv2.imwrite(image_path, face_image)
        
        # Lưu encoding (ảnh grayscale)
        success = self.db.add_face_encoding(user_id, face_roi, image_path)
        
        if success:
            # Train lại model
            self.train_model()
            return True, "Đăng ký khuôn mặt thành công"
        else:
            return False, "Lỗi lưu khuôn mặt vào database"
    
    def register_face_multi(self, user_id: str, name: str, frames: list,
                           email: str = "", phone: str = "", department: str = ""):
        """
        Đăng ký khuôn mặt với NHIỀU ảnh để tăng độ chính xác
        
        Args:
            user_id: Mã người dùng
            name: Tên người dùng
            frames: Danh sách các ảnh BGR chứa khuôn mặt
            email, phone, department: Thông tin bổ sung
            
        Returns:
            Tuple (success: bool, message: str)
        """
        if len(frames) == 0:
            return False, "Không có ảnh nào để đăng ký"
        
        valid_faces = []
        
        # Xử lý từng ảnh
        for frame in frames:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces_detected = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100)
            )
            
            if len(faces_detected) == 1:
                x, y, w, h = faces_detected[0]
                face_roi = gray[y:y+h, x:x+w]
                face_roi = cv2.resize(face_roi, (200, 200))
                
                # Lưu cả face color để lưu file ảnh
                face_color = frame[y:y+h, x:x+w]
                valid_faces.append((face_roi, face_color))
        
        if len(valid_faces) == 0:
            return False, "Không tìm thấy khuôn mặt hợp lệ trong các ảnh"
        
        # Kiểm tra user đã tồn tại chưa
        existing_user = self.db.get_user(user_id)
        
        if existing_user is None:
            success = self.db.add_user(user_id, name, email, phone, department)
            if not success:
                return False, "Không thể thêm người dùng vào database"
        
        # Lưu tất cả các ảnh khuôn mặt
        saved_count = 0
        for i, (face_gray, face_color) in enumerate(valid_faces):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_filename = f"{user_id}_{timestamp}_{i}.jpg"
            image_path = os.path.join(FACES_DIR, image_filename)
            
            # Lưu ảnh màu
            cv2.imwrite(image_path, face_color)
            
            # Lưu encoding (ảnh grayscale)
            success = self.db.add_face_encoding(user_id, face_gray, image_path)
            if success:
                saved_count += 1
        
        if saved_count > 0:
            # Train lại model
            self.train_model()
            return True, f"Đăng ký thành công với {saved_count} ảnh khuôn mặt!"
        else:
            return False, "Lỗi lưu khuôn mặt vào database"
    
    def train_model(self):
        """Train lại model với tất cả dữ liệu"""
        print("🔄 Đang train model...")
        
        faces = []
        labels = []
        
        self.label_to_user = {}
        self.user_to_label = {}
        
        # Lấy tất cả users
        users = self.db.get_all_users()
        
        for idx, user in enumerate(users):
            user_id = user['user_id']
            self.label_to_user[idx] = user_id
            self.user_to_label[user_id] = idx
            
            # Lấy tất cả ảnh của user
            encodings = self.db.get_user_encodings(user_id)
            
            for enc in encodings:
                face_data = enc['encoding']
                if isinstance(face_data, np.ndarray):
                    faces.append(face_data)
                    labels.append(idx)
        
        if len(faces) > 0:
            # Train model
            self.recognizer = cv2.face.LBPHFaceRecognizer_create()
            self.recognizer.train(faces, np.array(labels))
            self.save_trained_model()
            print(f"✓ Đã train với {len(faces)} ảnh từ {len(users)} người")
        else:
            print("⚠ Không có dữ liệu để train")
    
    def load_known_faces(self):
        """Tải lại model (alias cho reload)"""
        self.train_model()
    
    def add_more_faces(self, user_id: str, frame):
        """Thêm nhiều ảnh khuôn mặt cho user đã đăng ký"""
        existing_user = self.db.get_user(user_id)
        if existing_user is None:
            return False, "Người dùng không tồn tại"
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100)
        )
        
        if len(faces) == 0:
            return False, "Không tìm thấy khuôn mặt trong ảnh"
        
        if len(faces) > 1:
            return False, "Phát hiện nhiều hơn 1 khuôn mặt"
        
        x, y, w, h = faces[0]
        face_roi = gray[y:y+h, x:x+w]
        face_roi = cv2.resize(face_roi, (200, 200))
        
        # Lưu ảnh
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        image_filename = f"{user_id}_{timestamp}.jpg"
        image_path = os.path.join(FACES_DIR, image_filename)
        
        face_image = frame[y:y+h, x:x+w]
        cv2.imwrite(image_path, face_image)
        
        success = self.db.add_face_encoding(user_id, face_roi, image_path)
        
        if success:
            self.train_model()
            return True, "Thêm khuôn mặt thành công"
        else:
            return False, "Lỗi lưu khuôn mặt"
    
    def delete_user_faces(self, user_id: str):
        """Xóa tất cả khuôn mặt của người dùng"""
        success = self.db.delete_user(user_id)
        if success:
            self.train_model()
        return success
    
    def draw_face_boxes(self, frame, results, show_confidence=True, show_liveness=True):
        """
        Vẽ khung và thông tin lên frame (hỗ trợ tiếng Việt + Anti-Spoofing)
        """
        from PIL import Image, ImageDraw, ImageFont
        
        # Chuyển frame sang PIL để vẽ text tiếng Việt
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        # Load font hỗ trợ tiếng Việt
        try:
            font = ImageFont.truetype("arial.ttf", 18)
            font_small = ImageFont.truetype("arial.ttf", 12)
        except:
            font = ImageFont.load_default()
            font_small = font
        
        for result in results:
            top, right, bottom, left = result['location']
            name = result['name']
            confidence = result['confidence']
            is_real = result.get('is_real', True)
            liveness_score = result.get('liveness_score', 1.0)
            
            # Chọn màu dựa trên trạng thái
            if not is_real:
                # Khuôn mặt giả - màu cam/đỏ
                box_color = (0, 165, 255)  # BGR - cam
                text_color = (255, 165, 0)  # RGB - cam
            elif name == "Không xác định":
                box_color = (0, 0, 255)  # BGR - đỏ
                text_color = (255, 0, 0)  # RGB - đỏ
            else:
                box_color = (0, 255, 0)  # BGR - xanh lá
                text_color = (0, 255, 0)  # RGB - xanh lá
            
            # Vẽ khung bằng OpenCV (trên frame gốc trước)
            cv2.rectangle(frame, (left, top), (right, bottom), box_color, 2)
            
            # Vẽ nền cho text - cao hơn nếu hiển thị liveness
            text_height = 55 if show_liveness else 35
            cv2.rectangle(frame, (left, bottom - text_height), (right, bottom), box_color, cv2.FILLED)
        
        # Chuyển lại frame đã vẽ khung sang PIL
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        for result in results:
            top, right, bottom, left = result['location']
            name = result['name']
            confidence = result['confidence']
            is_real = result.get('is_real', True)
            liveness_score = result.get('liveness_score', 1.0)
            
            # Tạo text hiển thị
            display_text = name
            if show_confidence and confidence > 0:
                display_text = f"{name} ({confidence*100:.1f}%)"
            
            # Vẽ tên bằng PIL (hỗ trợ Unicode)
            if show_liveness:
                draw.text((left + 6, bottom - 50), display_text, font=font, fill=(255, 255, 255))
                
                # Hiển thị trạng thái liveness
                if is_real:
                    liveness_text = f"✅ Thật ({liveness_score*100:.0f}%)"
                    liveness_color = (0, 255, 100)
                else:
                    liveness_text = f"⚠️ Nghi giả ({liveness_score*100:.0f}%)"
                    liveness_color = (255, 165, 0)
                
                draw.text((left + 6, bottom - 28), liveness_text, font=font_small, fill=liveness_color)
            else:
                draw.text((left + 6, bottom - 30), display_text, font=font, fill=(255, 255, 255))
        
        # Chuyển về OpenCV format
        frame = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        
        return frame
    
    def get_face_count(self, user_id: str) -> int:
        """Lấy số lượng ảnh khuôn mặt của user"""
        encodings = self.db.get_user_encodings(user_id)
        return len(encodings)
