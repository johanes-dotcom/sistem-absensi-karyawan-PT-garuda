"""
Fingerprint Sensor Module
Interfaces with R307/AS608 fingerprint sensor via Arduino/ESP32
Also supports manual ID entry for devices with built-in fingerprint (like Windows Hello)
"""

import serial
import time
import struct
import threading
from queue import Queue


class FingerprintSensor:
    """Fingerprint sensor handler using serial communication"""
    
    # Command packets
    CMD_GET_IMAGE = 0x01
    CMD_IMAGE_2Tz = 0x02
    CMD_MATCH = 0x03
    CMD_SEARCH = 0x04
    CMD_REG_MODEL = 0x05
    CMD_STORE = 0x06
    CMD_LOAD = 0x07
    CMD_DELETE = 0x08
    CMD_EMPTY = 0x09
    CMD_VERIFY = 0x01
    CMD_IDENTIFY = 0x02
    
    # Response packets
    RESP_OK = 0x00
    RESP_RECV_ERROR = 0x01
    RESP_NO_FINGER = 0x02
    RESP_ENROLL_FAIL = 0x03
    RESP_BAD_IMAGE = 0x06
    RESP_FEW_FEATURES = 0x07
    RESP_NO_MATCH = 0x08
    RESP_NOT_FOUND = 0x09
    RESP_ENROLL_MISMATCH = 0x0A
    RESP_BAD_LOCATION = 0x0B
    RESP_DELETE_FAIL = 0x10
    RESP_CLEAR_FAIL = 0x11
    
    def __init__(self, port='COM3', baudrate=57600):
        self.port = port
        self.baudrate = baudrate
        self.serial_port = None
        self.connected = False
        self.data_queue = Queue()
        
    def connect(self):
        """Connect to fingerprint sensor via serial"""
        try:
            self.serial_port = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=1,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE
            )
            time.sleep(1)  # Wait for sensor initialization
            self.connected = True
            print(f"✓ Connected to fingerprint sensor on {self.port}")
            return True
        except Exception as e:
            print(f"✗ Error connecting to fingerprint sensor: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Disconnect from sensor"""
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            self.connected = False
            print("✓ Disconnected from fingerprint sensor")
    
    def send_command(self, packet):
        """Send command packet to sensor"""
        if not self.connected:
            return None
        
        try:
            # Calculate checksum
            checksum = sum(packet[1:-2]) & 0xFFFF
            
            # Build complete packet
            full_packet = bytearray([0xEF, 0x01])  # Start code
            full_packet.extend(packet)
            full_packet.extend(struct.pack('>H', checksum))  # Checksum
            full_packet.append(0x00)  # End code
            
            self.serial_port.write(full_packet)
            return True
        except Exception as e:
            print(f"✗ Error sending command: {e}")
            return False
    
    def read_response(self, expected_length=12):
        """Read response from sensor"""
        if not self.connected:
            return None
        
        try:
            time.sleep(0.1)  # Give sensor time to respond
            
            if self.serial_port.in_waiting >= expected_length:
                response = self.serial_port.read(expected_length)
                return response
            return None
        except Exception as e:
            print(f"✗ Error reading response: {e}")
            return None
    
    def get_image(self):
        """Capture fingerprint image"""
        packet = [0xFF, 0x01, 0x00, self.CMD_GET_IMAGE, 0x00, 0x00]
        if self.send_command(packet):
            response = self.read_response()
            if response and len(response) >= 9:
                return response[8] == self.RESP_OK
        return False
    
    def image_2_tz(self, slot=1):
        """Convert image to template"""
        if slot not in [1, 2]:
            return False
            
        packet = [0xFF, 0x01, 0x00, self.CMD_IMAGE_2Tz, slot, 0x00]
        if self.send_command(packet):
            response = self.read_response()
            if response and len(response) >= 9:
                return response[8] == self.RESP_OK
        return False
    
    def create_model(self):
        """Create template from two images"""
        packet = [0xFF, 0x01, 0x00, self.CMD_REG_MODEL, 0x00, 0x00]
        if self.send_command(packet):
            response = self.read_response()
            if response and len(response) >= 9:
                return response[8] == self.RESP_OK
        return False
    
    def store_model(self, slot=1, page_id=1):
        """Store template in sensor memory"""
        packet = [0xFF, 0x01, 0x00, self.CMD_STORE, slot, page_id]
        if self.send_command(packet):
            response = self.read_response()
            if response and len(response) >= 9:
                return response[8] == self.RESP_OK
        return False
    
    def search_fingerprint(self):
        """Search for fingerprint in sensor memory"""
        if not self.get_image():
            return False, None, None
        
        if not self.image_2_tz(1):
            return False, None, None
        
        packet = [0xFF, 0x01, 0x00, self.CMD_SEARCH, 0x01, 0x00, 0x00, 0x00, 0xA3, 0x00, 0x00]
        if self.send_command(packet):
            response = self.read_response(16)
            if response and len(response) >= 12:
                if response[8] == self.RESP_OK:
                    page_id = struct.unpack('>H', response[9:11])[0]
                    score = struct.unpack('>H', response[11:13])[0]
                    return True, page_id, score
        
        return False, None, None
    
    def enroll_fingerprint(self, page_id):
        """Complete enrollment process"""
        print("📱 Place finger on sensor for first scan...")
        
        while not self.get_image():
            time.sleep(0.1)
        
        print("✓ Finger detected! Remove finger...")
        time.sleep(0.5)
        
        if not self.image_2_tz(1):
            print("✗ Failed to process first image")
            return False
        
        print("📱 Place finger on sensor for second scan...")
        
        while not self.get_image():
            time.sleep(0.1)
        
        print("✓ Finger detected! Processing...")
        
        if not self.image_2_tz(2):
            print("✗ Failed to process second image")
            return False
        
        if not self.create_model():
            print("✗ Failed to create fingerprint template")
            return False
        
        if not self.store_model(1, page_id):
            print("✗ Failed to store fingerprint template")
            return False
        
        print(f"✓ Fingerprint enrolled successfully! (ID: {page_id})")
        return True
    
    def capture_fingerprint(self, timeout=30):
        """Wait for fingerprint capture and return page_id"""
        print("📱 Waiting for fingerprint scan...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            found, page_id, score = self.search_fingerprint()
            if found:
                print(f"✓ Fingerprint found! ID: {page_id}, Score: {score}")
                return True, page_id
            time.sleep(0.2)
        
        print("✗ Timeout waiting for fingerprint")
        return False, None


class ManualFingerprintID:
    """Manual fingerprint ID entry for devices with built-in fingerprint reader (Windows Hello, etc)"""
    
    def __init__(self):
        self.connected = True
        self.enrolled_ids = set()
        
    def connect(self):
        """Connect to manual ID system"""
        self.connected = True
        print("✓ Manual fingerprint ID system ready")
        return True
    
    def disconnect(self):
        """Disconnect"""
        self.connected = False
        print("✓ Disconnected from manual fingerprint ID")
    
    def enroll_fingerprint(self, page_id):
        """Simulate enrollment - just register the ID"""
        print(f"✓ Fingerprint ID {page_id} registered (manual entry)")
        self.enrolled_ids.add(str(page_id))
        return True
    
    def capture_fingerprint(self, timeout=30):
        """
        For manual entry, this returns the ID entered by user
        The actual capture is done via UI input
        """
        # This method should be overridden by UI with actual input
        return False, None
    
    def verify_fingerprint(self, page_id):
        """Verify fingerprint ID"""
        return str(page_id) in self.enrolled_ids
    
    def add_enrolled_id(self, finger_id):
        """Add an enrolled ID"""
        self.enrolled_ids.add(str(finger_id))
    
    def is_connected(self):
        """Check if connected"""
        return self.connected


# Mock fingerprint sensor for testing without hardware
class MockFingerprintSensor:
    """Mock fingerprint sensor for testing"""
    
    def __init__(self, port='COM3', baudrate=57600):
        self.port = port
        self.baudrate = baudrate
        self.connected = False
        self.enrolled_ids = set()
        self.current_id = 1
        
    def connect(self):
        self.connected = True
        print(f"✓ Connected to MOCK fingerprint sensor")
        return True
    
    def disconnect(self):
        self.connected = False
        print("✓ Disconnected from MOCK fingerprint sensor")
    
    def enroll_fingerprint(self, page_id):
        """Simulate enrollment"""
        print(f"📱 [MOCK] Place finger on sensor...")
        time.sleep(1)
        print(f"✓ [MOCK] Fingerprint enrolled! ID: {page_id}")
        self.enrolled_ids.add(str(page_id))
        return True
    
    def capture_fingerprint(self, timeout=30):
        """Simulate capture"""
        print("📱 [MOCK] Waiting for fingerprint...")
        time.sleep(1)
        
        if self.enrolled_ids:
            found_id = list(self.enrolled_ids)[0]
            print(f"✓ [MOCK] Fingerprint found! ID: {found_id}")
            return True, found_id
        
        print("✗ [MOCK] No fingerprint found - using mock data")
        # Return a mock ID for testing
        return True, "1234"
    
    def verify_fingerprint(self, page_id):
        """Simulate verification"""
        return str(page_id) in self.enrolled_ids
    
    def search_fingerprint(self):
        """Simulate search"""
        if self.enrolled_ids:
            found_id = list(self.enrolled_ids)[0]
            return True, found_id, 100
        return False, None, None
    
    def delete_fingerprint(self, page_id):
        if str(page_id) in self.enrolled_ids:
            self.enrolled_ids.remove(str(page_id))
            return True
        return False


def create_fingerprint_sensor(use_mock=True, use_manual=False):
    """Factory function to create fingerprint sensor"""
    if use_manual:
        return ManualFingerprintID()
    elif use_mock:
        return MockFingerprintSensor()
    else:
        return FingerprintSensor()
