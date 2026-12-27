from ultralytics import YOLO
import cv2

# Model 1: Driver Behavior
behavior_model = YOLO("models/driver_behavior.pt")

print("YOLO loaded successfully")
print(behavior_model.names)

# Model 2: Face Detection
face_detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx",
    "",
    (640, 480)
)

print("YuNet loaded successfully")

# Model 3: Face Recognition
face_recognizer = cv2.FaceRecognizerSF.create(
    "models/face_recognition_sface_2021dec.onnx",
    ""
)

print("SFace loaded successfully")

print("\nAll models loaded successfully!")