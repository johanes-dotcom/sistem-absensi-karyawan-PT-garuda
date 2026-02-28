# Admin password for editing user data
ADMIN_PASSWORD = "admin123"

# Arduino/Fingerprint Sensor Configuration
ARDUINO_PORT = 'COM3'  # Change to your Arduino port
ARDUINO_BAUDRATE = 57600

# Face Recognition Configuration
TOLERANCE = 0.6  # Lower = more strict
MODEL = 'hog'  # 'hog' or 'cnn' (cnn is more accurate but slower)

# Camera Configuration
CAMERA_INDEX = 0  # Try 0 first, if not working try 1

# Application Settings
APP_TITLE = "Sistem Absensi Biometrik"
APP_WIDTH = 1400
APP_HEIGHT = 800

# Database (SQLite - no configuration needed)
DB_PATH = "absensi.db"
