from flask import Flask, request, render_template, jsonify, redirect, url_for
from werkzeug.utils import secure_filename
import os

from analytics_engine import run_traffiq

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["OUTPUT_FOLDER"] = OUTPUT_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ---------------- GLOBAL STORE ----------------
# Holds latest analytics for dashboard refresh
LATEST_ANALYTICS = None


# ================= DASHBOARD PAGE =================
@app.route("/", methods=["GET", "POST"])
def dashboard():
    global LATEST_ANALYTICS

    if request.method == "POST":
        file = request.files.get("video")

        if not file or file.filename == "":
            return render_template(
                "index.html",
                error="Please upload a valid video file"
            )

        filename = secure_filename(file.filename)
        video_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(video_path)

        print(f"\n{'='*60}")
        print(f"📹 New video uploaded: {filename}")
        print(f"{'='*60}")

        # -------- RUN FULL TraffIQ PIPELINE --------
        try:
            LATEST_ANALYTICS = run_traffiq(video_path)
            print(f"\n✅ Analysis completed successfully!")
            print(f"📊 Results: {LATEST_ANALYTICS}")
            print(f"{'='*60}\n")
        except Exception as e:
            print(f"\n❌ Error during analysis: {e}")
            print(f"{'='*60}\n")
            return render_template(
                "index.html",
                error=f"Error processing video: {str(e)}"
            )

        # Redirect to refresh page with new data
        return redirect(url_for('dashboard'))

    return render_template("index.html")


# ================= ANALYTICS API =================
@app.route("/api/analytics")
def api_analytics():
    """
    Frontend dashboard (Chart.js) fetches data from here
    """
    if LATEST_ANALYTICS is None:
        # Initial empty state
        return jsonify({
            "total_vehicles": 0,
            "overall_congestion": "N/A",
            "severity_score": 0,
            "recommended_signal_time": 0,
            "overall_avg_speed": 0,
            "flow_rate": 0,
            "bottleneck_lane": None,
            "video_duration": 0,
            "recommendations": ["⚠️ No data available. Upload a traffic video to begin analysis."],
            "lanes": {
                "Lane 1": {"count": 0, "avg_speed": 0, "min_speed": 0, "max_speed": 0, "congestion": "N/A", "congestion_score": 0},
                "Lane 2": {"count": 0, "avg_speed": 0, "min_speed": 0, "max_speed": 0, "congestion": "N/A", "congestion_score": 0},
                "Lane 3": {"count": 0, "avg_speed": 0, "min_speed": 0, "max_speed": 0, "congestion": "N/A", "congestion_score": 0}
            }
        })

    return jsonify(LATEST_ANALYTICS)


# ================= MAIN =================
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚦 TraffIQ - Smart Traffic Analytics System")
    print("="*60)
    print("📡 Server starting at: http://127.0.0.1:5000")
    print("📝 Upload a traffic video to see real-time analysis")
    print("="*60 + "\n")
    app.run(debug=True)
