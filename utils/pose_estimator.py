"""
Face Pose Estimator using MediaPipe Face Mesh
Phát hiện hướng xoay đầu (trái/phải/lên/xuống) cho Anti-Spoofing nâng cao
"""
import cv2
import numpy as np
import mediapipe as mp


class PoseEstimator:
    """Ước lượng góc nghiêng khuôn mặt bằng MediaPipe Face Mesh"""
    
    def __init__(self, flip_yaw=True):
        """
        Khởi tạo MediaPipe Face Mesh
        
        Args:
            flip_yaw: Nếu True, đảo chiều yaw (dùng khi camera bị mirror)
        """
        self.flip_yaw = flip_yaw
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # 3D Model Points (Canonical Face Model)
        # Dùng cho PnP algorithm
        self.model_points = np.array([
            (0.0, 0.0, 0.0),             # Nose tip
            (0.0, -330.0, -65.0),        # Chin
            (-225.0, 170.0, -135.0),     # Left eye left corner
            (225.0, 170.0, -135.0),      # Right eye right corner
            (-150.0, -150.0, -125.0),    # Left Mouth corner
            (150.0, -150.0, -125.0)      # Right mouth corner
        ], dtype=np.float64)
        
        # Ngưỡng góc để phân loại hướng (điều chỉnh với giá trị thực)
        self.YAW_LEFT_THRESHOLD = -25    # Xoay trái < -25° (tăng độ khó chống ảnh tĩnh)
        self.YAW_RIGHT_THRESHOLD = 25    # Xoay phải > 25°
        self.PITCH_UP_THRESHOLD = -100   # Ngẩng lên < -100° (phù hợp với giá trị thực)
        self.PITCH_DOWN_THRESHOLD = 100  # Cúi xuống > 100°
        
    def estimate_head_pose(self, frame, face_box=None):
        """
        Ước lượng góc xoay đầu (pitch, yaw, roll)
        
        Args:
            frame: BGR image
            face_box: (x, y, w, h) optional - để crop face trước khi xử lý (tăng tốc)
        
        Returns:
            dict {
                'pitch': float (độ),
                'yaw': float (độ),
                'roll': float (độ),
                'direction': str ('LEFT', 'RIGHT', 'UP', 'DOWN', 'CENTER')
            }
            Hoặc None nếu không detect được
        """
        try:
            # Convert to RGB for MediaPipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Crop nếu có face_box để tăng tốc
            if face_box is not None:
                x, y, w, h = face_box
                # Expand box một chút để đảm bảo có đủ face
                margin = int(w * 0.2)
                x1 = max(0, x - margin)
                y1 = max(0, y - margin)
                x2 = min(frame.shape[1], x + w + margin)
                y2 = min(frame.shape[0], y + h + margin)
                
                cropped = rgb_frame[y1:y2, x1:x2]
                results = self.face_mesh.process(cropped)
                offset_x, offset_y = x1, y1
            else:
                results = self.face_mesh.process(rgb_frame)
                offset_x, offset_y = 0, 0
            
            if not results.multi_face_landmarks:
                return None
            
            face_landmarks = results.multi_face_landmarks[0]
            
            # Lấy image dimensions
            h, w = rgb_frame.shape[:2]
            
            # Extract 2D points tương ứng với 3D model
            # MediaPipe landmarks indices cho key points:
            # 1: Nose tip
            # 152: Chin
            # 33: Left eye left corner
            # 263: Right eye right corner
            # 61: Left mouth corner
            # 291: Right mouth corner
            
            image_points = np.array([
                self._get_landmark_coords(face_landmarks.landmark[1], w, h, offset_x, offset_y),    # Nose
                self._get_landmark_coords(face_landmarks.landmark[152], w, h, offset_x, offset_y),  # Chin
                self._get_landmark_coords(face_landmarks.landmark[33], w, h, offset_x, offset_y),   # Left eye
                self._get_landmark_coords(face_landmarks.landmark[263], w, h, offset_x, offset_y),  # Right eye
                self._get_landmark_coords(face_landmarks.landmark[61], w, h, offset_x, offset_y),   # Left mouth
                self._get_landmark_coords(face_landmarks.landmark[291], w, h, offset_x, offset_y),  # Right mouth
            ], dtype=np.float64)
            
            # Camera matrix (simplified - assumes centered camera)
            focal_length = w
            center = (w / 2, h / 2)
            camera_matrix = np.array([
                [focal_length, 0, center[0]],
                [0, focal_length, center[1]],
                [0, 0, 1]
            ], dtype=np.float64)
            
            # No lens distortion
            dist_coeffs = np.zeros((4, 1))
            
            # Solve PnP
            success, rotation_vec, translation_vec = cv2.solvePnP(
                self.model_points,
                image_points,
                camera_matrix,
                dist_coeffs,
                flags=cv2.SOLVEPNP_ITERATIVE
            )
            
            if not success:
                return None
            
            # Convert rotation vector to rotation matrix
            rotation_mat, _ = cv2.Rodrigues(rotation_vec)
            
            # Calculate Euler angles
            pitch, yaw, roll = self._rotation_matrix_to_euler_angles(rotation_mat)
            
            # Flip yaw nếu camera bị mirror (webcam thường bị)
            if self.flip_yaw:
                yaw = -yaw
            
            # Determine direction
            direction = self._angles_to_direction(pitch, yaw)
            
            return {
                'pitch': pitch,
                'yaw': yaw,
                'roll': roll,
                'direction': direction
            }
            
        except Exception as e:
            print(f"Pose estimation error: {e}")
            return None
    
    def _get_landmark_coords(self, landmark, img_w, img_h, offset_x=0, offset_y=0):
        """Convert normalized landmark to pixel coordinates"""
        x = int(landmark.x * img_w) + offset_x
        y = int(landmark.y * img_h) + offset_y
        return (x, y)
    
    def _rotation_matrix_to_euler_angles(self, R):
        """
        Convert rotation matrix to Euler angles (pitch, yaw, roll)
        Returns angles in degrees
        """
        sy = np.sqrt(R[0, 0] * R[0, 0] + R[1, 0] * R[1, 0])
        
        singular = sy < 1e-6
        
        if not singular:
            x = np.arctan2(R[2, 1], R[2, 2])
            y = np.arctan2(-R[2, 0], sy)
            z = np.arctan2(R[1, 0], R[0, 0])
        else:
            x = np.arctan2(-R[1, 2], R[1, 1])
            y = np.arctan2(-R[2, 0], sy)
            z = 0
        
        # Convert to degrees
        pitch = np.degrees(x)
        yaw = np.degrees(y)
        roll = np.degrees(z)
        
        return pitch, yaw, roll
    
    def _angles_to_direction(self, pitch, yaw):
        """
        Map pitch/yaw angles to direction
        
        Logic:
        1. Normalize Pitch to 0-360 (remove 180/-180 discontinuity)
        2. Priority: LEFT/RIGHT (Yaw) > UP/DOWN (Pitch)
        """
        # 1. Normalize Pitch
        # Input range: -180 to 180
        # Typical "Forward": ~170 or -170
        # Typical "Down": ~130
        # Typical "Up": ~-150 (> 210 when normalized)
        norm_pitch = pitch if pitch >= 0 else pitch + 360
        
        # 2. Check Horizontal (Yaw) FIRST
        # Priority to Yaw avoids "Looking Up/Down" overriding "Turning"
        if yaw < self.YAW_LEFT_THRESHOLD:
            return 'LEFT'
        elif yaw > self.YAW_RIGHT_THRESHOLD:
            return 'RIGHT'
        
        # 3. Check Vertical (Pitch)
        # DISABLE UP/DOWN detection as requested
        # Only focus on LEFT/RIGHT
        
        # if norm_pitch < 145:
        #     return 'UP'
        # elif 160 < norm_pitch < 205:
        #     return 'DOWN'
            
        return 'CENTER'
            
        return 'CENTER'
    
    def get_direction_emoji(self, direction):
        """Get emoji arrow for direction"""
        emoji_map = {
            'LEFT': '⬅️',
            'RIGHT': '➡️',
            'UP': '⬆️',
            'DOWN': '⬇️',
            'CENTER': '🎯'
        }
        return emoji_map.get(direction, '❓')
    
    def get_direction_vietnamese(self, direction):
        """Get Vietnamese text for direction"""
        vn_map = {
            'LEFT': 'TRÁI',
            'RIGHT': 'PHẢI',
            'UP': 'LÊN',
            'DOWN': 'XUỐNG',
            'CENTER': 'GIỮA'
        }
        return vn_map.get(direction, direction)
    
    def cleanup(self):
        """Release resources"""
        if hasattr(self, 'face_mesh') and self.face_mesh:
            self.face_mesh.close()
