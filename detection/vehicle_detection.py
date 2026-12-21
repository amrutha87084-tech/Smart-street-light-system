
from ultralytics import YOLO

# Load the YOLOv8 Nano model
model = YOLO("models/yolov8n.pt")

# COCO classes we want to detect
TARGET_CLASSES = {
    0: "person",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck"
}

def detect_objects(frame):
    """
    Detect vehicles and pedestrians in one video frame.
    """
    results = model(frame, conf=0.20, iou=0.45, imgsz=960, verbose=False)

    detections = []

    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])

            if class_id in TARGET_CLASSES:
                label = TARGET_CLASSES[class_id]
                confidence = float(box.conf[0])

                x1, y1, x2, y2 = map(int, box.xyxy[0])

                detections.append({
                    "label": label,
                    "confidence": confidence,
                    "box": (x1, y1, x2, y2)
                })

    return detections
