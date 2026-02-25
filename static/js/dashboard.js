/*
 TraffIQ Dashboard - Enhanced Frontend with Advanced Analytics
 Real-time analytics visualization with comprehensive insights
*/

let lanePieChart = null;
let speedBarChart = null;
let congestionChart = null;
let speedRangeChart = null;
let isLoading = false;

// Show loading overlay
function showLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.style.display = 'flex';
    }
    isLoading = true;
}

// Hide loading overlay
function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        setTimeout(() => {
            overlay.style.display = 'none';
        }, 500);
    }
    isLoading = false;
}

// Animate counter numbers
function animateCount(element, targetValue, duration = 1000) {
    const start = 0;
    const increment = targetValue / (duration / 16);
    let current = start;

    const timer = setInterval(() => {
        current += increment;
        if (current >= targetValue) {
            element.innerText = Math.round(targetValue);
            clearInterval(timer);
        } else {
            element.innerText = Math.round(current);
        }
    }, 16);
}

// Fetch and display analytics
async function loadAnalytics() {
    try {
        const response = await fetch("/api/analytics");
        const data = await response.json();

        // -------- UPDATE SUMMARY CARDS WITH ANIMATION --------
        const totalVehiclesEl = document.getElementById("totalVehicles");
        const congestionLevelEl = document.getElementById("congestionLevel");
        const signalTimeEl = document.getElementById("signalTime");
        const severityScoreEl = document.getElementById("severityScore");
        const avgSpeedEl = document.getElementById("avgSpeed");
        const flowRateEl = document.getElementById("flowRate");

        // Animate total vehicles count
        animateCount(totalVehiclesEl, data.total_vehicles);

        // Update congestion level with color coding
        congestionLevelEl.innerText = data.overall_congestion;
        congestionLevelEl.className = 'metric-value congestion-' + data.overall_congestion.toLowerCase();

        // Animate signal time
        signalTimeEl.innerText = data.recommended_signal_time + ' sec';

        // Severity score with progress bar
        animateCount(severityScoreEl, data.severity_score);
        const severityFill = document.getElementById("severityFill");
        if (severityFill) {
            severityFill.style.width = data.severity_score + '%';
            severityFill.className = 'severity-fill severity-' + getSeverityClass(data.severity_score);
        }

        // Average speed
        avgSpeedEl.innerText = data.overall_avg_speed + ' km/h';

        // Flow rate
        flowRateEl.innerText = data.flow_rate + '/min';

        // -------- RECOMMENDATIONS --------
        const recommendationsEl = document.getElementById("recommendations");
        if (recommendationsEl && data.recommendations) {
            recommendationsEl.innerHTML = data.recommendations.map(rec => 
                `<div class="recommendation-item">${rec}</div>`
            ).join('');
        }

        // -------- TRAFFIC INSIGHTS --------
        const bottleneckLaneEl = document.getElementById("bottleneckLane");
        const videoDurationEl = document.getElementById("videoDuration");
        const trafficDensityEl = document.getElementById("trafficDensity");
        const busiestLaneEl = document.getElementById("busiestLane");

        if (bottleneckLaneEl) bottleneckLaneEl.innerText = data.bottleneck_lane || 'Balanced';
        if (videoDurationEl) videoDurationEl.innerText = data.video_duration + 's';
        if (busiestLaneEl) busiestLaneEl.innerText = data.bottleneck_lane || '-';
        
        const density = data.total_vehicles > 30 ? 'High' : data.total_vehicles > 15 ? 'Medium' : 'Low';
        if (trafficDensityEl) trafficDensityEl.innerText = density;

        // -------- LANE-WISE CARDS --------
        const laneCardsEl = document.getElementById("laneCards");
        if (laneCardsEl && data.lanes) {
            laneCardsEl.innerHTML = Object.keys(data.lanes).map(lane => {
                const laneData = data.lanes[lane];
                return `
                    <div class="lane-card">
                        <div class="lane-header">
                            <h4>${lane}</h4>
                            <span class="lane-status lane-status-${laneData.congestion.toLowerCase()}">${laneData.congestion}</span>
                        </div>
                        <div class="lane-stats">
                            <div class="lane-stat">
                                <span class="stat-label">🚗 Vehicles</span>
                                <span class="stat-value">${laneData.count}</span>
                            </div>
                            <div class="lane-stat">
                                <span class="stat-label">⚡ Avg Speed</span>
                                <span class="stat-value">${laneData.avg_speed} km/h</span>
                            </div>
                            <div class="lane-stat">
                                <span class="stat-label">📊 Score</span>
                                <span class="stat-value">${laneData.congestion_score}</span>
                            </div>
                        </div>
                        <div class="speed-range">
                            <span>Min: ${laneData.min_speed} km/h</span>
                            <span>Max: ${laneData.max_speed} km/h</span>
                        </div>
                    </div>
                `;
            }).join('');
        }

        // Extract lane data
        const lanes = Object.keys(data.lanes);
        const vehicleCounts = lanes.map(l => data.lanes[l].count);
        const avgSpeeds = lanes.map(l => data.lanes[l].avg_speed);
        const congestionScores = lanes.map(l => data.lanes[l].congestion_score);
        const minSpeeds = lanes.map(l => data.lanes[l].min_speed);
        const maxSpeeds = lanes.map(l => data.lanes[l].max_speed);

        // -------- PIE CHART (LANE DISTRIBUTION) --------
        if (lanePieChart) lanePieChart.destroy();
        
        const pieCtx = document.getElementById("lanePie");
        lanePieChart = new Chart(pieCtx, {
            type: "doughnut",
            data: {
                labels: lanes,
                datasets: [{
                    data: vehicleCounts,
                    backgroundColor: [
                        "rgba(56, 189, 248, 0.8)",
                        "rgba(34, 197, 94, 0.8)",
                        "rgba(250, 204, 21, 0.8)"
                    ],
                    borderColor: [
                        "rgba(56, 189, 248, 1)",
                        "rgba(34, 197, 94, 1)",
                        "rgba(250, 204, 21, 1)"
                    ],
                    borderWidth: 2,
                    hoverOffset: 15
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            color: "#e5e7eb",
                            font: { size: 14 },
                            padding: 20
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#38bdf8',
                        bodyColor: '#e5e7eb',
                        borderColor: '#38bdf8',
                        borderWidth: 1,
                        padding: 12,
                        displayColors: true
                    }
                },
                animation: {
                    animateRotate: true,
                    animateScale: true,
                    duration: 1500,
                    easing: 'easeInOutQuart'
                }
            }
        });

        // -------- BAR CHART (AVG SPEED) --------
        if (speedBarChart) speedBarChart.destroy();
        
        const barCtx = document.getElementById("speedBar");
        speedBarChart = new Chart(barCtx, {
            type: "bar",
            data: {
                labels: lanes,
                datasets: [{
                    label: "Average Speed (km/h)",
                    data: avgSpeeds,
                    backgroundColor: [
                        "rgba(56, 189, 248, 0.7)",
                        "rgba(34, 197, 94, 0.7)",
                        "rgba(250, 204, 21, 0.7)"
                    ],
                    borderColor: [
                        "rgba(56, 189, 248, 1)",
                        "rgba(34, 197, 94, 1)",
                        "rgba(250, 204, 21, 1)"
                    ],
                    borderWidth: 2,
                    borderRadius: 8,
                    borderSkipped: false,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    x: {
                        ticks: {
                            color: "#e5e7eb",
                            font: { size: 13 }
                        },
                        grid: {
                            color: "rgba(255, 255, 255, 0.1)",
                            drawBorder: false
                        }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: {
                            color: "#e5e7eb",
                            font: { size: 13 }
                        },
                        grid: {
                            color: "rgba(255, 255, 255, 0.1)",
                            drawBorder: false
                        }
                    }
                },
                plugins: {
                    legend: {
                        labels: {
                            color: "#e5e7eb",
                            font: { size: 14 }
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#38bdf8',
                        bodyColor: '#e5e7eb',
                        borderColor: '#38bdf8',
                        borderWidth: 1,
                        padding: 12
                    }
                },
                animation: {
                    duration: 1500,
                    easing: 'easeInOutQuart'
                }
            }
        });

        // -------- CONGESTION SCORE CHART --------
        if (congestionChart) congestionChart.destroy();
        
        const congestionCtx = document.getElementById("congestionChart");
        congestionChart = new Chart(congestionCtx, {
            type: "radar",
            data: {
                labels: lanes,
                datasets: [{
                    label: "Congestion Score",
                    data: congestionScores,
                    backgroundColor: "rgba(239, 68, 68, 0.2)",
                    borderColor: "rgba(239, 68, 68, 1)",
                    borderWidth: 2,
                    pointBackgroundColor: "rgba(239, 68, 68, 1)",
                    pointBorderColor: "#fff",
                    pointHoverBackgroundColor: "#fff",
                    pointHoverBorderColor: "rgba(239, 68, 68, 1)"
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    r: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            color: "#e5e7eb",
                            backdropColor: "transparent"
                        },
                        grid: {
                            color: "rgba(255, 255, 255, 0.1)"
                        },
                        pointLabels: {
                            color: "#e5e7eb",
                            font: { size: 13 }
                        }
                    }
                },
                plugins: {
                    legend: {
                        labels: {
                            color: "#e5e7eb",
                            font: { size: 14 }
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#ef4444',
                        bodyColor: '#e5e7eb',
                        borderColor: '#ef4444',
                        borderWidth: 1,
                        padding: 12
                    }
                },
                animation: {
                    duration: 1500,
                    easing: 'easeInOutQuart'
                }
            }
        });

        // -------- SPEED RANGE CHART --------
        if (speedRangeChart) speedRangeChart.destroy();
        
        const speedRangeCtx = document.getElementById("speedRangeChart");
        speedRangeChart = new Chart(speedRangeCtx, {
            type: "bar",
            data: {
                labels: lanes,
                datasets: [
                    {
                        label: "Min Speed (km/h)",
                        data: minSpeeds,
                        backgroundColor: "rgba(59, 130, 246, 0.7)",
                        borderColor: "rgba(59, 130, 246, 1)",
                        borderWidth: 2,
                        borderRadius: 6
                    },
                    {
                        label: "Avg Speed (km/h)",
                        data: avgSpeeds,
                        backgroundColor: "rgba(34, 197, 94, 0.7)",
                        borderColor: "rgba(34, 197, 94, 1)",
                        borderWidth: 2,
                        borderRadius: 6
                    },
                    {
                        label: "Max Speed (km/h)",
                        data: maxSpeeds,
                        backgroundColor: "rgba(249, 115, 22, 0.7)",
                        borderColor: "rgba(249, 115, 22, 1)",
                        borderWidth: 2,
                        borderRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    x: {
                        ticks: {
                            color: "#e5e7eb",
                            font: { size: 13 }
                        },
                        grid: {
                            color: "rgba(255, 255, 255, 0.1)",
                            drawBorder: false
                        }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: {
                            color: "#e5e7eb",
                            font: { size: 13 }
                        },
                        grid: {
                            color: "rgba(255, 255, 255, 0.1)",
                            drawBorder: false
                        }
                    }
                },
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            color: "#e5e7eb",
                            font: { size: 13 },
                            padding: 15
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#38bdf8',
                        bodyColor: '#e5e7eb',
                        borderColor: '#38bdf8',
                        borderWidth: 1,
                        padding: 12
                    }
                },
                animation: {
                    duration: 1500,
                    easing: 'easeInOutQuart'
                }
            }
        });

        // Hide loading overlay
        hideLoading();

        // Add success animation to cards
        document.querySelectorAll('.card').forEach((card, index) => {
            setTimeout(() => {
                card.style.animation = 'none';
                setTimeout(() => {
                    card.style.animation = '';
                }, 10);
            }, index * 100);
        });

    } catch (err) {
        console.error("Analytics load failed:", err);
        hideLoading();
        
        // Show error message
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-message';
        errorDiv.innerHTML = '⚠️ Failed to load analytics. Please try uploading a video.';
        document.querySelector('.container').insertBefore(errorDiv, document.querySelector('.cards'));
        
        setTimeout(() => errorDiv.remove(), 5000);
    }
}

// Helper function to get severity class
function getSeverityClass(score) {
    if (score < 30) return 'low';
    if (score < 70) return 'medium';
    return 'high';
}

// Handle form submission
function handleFormSubmit(event) {
    const fileInput = document.querySelector('input[type="file"]');
    if (fileInput && fileInput.files.length > 0) {
        showLoading();
    }
}

// Auto-refresh analytics every 30 seconds (optional)
let autoRefreshInterval = null;

function startAutoRefresh() {
    autoRefreshInterval = setInterval(loadAnalytics, 30000);
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
    }
}

// Initialize dashboard on page load
window.onload = function() {
    loadAnalytics();
    
    // Attach form submit handler
    const form = document.querySelector('form');
    if (form) {
        form.addEventListener('submit', handleFormSubmit);
    }
    
    // Optional: Enable auto-refresh
    // startAutoRefresh();
};

// Cleanup on page unload
window.onbeforeunload = function() {
    stopAutoRefresh();
};
