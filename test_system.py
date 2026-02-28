"""Test script to verify the biometric attendance system"""
import sys

print("=" * 50)
print("Testing Biometric Attendance System")
print("=" * 50)

# Test 1: Import config
print("\n[1] Testing config.py...")
try:
    import config
    print(f"   ✓ App Title: {config.APP_TITLE}")
    print(f"   ✓ Camera Index: {config.CAMERA_INDEX}")
    print(f"   ✓ DB Path: {config.DB_PATH}")
except Exception as e:
    print(f"   ✗ Error: {e}")
    sys.exit(1)

# Test 2: Import database
print("\n[2] Testing database.py...")
try:
    import database
    db = database.get_database()
    print("   ✓ Database module loaded")
    print(f"   ✓ Connected to: {db.db_path}")
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 3: Import fingerprint
print("\n[3] Testing fingerprint.py...")
try:
    import fingerprint
    sensor = fingerprint.create_fingerprint_sensor(use_mock=True)
    print("   ✓ Fingerprint module loaded")
    print(f"   ✓ Mock sensor created")
except Exception as e:
    print(f"   ✗ Error: {e}")
    sys.exit(1)

# Test 4: Import face recognition
print("\n[4] Testing face_recognition.py...")
try:
    import face_recognition
    print("   ✓ Face recognition module loaded")
except Exception as e:
    print(f"   ✗ Error: {e}")
    sys.exit(1)

# Test 5: Import main
print("\n[5] Testing main.py...")
try:
    import main
    print("   ✓ Main module loaded")
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 6: Database operations
print("\n[6] Testing database operations...")
try:
    # Test get all users
    users = db.get_all_users()
    print(f"   ✓ Get all users: {len(users)} users")
    
    # Test get attendance history
    attendance = db.get_attendance_history()
    print(f"   ✓ Get attendance history: {len(attendance)} records")
    
    # Test get today attendance
    today = db.get_today_attendance()
    print(f"   ✓ Get today attendance: {len(today)} records")
    
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 50)
print("All tests passed! ✓")
print("=" * 50)
print("\nTo run the application:")
print("  python main.py")
print("\nNote: Using SQLite database (absensi.db)")
print("      No MySQL server required!")
