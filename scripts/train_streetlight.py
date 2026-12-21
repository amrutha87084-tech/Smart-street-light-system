
from ultralytics import YOLO
from pathlib import Path

# Dataset configuration
DATASET = Path("data/streetlight_dataset/data.yaml")

# Load pretrained YOLOv8 nano model
model = YOLO("models/yolov8n.pt")

# Train custom streetlight detector
results = model.train(
    data=str(DATASET),
    epochs=100,
    imgsz=512,
    batch=8,
    patience=20,
    device="cpu",
    workers=0,
    project="runs/streetlight",
    name="streetlight_yolov8n",
    exist_ok=True,
    plots=True,
    save=True
)

print("\nTraining completed!")
print("Best model: runs/streetlight/streetlight_yolov8n/weights/best.pt")
