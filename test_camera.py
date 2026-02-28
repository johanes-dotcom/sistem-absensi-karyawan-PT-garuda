import cv2
import numpy as np
import time

print("Testing camera and face detection...")

# Test camera
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("ERROR: Cannot access camera")
    exit(1)

print("Camera opened successfully!")

# Load Haar Cascade
cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(cascade_path)

if face_cascade.empty():
    print("ERROR: Cannot load Haar Cascade")
    exit(1)

print("Haar Cascade loaded successfully!")
print("\nPress 'q' to quit")
print("Show your face to the camera...")

start_time = time.time()
face_detected = False

while time.time() - start_time < 30:
    ret, frame = cap.read()
    if not ret:
        continue
    
    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detect faces
    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(100, 100)
    )
    
    # Draw rectangles around faces
    for (x, y, w, h) in faces:
        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
        face_detected = True
    
    # Show frame
    cv2.imshow('Face Detection Test', frame)
    
    # Check for quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
    
    if face_detected:
        print(f"Face detected at {time.time() - start_time:.1f}s!")
        break

cap.release()
cv2.destroyAllWindows()

if face_detected:
    print("\n✓ Face detection is working!")
else:
    print("\n✗ No face detected within 30 seconds")
    print("Tips:")
    print("- Make sure your face is visible and well-lit")
    print("- Face the camera directly")
    print("- Remove glasses or items covering your face")
