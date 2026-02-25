from ultralytics import YOLO
import cv2

# Load YOLOv8 model
model = YOLO("yolov8n.pt")

# Open video
cap = cv2.VideoCapture("traffic.mp4")

# Optional: set window to resizable
cv2.namedWindow("TraffIQ - Vehicle Tracking", cv2.WINDOW_NORMAL)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    # Run YOLO tracking (ByteTrack default)
    results = model.track(
        frame,
        persist=True,   # keeps IDs consistent
        conf=0.4,       # confidence threshold
        iou=0.5,        # overlap control
        classes=[2, 3, 5, 7]  # car, motorcycle, bus, truck (COCO)
    )

    # Plot results (with IDs)
    annotated_frame = results[0].plot()

    cv2.imshow("TraffIQ - Vehicle Tracking", annotated_frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
