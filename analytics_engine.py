import os
import csv
import time
import cv2
import math
from collections import deque
from ultralytics import YOLO

def run_traffiq(video_path):
    """
    TraffIQ Analytics Engine - REAL YOLOv8 Analysis (OPTIMIZED FOR SPEED)
    - Accepts uploaded video
    - Runs YOLOv8 vehicle detection & tracking (with speed optimizations)
    - Calculates lane-wise counts, speeds, congestion
    - Saves CSV report
    - Returns structured JSON for dashboard
    """

    # ---------------- OUTPUT DIR ----------------
    output_dir = "outputs"
    os.makedirs(output_dir, exist_ok=True)

    timestamp = int(time.time())
    csv_path = os.path.join(output_dir, f"traffiq_report_{timestamp}.csv")

    # ---------------- CHECK VIDEO FILE ----------------
    if not os.path.exists(video_path):
        print(f"❌ Video file not found: {video_path}")
        return _get_demo_data(csv_path)

    # ---------------- LOAD MODEL ----------------
    print("🤖 Loading YOLOv8 model...")
    model = YOLO("yolov8n.pt")
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"❌ Cannot open video: {video_path}")
        return _get_demo_data(csv_path)
    
    FPS = cap.get(cv2.CAP_PROP_FPS)
    FRAME_WIDTH = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    TOTAL_FRAMES = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # ---------------- PERFORMANCE OPTIMIZATIONS ----------------
    SKIP_FRAMES = 3  # Process every 3rd frame (3x faster!)
    MAX_FRAMES = 200  # Limit to first 200 processed frames (adjust as needed)
    RESIZE_SCALE = 0.6  # Resize to 60% for faster processing

    # ---------------- CONSTANTS ----------------
    # Adjust pixel-to-meter based on resize scale
    PIXEL_TO_METER = 0.03 / RESIZE_SCALE  # Compensate for resizing
    MIN_BOX_HEIGHT = 60  # Minimum height for vehicle detection
    MAX_BOX_HEIGHT = 400  # Maximum height to filter out unrealistic detections
    MIN_BOX_WIDTH = 40  # Minimum width for vehicles
    EXIT_FRAME_THRESHOLD = 10  # Reduced for quicker counting
    
    # Adjust FPS for frame skipping (effective FPS between processed frames)
    EFFECTIVE_FPS = FPS / SKIP_FRAMES
    
    # Vehicle validation thresholds
    MIN_VEHICLES_FOR_VALID_VIDEO = 3  # Need at least 3 vehicles to consider it traffic video
    MAX_REALISTIC_SPEED = 120  # km/h - speeds above this are likely errors

    # ---------------- LANES ----------------
    # Adjust lane width based on resized frame
    adjusted_width = int(FRAME_WIDTH * RESIZE_SCALE)
    LANES = {
        "Lane 1": (0, adjusted_width // 3),
        "Lane 2": (adjusted_width // 3, 2 * adjusted_width // 3),
        "Lane 3": (2 * adjusted_width // 3, adjusted_width)
    }

    lane_counts = {lane: 0 for lane in LANES}
    lane_speeds = {lane: [] for lane in LANES}

    def get_lane(cx):
        for lane, (x1, x2) in LANES.items():
            if x1 <= cx < x2:
                return lane
        return None

    # ---------------- TRACKING STATE ----------------
    vehicle_history = {}
    speed_buffer = {}
    last_seen = {}
    counted_ids = set()
    retired_ids = set()
    vehicle_count = 0
    frame_index = 0
    processed_frames = 0

    # ---------------- PROCESS VIDEO ----------------
    print(f"🔄 Processing video: {video_path}")
    print(f"⚡ Speed optimizations: Skip {SKIP_FRAMES} frames, Max {MAX_FRAMES} frames, Scale {RESIZE_SCALE}")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_index += 1
        
        # Skip frames for speed boost
        if frame_index % SKIP_FRAMES != 0:
            continue
        
        # Limit total frames processed
        if processed_frames >= MAX_FRAMES:
            print(f"⏭️  Reached max frames limit ({MAX_FRAMES}), stopping early")
            break
        
        processed_frames += 1
        
        # Progress indicator
        if processed_frames % 20 == 0:
            print(f"   Processing frame {processed_frames}/{MAX_FRAMES}...")
        
        # Resize frame for faster YOLO inference
        if RESIZE_SCALE < 1.0:
            frame = cv2.resize(frame, None, fx=RESIZE_SCALE, fy=RESIZE_SCALE)

        # Run YOLO tracking with optimized settings
        try:
            results = model.track(
                frame,
                persist=True,
                conf=0.5,  # Higher confidence to avoid false detections
                iou=0.5,
                tracker="bytetrack.yaml",  # ByteTrack is faster than BotSort
                classes=[2, 3, 5, 7],  # car, motorcycle, bus, truck ONLY
                verbose=False,
                imgsz=640  # Smaller image size for faster inference
            )
        except Exception as e:
            # Fallback to default tracker if bytetrack fails
            results = model.track(
                frame,
                persist=True,
                conf=0.5,
                iou=0.5,
                classes=[2, 3, 5, 7],
                verbose=False,
                imgsz=640
            )

        # Process detections
        if results[0].boxes.id is not None:
            for box, track_id in zip(results[0].boxes.xyxy, results[0].boxes.id):
                track_id = int(track_id)
                if track_id in retired_ids:
                    continue

                x1, y1, x2, y2 = map(int, box)
                box_height = y2 - y1
                box_width = x2 - x1
                
                # Enhanced validation: check box dimensions are vehicle-like
                if box_height < MIN_BOX_HEIGHT or box_height > MAX_BOX_HEIGHT:
                    continue
                if box_width < MIN_BOX_WIDTH:
                    continue
                
                # Check aspect ratio - vehicles typically have width >= height
                aspect_ratio = box_width / box_height if box_height > 0 else 0
                if aspect_ratio < 0.3 or aspect_ratio > 4.0:  # Filter out unrealistic shapes
                    continue

                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                last_seen[track_id] = frame_index

                if track_id not in vehicle_history:
                    vehicle_history[track_id] = (cx, cy)
                    speed_buffer[track_id] = deque(maxlen=5)
                    continue

                # Calculate speed (adjusted for frame skipping)
                px, py = vehicle_history[track_id]
                dist_px = math.hypot(cx - px, cy - py)
                
                # Speed formula: distance (meters) / time (seconds) * 3.6 (convert m/s to km/h)
                # Time between frames = 1/EFFECTIVE_FPS
                speed = int(dist_px * PIXEL_TO_METER * EFFECTIVE_FPS * 3.6)
                
                # Cap unrealistic speeds - only accept reasonable vehicle speeds
                if speed > 0 and speed < MAX_REALISTIC_SPEED:
                    speed_buffer[track_id].append(speed)
                
                vehicle_history[track_id] = (cx, cy)

        # Exit-based counting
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
                            avg_speed = int(sum(speed_buffer[tid]) / len(speed_buffer[tid]))
                            lane_speeds[lane].append(avg_speed)

    cap.release()
    
    # ---------------- VALIDATE TRAFFIC VIDEO ----------------
    if vehicle_count < MIN_VEHICLES_FOR_VALID_VIDEO:
        print(f"⚠️ WARNING: Only {vehicle_count} vehicles detected!")
        print(f"❌ This doesn't appear to be a traffic video.")
        print(f"💡 Please upload a video showing road traffic with cars, buses, or trucks.")
        return _get_error_data(csv_path, "Not a traffic video. Please upload vehicle traffic footage.")
    
    print(f"✅ Analysis complete! Total vehicles: {vehicle_count}")
    print(f"📊 Speed calculation settings:")
    print(f"   - Original FPS: {FPS:.2f}")
    print(f"   - Effective FPS (with skip): {EFFECTIVE_FPS:.2f}")
    print(f"   - Pixel to Meter ratio: {PIXEL_TO_METER:.4f}")

    # ---------------- CALCULATE METRICS ----------------
    # Prepare lane data with advanced analytics
    lanes_data = {}
    total_count = 0
    all_speeds = []
    
    for lane in LANES:
        count = lane_counts[lane]
        speeds = lane_speeds[lane]
        avg_speed = int(sum(speeds) / len(speeds)) if speeds else 0
        min_speed = min(speeds) if speeds else 0
        max_speed = max(speeds) if speeds else 0
        total_count += count
        all_speeds.extend(speeds)
        
        # Lane-specific congestion
        if count <= 5:
            lane_congestion = "SMOOTH"
            congestion_score = 20
        elif count <= 12:
            lane_congestion = "MODERATE"
            congestion_score = 50
        else:
            lane_congestion = "HEAVY"
            congestion_score = 85
            
        # Adjust score based on speed
        if avg_speed < 20 and count > 8:
            congestion_score = min(100, congestion_score + 15)
        
        print(f"   {lane}: {count} vehicles, Avg Speed: {avg_speed} km/h, Status: {lane_congestion}")
        
        lanes_data[lane] = {
            "count": count,
            "avg_speed": avg_speed,
            "min_speed": min_speed,
            "max_speed": max_speed,
            "congestion": lane_congestion,
            "congestion_score": congestion_score
        }

    # Overall metrics
    overall_avg_speed = int(sum(all_speeds) / len(all_speeds)) if all_speeds else 0
    
    # Determine overall congestion
    if total_count <= 15:
        overall_congestion = "SMOOTH"
        recommended_signal_time = 45
        severity_score = 25
    elif total_count <= 30:
        overall_congestion = "MODERATE"
        recommended_signal_time = 60
        severity_score = 55
    else:
        overall_congestion = "HEAVY"
        recommended_signal_time = 90
        severity_score = 90

    # Find heaviest lane and adjust signal time
    max_lane_count = max(lane_counts.values()) if lane_counts else 0
    bottleneck_lane = max(lane_counts, key=lane_counts.get) if lane_counts else None
    
    if max_lane_count > 15:
        recommended_signal_time = min(120, recommended_signal_time + (max_lane_count - 15) * 3)

    # Traffic flow rate (vehicles per minute)
    video_duration_seconds = processed_frames * SKIP_FRAMES / FPS if FPS > 0 else 1
    flow_rate = round((vehicle_count / video_duration_seconds) * 60, 1) if video_duration_seconds > 0 else 0

    # Generate recommendations
    recommendations = []
    if severity_score > 70:
        recommendations.append("⚠️ High congestion detected. Consider extending green light duration.")
    if bottleneck_lane and lane_counts[bottleneck_lane] > max_lane_count * 0.6:
        recommendations.append(f"🚦 {bottleneck_lane} has highest traffic. Prioritize this lane.")
    if overall_avg_speed < 25 and total_count > 20:
        recommendations.append("🐌 Low average speed detected. Check for potential blockages.")
    if not recommendations:
        recommendations.append("✅ Traffic flow is optimal. No immediate action required.")

    analytics_result = {
        "total_vehicles": vehicle_count,
        "overall_congestion": overall_congestion,
        "severity_score": severity_score,
        "recommended_signal_time": recommended_signal_time,
        "overall_avg_speed": overall_avg_speed,
        "flow_rate": flow_rate,
        "bottleneck_lane": bottleneck_lane,
        "video_duration": round(video_duration_seconds, 1),
        "recommendations": recommendations,
        "lanes": lanes_data
    }

    # ---------------- CSV EXPORT ----------------
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Lane",
            "Vehicle_Count",
            "Average_Speed",
            "Congestion_Level"
        ])

        for lane, data in lanes_data.items():
            if data["count"] <= 5:
                congestion = "SMOOTH"
            elif data["count"] <= 12:
                congestion = "SLOW"
            else:
                congestion = "HEAVY"

            writer.writerow([
                lane,
                data["count"],
                data["avg_speed"],
                congestion
            ])

    print(f"📊 Report saved: {csv_path}")
    return analytics_result


def _get_demo_data(csv_path):
    """Fallback demo data if video processing fails"""
    demo_data = {
        "total_vehicles": 0,
        "overall_congestion": "N/A",
        "severity_score": 0,
        "recommended_signal_time": 0,
        "overall_avg_speed": 0,
        "flow_rate": 0,
        "bottleneck_lane": None,
        "video_duration": 0,
        "recommendations": ["⚠️ No video data available. Please upload a traffic video."],
        "lanes": {
            "Lane 1": {"count": 0, "avg_speed": 0, "min_speed": 0, "max_speed": 0, "congestion": "N/A", "congestion_score": 0},
            "Lane 2": {"count": 0, "avg_speed": 0, "min_speed": 0, "max_speed": 0, "congestion": "N/A", "congestion_score": 0},
            "Lane 3": {"count": 0, "avg_speed": 0, "min_speed": 0, "max_speed": 0, "congestion": "N/A", "congestion_score": 0}
        }
    }
    
    # Write empty CSV
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Lane", "Vehicle_Count", "Average_Speed", "Congestion_Level"])
        for lane in ["Lane 1", "Lane 2", "Lane 3"]:
            writer.writerow([lane, 0, 0, "N/A"])
    
    return demo_data


def _get_error_data(csv_path, error_message):
    """Return error data when video is not suitable for traffic analysis"""
    error_data = {
        "total_vehicles": 0,
        "overall_congestion": "ERROR",
        "severity_score": 0,
        "recommended_signal_time": 0,
        "overall_avg_speed": 0,
        "flow_rate": 0,
        "bottleneck_lane": None,
        "video_duration": 0,
        "recommendations": [f"❌ {error_message}", "💡 Upload a video showing road traffic (cars, buses, trucks)", "🎯 Ensure the video has clear view of vehicles on road"],
        "lanes": {
            "Lane 1": {"count": 0, "avg_speed": 0, "min_speed": 0, "max_speed": 0, "congestion": "N/A", "congestion_score": 0},
            "Lane 2": {"count": 0, "avg_speed": 0, "min_speed": 0, "max_speed": 0, "congestion": "N/A", "congestion_score": 0},
            "Lane 3": {"count": 0, "avg_speed": 0, "min_speed": 0, "max_speed": 0, "congestion": "N/A", "congestion_score": 0}
        }
    }
    
    # Write error CSV
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Error", error_message])
        writer.writerow(["Lane", "Vehicle_Count", "Average_Speed", "Congestion_Level"])
        for lane in ["Lane 1", "Lane 2", "Lane 3"]:
            writer.writerow([lane, 0, 0, "ERROR"])
    
    return error_data
