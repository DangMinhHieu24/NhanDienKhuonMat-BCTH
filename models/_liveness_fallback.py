    def _check_liveness_old_method(self, user_id, face_region, gray_face, face_location):
        """
        Fallback method nếu không có PoseEstimator
        Dùng phương pháp cũ: movement + size/aspect variance
        """
        import time
        
        x, y, w, h = face_location
        center_x = x + w // 2
        center_y = y + h // 2
        current_pos = (center_x, center_y)
        current_size = w * h
        current_aspect = w / max(h, 1)
        current_time = time.time()
        
        # Track positions, sizes, aspect ratios
        self.movement_tracking['positions'].append(current_pos)
        self.movement_tracking['sizes'].append(current_size)
        self.movement_tracking['aspect_ratios'].append(current_aspect)
        
        max_frames = self.movement_tracking['max_frames']
        if len(self.movement_tracking['positions']) > max_frames:
            self.movement_tracking['positions'].pop(0)
            self.movement_tracking['sizes'].pop(0)
            self.movement_tracking['aspect_ratios'].pop(0)
        
        # Tính max movement
        positions = self.movement_tracking['positions']
        max_movement = 0
        if len(positions) > 1:
            xs = [p[0] for p in positions]
            ys = [p[1] for p in positions]
            max_movement = ((max(xs)-min(xs))**2 + (max(ys)-min(ys))**2)**0.5
        
        # Tính variance
        sizes = self.movement_tracking['sizes']
        aspect_ratios = self.movement_tracking['aspect_ratios']
        
        size_variance = 0
        aspect_variance = 0
        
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
