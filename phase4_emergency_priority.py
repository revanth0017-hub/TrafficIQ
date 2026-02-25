from ultralytics import YOLO
import cv2
import math
from collections import deque

# ================= LOAD MODEL =================
model = YOLO("yolov8n.pt")

cap = cv2.VideoCapture("traffic.mp4")
FPS = cap.get(cv2.CAP_PROP_FPS)
FRAME_WIDTH = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))

# ================= CONSTANTS =================
PIXEL_TO_METER = 0.03
MIN_BOX_HEIGHT = 70
EXIT_FRAME_THRESHOLD = 15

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

# ================= TRACKING =================
vehicle_history = {}
speed_buffer = {}
last_seen = {}

counted_ids = set()
retired_ids = set()
vehicle_count = 0
frame_index = 0

lane_active = {lane: set() for lane in LANES}
emergency_lane = None

# ================= SIGNAL =================
BASE_GREEN = 20
MAX_GREEN = 90

def recommend_green(count):
    return min(BASE_GREEN + count * 4, MAX_GREEN)

# ================= UI =================
BOX = (0, 255, 255)
GREEN = (0, 255, 0)
RED = (0, 0, 255)
YELLOW = (0, 255, 255)
WHITE = (255, 255, 255)
BG = (15, 15, 15)

cv2.namedWindow("TraffIQ - Phase 4.4 Emergency Priority", cv2.WINDOW_NORMAL)

# ================= MAIN LOOP =================
while True:
    ret, frame = cap.read()
    if not ret:
        print("Video completed")
        break

    frame_index += 1
    annotated = frame.copy()
    emergency_lane = None

    for lane in lane_active:
        lane_active[lane].clear()

    results = model.track(
        frame,
        persist=True,
        conf=0.5,
        iou=0.5,
        tracker="botsort.yaml",
        classes=[3, 5, 7]  # motorcycle excluded, bus & truck included
    )

    if results[0].boxes.id is not None:
        for box, tid, cls in zip(
            results[0].boxes.xyxy,
            results[0].boxes.id,
            results[0].boxes.cls
        ):
            tid = int(tid)
            cls = int(cls)

            if tid in retired_ids:
                continue

            x1, y1, x2, y2 = map(int, box)
            h = y2 - y1
            if h < MIN_BOX_HEIGHT:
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

            # ================= EMERGENCY HEURISTIC =================
            if cls in [5, 7] and speed > 40 and h > 90:
                emergency_lane = lane

            # DRAW
            color = RED if lane == emergency_lane else BOX
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 3)

    # ================= DASHBOARD =================
    overlay = annotated.copy()
    cv2.rectangle(overlay, (20, 20), (720, 300), BG, -1)
    annotated = cv2.addWeighted(overlay, 0.85, annotated, 0.15, 0)

    cv2.putText(
        annotated,
        "TraffIQ | Emergency Vehicle Priority",
        (35, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        YELLOW,
        3
    )

    y = 100
    for lane in LANES:
        count = len(lane_active[lane])
        green_time = MAX_GREEN if lane == emergency_lane else recommend_green(count)

        label = f"{lane} → GREEN: {green_time} sec"
        color = RED if lane == emergency_lane else GREEN

        cv2.putText(
            annotated,
            label,
            (35, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            color,
            2
        )
        y += 45

    if emergency_lane:
        cv2.putText(
            annotated,
            f"🚨 EMERGENCY PRIORITY ACTIVATED ({emergency_lane})",
            (35, 260),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.85,
            RED,
            3
        )

    cv2.imshow("TraffIQ - Phase 4.4 Emergency Priority", annotated)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
