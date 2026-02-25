from ultralytics import YOLO
import cv2
import math
from collections import deque

# ================= LOAD MODEL =================
model = YOLO("yolov8n.pt")

# ================= INPUT SOURCE =================
# 0 = Webcam
# Replace with RTSP later if needed
cap = cv2.VideoCapture(0)

FPS = cap.get(cv2.CAP_PROP_FPS) or 30
FRAME_WIDTH = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))

# ================= CONSTANTS =================
PIXEL_TO_METER = 0.03
MIN_BOX_HEIGHT = 60
EXIT_FRAME_THRESHOLD = 20

# ================= LANES =================
LANES = {
    "Lane 1": (0, FRAME_WIDTH // 3),
    "Lane 2": (FRAME_WIDTH // 3, 2 * FRAME_WIDTH // 3),
    "Lane 3": (2 * FRAME_WIDTH // 3, FRAME_WIDTH)
}

def get_lane(cx):
    for lane, (x1, x2) in LANES.items():
        if x1 <= cx < x2:
            return lane
    return None

# ================= TRACKING STATE =================
vehicle_history = {}
speed_buffer = {}
last_seen = {}

counted_ids = set()
retired_ids = set()
vehicle_count = 0
frame_index = 0

lane_active = {lane: set() for lane in LANES}

# ================= UI =================
cv2.namedWindow("TraffIQ LIVE", cv2.WINDOW_NORMAL)

# ================= MAIN LOOP =================
while True:
    ret, frame = cap.read()
    if not ret:
        print("Camera feed lost.")
        break

    frame_index += 1
    annotated = frame.copy()

    # Reset lane activity per frame
    for lane in lane_active:
        lane_active[lane].clear()

    results = model.track(
        frame,
        persist=True,
        conf=0.5,
        iou=0.5,
        tracker="botsort.yaml",
        classes=[2, 3, 5, 7]  # vehicles only
    )

    if results[0].boxes.id is not None:
        for box, tid in zip(results[0].boxes.xyxy, results[0].boxes.id):
            tid = int(tid)
            if tid in retired_ids:
                continue

            x1, y1, x2, y2 = map(int, box)
            if (y2 - y1) < MIN_BOX_HEIGHT:
                continue

            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            lane = get_lane(cx)
            if lane:
                lane_active[lane].add(tid)

            last_seen[tid] = frame_index

            if tid not in vehicle_history:
                vehicle_history[tid] = (cx, cy)
                speed_buffer[tid] = deque(maxlen=5)
                continue

            px, py = vehicle_history[tid]
            dist = math.hypot(cx - px, cy - py)
            speed = int(dist * PIXEL_TO_METER * FPS * 3.6)
            speed_buffer[tid].append(speed)
            vehicle_history[tid] = (cx, cy)

            avg_speed = int(sum(speed_buffer[tid]) / len(speed_buffer[tid]))

            # Draw box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 255), 2)
            cv2.putText(
                annotated,
                f"ID {tid} | {avg_speed} km/h",
                (x1, y1 - 6),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

    # ================= EXIT COUNT =================
    for tid in list(last_seen.keys()):
        if frame_index - last_seen[tid] > EXIT_FRAME_THRESHOLD:
            if tid not in counted_ids:
                counted_ids.add(tid)
                retired_ids.add(tid)
                vehicle_count += 1

    # ================= LIVE DASHBOARD =================
    cv2.rectangle(annotated, (20, 20), (520, 200), (0, 0, 0), -1)

    cv2.putText(
        annotated,
        "TraffIQ | LIVE TRAFFIC",
        (30, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        (0, 255, 255),
        3
    )

    cv2.putText(
        annotated,
        f"Total Vehicles: {vehicle_count}",
        (30, 90),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.9,
        (0, 255, 0),
        2
    )

    y = 130
    for lane in LANES:
        count = len(lane_active[lane])
        state = "SMOOTH" if count <= 5 else "SLOW" if count <= 12 else "HEAVY"

        cv2.putText(
            annotated,
            f"{lane}: {count} | {state}",
            (30, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (255, 255, 255),
            2
        )
        y += 30

    cv2.imshow("TraffIQ LIVE", annotated)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
