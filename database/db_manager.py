"""
Quản lý cơ sở dữ liệu SQLite
"""
import sqlite3
import os
from datetime import datetime
import pickle
import numpy as np
from config import DATABASE_PATH


class DatabaseManager:
    """Lớp quản lý cơ sở dữ liệu"""
    
    def __init__(self):
        self.db_path = DATABASE_PATH
        self.init_database()
    
    def get_connection(self):
        """Tạo kết nối đến database"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Khởi tạo cơ sở dữ liệu và các bảng"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Bảng người dùng
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                department TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Bảng lưu encoding khuôn mặt
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS face_encodings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                encoding BLOB NOT NULL,
                image_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Bảng lịch sử nhận diện
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recognition_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                user_name TEXT,
                confidence REAL,
                recognized_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'success'
            )
        ''')
        
        conn.commit()
        conn.close()
    
    # ==================== QUẢN LÝ NGƯỜI DÙNG ====================
    
    def add_user(self, user_id: str, name: str, email: str = "", 
                 phone: str = "", department: str = "") -> bool:
        """Thêm người dùng mới"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO users (user_id, name, email, phone, department)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, name, email, phone, department))
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def get_user(self, user_id: str) -> dict:
        """Lấy thông tin người dùng theo ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    def get_all_users(self) -> list:
        """Lấy danh sách tất cả người dùng"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def update_user(self, user_id: str, name: str = None, email: str = None,
                    phone: str = None, department: str = None) -> bool:
        """Cập nhật thông tin người dùng"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            updates = []
            values = []
            
            if name is not None:
                updates.append("name = ?")
                values.append(name)
            if email is not None:
                updates.append("email = ?")
                values.append(email)
            if phone is not None:
                updates.append("phone = ?")
                values.append(phone)
            if department is not None:
                updates.append("department = ?")
                values.append(department)
            
            if updates:
                updates.append("updated_at = ?")
                values.append(datetime.now())
                values.append(user_id)
                
                query = f"UPDATE users SET {', '.join(updates)} WHERE user_id = ?"
                cursor.execute(query, values)
                conn.commit()
            
            conn.close()
            return True
        except Exception as e:
            print(f"Lỗi cập nhật: {e}")
            return False
    
    def delete_user(self, user_id: str) -> bool:
        """Xóa người dùng"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Xóa face encodings
            cursor.execute('DELETE FROM face_encodings WHERE user_id = ?', (user_id,))
            # Xóa user
            cursor.execute('DELETE FROM users WHERE user_id = ?', (user_id,))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Lỗi xóa: {e}")
            return False
    
    def search_users(self, keyword: str) -> list:
        """Tìm kiếm người dùng"""
        conn = self.get_connection()
        cursor = conn.cursor()
        keyword = f"%{keyword}%"
        cursor.execute('''
            SELECT * FROM users 
            WHERE user_id LIKE ? OR name LIKE ? OR email LIKE ? OR department LIKE ?
            ORDER BY name
        ''', (keyword, keyword, keyword, keyword))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    # ==================== QUẢN LÝ FACE ENCODING ====================
    
    def add_face_encoding(self, user_id: str, encoding: np.ndarray, 
                          image_path: str = "") -> bool:
        """Lưu encoding khuôn mặt"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Chuyển numpy array thành bytes
            encoding_bytes = pickle.dumps(encoding)
            
            cursor.execute('''
                INSERT INTO face_encodings (user_id, encoding, image_path)
                VALUES (?, ?, ?)
            ''', (user_id, encoding_bytes, image_path))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Lỗi lưu encoding: {e}")
            return False
    
    def get_all_face_encodings(self) -> list:
        """Lấy tất cả face encodings"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT fe.*, u.name 
            FROM face_encodings fe
            JOIN users u ON fe.user_id = u.user_id
        ''')
        rows = cursor.fetchall()
        conn.close()
        
        result = []
        for row in rows:
            data = dict(row)
            data['encoding'] = pickle.loads(data['encoding'])
            result.append(data)
        
        return result
    
    def get_user_encodings(self, user_id: str) -> list:
        """Lấy encodings của một người dùng"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM face_encodings WHERE user_id = ?
        ''', (user_id,))
        rows = cursor.fetchall()
        conn.close()
        
        result = []
        for row in rows:
            data = dict(row)
            data['encoding'] = pickle.loads(data['encoding'])
            result.append(data)
        
        return result
    
    def delete_face_encodings(self, user_id: str) -> bool:
        """Xóa tất cả encodings của người dùng"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DELETE FROM face_encodings WHERE user_id = ?', (user_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Lỗi xóa encoding: {e}")
            return False
    
    # ==================== LỊCH SỬ NHẬN DIỆN ====================
    
    def add_recognition_history(self, user_id: str, user_name: str, 
                                confidence: float, status: str = "success") -> bool:
        """Thêm lịch sử nhận diện"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO recognition_history (user_id, user_name, confidence, status, recognized_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, user_name, confidence, status, datetime.now()))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Lỗi lưu lịch sử: {e}")
            return False
    
    def get_recognition_history(self, limit: int = 100) -> list:
        """Lấy lịch sử nhận diện"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM recognition_history 
            ORDER BY recognized_at DESC 
            LIMIT ?
        ''', (limit,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_statistics(self) -> dict:
        """Lấy thống kê"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Tổng số người dùng đang hoạt động
        cursor.execute('SELECT COUNT(*) as count FROM users')
        total_users = cursor.fetchone()['count']
        
        # Số người đã điểm danh hôm nay (chỉ đếm user còn tồn tại)
        cursor.execute('''
            SELECT COUNT(DISTINCT rh.user_id) as count 
            FROM recognition_history rh
            INNER JOIN users u ON rh.user_id = u.user_id
            WHERE DATE(rh.recognized_at) = DATE('now', 'localtime') 
            AND rh.status = 'success'
        ''')
        today_unique_users = cursor.fetchone()['count']
        
        # Số người chưa điểm danh
        absent_count = total_users - today_unique_users
        
        # Tính tỷ lệ điểm danh
        attendance_rate = 0
        if total_users > 0:
            attendance_rate = round((today_unique_users / total_users) * 100)
        
        # Thời gian check-in đầu tiên hôm nay
        cursor.execute('''
            SELECT MIN(recognized_at) as first_time 
            FROM recognition_history 
            WHERE DATE(recognized_at) = DATE('now', 'localtime') 
            AND status = 'success'
        ''')
        result = cursor.fetchone()
        first_checkin = result['first_time'] if result and result['first_time'] else None
        
        conn.close()
        
        return {
            'total_users': total_users,
            'today_unique_users': today_unique_users,
            'absent_count': absent_count,
            'attendance_rate': attendance_rate,
            'first_checkin': first_checkin
        }
