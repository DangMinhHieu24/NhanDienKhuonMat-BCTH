"""
Simplified CNN Liveness Detector
Sử dụng architecture đơn giản hơn, dễ train và deploy
"""
import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import os

class SimpleLivenessNet(nn.Module):
    """
    Simple CNN cho liveness detection
    Nhẹ, nhanh, dễ train
    """
    def __init__(self):
        super(SimpleLivenessNet, self).__init__()
        # Convolutional layers
        self.conv1 = nn.Conv2d(3, 32, kernel_size=3, padding=1)
        self.bn1 = nn.BatchNorm2d(32)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.bn2 = nn.BatchNorm2d(64)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=1)
        self.bn3 = nn.BatchNorm2d(128)
        
        # Fully connected layers
        self.fc1 = nn.Linear(128 * 10 * 10, 256)
        self.dropout = nn.Dropout(0.5)
        self.fc2 = nn.Linear(256, 2)  # 0=fake, 1=real
        
    def forward(self, x):
        # Conv block 1
        x = F.relu(self.bn1(self.conv1(x)))
        x = F.max_pool2d(x, 2)  # 80x80 -> 40x40
        
        # Conv block 2
        x = F.relu(self.bn2(self.conv2(x)))
        x = F.max_pool2d(x, 2)  # 40x40 -> 20x20
        
        # Conv block 3
        x = F.relu(self.bn3(self.conv3(x)))
        x = F.max_pool2d(x, 2)  # 20x20 -> 10x10
        
        # Flatten
        x = x.view(x.size(0), -1)
        
        # FC layers
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        x = self.fc2(x)
        
        return x


class LivenessDetector:
    """Wrapper class cho CNN Liveness Detection"""
    def __init__(self, model_path='models/liveness_model.pth'):
        """
        Khởi tạo Liveness Detector
        Args:
            model_path: Đường dẫn đến file model .pth
        """
        self.device = torch.device("cpu")
        self.model = None
        self.input_size = (80, 80)
        self.mean = np.array([0.485, 0.456, 0.406])
        self.std = np.array([0.229, 0.224, 0.225])
        
        # Load model
        try:
            self.model = SimpleLivenessNet()
            
            # Kiểm tra nếu có pretrained weights
            if os.path.exists(model_path):
                try:
                    state_dict = torch.load(model_path, map_location=self.device)
                    self.model.load_state_dict(state_dict)
                    print("✓ Đã tải CNN Liveness weights")
                except Exception as e:
                    print(f"⚠ Không load được weights: {e}")
                    print("  → Sử dụng model chưa train (random weights)")
            else:
                print("⚠ Không tìm thấy weights, sử dụng heuristic-based detection")
                # Không có weights -> Dùng heuristic
                self.model = None
                
            if self.model:
                self.model.eval()
                self.model.to(self.device)
                print("✓ CNN Liveness Detection sẵn sàng")
        except Exception as e:
            print(f"⚠ Không thể khởi tạo CNN model: {e}")
            self.model = None
    
    def preprocess(self, face_image):
        """
        Tiền xử lý ảnh cho model
        """
        # Resize về 80x80
        img = cv2.resize(face_image, self.input_size)
        
        # Chuyển BGR -> RGB
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Chuẩn hóa [0-255] -> [0-1]
        img = img.astype(np.float32) / 255.0
        
        # Normalize
        img = (img - self.mean) / self.std
        
        # HWC -> CHW
        img = img.transpose(2, 0, 1)
        
        # Add batch dimension
        img = np.expand_dims(img, axis=0)
        
        return torch.from_numpy(img).float()
    
    def _heuristic_check(self, face_image):
        """
        Phương pháp đơn giản - CHỈ chặn giả mạo RÕ RÀNG
        Tránh false positive với người thật
        """
        try:
            h, w = face_image.shape[:2]
            if h < 20 or w < 20:
                return True, 0.6  # Ảnh nhỏ, cho qua
            
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            
            # 1. Kiểm tra độ mờ CỰC KỲ RÕ (chỉ reject nếu QUÁ mờ)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            # Ảnh in/màn hình thường có var < 100, người thật > 150
            if laplacian_var < 80:  # QUÁ mờ -> chắc chắn là ảnh
                blur_score = 0.2
            elif laplacian_var < 150:  # Hơi mờ -> nghi ngờ nhẹ
                blur_score = 0.5
            else:  # Sắc nét -> OK
                blur_score = 0.9
            
            # 2. Kiểm tra màu sắc da (chỉ check cơ bản)
            hsv = cv2.cvtColor(face_image, cv2.COLOR_BGR2HSV)
            h_ch, s, v = cv2.split(hsv)
            # Da người: S > 20, V > 40
            skin_pixels = ((s > 20) & (v > 40)).sum()
            total_pixels = s.size
            skin_ratio = skin_pixels / total_pixels if total_pixels > 0 else 0.5
            
            if skin_ratio > 0.4:  # Có đủ màu da -> OK
                color_score = 0.8
            elif skin_ratio > 0.2:  # Ít màu da -> nghi ngờ
                color_score = 0.5
            else:  # Hầu như không có màu da -> giả
                color_score = 0.2
            
            # Kết hợp đơn giản (50-50)
            final_score = (blur_score * 0.5 + color_score * 0.5)
            
            # Threshold RẤT THẤP: chỉ reject nếu chắc chắn là giả
            is_real = final_score > 0.35  # Rất dễ pass
            
            return is_real, final_score
            
        except Exception as e:
            print(f"Lỗi heuristic: {e}")
            return True, 0.6  # Lỗi -> Cho qua
    
    def predict(self, face_image):
        """
        Dự đoán liveness score
        """
        # Nếu không có model CNN, dùng heuristic nâng cấp
        if self.model is None:
            return self._heuristic_check(face_image)
        
        try:
            # Preprocess
            input_tensor = self.preprocess(face_image)
            input_tensor = input_tensor.to(self.device)
            
            # Inference
            with torch.no_grad():
                output = self.model(input_tensor)
                probs = F.softmax(output, dim=1)
                fake_prob = probs[0][0].item()
                real_prob = probs[0][1].item()
            
            # Threshold chặt: 0.7
            threshold = 0.7
            is_real = real_prob > threshold
            confidence = real_prob
            
            # Debug log
            print(f"[CNN] Fake: {fake_prob:.2%} | Real: {real_prob:.2%} | Kết quả: {'✓ THẬT' if is_real else '✗ GIẢ'}")
            
            return is_real, confidence
            
        except Exception as e:
            print(f"Lỗi CNN prediction: {e}, dùng heuristic")
            return self._heuristic_check(face_image)
    
    def is_real(self, face_image, threshold=0.7):
        """
        Kiểm tra ảnh có phải người thật không
        """
        is_real, confidence = self.predict(face_image)
        return confidence >= threshold
