
from ultralytics import YOLO

print("Loading YOLOv8 model...")

model = YOLO("models/yolov8n.pt")

print("YOLOv8 model loaded successfully!")

print("\nClasses supported:")
for class_id, class_name in model.names.items():
    if class_id in [0, 2, 3, 5, 7]:
        print(class_id, "-", class_name)
