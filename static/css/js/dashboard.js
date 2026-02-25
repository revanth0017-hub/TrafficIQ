/*
 Phase 7.3 – Dashboard Integration
 Fetch analytics JSON from Flask
 Render cards + charts dynamically
*/

let lanePieChart = null;
let speedBarChart = null;

// Fetch analytics from backend
async function loadAnalytics() {
    try {
        const response = await fetch("/api/analytics");
        const data = await response.json();

        // -------- UPDATE SUMMARY CARDS --------
        document.getElementById("totalVehicles").innerText = data.total_vehicles;
        document.getElementById("congestionLevel").innerText = data.overall_congestion;
        document.getElementById("signalTime").innerText = data.recommended_signal_time;

        const lanes = Object.keys(data.lanes);
        const vehicleCounts = lanes.map(l => data.lanes[l].count);
        const avgSpeeds = lanes.map(l => data.lanes[l].avg_speed);

        // -------- PIE CHART (LANE DISTRIBUTION) --------
        if (lanePieChart) lanePieChart.destroy();
        lanePieChart = new Chart(document.getElementById("lanePie"), {
            type: "pie",
            data: {
                labels: lanes,
                datasets: [{
                    data: vehicleCounts,
                    backgroundColor: ["#38bdf8", "#22c55e", "#facc15"]
                }]
            },
            options: {
                plugins: {
                    legend: { labels: { color: "#e5e7eb" } }
                }
            }
        });

        // -------- BAR CHART (AVG SPEED) --------
        if (speedBarChart) speedBarChart.destroy();
        speedBarChart = new Chart(document.getElementById("speedBar"), {
            type: "bar",
            data: {
                labels: lanes,
                datasets: [{
                    label: "Avg Speed (km/h)",
                    data: avgSpeeds,
                    backgroundColor: "#22d3ee"
                }]
            },
            options: {
                scales: {
                    x: { ticks: { color: "#e5e7eb" } },
                    y: { ticks: { color: "#e5e7eb" } }
                },
                plugins: {
                    legend: { labels: { color: "#e5e7eb" } }
                }
            }
        });

    } catch (err) {
        console.error("Analytics load failed:", err);
    }
}

// Load analytics on page load
window.onload = loadAnalytics;
