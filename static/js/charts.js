/* ============================================================
   charts.js – Antigravity Health Monitor
   Real-time vital graphs (Chart.js) + card interactions
   ============================================================ */

// ── Chart.js global defaults ───────────────────────────────────
Chart.defaults.color = 'rgba(255,255,255,0.45)';
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.font.size = 10;

// ── State ──────────────────────────────────────────────────────
const MAX_POINTS = 20;
let monitoringInterval = null;
let isMonitoring = false;

const vitalData = {
    labels: [],
    heart_rate: [],
    spo2: [],
    temperature: [],
    bp: [],
};

// ── Gradient helpers ───────────────────────────────────────────
function createGradient(ctx, r, g, b) {
    const gradient = ctx.createLinearGradient(0, 0, 0, 90);
    gradient.addColorStop(0, `rgba(${r},${g},${b}, 0.35)`);
    gradient.addColorStop(1, `rgba(${r},${g},${b}, 0.0)`);
    return gradient;
}

// ── Shared chart config factory ────────────────────────────────
function makeChart(canvasId, label, r, g, b) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label,
                data: [],
                borderColor: `rgba(${r},${g},${b}, 1)`,
                backgroundColor: createGradient(ctx, r, g, b),
                borderWidth: 2,
                pointRadius: 0,
                pointHoverRadius: 4,
                pointHoverBackgroundColor: `rgba(${r},${g},${b}, 1)`,
                fill: true,
                tension: 0.4,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(10,14,26,0.85)',
                    borderColor: 'rgba(255,255,255,0.1)',
                    borderWidth: 1,
                    titleFont: { weight: '600' },
                    padding: 10,
                    cornerRadius: 8,
                },
            },
            scales: {
                x: {
                    display: false,
                    grid: { display: false },
                },
                y: {
                    display: false,
                    grid: { display: false },
                },
            },
            interaction: { intersect: false, mode: 'index' },
            animation: { duration: 600, easing: 'easeOutQuart' },
        },
    });
}

// ── Initialise charts ──────────────────────────────────────────
const hrChart = makeChart('hrChart', 'Heart Rate', 251, 113, 133);
const spo2Chart = makeChart('spo2Chart', 'SpO2', 34, 211, 238);
const tempChart = makeChart('tempChart', 'Temp', 251, 191, 36);
const bpChart = makeChart('bpChart', 'BP', 129, 140, 248);

// ── SVG gradient for score ring ────────────────────────────────
(function addScoreGradient() {
    const svg = document.querySelector('.score-ring');
    if (!svg) return;
    const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
    const grad = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
    grad.setAttribute('id', 'scoreGradient');
    grad.setAttribute('x1', '0%'); grad.setAttribute('y1', '0%');
    grad.setAttribute('x2', '100%'); grad.setAttribute('y2', '100%');
    const s1 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
    s1.setAttribute('offset', '0%'); s1.setAttribute('stop-color', '#6366f1');
    const s2 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
    s2.setAttribute('offset', '100%'); s2.setAttribute('stop-color', '#06b6d4');
    grad.appendChild(s1); grad.appendChild(s2);
    defs.appendChild(grad);
    svg.insertBefore(defs, svg.firstChild);
    document.getElementById('scoreRingFill').setAttribute('stroke', 'url(#scoreGradient)');
})();

// ── Push data to a chart ───────────────────────────────────────
function pushToChart(chart, label, value) {
    chart.data.labels.push(label);
    chart.data.datasets[0].data.push(value);
    if (chart.data.labels.length > MAX_POINTS) {
        chart.data.labels.shift();
        chart.data.datasets[0].data.shift();
    }
    chart.update('none');  // skip animation for perf on rapid updates
}

// ── Update health score ring ───────────────────────────────────
function updateScoreRing(score) {
    const el = document.getElementById('healthScoreValue');
    const ring = document.getElementById('scoreRingFill');
    el.textContent = score;

    // circumference = 2πr = 2·π·85 ≈ 534
    const circumference = 534;
    const offset = circumference - (score / 100) * circumference;
    ring.style.strokeDashoffset = offset;
}

// ── Condition badge class ──────────────────────────────────────
function updateConditionBadge(condition, score) {
    const badge = document.getElementById('conditionBadge');
    const text = document.getElementById('conditionText');
    text.textContent = condition;

    badge.classList.remove('status-good', 'status-warn', 'status-danger');
    if (score >= 65) badge.classList.add('status-good');
    else if (score >= 35) badge.classList.add('status-warn');
    else badge.classList.add('status-danger');
}

// ── Value colouring ────────────────────────────────────────────
function colorValue(elementId, value, goodRange) {
    const el = document.getElementById(elementId);
    el.classList.remove('val-good', 'val-warn', 'val-danger');
    if (value >= goodRange[0] && value <= goodRange[1]) el.classList.add('val-good');
    else if (Math.abs(value - goodRange[0]) <= 15 || Math.abs(value - goodRange[1]) <= 15) el.classList.add('val-warn');
    else el.classList.add('val-danger');
}

// ── Insight text ───────────────────────────────────────────────
function updateInsight(elementId, value, avgDiff) {
    const el = document.getElementById(elementId);
    const dir = avgDiff >= 0 ? 'higher' : 'lower';
    const pct = Math.abs(avgDiff).toFixed(1);
    if (Math.abs(avgDiff) < 0.5) {
        el.textContent = `Right on your average.`;
    } else {
        el.textContent = `This is ${pct}% ${dir} than your average.`;
    }
}

// ── Probability bars ───────────────────────────────────────────
function updateProbBars(probMap) {
    const container = document.getElementById('probBars');
    // Sort by value desc
    const sorted = Object.entries(probMap).sort((a, b) => b[1] - a[1]);

    const barColors = {
        'normal': '#10b981',
        'stress': '#f59e0b',
        'cardiac_issue': '#f43f5e',
        'hypertension': '#ef4444',
        'respiratory_issue': '#06b6d4',
        'critical_respiratory': '#ec4899',
        'infection': '#f97316',
        'hypothermia': '#3b82f6',
        'shock': '#8b5cf6',
    };

    let html = '';
    for (const [label, pct] of sorted) {
        const color = barColors[label] || '#6366f1';
        const displayLabel = label.replace(/_/g, ' ');
        html += `
            <div class="prob-bar-row">
                <span class="prob-bar-label">${displayLabel}</span>
                <div class="prob-bar-track">
                    <div class="prob-bar-fill" style="width: ${pct}%; background: ${color};"></div>
                </div>
                <span class="prob-bar-value">${pct}%</span>
            </div>`;
    }
    container.innerHTML = html;
}

// ── Flash card shimmer ─────────────────────────────────────────
function flashCard(cardId) {
    const card = document.getElementById(cardId);
    if (!card) return;
    card.classList.add('updating');
    setTimeout(() => card.classList.remove('updating'), 1500);
}

// ── Fetch vitals from API ──────────────────────────────────────
async function fetchVitals() {
    try {
        const res = await fetch('/api/vitals');
        if (!res.ok) throw new Error('Network error');
        const d = await res.json();

        const ts = d.timestamp || new Date().toLocaleTimeString();

        // Values
        document.getElementById('hrValue').textContent = d.heart_rate;
        document.getElementById('spo2Value').textContent = d.spo2;
        document.getElementById('tempValue').textContent = d.temperature;
        document.getElementById('bpValue').textContent = d.bp;

        // Colour code
        colorValue('hrValue', d.heart_rate, [60, 100]);
        colorValue('spo2Value', d.spo2, [95, 100]);
        colorValue('tempValue', d.temperature, [36.1, 37.5]);
        colorValue('bpValue', d.bp, [90, 140]);

        // Insights
        updateInsight('hrInsight', d.heart_rate, d.comparisons.hr_diff);
        updateInsight('spo2Insight', d.spo2, d.comparisons.spo2_diff);
        updateInsight('tempInsight', d.temperature, d.comparisons.temp_diff);
        updateInsight('bpInsight', d.bp, d.comparisons.bp_diff);

        // Charts
        pushToChart(hrChart, ts, d.heart_rate);
        pushToChart(spo2Chart, ts, d.spo2);
        pushToChart(tempChart, ts, d.temperature);
        pushToChart(bpChart, ts, d.bp);

        // Score
        updateScoreRing(d.health_score);
        updateConditionBadge(d.condition, d.health_score);
        document.getElementById('predictionText').textContent = d.prediction;

        // Probability bars
        if (d.prob_map) updateProbBars(d.prob_map);

        // Shimmer
        flashCard('hrCard');
        flashCard('spo2Card');
        flashCard('tempCard');
        flashCard('bpCard');

    } catch (err) {
        console.error('Fetch vitals error:', err);
    }
}

// ── Load history on page load ──────────────────────────────────
async function loadHistory() {
    try {
        const res = await fetch('/api/history');
        if (!res.ok) return;
        const data = await res.json();
        for (const d of data) {
            const ts = d.timestamp || '';
            pushToChart(hrChart, ts, d.heart_rate);
            pushToChart(spo2Chart, ts, d.spo2);
            pushToChart(tempChart, ts, d.temperature);
            pushToChart(bpChart, ts, d.bp);
        }
        // Show last values
        if (data.length > 0) {
            const last = data[data.length - 1];
            document.getElementById('hrValue').textContent = last.heart_rate;
            document.getElementById('spo2Value').textContent = last.spo2;
            document.getElementById('tempValue').textContent = last.temperature;
            document.getElementById('bpValue').textContent = last.bp;
            if (last.health_score != null) updateScoreRing(last.health_score);
        }
    } catch (e) { /* ignore */ }
}

// ── Toggle monitoring ──────────────────────────────────────────
function toggleMonitoring() {
    const btn = document.getElementById('startMonitorBtn');
    const btnText = document.getElementById('monitorBtnText');
    const badge = document.getElementById('monitoringBadge');

    if (isMonitoring) {
        clearInterval(monitoringInterval);
        monitoringInterval = null;
        isMonitoring = false;
        btnText.textContent = 'Start Monitoring';
        badge.classList.remove('active');
        btn.querySelector('svg').innerHTML = '<polygon points="5 3 19 12 5 21 5 3"/>';
    } else {
        isMonitoring = true;
        btnText.textContent = 'Stop Monitoring';
        badge.classList.add('active');
        btn.querySelector('svg').innerHTML = '<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>';
        fetchVitals();  // immediate first tick
        monitoringInterval = setInterval(fetchVitals, 4000);  // every 4 s
    }
}

// ── Manual Modal ───────────────────────────────────────────────
function openManualModal() {
    document.getElementById('manualModal').classList.add('active');
    document.getElementById('manualResult').style.display = 'none';
    // Init colors
    syncManualInput('hr'); syncManualInput('spo2');
    syncManualInput('temp'); syncManualInput('bp');
}

function closeManualModal() {
    document.getElementById('manualModal').classList.remove('active');
}

function colorCodeNumber(inputEl, value, goodRange) {
    inputEl.classList.remove('val-good-input', 'val-warn-input', 'val-danger-input');
    if (value >= goodRange[0] && value <= goodRange[1]) inputEl.classList.add('val-good-input');
    else if (Math.abs(value - goodRange[0]) <= 15 || Math.abs(value - goodRange[1]) <= 15) inputEl.classList.add('val-warn-input');
    else inputEl.classList.add('val-danger-input');
}

function syncManualInput(id) {
    const numEl = document.getElementById(`manual_${id}_num`);
    const sliderEl = document.getElementById(`manual_${id}`);

    if (document.activeElement === numEl) {
        sliderEl.value = numEl.value;
    } else {
        numEl.value = sliderEl.value;
    }

    const val = parseFloat(numEl.value);
    if (id === 'hr') colorCodeNumber(numEl, val, [60, 100]);
    if (id === 'spo2') colorCodeNumber(numEl, val, [95, 100]);
    if (id === 'temp') colorCodeNumber(numEl, val, [36.1, 37.5]);
    if (id === 'bp') colorCodeNumber(numEl, val, [90, 140]);
}

async function submitManualVitals() {
    const btn = document.getElementById('manualSubmitBtn');
    btn.disabled = true;
    btn.querySelector('span').textContent = "Predicting...";

    const hr = document.getElementById('manual_hr').value;
    const spo2 = document.getElementById('manual_spo2').value;
    const temp = document.getElementById('manual_temp').value;
    const bp = document.getElementById('manual_bp').value;

    try {
        const res = await fetch('/api/predict_manual', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                heart_rate: hr,
                spo2: spo2,
                temperature: temp,
                bp: bp
            })
        });

        if (!res.ok) throw new Error('Network error');
        const d = await res.json();

        // Show result card inside modal
        const resultCard = document.getElementById('manualResult');
        resultCard.style.display = 'flex';

        const scoreEl = document.getElementById('mrScore');
        scoreEl.textContent = d.health_score;
        document.getElementById('mrDiagnosis').textContent = d.prediction;

        scoreEl.className = 'score-number'; // reset base styles if any
        if (d.health_score >= 65) scoreEl.classList.add('val-good');
        else if (d.health_score >= 35) scoreEl.classList.add('val-warn');
        else scoreEl.classList.add('val-danger');

        // Update main dashboard stats so it matches the manual reading
        document.getElementById('hrValue').textContent = d.heart_rate;
        document.getElementById('spo2Value').textContent = d.spo2;
        document.getElementById('tempValue').textContent = d.temperature;
        document.getElementById('bpValue').textContent = d.bp;

        colorValue('hrValue', d.heart_rate, [60, 100]);
        colorValue('spo2Value', d.spo2, [95, 100]);
        colorValue('tempValue', d.temperature, [36.1, 37.5]);
        colorValue('bpValue', d.bp, [90, 140]);

        updateScoreRing(d.health_score);
        updateConditionBadge(d.condition, d.health_score);
        document.getElementById('predictionText').textContent = d.prediction;
        if (d.prob_map) updateProbBars(d.prob_map);

        pushToChart(hrChart, d.timestamp, d.heart_rate);
        pushToChart(spo2Chart, d.timestamp, d.spo2);
        pushToChart(tempChart, d.timestamp, d.temperature);
        pushToChart(bpChart, d.timestamp, d.bp);

        flashCard('hrCard'); flashCard('spo2Card'); flashCard('tempCard'); flashCard('bpCard');

    } catch (err) {
        console.error('Manual submit error:', err);
    } finally {
        btn.disabled = false;
        btn.querySelector('span').textContent = "Predict";
    }
}

// ── Init ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadHistory();
    // Auto-start if user wants (uncomment below)
    // toggleMonitoring();
});
