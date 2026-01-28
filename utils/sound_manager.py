"""
Module quản lý âm thanh thông báo
Sử dụng winsound (Windows) hoặc pygame (cross-platform)
"""
import os
import sys
import threading
from config import DATA_DIR

# Thư mục chứa file âm thanh
SOUNDS_DIR = os.path.join(DATA_DIR, "sounds")
os.makedirs(SOUNDS_DIR, exist_ok=True)


class SoundManager:
    """Quản lý phát âm thanh thông báo"""
    
    def __init__(self):
        self.enabled = True
        self.volume = 1.0
        
        # Kiểm tra platform
        self.use_winsound = sys.platform == 'win32'
        
        if self.use_winsound:
            import winsound
            self.winsound = winsound
        else:
            try:
                import pygame
                pygame.mixer.init()
                self.pygame = pygame
            except ImportError:
                print("⚠ Không thể khởi tạo pygame. Âm thanh sẽ bị tắt.")
                self.enabled = False
        
        # Khởi tạo gTTS (Google TTS - Giọng Việt tự nhiên)
        self.gtts_enabled = False
        try:
            import gtts
            # Test pygame mixer (dùng để phát audio từ gTTS)
            if not self.use_winsound and hasattr(self, 'pygame'):
                self.gtts_enabled = True
                print("✓ Đã khởi tạo Google TTS (gTTS) - Giọng Việt tự nhiên")
            elif self.use_winsound:
                # Trên Windows, sử dụng pygame riêng cho gTTS
                try:
                    import pygame
                    # Init mixer nếu chưa có
                    if not pygame.mixer.get_init():
                        pygame.mixer.init()
                    self.pygame_tts = pygame
                    self.gtts_enabled = True
                    print("✓ Đã khởi tạo Google TTS (gTTS) - Giọng Việt tự nhiên")
                except Exception as e:
                    print(f"⚠ Không thể init pygame cho gTTS: {e}")
        except Exception as e:
            print(f"⚠ Không thể khởi tạo gTTS: {e}")
        
        # Khởi tạo pyttsx3 (Offline TTS - fallback)
        self.tts_engine = None
        self.tts_enabled = False
        try:
            import pyttsx3
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty('rate', 150)
            self.tts_engine.setProperty('volume', 0.9)
            self.tts_enabled = True
            if not self.gtts_enabled:
                print("✓ Đã khởi tạo pyttsx3 TTS (Offline)")
            else:
                print("  → pyttsx3 sẵn sàng làm fallback (offline)")
        except Exception as e:
            if not self.gtts_enabled:
                print(f"⚠ Không thể khởi tạo TTS: {e}")
                print("   → Cài đặt: pip install pyttsx3 hoặc pip install gTTS pygame")
        
        # Định nghĩa các âm thanh
        self.sounds = {
            'success': self._get_sound_file('success'),
            'error': self._get_sound_file('error'),
            'warning': self._get_sound_file('warning'),
            'recognized': self._get_sound_file('recognized'),
            'unknown': self._get_sound_file('unknown'),
            'registered': self._get_sound_file('registered'),
            'camera_on': self._get_sound_file('camera_on'),
            'camera_off': self._get_sound_file('camera_off'),
        }
    
    def _get_sound_file(self, name):
        """Lấy đường dẫn file âm thanh"""
        extensions = ['.wav', '.mp3']
        for ext in extensions:
            path = os.path.join(SOUNDS_DIR, f"{name}{ext}")
            if os.path.exists(path):
                return path
        return None
    
    def play(self, sound_name: str, block: bool = False):
        """
        Phát âm thanh theo tên
        
        Args:
            sound_name: Tên âm thanh (success, error, recognized, ...)
            block: Chờ âm thanh phát xong hay không
        """
        if not self.enabled:
            return
        
        if block:
            self._play_sound(sound_name)
        else:
            # Phát trong thread riêng để không block UI
            thread = threading.Thread(target=self._play_sound, args=(sound_name,), daemon=True)
            thread.start()
    
    def _play_sound(self, sound_name: str):
        """Thực hiện phát âm thanh"""
        try:
            sound_file = self.sounds.get(sound_name)
            
            if self.use_winsound:
                if sound_file and os.path.exists(sound_file):
                    # Phát file WAV
                    self.winsound.PlaySound(sound_file, self.winsound.SND_FILENAME)
                else:
                    # Phát beep mặc định
                    self._play_beep(sound_name)
            else:
                if sound_file and os.path.exists(sound_file):
                    self.pygame.mixer.music.load(sound_file)
                    self.pygame.mixer.music.set_volume(self.volume)
                    self.pygame.mixer.music.play()
        except Exception as e:
            print(f"⚠ Lỗi phát âm thanh: {e}")
    
    def _play_beep(self, sound_name: str):
        """Phát beep với tần số và thời lượng khác nhau cho từng loại"""
        if not self.use_winsound:
            return
        
        # Định nghĩa beep cho từng loại âm thanh
        beep_configs = {
            'success': [(800, 150), (1000, 150)],  # Hai tiếng beep cao dần
            'error': [(400, 300)],  # Một tiếng beep trầm dài
            'warning': [(600, 100), (600, 100)],  # Hai tiếng beep ngắn
            'recognized': [(1000, 100), (1200, 100), (1400, 100)],  # Ba tiếng beep tăng dần
            'unknown': [(400, 200), (300, 200)],  # Hai tiếng beep giảm dần
            'registered': [(800, 100), (1000, 100), (1200, 100), (1400, 100)],  # Bốn tiếng vui
            'camera_on': [(1000, 100)],  # Một tiếng cao
            'camera_off': [(500, 100)],  # Một tiếng trầm
        }
        
        config = beep_configs.get(sound_name, [(800, 100)])
        
        for freq, duration in config:
            try:
                self.winsound.Beep(freq, duration)
            except Exception:
                pass
    
    def play_success(self):
        """Phát âm thanh thành công"""
        self.play('success')
    
    def play_error(self):
        """Phát âm thanh lỗi"""
        self.play('error')
    
    def play_warning(self):
        """Phát âm thanh cảnh báo"""
        self.play('warning')
    
    def speak(self, text: str, block: bool = False):
        """
        Đọc văn bản bằng TTS (ưu tiên gTTS cho giọng Việt tự nhiên)
        
        Args:
            text: Văn bản cần đọc
            block: Chờ đọc xong hay không
        """
        def _speak():
            # Ưu tiên gTTS (giọng Việt tự nhiên) nếu có
            if self.gtts_enabled:
                try:
                    from gtts import gTTS
                    import tempfile
                    import os
                    import time
                    
                    # Tạo file âm thanh tạm
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as fp:
                        temp_file = fp.name
                    
                    # Sinh giọng nói (tiếng Việt)
                    tts = gTTS(text=text, lang='vi', slow=False)
                    tts.save(temp_file)
                    
                    # Phát âm thanh
                    if hasattr(self, 'pygame_tts'):
                        # Windows: dùng pygame riêng
                        self.pygame_tts.mixer.music.load(temp_file)
                        self.pygame_tts.mixer.music.play()
                        while self.pygame_tts.mixer.music.get_busy():
                            time.sleep(0.1)
                    elif hasattr(self, 'pygame'):
                        # Linux/Mac: dùng pygame chung
                        self.pygame.mixer.music.load(temp_file)
                        self.pygame.mixer.music.play()
                        while self.pygame.mixer.music.get_busy():
                            time.sleep(0.1)
                    
                    # Cleanup
                    try:
                        os.remove(temp_file)
                    except:
                        pass
                    
                    return  # Thành công, không cần fallback
                    
                except Exception as e:
                    print(f"⚠ gTTS failed: {e}, fallback to pyttsx3...")
            
            # Fallback: pyttsx3 (offline)
            if self.tts_enabled:
                try:
                    import pyttsx3
                    engine = pyttsx3.init()
                    engine.setProperty('rate', 150)
                    engine.setProperty('volume', 0.9)
                    engine.say(text)
                    engine.runAndWait()
                    engine.stop()
                    del engine
                except Exception as e:
                    print(f"⚠ Lỗi TTS: {e}")
        
        if block:
            _speak()
        else:
            # Chạy trong thread riêng để không block UI
            thread = threading.Thread(target=_speak, daemon=True)
            thread.start()
    
    def play_recognized(self, name: str = None):
        """
        Phát âm thanh khi nhận diện thành công
        
        Args:
            name: Tên người được nhận diện (sẽ đọc lên bằng TTS)
        """
        # Phát âm thanh beep
        self.play('recognized')
        
        # Đọc tên nếu có
        if name:
            # Tạo câu thông báo
            message = f"Xin chào {name}"
            self.speak(message)
    
    def play_unknown(self):
        """Phát âm thanh khi không nhận diện được"""
        self.play('unknown')
    
    def play_registered(self):
        """Phát âm thanh khi đăng ký thành công"""
        self.play('registered')
    
    def play_camera_on(self):
        """Phát âm thanh bật camera"""
        self.play('camera_on')
    
    def play_camera_off(self):
        """Phát âm thanh tắt camera"""
        self.play('camera_off')
    
    def set_enabled(self, enabled: bool):
        """Bật/tắt âm thanh"""
        self.enabled = enabled
    
    def set_volume(self, volume: float):
        """Điều chỉnh âm lượng (0.0 - 1.0)"""
        self.volume = max(0.0, min(1.0, volume))
    
    def is_enabled(self) -> bool:
        """Kiểm tra âm thanh có bật không"""
        return self.enabled


# Singleton instance
_sound_manager = None

def get_sound_manager() -> SoundManager:
    """Lấy instance SoundManager (singleton)"""
    global _sound_manager
    if _sound_manager is None:
        _sound_manager = SoundManager()
    return _sound_manager


# Các hàm tiện ích
def play_success():
    get_sound_manager().play_success()

def play_error():
    get_sound_manager().play_error()

def play_warning():
    get_sound_manager().play_warning()

def play_recognized(name=None):
    get_sound_manager().play_recognized(name)

def play_unknown():
    get_sound_manager().play_unknown()

def play_registered():
    get_sound_manager().play_registered()
