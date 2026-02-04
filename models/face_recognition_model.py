import cv2
import numpy as np
import os
import pickle
from datetime import datetime
from config import FACES_DIR
from database.db_manager import DatabaseManager
from utils.pose_estimator import PoseEstimator

# Gender and Emotion labels
GENDER_LIST = ['Male', 'Female']
EMOTION_LIST = ['Neutral', 'Happy', 'Surprise', 'Sad', 'Anger', 'Disgust', 'Fear', 'Contempt']

class FaceRecognitionModel:
    """Lớp xử lý nhận diện khuôn mặt sử dụng OpenCV"""
    
    def __init__(self):
        self.db = DatabaseManager()
        
        # Load SSD Model (Deep Learning) thay cho Haar Cascade
        proto_path = os.path.join("models", "deploy.prototxt")
        model_path = os.path.join("models", "res10_300x300_ssd_iter_140000.caffemodel")
        
        if os.path.exists(proto_path) and os.path.exists(model_path):
            self.net = cv2.dnn.readNetFromCaffe(proto_path, model_path)
            self.use_dnn = True
            print("✓ Đã tải model SSD Face Detection")
        else:
            print("⚠ Không tìm thấy model SSD, quay lại dùng Haar Cascade")
            self.use_dnn = False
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
        
        # Load fonts once to improve performance
        try:
            from PIL import ImageFont
            self.font = ImageFont.truetype("arial.ttf", 14)
            self.font_bold = ImageFont.truetype("arialbd.ttf", 15)
        except:
            from PIL import ImageFont
            self.font = ImageFont.load_default()
            self.font_bold = self.font
            
        # --- Load Gender & Emotion Models ---
        self.gender_net = None
        self.emotion_net = None
        
        # Gender
        gender_proto = os.path.join("models", "gender_deploy.prototxt")
        gender_model = os.path.join("models", "gender_net.caffemodel")
        if os.path.exists(gender_proto) and os.path.exists(gender_model):
            try:
                self.gender_net = cv2.dnn.readNet(gender_proto, gender_model)
                print("✓ Đã tải model Giới tính")
            except Exception as e:
                print(f"⚠ Lỗi tải model Giới tính: {e}")
        
        # Emotion
        emotion_model = os.path.join("models", "emotion-ferplus-8.onnx")
        if os.path.exists(emotion_model):
            try:
                self.emotion_net = cv2.dnn.readNet(emotion_model)
                print("✓ Đã tải model Cảm xúc")
            except Exception as e:
                print(f"⚠ Lỗi tải model Cảm xúc: {e}")
        
        # Pose Estimator for Directional Challenge
        try:
            self.pose_estimator = PoseEstimator()
            print("✓ Đã tải PoseEstimator (MediaPipe)")
        except Exception as e:
            print(f"⚠ Không thể khởi tạo PoseEstimator: {e}")
            self.pose_estimator = None
        
        # Face Movement Detection (Anti-Spoofing nâng cao)
        self.movement_tracking = {
            'positions': [],  # Lưu vị trí face box qua các frames
            'sizes': [],  # Lưu kích thước (w*h) qua các frames
            'aspect_ratios': [],  # Lưu tỷ lệ w/h qua các frames
            'max_frames': 60,  # Track trong 2 giây (30 FPS)
            'min_movement': 35,  # Di chuyển tối thiểu (pixels)
            'verified_users': {},  # Dict: user_id -> (timestamp, verified)
            'current_tracking_id': None,  # Face nào đang được track
            'last_verified_pos': None,
            'last_verified_time': 0,
            # Directional Challenge (NEW)
            'challenge_direction': None,  # 'LEFT', 'RIGHT', 'UP', None
            'challenge_start_time': 0,
            'challenge_timeout': 15,  # 15 giây để hoàn thành (tăng từ 10s)
            'challenge_frames_matched': 0,  # Số frames đã match hướng
            'challenge_frames_required': 10,  # Cần 10 frames (~0.33s) để confirm (giảm từ 15)
        }
    def load_trained_model(self):
        """Load model đã train"""
        try:
            if os.path.exists(self.model_path) and os.path.exists(self.mapping_path):
                self.recognizer.read(self.model_path)
                with open(self.mapping_path, 'rb') as f:
                    data = pickle.load(f)
                    self.label_to_user = data.get('label_to_user', {})
                    self.user_to_label = data.get('user_to_label', {})
                print(f"✓ Đã tải model với {len(self.label_to_user)} người dùng")
            else:
                print("⚠ Chưa có model trained")
                self.label_to_user = {}
                self.user_to_label = {}
        except Exception as e:
            print(f"⚠ Lỗi tải model: {e}")
            # Reset if load fails to avoid 'model not computed' error
            self.label_to_user = {}
            self.user_to_label = {}
            # Initialize new recognizer
            self.recognizer = cv2.face.LBPHFaceRecognizer_create()
    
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
    
    def _validate_static_liveness(self, face_region, gray_face) -> tuple:
        """
        Phân tích tĩnh (Static Analysis) kết hợp 4 phương pháp:
        1. Blur (Mờ)
        2. Texture (Kết cấu LBP)
        3. Color (Màu sắc HSV)
        4. Edge (Viền Sobel)
        """
        # 1. Blur
        blur_score = self._check_blur(gray_face)
        
        # 2. Texture
        texture_score = self._check_texture(gray_face)
        
        # 3. Color
        color_score = self._check_color(face_region)
        
        # 4. Edge
        edge_score = self._check_edges(gray_face)
        
        # Weighted Voting System
        # Texture và Color thường quan trọng nhất để phát hiện màn hình
        final_score = (blur_score * 0.15 + 
                      texture_score * 0.45 + 
                      color_score * 0.25 + 
                      edge_score * 0.15)
        
        details = f"B:{blur_score:.2f} T:{texture_score:.2f} C:{color_score:.2f} E:{edge_score:.2f}"
        
        # Ngưỡng phát hiện
        is_real = final_score > 0.45
        return is_real, final_score, details

    def check_liveness(self, face_region, gray_face, face_location=None) -> tuple:
        """
        Kiểm tra Live-ness (Chống giả mạo)
        Chiến lược Hybrid: Static Analysis + Movement Challenge
        """
        import time
        
        # 1. Static Analysis (Phân tích ảnh tĩnh trước)
        static_real, static_score, static_details = self._validate_static_liveness(face_region, gray_face)
        
        # Nếu Static Score quá thấp -> Chắc chắn là giả -> Reject ngay
        if static_score < 0.35:
            return False, static_score, f"Giả mạo (Độ nét thấp) {static_details}"
        
        # 2. Movement Challenge (Yêu cầu di chuyển)
        if face_location is None:
            return static_real, static_score, "Static Check"
        
        x, y, w, h = face_location
        center_x = x + w // 2
        center_y = y + h // 2
        current_pos = (center_x, center_y)
        current_time = time.time()
        
        # Track position
        self.movement_tracking['positions'].append(current_pos)
        
        # Keep only max_frames
        if len(self.movement_tracking['positions']) > self.movement_tracking['max_frames']:
            self.movement_tracking['positions'].pop(0)
        
        # Tính toán di chuyển
        positions = self.movement_tracking['positions']
        max_movement = 0
        if len(positions) > 1:
            # Lấy khoảng cách xa nhất giữa các điểm
            xs = [p[0] for p in positions]
            ys = [p[1] for p in positions]
            max_movement = ((max(xs)-min(xs))**2 + (max(ys)-min(ys))**2)**0.5
            
        min_required = self.movement_tracking['min_movement']
        
        # Kiểm tra Cache (trong 60s)
        last_verified_pos = self.movement_tracking.get('last_verified_pos')
        last_verified_time = self.movement_tracking.get('last_verified_time', 0)
        
        if last_verified_pos is not None and last_verified_time > 0:
            pos_diff = ((current_pos[0] - last_verified_pos[0]) ** 2 +
                       (current_pos[1] - last_verified_pos[1]) ** 2) ** 0.5
            
            # Nếu người đó vẫn ở vị trí cũ (sai số 50px) và chưa hết hạn 60s
            if pos_diff < 50 and (current_time - last_verified_time) < 60.0:
                # Trả về kết quả Static (vì đã verify movement rồi)
                return static_real, static_score, "Đã xác thực"
            elif pos_diff >= 50:
                # Reset tracking
                self.movement_tracking['positions'] = [current_pos]
                self.movement_tracking['last_verified_pos'] = None
        
        # Check Movement
        if max_movement >= min_required:
            # OK -> Passed Movement Challenge
            self.movement_tracking['last_verified_pos'] = current_pos
            self.movement_tracking['last_verified_time'] = current_time
            
            # Combine scores: Movement passed -> Boost confidence
            final_conf = (static_score + 1.0) / 2  # Boost
            return True, final_conf, "Người thật (Di chuyển OK)"
        else:
            # Chưa đủ di chuyển -> Yêu cầu người dùng
            progress = min(max_movement / min_required, 0.9)
            return False, progress, f"Hãy di chuyển đầu... ({int(max_movement)}/{min_required})"
    
    def check_liveness_for_user(self, user_id, face_region, gray_face, face_location=None, full_frame=None) -> tuple:
        """
        Kiểm tra Liveness cho TỪNG NGƯỜI (Per-user verification)
        Sử dụng Directional Head Pose Challenge
        
        Args:
            user_id: ID của người dùng
            face_region: Vùng khuôn mặt màu
            gray_face: Vùng khuôn mặt grayscale
            face_location: (x, y, w, h)
            full_frame: Frame đầy đủ (cần cho pose estimation)
        
        Returns:
            (is_real, confidence, reason)
        """
        import time
        import random
        
        # 1. Kiểm tra xem user đã verify chưa
        current_time = time.time()
        verified_users = self.movement_tracking.get('verified_users', {})
        
        if user_id in verified_users:
            verify_time = verified_users[user_id]
            # Trong vòng 300 giây (5 phút) → Dùng cache
            if (current_time - verify_time) < 300:
                return True, 1.0, "Đã xác thực"
        
        # 2. Static analysis trước
        static_real, static_score, static_details = self._validate_static_liveness(face_region, gray_face)
        
        if static_score < 0.35:
            return False, static_score, f"Giả mạo {static_details}"
        
        # 3. Directional Pose Challenge
        if face_location is None or full_frame is None:
            return False, 0.5, "Cần vị trí khuôn mặt"
        
        # ✅ Reset tracking nếu đổi người
        last_tracking_id = self.movement_tracking.get('current_tracking_id')
        if last_tracking_id != user_id:
            self.movement_tracking['current_tracking_id'] = user_id
            self.movement_tracking['challenge_direction'] = None
            self.movement_tracking['challenge_start_time'] = 0
            self.movement_tracking['challenge_frames_matched'] = 0
        
        # Khởi tạo challenge nếu chưa có
        if self.movement_tracking['challenge_direction'] is None:
            # Random chọn hướng: LEFT, RIGHT (bỏ UP/DOWN)
            directions = ['LEFT', 'RIGHT']
            self.movement_tracking['challenge_direction'] = random.choice(directions)
            self.movement_tracking['challenge_start_time'] = current_time
            self.movement_tracking['challenge_frames_matched'] = 0
            
            direction_vn = self.pose_estimator.get_direction_vietnamese(self.movement_tracking['challenge_direction']) if self.pose_estimator else self.movement_tracking['challenge_direction']
            return False, 0.1, f"🎯 Xoay đầu sang {direction_vn}"
        
        # Kiểm tra timeout
        elapsed = current_time - self.movement_tracking['challenge_start_time']
        if elapsed > self.movement_tracking['challenge_timeout']:
            # Timeout → Reset và tạo challenge mới
            self.movement_tracking['challenge_direction'] = None
            return False, 0.0, "⏱️ Hết thời gian! Thử lại"
        
        # Estimate pose nếu có PoseEstimator
        if self.pose_estimator is None:
            # Fallback về old method nếu không có pose estimator
            return self._check_liveness_old_method(user_id, face_region, gray_face, face_location)
        
        x, y, w, h = face_location
        pose_result = self.pose_estimator.estimate_head_pose(full_frame, face_box=(x, y, w, h))
        
        if pose_result is None:
            # Không detect được pose → Yêu cầu thử lại
            return False, 0.3, "⚠️ Không phát hiện được pose, hãy quay mặt vào camera"
        
        current_direction = pose_result['direction']
        required_direction = self.movement_tracking['challenge_direction']
        # DEBUG: In ra góc và hướng
        pitch, yaw = pose_result['pitch'], pose_result['yaw']
        norm_pitch = pitch if pitch >= 0 else pitch + 360
        # print(f"DEBUG: Yaw={yaw:.1f}° | Ptch={pitch:.0f}°(Norm={norm_pitch:.0f}) → {current_direction} (Target: {required_direction})")
        # Uncomment line above to debug
        if current_direction == required_direction:
            self.movement_tracking['challenge_frames_matched'] += 1
        else:
            # Reset nếu không match (để đảm bảo phải giữ pose ổn định)
            self.movement_tracking['challenge_frames_matched'] = max(0, self.movement_tracking['challenge_frames_matched'] - 1)
        
        frames_matched = self.movement_tracking['challenge_frames_matched']
        frames_required = self.movement_tracking['challenge_frames_required']
        
        # Check nếu đã đủ frames
        if frames_matched >= frames_required:
            # ✅ PASS
            self.movement_tracking['verified_users'][user_id] = current_time
            self.movement_tracking['challenge_direction'] = None  # Reset
            return True, 1.0, "✅ Xác thực thành công!"
        
        # Hiển thị progress
        direction_vn = self.pose_estimator.get_direction_vietnamese(required_direction)
        emoji = self.pose_estimator.get_direction_emoji(required_direction)
        progress = frames_matched / frames_required
        
        if current_direction == required_direction:
            return False, progress, f"{emoji} Giữ vững! ({frames_matched}/{frames_required})"
        else:
            current_vn = self.pose_estimator.get_direction_vietnamese(current_direction)
            return False, progress, f"{emoji} Xoay {direction_vn} (hiện: {current_vn})"
    
    def _check_liveness_old_method(self, user_id, face_region, gray_face, face_location):
        """Fallback method nếu không có PoseEstimator"""
        import time
        
        x, y, w, h = face_location
        center_x, center_y = x + w // 2, y + h // 2
        current_pos = (center_x, center_y)
        current_size, current_aspect = w * h, w / max(h, 1)
        current_time = time.time()
        
        # Track
        if 'positions' not in self.movement_tracking: self.movement_tracking['positions'] = []
        if 'sizes' not in self.movement_tracking: self.movement_tracking['sizes'] = []
        if 'aspect_ratios' not in self.movement_tracking: self.movement_tracking['aspect_ratios'] = []
            
        self.movement_tracking['positions'].append(current_pos)
        self.movement_tracking['sizes'].append(current_size)
        self.movement_tracking['aspect_ratios'].append(current_aspect)
        
        max_frames = self.movement_tracking['max_frames']
        if len(self.movement_tracking['positions']) > max_frames:
            self.movement_tracking['positions'].pop(0)
            self.movement_tracking['sizes'].pop(0)
            self.movement_tracking['aspect_ratios'].pop(0)
        
        # Calc movement
        positions = self.movement_tracking['positions']
        max_movement = 0
        if len(positions) > 1:
            xs, ys = [p[0] for p in positions], [p[1] for p in positions]
            max_movement = ((max(xs)-min(xs))**2 + (max(ys)-min(ys))**2)**0.5
        
        # Variance
        sizes, aspect_ratios = self.movement_tracking['sizes'], self.movement_tracking['aspect_ratios']
        size_variance = aspect_variance = 0
        if len(sizes) > 5:
            import numpy as np
            size_variance = np.var(sizes) / (np.mean(sizes) ** 2) if np.mean(sizes) > 0 else 0
            aspect_variance = np.var(aspect_ratios)
        
        min_required = self.movement_tracking['min_movement']
        movement_ok = max_movement >= min_required
        size_change_ok = size_variance > 0.0005 or aspect_variance > 0.002
        
        if movement_ok and size_change_ok:
            self.movement_tracking['verified_users'][user_id] = current_time
            return True, 1.0, f"Xác thực OK ({int(max_movement)}px)"
        elif movement_ok and not size_change_ok:
            return False, 0.6, "Nghi màn hình! Di chuyển gần/xa camera"
        else:
            progress = min(max_movement / min_required, 0.9)
            return False, progress, f"Xoay đầu... ({int(max_movement)}/{min_required}px)"

    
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
        Phân tích texture bằng Vectorized LBP (High Performance)
        Phát hiện nhiễu Moiré pattern thường thấy trên màn hình điện thoại/laptop
        """
        try:
            face = cv2.resize(gray_face, (128, 128))
            
            # Vectorized LBP Implementation (Nhanh gấp 100 lần vòng lặp)
            # Lấy vùng trung tâm và các vùng lân cận bằng slicing
            h, w = face.shape
            center = face[1:h-1, 1:w-1]
            
            # Khởi tạo ma trận code
            code = np.zeros((h-2, w-2), dtype=np.uint8)
            
            # So sánh với 8 điểm lân cận (Bitwise logic)
            # Cast boolean to uint8 to prevent dtype errors
            code |= ((face[0:h-2, 0:w-2] >= center).astype(np.uint8)) << 7  # Top-Left
            code |= ((face[0:h-2, 1:w-1] >= center).astype(np.uint8)) << 6  # Top
            code |= ((face[0:h-2, 2:w]   >= center).astype(np.uint8)) << 5  # Top-Right
            code |= ((face[1:h-1, 2:w]   >= center).astype(np.uint8)) << 4  # Right
            code |= ((face[2:h, 2:w]     >= center).astype(np.uint8)) << 3  # Bottom-Right
            code |= ((face[2:h, 1:w-1]   >= center).astype(np.uint8)) << 2  # Bottom
            code |= ((face[2:h, 0:w-2]   >= center).astype(np.uint8)) << 1  # Bottom-Left
            code |= ((face[1:h-1, 0:w-2] >= center).astype(np.uint8)) << 0  # Left
            
            # Tính histogram của LBP
            hist, _ = np.histogram(code.ravel(), bins=256, range=(0, 256))
            
            # Chuẩn hóa histogram để không phụ thuộc kích thước ảnh
            hist = hist.astype(float) / (hist.sum() + 1e-7)
            
            # Tính Entropy (Độ phức tạp của texture)
            entropy = -np.sum(hist * np.log2(hist + 1e-7))
            
            # Tính Uniformity (Độ đồng đều)
            # Screen/print thường có pattern rất đồng đều (uniformity cao)
            # Face thật có texture tự nhiên (uniformity vừa phải)
            uniformity = np.sum(hist ** 2)
            
            # Simplified stable scoring:
            # Most real faces have entropy between 5.5 - 8.0
            # Uniformity between 0.01 - 0.05
            
            # If entropy too low (< 5.0) or too high (> 8.5): suspicious
            # But be very lenient to avoid false positives
            if entropy < 4.5:
                score = 0.4  # Very smooth (possibly filtered)
            elif entropy > 8.5:
                score = 0.5  # Very noisy (possibly screen noise)
            else:
                # Normal range: give good score
                score = 0.75
            
            return score
        except Exception as e:
            print(f"LBP Error: {e}")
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
    
    def analyze_face_attributes(self, face_roi):
        """
        Phân tích giới tính và cảm xúc
        
        Args:
            face_roi: Ảnh khuôn mặt (đã crop)
            
        Returns:
            Dict { 'gender': str, 'gender_conf': float, 'emotion': str, 'emotion_conf': float }
        """
        results = {}
        
        # 1. Gender Recognition
        if self.gender_net:
            try:
                blob = cv2.dnn.blobFromImage(face_roi, 1.0, (227, 227),
                    (78.4263377603, 87.7689143744, 114.895847746), swapRB=False)
                self.gender_net.setInput(blob)
                preds = self.gender_net.forward()
                i = preds[0].argmax()
                results['gender'] = "Nam" if GENDER_LIST[i] == 'Male' else "Nữ"
                results['gender_conf'] = preds[0][i]
            except:
                results['gender'] = None
        
        # 2. Emotion Recognition
        if self.emotion_net:
            try:
                # FERPlus expects 64x64 grayscale
                gray_roi = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
                blob = cv2.dnn.blobFromImage(gray_roi, 1.0, (64, 64),
                    (0, 0, 0), swapRB=False, crop=False)
                self.emotion_net.setInput(blob)
                preds = self.emotion_net.forward()
                
                # Softmax
                preds = np.exp(preds - np.max(preds))
                prob = preds / preds.sum()
                
                i = prob[0].argmax()
                emotion = EMOTION_LIST[i]
                
                # Translate
                vn_emotions = {
                    'Neutral': 'Bình thường', 'Happy': 'Vui vẻ', 
                    'Surprise': 'Ngạc nhiên', 'Sad': 'Buồn',
                    'Anger': 'Tức giận', 'Disgust': 'Ghê tởm',
                    'Fear': 'Sợ hãi', 'Contempt': 'Khinh bỉ'
                }
                results['emotion'] = vn_emotions.get(emotion, emotion)
                results['emotion_conf'] = prob[0][i]
            except:
                results['emotion'] = None
                
        return results

    # ===================== END ANTI-SPOOFING =====================
    
    def detect_faces(self, frame):
        """
        Phát hiện khuôn mặt trong frame
        
        Args:
            frame: Ảnh BGR từ OpenCV
            
        Returns:
            List các vị trí khuôn mặt (x, y, w, h)
        """
        faces = []
        
        if self.use_dnn:
            (h, w) = frame.shape[:2]
            # Preprocessing cho DNN
            blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 1.0,
                (300, 300), (104.0, 177.0, 123.0))
                
            self.net.setInput(blob)
            detections = self.net.forward()
            
            # Loop qua các kết quả
            for i in range(0, detections.shape[2]):
                confidence = detections[0, 0, i, 2]
                
                # Lọc bỏ các kết quả độ tin cậy thấp
                if confidence > 0.5:
                    box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                    (startX, startY, endX, endY) = box.astype("int")
                    
                    # Đảm bảo box nằm trong khung hình
                    startX = max(0, startX)
                    startY = max(0, startY)
                    endX = min(w, endX)
                    endY = min(h, endY)
                    
                    width_face = endX - startX
                    height_face = endY - startY
                    
                    # Chỉ lấy khuôn mặt đủ lớn
                    if width_face > 20 and height_face > 20:
                        faces.append((startX, startY, width_face, height_face))
        else:
            # Fallback to Haar Cascade
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30)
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
        
        # Sử dụng hàm detect_faces chung
        faces = self.detect_faces(frame)
        
        # Nếu dùng DNN thì không cần gray scale để detect, 
        # nhưng vẫn cần cho LBPH recognizer và liveness check (một phần)
        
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
            
            # Bước 1: Nhận diện TRƯỚC để lấy user_id
            if len(self.label_to_user) > 0:
                try:
                    label, conf = self.recognizer.predict(face_roi)
                    
                    # LBPH: conf càng thấp càng giống (0 = hoàn toàn giống)
                    if conf < 90:  # Ngưỡng nới lỏng cho nhận diện ổn định (database nhỏ <10 người)
                        confidence = 1.0 - (conf / 90.0) ** 2
                        
                        if label in self.label_to_user:
                            user_id = self.label_to_user[label]
                            user = self.db.get_user(user_id)
                            if user:
                                name = user['name']
                except Exception as e:
                    print(f"Lỗi nhận diện: {e}")
            
            # Bước 2: Kiểm tra Liveness PER USER
            if check_liveness and user_id:
                is_real, liveness_score, liveness_reason = self.check_liveness_for_user(
                    user_id, face_color, face_roi, face_location=(x, y, w, h), full_frame=frame
                )
                
                # Nếu không pass liveness → Ghi đè name
                if not is_real:
                    name = "Chưa xác thực"
                    user_id = None
                    confidence = 0.0
            elif check_liveness and not user_id:
                # Không nhận diện được → Vẫn check static liveness
                static_real, static_score, static_details = self._validate_static_liveness(face_color, face_roi)
                if not static_real:
                    name = "Nghi giả mạo"
                    is_real = False
                    liveness_score = static_score
                    liveness_reason = static_details
            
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
    
    def recognize_faces_from_boxes(self, frame, faces, check_liveness=True):
        """
        Nhận diện từ danh sách các box đã detect trước (Optimization)
        
        Args:
            frame: Ảnh gốc (High Resolution)
            faces: List (x, y, w, h)
            
        Returns:
            List dict kết quả
        """
        results = []
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        for (x, y, w, h) in faces:
            name = "Không xác định"
            user_id = None
            confidence = 0.0
            is_real = True
            liveness_score = 1.0
            liveness_reason = ""
            
            # Lấy vùng khuôn mặt (từ ảnh gốc High-Res)
            # Ensure coords are within frame
            H, W = frame.shape[:2]
            x = max(0, int(x)); y = max(0, int(y))
            w = min(int(w), W-x); h = min(int(h), H-y)
            
            if w < 10 or h < 10: continue

            face_roi = gray[y:y+h, x:x+w]
            face_roi = cv2.resize(face_roi, (200, 200))
            face_color = frame[y:y+h, x:x+w]
            
            # Bước 1: Nhận diện TRƯỚC để lấy user_id
            if len(self.label_to_user) > 0 and self.recognizer:
                try:
                    # Catch OpenCV errors specifically
                    label, conf = self.recognizer.predict(face_roi)
                    if conf < 90:  # Ngưỡng nhận diện
                        confidence = 1.0 - (conf / 90.0) ** 2
                        if label in self.label_to_user:
                            user_id = self.label_to_user[label]
                            user = self.db.get_user(user_id)
                            if user:
                                name = user['name']
                except Exception as e:
                    # Log once or verbose only to avoid spam
                    # print(f"Lỗi nhận diện (có thể do model chưa ready): {e}")
                    pass
            
            # Bước 2: Kiểm tra Liveness PER USER (với directional challenge)
            if check_liveness and user_id:
                is_real, liveness_score, liveness_reason = self.check_liveness_for_user(
                    user_id, face_color, face_roi, face_location=(x, y, w, h), full_frame=frame
                )
                
                # Nếu không pass liveness → Ghi đè name
                if not is_real:
                    name = "Chưa xác thực"
                    user_id = None
                    confidence = 0.0
            elif check_liveness and not user_id:
                # Không nhận diện được → Vẫn check static liveness
                static_real, static_score, static_details = self._validate_static_liveness(face_color, face_roi)
                if not static_real:
                    name = "Nghi giả mạo"
                    is_real = False
                    liveness_score = static_score
                    liveness_reason = static_details
            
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
        # Sử dụng hàm detect_faces chung
        faces = self.detect_faces(frame)
        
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
            # Sử dụng hàm detect_faces chung
            faces_detected = self.detect_faces(frame)
            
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
        # Sử dụng hàm detect_faces chung
        faces = self.detect_faces(frame)
        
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
    
    def add_user_faces(self, user_id: str, frames: list):
        """
        Thêm nhiều ảnh khuôn mặt cho user đã có (Batch Processing)
        
        Args:
            user_id: Mã người dùng
            frames: List các frame BGR chứa khuôn mặt
            
        Returns:
            bool: True nếu thành công
        """
        existing_user = self.db.get_user(user_id)
        if existing_user is None:
            return False
        
        saved_count = 0
        
        for frame in frames:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.detect_faces(frame)
            
            if len(faces) == 0:
                continue  # Skip frame không có khuôn mặt
            
            # Chỉ lấy khuôn mặt đầu tiên nếu có nhiều
            x, y, w, h = faces[0]
            face_roi = gray[y:y+h, x:x+w]
            face_roi = cv2.resize(face_roi, (200, 200))
            
            # Lưu ảnh gốc (màu)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            image_filename = f"{user_id}_{timestamp}.jpg"
            image_path = os.path.join(FACES_DIR, image_filename)
            
            face_image = frame[y:y+h, x:x+w]
            cv2.imwrite(image_path, face_image)
            
            # Lưu encoding vào database
            success = self.db.add_face_encoding(user_id, face_roi, image_path)
            if success:
                saved_count += 1
        
        # Train model 1 lần sau khi lưu hết
        if saved_count > 0:
            self.train_model()
            return True
        
        return False
    
    def get_face_count(self, user_id: str):
        """Lấy số lượng ảnh khuôn mặt đã đăng ký"""
        encodings = self.db.get_user_encodings(user_id)
        return len(encodings) if encodings else 0
    
    
    def draw_face_boxes(self, frame, results, show_confidence=True, show_liveness=True):
        """
        Vẽ khung và thông tin phong cách HUD Futuristic
        """
        from PIL import Image, ImageDraw, ImageFont
        import time
        
        # Color palette
        COLOR_HUD = (0, 255, 255)      # Cyan for normal
        COLOR_ALERT = (0, 0, 255)      # Red for alert
        COLOR_SUCCESS = (0, 255, 0)    # Green for success
        
        height, width = frame.shape[:2]
        
        # 1. Scanning Line Effect (Removed)
        # t = time.time()
        # scan_y = int((np.sin(t * 2) + 1) / 2 * height)
        # cv2.line(frame, (0, scan_y), (width, scan_y), (0, 50, 0), 1)
        
        # 1.5. Global Anti-Spoof Status (Góc trên-trái màn hình)
        if show_liveness and len(results) > 0:
            # Lấy liveness_reason từ face đầu tiên (nếu có)
            first_result = results[0]
            is_real = first_result.get('is_real', True)
            liveness_reason = first_result.get('liveness_reason', '')
            
            if liveness_reason and not is_real:
                # Vẽ background box
                pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                draw = ImageDraw.Draw(pil_image)
                
                msg_text = f"🔍 {liveness_reason}"
                text_width = len(msg_text) * 7
                
                # Semi-transparent background
                overlay = frame.copy()
                cv2.rectangle(overlay, (10, 10), (min(text_width + 20, width - 10), 45), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)
                cv2.rectangle(frame, (10, 10), (min(text_width + 20, width - 10), 45), (0, 255, 255), 2)
                
                # Draw text
                pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                draw = ImageDraw.Draw(pil_image)
                draw.text((20, 20), msg_text, font=self.font_bold, fill=(0, 255, 255))
                frame = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        
        # 2. Draw Face Elements
        for result in results:
            top, right, bottom, left = result['location']
            name = result['name']
            confidence = result['confidence']
            is_real = result.get('is_real', True)
            
            # Determine Color
            if not is_real:
                color = COLOR_ALERT  # Red
                status_icon = "[!]" # Safe text icon
            elif name == "Không xác định":
                color = (0, 165, 255) # Orange
                status_icon = "[?]"
            else:
                color = COLOR_SUCCESS # Green
                status_icon = "[OK]"
            
            # --- Draw Corner Brackets (Tech Style) ---
            line_len = int((right - left) * 0.2)
            thickness = 2
            
            # Top-Left
            cv2.line(frame, (left, top), (left + line_len, top), color, thickness)
            cv2.line(frame, (left, top), (left, top + line_len), color, thickness)
            
            # Top-Right
            cv2.line(frame, (right, top), (right - line_len, top), color, thickness)
            cv2.line(frame, (right, top), (right, top + line_len), color, thickness)
            
            # Bottom-Left
            cv2.line(frame, (left, bottom), (left + line_len, bottom), color, thickness)
            cv2.line(frame, (left, bottom), (left, bottom - line_len), color, thickness)
            
            # Bottom-Right
            cv2.line(frame, (right, bottom), (right - line_len, bottom), color, thickness)
            cv2.line(frame, (right, bottom), (right, bottom - line_len), color, thickness)
            
            # --- Gender & Emotion Info ---
            gender = result.get('gender')
            emotion = result.get('emotion')
            
            info_lines = []
            if gender:
                info_lines.append(f"Gioi tinh: {gender}")
            if emotion:
                info_lines.append(f"Cam xuc: {emotion}")
            
            # --- Stats Panel ---
            # Create a semi-transparent panel for text
            start_point = (right + 10, top)
            panel_height = 60 + (len(info_lines) * 20)
            end_point = (right + 160, top + panel_height)
            
            # Ensure panel stays within frame
            if end_point[0] > width:
                # Flip to left side
                start_point = (left - 160, top)
                end_point = (left - 10, top + 60)
            
            overlay = frame.copy()
            cv2.rectangle(overlay, start_point, end_point, (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
            
            # Draw decorative border for panel
            cv2.rectangle(frame, start_point, end_point, color, 1)
            
            # Draw Text
            pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_image)
            
            # Fonts are loaded in __init__
            font = self.font
            font_bold = self.font_bold
            
            # Draw Name
            text_x = start_point[0] + 10
            draw.text((text_x, start_point[1] + 5), f"{status_icon} {name}", font=font_bold, fill=(255, 255, 255))
            
            # Draw Confidence (Only if Real and Known)
            if is_real and name != "Không xác định":
                conf_percent = int(confidence * 100)
                draw.text((text_x, start_point[1] + 25), f"Độ khớp: {conf_percent}%", font=font, fill=(0, 255, 255))
            
            # Draw Liveness
            if show_liveness:
                liveness = "Thật" if is_real else "Giả mạo"
                live_color = (0, 255, 0) if is_real else (255, 0, 0)
                draw.text((text_x, start_point[1] + 42), f"Vật thể: {liveness}", font=font, fill=live_color)
            
            # Draw Attributes
            y_offset = 62
            for line in info_lines:
                draw.text((text_x, start_point[1] + y_offset), line, font=font, fill=(200, 200, 200))
                y_offset += 20
                
            frame = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

        return frame
    
    def get_face_count(self, user_id: str) -> int:
        """Lấy số lượng ảnh khuôn mặt của user"""
        encodings = self.db.get_user_encodings(user_id)
        return len(encodings)
