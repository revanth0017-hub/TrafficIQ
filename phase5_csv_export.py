from ultralytics import YOLO
import cv2
import math
import csv
import time
from collections import deque

# ================= LOAD MODEL =================
model = YOLO("yolov8n.pt")

cap = cv2.VideoCapture("traffic.mp4")
FPS = cap.get(cv2.CAP_PROP_FPS)
FRAME_WIDTH = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
TOTAL_FRAMES = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))  # 🔒 HARD STOP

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

# ================= TRACKING =================
vehicle_history = {}
speed_buffer = {}
last_seen = {}

counted_ids = set()
retired_ids = set()
vehicle_count = 0
frame_index = 0

lane_active = {lane: set() for lane in LANES}
lane_speeds = {lane: [] for lane in LANES}

# ================= CSV SETUP =================
csv_file = open("traffiq_report.csv", mode="w", newline="")
csv_writer = csv.writer(csv_file)

csv_writer.writerow([
    "Timestamp(sec)",
    "Total_Vehicles",
    "Lane",
    "Active_Vehicles",
    "Avg_Speed(km/h)",
    "Congestion_State",
    "Traffic_Severity"
])

start_time = time.time()

# ================= MAIN LOOP =================
while True:
    current_frame = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
    if current_frame >= TOTAL_FRAMES:
        print("Video ended cleanly.")
        break

    ret, frame = cap.read()
    if not ret:
        break

    frame_index += 1

    for lane in lane_active:
        lane_active[lane].clear()

    results = model.track(
        frame,
        persist=True,
        conf=0.5,
        iou=0.5,
        tracker="botsort.yaml",
        classes=[2, 3, 5, 7],
        verbose=False  # 🔕 STOP YOLO SPAM
    )

    if results and results[0].boxes.id is not None:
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

    # ================= EXIT COUNT =================
    for tid in list(last_seen.keys()):
        if frame_index - last_seen[tid] > EXIT_FRAME_THRESHOLD:
            if tid not in counted_ids:
                counted_ids.add(tid)
                retired_ids.add(tid)
                vehicle_count += 1

                cx, _ = vehicle_history.get(tid, (None, None))
                lane = get_lane(cx)
                if lane and speed_buffer[tid]:
                    lane_speeds[lane].append(
                        int(sum(speed_buffer[tid]) / len(speed_buffer[tid]))
                    )

    # ================= CSV LOGGING (EVERY 30 FRAMES) =================
    if frame_index % 30 == 0:
        timestamp = round(time.time() - start_time, 2)

        for lane in LANES:
            count = len(lane_active[lane])
            avg_speed = (
                int(sum(lane_speeds[lane]) / len(lane_speeds[lane]))
                if lane_speeds[lane] else 0
            )

            if count <= 5:
                state = "SMOOTH"
            elif count <= 12:
                state = "SLOW"
            else:
                state = "HEAVY"

            severity = min(100, max(0, (count * 6) + (30 - avg_speed)))

            csv_writer.writerow([
                timestamp,
                vehicle_count,
                lane,
                count,
                avg_speed,
                state,
                severity
            ])

# ================= CLEANUP =================
csv_file.close()
cap.release()
cv2.destroyAllWindows()

print("CSV export completed → traffiq_report.csv")
