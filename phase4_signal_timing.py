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
MIN_BOX_HEIGHT = 60
EXIT_FRAME_THRESHOLD = 15

# ================= LANES =================
LANES = {
    "Lane 1": (0, FRAME_WIDTH // 3),
    "Lane 2": (FRAME_WIDTH // 3, 2 * FRAME_WIDTH // 3),
    "Lane 3": (2 * FRAME_WIDTH // 3, FRAME_WIDTH)
}

lane_counts = {lane: 0 for lane in LANES}
lane_speeds = {lane: [] for lane in LANES}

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

# ================= SIGNAL LOGIC =================
BASE_GREEN = 20      # seconds
MAX_GREEN = 90

def recommend_signal_time(count, avg_speed):
    if count == 0:
        return 15
    time = BASE_GREEN + count * 3
    if avg_speed < 15:
        time += 10
    return min(time, MAX_GREEN)

# ================= UI =================
BOX_COLOR = (0, 255, 255)
BG = (20, 20, 20)
GREEN = (0, 255, 0)
YELLOW = (0, 255, 255)
WHITE = (255, 255, 255)

cv2.namedWindow("TraffIQ - Phase 4.3 Signal Timing", cv2.WINDOW_NORMAL)

# ================= MAIN LOOP =================
while True:
    ret, frame = cap.read()
    if not ret:
        print("Video completed")
        break

    frame_index += 1
    annotated = frame.copy()

    results = model.track(
        frame,
        persist=True,
        conf=0.5,
        iou=0.5,
        tracker="botsort.yaml",
        classes=[2, 3, 5, 7]
    )

    if results[0].boxes.id is not None:
        for box, track_id in zip(results[0].boxes.xyxy, results[0].boxes.id):
            track_id = int(track_id)
            if track_id in retired_ids:
                continue

            x1, y1, x2, y2 = map(int, box)
            if (y2 - y1) < MIN_BOX_HEIGHT:
                continue

            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            last_seen[track_id] = frame_index

            if track_id not in vehicle_history:
                vehicle_history[track_id] = (cx, cy)
                speed_buffer[track_id] = deque(maxlen=5)
                continue

            px, py = vehicle_history[track_id]
            dist = math.hypot(cx - px, cy - py)
            speed = int(dist * PIXEL_TO_METER * FPS * 3.6)

            speed_buffer[track_id].append(speed)
            vehicle_history[track_id] = (cx, cy)

            cv2.rectangle(annotated, (x1, y1), (x2, y2), BOX_COLOR, 2)

    # ============ EXIT COUNTING ============
    for tid in list(last_seen.keys()):
        if frame_index - last_seen[tid] > EXIT_FRAME_THRESHOLD:
            if tid not in counted_ids:
                counted_ids.add(tid)
                retired_ids.add(tid)
                vehicle_count += 1

                cx, _ = vehicle_history.get(tid, (None, None))
                lane = get_lane(cx)
                if lane:
                    lane_counts[lane] += 1
                    if speed_buffer[tid]:
                        lane_speeds[lane].append(
                            int(sum(speed_buffer[tid]) / len(speed_buffer[tid]))
                        )

    # ============ DASHBOARD ============
    panel_x, panel_y = 20, 20
    panel_w, panel_h = 560, 300

    overlay = annotated.copy()
    cv2.rectangle(
        overlay,
        (panel_x, panel_y),
        (panel_x + panel_w, panel_y + panel_h),
        BG,
        -1
    )
    annotated = cv2.addWeighted(overlay, 0.8, annotated, 0.2, 0)

    cv2.putText(
        annotated,
        "TraffIQ | Signal Timing Recommendation",
        (panel_x + 20, panel_y + 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.9,
        YELLOW,
        2
    )

    y = panel_y + 90
    for lane in LANES:
        count = lane_counts[lane]
        avg_speed = (
            int(sum(lane_speeds[lane]) / len(lane_speeds[lane]))
            if lane_speeds[lane] else 0
        )
        green_time = recommend_signal_time(count, avg_speed)

        cv2.putText(
            annotated,
            f"{lane} → GREEN: {green_time} sec",
            (panel_x + 30, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            GREEN,
            2
        )
        y += 50

    cv2.imshow("TraffIQ - Phase 4.3 Signal Timing", annotated)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
