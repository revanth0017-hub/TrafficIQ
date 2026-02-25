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

# ================= TRACKING STATE =================
vehicle_history = {}
speed_buffer = {}
last_seen = {}

counted_ids = set()
retired_ids = set()
vehicle_count = 0
frame_index = 0

# ================= UI =================
BOX_COLOR = (0, 255, 255)
TEXT_COLOR = (255, 255, 255)
ACCENT = (0, 255, 0)
BG_COLOR = (20, 20, 20)

cv2.namedWindow("TraffIQ - Phase 3 Analytics", cv2.WINDOW_NORMAL)

# ================= MAIN LOOP =================
while True:
    ret, frame = cap.read()
    if not ret:
        print("\nVideo completed.")
        print("Total vehicles:", vehicle_count)
        print("Lane-wise:", lane_counts)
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

    # ========== VEHICLE DRAW ==========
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
            dist_px = math.hypot(cx - px, cy - py)
            speed = int(dist_px * PIXEL_TO_METER * FPS * 3.6)

            speed_buffer[track_id].append(speed)
            avg_speed = int(sum(speed_buffer[track_id]) / len(speed_buffer[track_id]))
            vehicle_history[track_id] = (cx, cy)

            # Box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), BOX_COLOR, 3)

            label = f"ID {track_id} | {avg_speed} km/h"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)

            cv2.rectangle(
                annotated,
                (x1, y1 - th - 10),
                (x1 + tw + 10, y1),
                BG_COLOR,
                -1
            )
            cv2.putText(
                annotated,
                label,
                (x1 + 5, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                ACCENT,
                2,
                cv2.LINE_AA
            )

    # ========== EXIT-BASED COUNT ==========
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
                    if speed_buffer.get(tid):
                        lane_speeds[lane].append(
                            int(sum(speed_buffer[tid]) / len(speed_buffer[tid]))
                        )

    # ================= DASHBOARD =================
    panel_x, panel_y = 20, 20
    panel_w, panel_h = 620, 260

    overlay = annotated.copy()
    cv2.rectangle(
        overlay,
        (panel_x, panel_y),
        (panel_x + panel_w, panel_y + panel_h),
        (0, 0, 0),
        -1
    )
    annotated = cv2.addWeighted(overlay, 0.75, annotated, 0.25, 0)

    cv2.putText(
        annotated,
        "TraffIQ | Traffic Analytics",
        (panel_x + 20, panel_y + 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        (0, 255, 255),
        3
    )

    cv2.putText(
        annotated,
        f"TOTAL VEHICLES: {vehicle_count}",
        (panel_x + 20, panel_y + 85),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.1,
        (0, 255, 0),
        3
    )

    y = panel_y + 135
    for lane in LANES:
        avg = int(sum(lane_speeds[lane]) / len(lane_speeds[lane])) if lane_speeds[lane] else 0
        cv2.putText(
            annotated,
            f"{lane}  |  Count: {lane_counts[lane]}  |  Avg Speed: {avg} km/h",
            (panel_x + 25, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.85,
            (255, 255, 255),
            2
        )
        y += 40

    cv2.imshow("TraffIQ - Phase 3 Analytics", annotated)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
