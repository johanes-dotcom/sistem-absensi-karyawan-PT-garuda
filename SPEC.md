# Biometric Attendance System Specification

## Project Overview
- **Project Name**: Biometric Attendance System (Sistem Absensi Biometrik)
- **Type**: Desktop Application with Hardware Integration
- **Core Functionality**: Automatic attendance tracking using face recognition and fingerprint verification
- **Target Users**: Office/educational institutions for employee/student attendance

## Technology Stack
- **Language**: Python
- **Face Recognition**: OpenCV + face_recognition library
- **Fingerprint Sensor**: R307/AS608 via serial communication
- **Database**: MySQL
- **GUI**: CustomTkinter (modern UI)

## Functionality Specification

### 1. User Registration
- **Face Registration**: Capture face via webcam, encode and store
- **Fingerprint Registration**: Capture fingerprint template from sensor
- **User Details**: Name, ID, Department

### 2. Attendance Verification
- **Face Detection**: Real-time face detection via webcam
- **Face Matching**: Compare with stored encodings
- **Fingerprint Verification**: Additional biometric verification
- **Dual Verification**: Both face AND fingerprint must match

### 3. Attendance Recording
- **Check-In**: Record arrival time
- **Check-Out**: Record departure time
- **Real-time Database Storage**: Immediate persistence

### 4. Database Schema
- **users**: id, name, employee_id, department, face_encoding, finger_id
- **attendance**: id, user_id, check_in, check_out, date, status

## UI/UX Specification

### Layout
- **Login/Registration Panel**: Left side
- **Camera Preview**: Center (main area)
- **Status Panel**: Right side
- **Control Buttons**: Bottom

### Color Scheme
- **Primary**: #1E3A5F (Dark Blue)
- **Secondary**: #2D5A87 (Medium Blue)
- **Accent**: #4CAF50 (Green for success)
- **Error**: #F44336 (Red for failures)
- **Background**: #0D1B2A (Dark Navy)

### Components
- Modern rounded buttons
- Real-time camera feed display
- Status indicators with icons
- Form inputs with validation
- Notification popups

## Acceptance Criteria
1. System can register new users with face and fingerprint
2. System can verify user identity using both biometrics
3. Attendance is recorded with timestamp in MySQL
4. Real-time feedback displayed on UI
5. System handles multiple users
6. Data persists between sessions
