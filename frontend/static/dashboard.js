// frontend/static/dashboard.js

(function () {
  // Support both old and new IDs
const fraudCanvas =
    document.getElementById("fraudDonut") || // your current ID
    document.getElementById("fraudChart");   // fallback

const merchantCanvas =
    document.getElementById("merchantBar") || // your current ID
    document.getElementById("merchantChart"); // fallback

const timeCanvas =
    document.getElementById("timeLine") ||    // if you used this
    document.getElementById("timeChart");     // or old ID

if (!fraudCanvas || !merchantCanvas || !timeCanvas) {
    console.warn("One or more dashboard canvases not found.");
    // We still continue if at least one exists
}

let fraudChart = null;
let merchantChart = null;
let timeChart = null;

async function loadSummary() {
    const resp = await fetch("/api/summary");
    if (!resp.ok) {
    throw new Error("Failed to load /api/summary: " + resp.status);
    }
    return resp.json();
}

function buildFraudChart(ctx, fraud_counts) {
    const fraud = fraud_counts.fraud || 0;
    const legit = fraud_counts.legit || 0;

    if (!ctx) return;
    if (fraudChart) fraudChart.destroy();

    fraudChart = new Chart(ctx, {
    type: "doughnut",
    data: {
        labels: ["Fraud", "Legit"],
        datasets: [
        {
            data: [fraud, legit],
        },
        ],
    },
    options: {
        responsive: true,
        plugins: {
        legend: { position: "bottom" },
        },
    },
    });
}

function buildMerchantChart(ctx, merchant_counts) {
    if (!ctx) return;

    const labels = Object.keys(merchant_counts || {});
    const values = labels.map((m) => merchant_counts[m]);

    if (merchantChart) merchantChart.destroy();

    merchantChart = new Chart(ctx, {
    type: "bar",
    data: {
        labels,
        datasets: [
        {
            label: "Transactions",
            data: values,
        },
        ],
    },
    options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: {
        x: { ticks: { autoSkip: false, maxRotation: 45, minRotation: 0 } },
        y: { beginAtZero: true },
        },
    },
    });
}

function buildTimeChart(ctx, timeseries) {
    if (!ctx) return;

    const labels = (timeseries && timeseries.labels) || [];
    const values = (timeseries && timeseries.counts) || [];

    if (timeChart) timeChart.destroy();

    timeChart = new Chart(ctx, {
    type: "line",
    data: {
        labels,
        datasets: [
        {
            label: "Transactions",
            data: values,
            fill: false,
        },
        ],
    },
    options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: {
        y: { beginAtZero: true },
        },
    },
    });
}

async function initDashboard() {
    try {
    if (typeof showLoading === "function") {
        showLoading("Loading charts…");
    }

    const data = await loadSummary();

    if (fraudCanvas) {
        buildFraudChart(
        fraudCanvas.getContext("2d"),
        data.fraud_counts || {}
        );
    }
    if (merchantCanvas) {
        buildMerchantChart(
        merchantCanvas.getContext("2d"),
        data.merchant_counts || {}
        );
    }
    if (timeCanvas) {
        buildTimeChart(
        timeCanvas.getContext("2d"),
        data.timeseries || {}
        );
    }
    } catch (err) {
    console.error("Error loading dashboard:", err);
    alert("Could not load dashboard charts. Check console for details.");
    } finally {
    if (typeof hideLoading === "function") {
        hideLoading();
    }
    }
    
}

document.addEventListener("DOMContentLoaded", initDashboard);
})();
