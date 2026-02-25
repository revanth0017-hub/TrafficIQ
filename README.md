# 🚦 TraffIQ - Smart Traffic Analytics System

![TraffIQ Banner](https://img.shields.io/badge/TraffIQ-AI%20Powered-blue?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxMDAgMTAwIj48dGV4dCB5PSIuOWVtIiBmb250LXNpemU9IjkwIj7wn5qmPC90ZXh0Pjwvc3ZnPg==)

An AI-powered traffic analytics system that uses YOLOv8 for real-time vehicle detection, tracking, and comprehensive traffic flow analysis.

## ✨ Features

### 🎯 Core Analytics
- **Real-time Vehicle Detection** - YOLOv8-powered detection of cars, motorcycles, buses, and trucks
- **Multi-lane Tracking** - Analyzes traffic across 3 lanes simultaneously
- **Speed Estimation** - Calculates vehicle speeds with realistic validation
- **Congestion Analysis** - Real-time congestion level assessment per lane
- **Traffic Flow Rate** - Measures vehicles per minute
- **Bottleneck Detection** - Identifies lanes with highest traffic

### 📊 Advanced Metrics
- **Severity Score** (0-100 scale) - Overall traffic congestion indicator
- **Signal Timing Recommendations** - AI-suggested green light durations
- **Lane-wise Statistics** - Individual metrics for each lane
- **Speed Range Analysis** - Min/Max/Average speeds per lane
- **Traffic Density Classification** - Low/Medium/High density detection
- **AI-Powered Recommendations** - Smart suggestions for traffic optimization

### 🎨 Modern Dashboard
- **Interactive Charts** - Pie charts, bar graphs, radar charts, and more
- **Real-time Updates** - Live data visualization
- **Responsive Design** - Works on desktop, tablet, and mobile
- **Beautiful UI** - Modern dark theme with smooth animations
- **Video Validation** - Ensures uploaded videos contain actual traffic

### 📈 Visualizations
- Lane-wise vehicle distribution (Doughnut chart)
- Average speed per lane (Bar chart)
- Congestion scores (Radar chart)
- Speed range analysis (Grouped bar chart)
- Traffic insights cards
- Lane detail cards with status badges

## 🚀 Getting Started

### Prerequisites
- Python 3.8 or higher
- pip package manager
- A webcam or traffic video files

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/traffiq.git
cd traffiq
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Download YOLOv8 model** (if not included)
```bash
# The yolov8n.pt model should be in the project root
# It will auto-download on first run if not present
```

4. **Run the application**
```bash
python app.py
```

5. **Access the dashboard**
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

## 📦 Dependencies

```
flask>=3.0.0
opencv-python>=4.8.0
ultralytics>=8.0.0
torch>=2.0.0
numpy>=1.24.0
```

## 💻 Usage

### Analyzing Traffic Videos

1. **Upload Video**
   - Click the upload button on the dashboard
   - Select a traffic video (MP4, AVI, MOV, MKV)
   - Click "Analyze Traffic"

2. **View Results**
   - Total vehicles detected
   - Congestion levels per lane
   - Speed analysis
   - AI recommendations
   - Interactive charts

3. **Export Data**
   - CSV reports are automatically saved in `outputs/` folder
   - Each analysis includes timestamp and detailed metrics

### Live Camera Feed (Phase 6)

```python
# For live monitoring (requires webcam or RTSP stream)
python phase6_live_monitor.py
```

## 📁 Project Structure

```
TraffIQ/
├── app.py                          # Flask web application
├── analytics_engine.py             # Core YOLOv8 analytics engine
├── detect_vehicles.py              # Vehicle detection utilities
├── phase3_analytics.py             # Analytics implementation
├── phase4_analytics.py             # Advanced analytics
├── phase4_emergency_priority.py    # Emergency vehicle priority
├── phase4_signal_timing.py         # Signal timing optimization
├── phase5_csv_export.py            # CSV export functionality
├── phase6_live_monitor.py          # Live camera monitoring
├── test_backend.py                 # Backend tests
├── yolov8n.pt                      # YOLOv8 nano model
├── templates/
│   └── index.html                  # Dashboard HTML
├── static/
│   ├── css/
│   │   └── style.css              # Dashboard styling
│   └── js/
│       └── dashboard.js           # Dashboard JavaScript
├── uploads/                        # Uploaded videos
├── outputs/                        # Analysis reports (CSV)
└── __pycache__/                   # Python cache
```

## 🎯 Technical Details

### Vehicle Detection
- **Model**: YOLOv8 Nano (yolov8n.pt)
- **Classes**: Car (2), Motorcycle (3), Bus (5), Truck (7)
- **Tracker**: ByteTrack for efficient multi-object tracking
- **Confidence**: 0.5 threshold for accurate detection
- **Validation**: Size, aspect ratio, and speed validation

### Performance Optimizations
- Frame skipping (processes every 3rd frame)
- Image resizing (60% scale) for faster inference
- Maximum frame limit (200 frames)
- Efficient tracking algorithms
- Minimal memory footprint

### Speed Calculation
```python
speed (km/h) = distance (pixels) × PIXEL_TO_METER × FPS × 3.6
```
- Realistic speed validation (0-120 km/h)
- Moving average over 5 frames for stability
- Adjusted for frame skipping

### Congestion Levels
- **SMOOTH**: ≤5 vehicles per lane
- **MODERATE**: 6-12 vehicles per lane
- **HEAVY**: >12 vehicles per lane

## 🔧 Configuration

### Adjusting Lane Divisions
Edit `analytics_engine.py`:
```python
LANES = {
    "Lane 1": (0, FRAME_WIDTH // 3),
    "Lane 2": (FRAME_WIDTH // 3, 2 * FRAME_WIDTH // 3),
    "Lane 3": (2 * FRAME_WIDTH // 3, FRAME_WIDTH)
}
```

### Performance Tuning
```python
SKIP_FRAMES = 3        # Process every Nth frame
MAX_FRAMES = 200       # Maximum frames to process
RESIZE_SCALE = 0.6     # Image resize scale
```

## 📊 Example Output

### Console Output
```
🤖 Loading YOLOv8 model...
🔄 Processing video: traffic_video.mp4
⚡ Speed optimizations: Skip 3 frames, Max 200 frames, Scale 0.6
   Processing frame 20/200...
   Processing frame 40/200...
✅ Analysis complete! Total vehicles: 35
   Lane 1: 12 vehicles, Avg Speed: 45 km/h, Status: MODERATE
   Lane 2: 15 vehicles, Avg Speed: 38 km/h, Status: HEAVY
   Lane 3: 8 vehicles, Avg Speed: 52 km/h, Status: MODERATE
📊 Report saved: outputs/traffiq_report_1772014397.csv
```

### CSV Report
```csv
Lane,Vehicle_Count,Average_Speed,Congestion_Level
Lane 1,12,45,MODERATE
Lane 2,15,38,HEAVY
Lane 3,8,52,MODERATE
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the project
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👨‍💻 Author

**Your Name**
- GitHub: [@yourusername](https://github.com/yourusername)

## 🙏 Acknowledgments

- [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) - Object detection framework
- [Flask](https://flask.palletsprojects.com/) - Web framework
- [Chart.js](https://www.chartjs.org/) - Data visualization
- [OpenCV](https://opencv.org/) - Computer vision library

## 🐛 Known Issues

- Cricket/sports videos are now properly rejected with validation
- First run may be slow due to model loading
- Large videos may require increased MAX_FRAMES limit

## 🚀 Future Enhancements

- [ ] Real-time RTSP camera support
- [ ] Multi-intersection analysis
- [ ] Historical data tracking
- [ ] Advanced ML models for vehicle classification
- [ ] Emergency vehicle detection with priority
- [ ] Weather-based traffic analysis
- [ ] Integration with traffic light systems

## 📞 Support

If you encounter any issues or have questions, please open an issue on GitHub.

---

Made with ❤️ using Python, YOLOv8, and AI
