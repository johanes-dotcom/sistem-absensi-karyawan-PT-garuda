"""
Face Recognition Module
Handles face detection and recognition using OpenCV (Haar Cascade for detection)
"""

import cv2
import numpy as np
import threading
import time
from queue import Queue


class FaceRecognition:
    """Face recognition handler using OpenCV Haar Cascade"""
    
    def __init__(self, tolerance=0.6, model='hog'):
        self.tolerance = tolerance
        self.model = model
        self.known_encodings = []
        self.known_user_ids = []
        
        # Load Haar Cascade for face detection
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        
        # For face recognition, we'll use simple template matching
        self.known_faces = {}  # user_id -> face image
        
    def load_encodings(self, users_data):
        """Load face encodings from user data"""
        self.known_encodings = []
        self.known_user_ids = []
        
        for user in users_data:
            if user.get('face_encoding') is not None:
                self.known_encodings.append(user['face_encoding'])
                self.known_user_ids.append(user['id'])
        
        print(f"✓ Loaded {len(self.known_encodings)} face templates")
        return len(self.known_encodings) > 0
    
    def add_encoding(self, user_id, encoding):
        """Add a new face encoding"""
        self.known_encodings.append(encoding)
        self.known_user_ids.append(user_id)
    
    def detect_face(self, frame):
        """Detect face in a frame using Haar Cascade"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.equalizeHist(gray)
            
            # More sensitive detection
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=2,
                minSize=(50, 50),
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            
            if len(faces) == 0:
                faces = self.face_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.05,
                    minNeighbors=1,
                    minSize=(30, 30),
                    flags=cv2.CASCADE_SCALE_IMAGE
                )
            
            if len(faces) == 0:
                return False, None, None
            
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            location = (y, x + w, y + h, x)
            face_roi = gray[y:y+h, x:x+w]
            face_roi = cv2.resize(face_roi, (200, 200))
            
            return True, face_roi, location
            
        except Exception as e:
            print(f"✗ Error detecting face: {e}")
            return False, None, None
    
    def recognize_face(self, encoding):
        """Recognize face from encoding using template matching"""
        if not self.known_encodings:
            return False, None, None
        
        try:
            encoding_hist = cv2.calcHist([encoding], [0], None, [256], [0, 256])
            encoding_hist = cv2.normalize(encoding_hist, encoding_hist).flatten()
            
            best_match_idx = -1
            best_score = float('inf')
            
            for idx, known_encoding in enumerate(self.known_encodings):
                if known_encoding is None:
                    continue
                    
                known_hist = cv2.calcHist([known_encoding], [0], None, [256], [0, 256])
                known_hist = cv2.normalize(known_hist, known_hist).flatten()
                
                score = cv2.compareHist(encoding_hist, known_hist, cv2.HISTCMP_BHATTACHARYYA)
                
                if score < best_score:
                    best_score = score
                    best_match_idx = idx
            
            if best_score < 0.5:
                user_id = self.known_user_ids[best_match_idx]
                return True, user_id, best_match_idx
            
            return False, None, None
            
        except Exception as e:
            print(f"✗ Error recognizing face: {e}")
            return False, None, None
    
    def capture_face(self, camera_index=0, timeout=30):
        """Capture face from camera"""
        print("📷 Opening camera for face capture...")
        
        cap = None
        for try_index in [camera_index, 0, 1, 2, 3]:
            cap = cv2.VideoCapture(try_index)
            if cap.isOpened():
                print(f"✓ Camera opened on index {try_index}")
                camera_index = try_index
                break
        
        if not cap or not cap.isOpened():
            print("✗ Error: Cannot access camera")
            return False, None
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        print("📷 Look at the camera and stay still...")
        print("   (Press 'q' to quit early)")
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            ret, frame = cap.read()
            
            if not ret:
                continue
            
            cv2.imshow('Face Capture - Press Q to capture', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            
            success, encoding, location = self.detect_face(frame)
            
            if success:
                top, right, bottom, left = location
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                cv2.imshow('Face Captured!', frame)
                cv2.waitKey(1000)
                
                cap.release()
                cv2.destroyAllWindows()
                print("✓ Face captured successfully!")
                return True, encoding
        
        cap.release()
        cv2.destroyAllWindows()
        print("✗ Timeout: No face detected")
        return False, None
    
    def verify_face(self, encoding, user_id):
        """Verify if encoding matches specific user"""
        if user_id not in self.known_user_ids:
            return False
        
        try:
            index = self.known_user_ids.index(user_id)
            known_encoding = self.known_encodings[index]
            
            if known_encoding is None:
                return False
            
            encoding_hist = cv2.calcHist([encoding], [0], None, [256], [0, 256])
            encoding_hist = cv2.normalize(encoding_hist, encoding_hist).flatten()
            
            known_hist = cv2.calcHist([known_encoding], [0], None, [256], [0, 256])
            known_hist = cv2.normalize(known_hist, known_hist).flatten()
            
            score = cv2.compareHist(encoding_hist, known_hist, cv2.HISTCMP_BHATTACHARYYA)
            
            return score < 0.5
            
        except Exception as e:
            print(f"✗ Error verifying face: {e}")
            return False


class CameraHandler:
    """Real-time camera handler for attendance - OPTIMIZED"""
    
    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self.capture = None
        self.is_running = False
        self.current_frame = None
        self.thread = None
        self.lock = threading.Lock()
        
    def start(self):
        """Start camera capture in background"""
        if self.is_running:
            return True
        
        self.capture = None
        for try_index in [self.camera_index, 0, 1, 2]:
            try:
                cap = cv2.VideoCapture(try_index, cv2.CAP_DSHOW)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        self.capture = cap
                        self.camera_index = try_index
                        print(f"✓ Camera opened on index {try_index}")
                        break
                    else:
                        cap.release()
            except Exception as e:
                print(f"Failed to try camera {try_index}: {e}")
                continue
        
        if not self.capture or not self.capture.isOpened():
            print("✗ Error: Cannot access camera on any index")
            return False
        
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.capture.set(cv2.CAP_PROP_FPS, 30)
        
        ret, frame = self.capture.read()
        if not ret or frame is None:
            print("✗ Error: Cannot read from camera")
            self.capture.release()
            self.capture = None
            return False
        
        self.is_running = True
        self.thread = threading.Thread(target=self._capture_loop)
        self.thread.daemon = True
        self.thread.start()
        
        print("✓ Camera started successfully")
        return True
    
    def stop(self):
        """Stop camera capture"""
        self.is_running = False
        
        if self.thread:
            self.thread.join(timeout=2)
        
        if self.capture:
            try:
                self.capture.release()
            except:
                pass
            self.capture = None
        
        self.current_frame = None
        print("✓ Camera stopped")
    
    def _capture_loop(self):
        """Background capture loop - optimized for low latency"""
        while self.is_running:
            try:
                if self.capture and self.capture.isOpened():
                    ret, frame = self.capture.read()
                    if ret and frame is not None:
                        with self.lock:
                            self.current_frame = frame.copy()
                time.sleep(0.01)
            except Exception as e:
                print(f"Capture error: {e}")
                time.sleep(0.1)
    
    def get_frame(self):
        """Get current frame - thread safe"""
        with self.lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
            return None
    
    def draw_face_box(self, frame, location, label="", color=(0, 255, 0)):
        """Draw face bounding box and label"""
        if location is None or frame is None:
            return frame
        
        try:
            top, right, bottom, left = location
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            
            if label:
                cv2.rectangle(frame, (left, bottom - 25), (right, bottom), color, cv2.FILLED)
                cv2.putText(frame, label, (left + 5, bottom - 7), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
            
            return frame
        except:
            return frame


def create_face_recognition(tolerance=0.6, model='hog'):
    """Factory function to create face recognition handler"""
    return FaceRecognition(tolerance=tolerance, model=model)


def get_available_cameras(max_check=5):
    """Check for available cameras"""
    available = []
    
    for i in range(max_check):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            available.append(i)
            cap.release()
    
    return available
