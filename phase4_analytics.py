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

# ================= UI COLORS =================
BOX = (0, 255, 255)
GREEN = (0, 255, 0)
YELLOW = (0, 255, 255)
RED = (0, 0, 255)
WHITE = (255, 255, 255)
BG = (15, 15, 15)

cv2.namedWindow("TraffIQ - Phase 4.2 Analytics", cv2.WINDOW_NORMAL)

# ================= MAIN LOOP =================
while True:
    ret, frame = cap.read()
    if not ret:
        print("Video Completed | Total Vehicles:", vehicle_count)
        break

    frame_index += 1
    annotated = frame.copy()

    for lane in lane_active:
        lane_active[lane].clear()

    results = model.track(
        frame,
        persist=True,
        conf=0.5,
        iou=0.5,
        tracker="botsort.yaml",
        classes=[2, 3, 5, 7]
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
            avg_speed = int(sum(speed_buffer[tid]) / len(speed_buffer[tid]))
            vehicle_history[tid] = (cx, cy)

            cv2.rectangle(annotated, (x1, y1), (x2, y2), BOX, 3)
            cv2.putText(
                annotated,
                f"ID {tid} | {avg_speed} km/h",
                (x1, y1 - 6),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                GREEN,
                2
            )

    # ================= EXIT COUNT =================
    for tid in list(last_seen.keys()):
        if frame_index - last_seen[tid] > EXIT_FRAME_THRESHOLD:
            if tid not in counted_ids:
                counted_ids.add(tid)
                retired_ids.add(tid)
                vehicle_count += 1

    # ================= CONGESTION + SEVERITY =================
    severity_scores = []
    lane_status = {}

    for lane in LANES:
        count = len(lane_active[lane])
        speeds = [
            speed_buffer[tid][-1]
            for tid in lane_active[lane]
            if tid in speed_buffer and speed_buffer[tid]
        ]
        avg = int(sum(speeds) / len(speeds)) if speeds else 0

        if count <= 5:
            state, color = "SMOOTH", GREEN
        elif count <= 12:
            state, color = "SLOW", YELLOW
        else:
            state, color = "HEAVY", RED

        lane_score = min(100, max(0, (count * 6) + (30 - avg)))
        severity_scores.append(lane_score)

        lane_status[lane] = (count, avg, state, color)

    traffic_severity = int(sum(severity_scores) / len(severity_scores)) if severity_scores else 0

    # ================= DASHBOARD =================
    overlay = annotated.copy()
    cv2.rectangle(overlay, (20, 20), (700, 280), BG, -1)
    annotated = cv2.addWeighted(overlay, 0.85, annotated, 0.15, 0)

    cv2.putText(annotated, "TraffIQ | Smart Traffic Analytics", (35, 55),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, YELLOW, 3)

    cv2.putText(annotated, f"TOTAL VEHICLES: {vehicle_count}", (35, 95),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, GREEN, 2)

    cv2.putText(annotated, f"TRAFFIC SEVERITY: {traffic_severity}/100",
                (35, 135),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                RED if traffic_severity > 60 else YELLOW if traffic_severity > 30 else GREEN,
                3)

    y = 175
    for lane in LANES:
        count, avg, state, color = lane_status[lane]
        cv2.putText(
            annotated,
            f"{lane} | {state} | Count: {count} | Avg: {avg} km/h",
            (35, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            color,
            2
        )
        y += 35

    cv2.imshow("TraffIQ - Phase 4.2 Analytics", annotated)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
