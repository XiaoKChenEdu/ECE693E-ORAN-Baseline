const REFRESH_MS = 2000;
const colors = {
  streaming: "#ef4444", // red-500
  gaming: "#f59e0b",    // amber-500
  texting: "#10b981",   // emerald-500
  default: "#3b82f6",   // blue-500
  grid: "rgba(148, 163, 184, 0.1)",
  text: "#94a3b8"
};

const elements = {
  statusDot: document.getElementById("statusDot"),
  statusLabel: document.getElementById("statusLabel"),
  deviceCount: document.getElementById("deviceCount"),
  ricModeLabel: document.getElementById("ricModeLabel"),
  
  allocationBar: document.getElementById("allocationBar"),
  allocationLegend: document.getElementById("allocationLegend"),
  totalUtilization: document.getElementById("totalUtilization"),
  
  totalThroughput: document.getElementById("totalThroughput"),
  latencyGap: document.getElementById("latencyGap"),
  jitterGap: document.getElementById("jitterGap"),
  
  deviceGrid: document.getElementById("deviceGrid"),
  template: document.getElementById("deviceCardTemplate"),
};

const axisConfig = {
  throughputMin: Number(document.body.dataset.throughputMin || 0),
  throughputMax: Number(document.body.dataset.throughputMax || 1500),
  latencyMin: Number(document.body.dataset.latencyMin || 0),
  latencyMax: Number(document.body.dataset.latencyMax || 300),
};

const commonChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  parsing: false,
  interaction: { mode: "nearest", intersect: false },
  plugins: {
    legend: { 
      display: true, 
      position: 'top',
      align: 'center',
      labels: { 
        color: colors.text, 
        usePointStyle: true, 
        boxWidth: 8,
        padding: 30,
        font: {
          size: 11,
          family: "system-ui, -apple-system, sans-serif",
          weight: 500
        }
      } 
    },
    tooltip: {
      backgroundColor: 'rgba(15, 23, 42, 0.9)',
      titleColor: '#f8fafc',
      bodyColor: '#cbd5e1',
      borderColor: 'rgba(148, 163, 184, 0.1)',
      borderWidth: 1,
      padding: 10,
      cornerRadius: 8,
      displayColors: true
    }
  },
  scales: {
    x: {
      type: "linear",
      display: false, // Hide x-axis labels for cleaner look
      grid: { display: false }
    },
    y: {
      grid: { color: colors.grid, borderDash: [4, 4] },
      ticks: { color: colors.text, font: { size: 10 } },
      border: { display: false }
    },
  },
  elements: {
    point: { radius: 0, hitRadius: 10, hoverRadius: 4 },
    line: { borderWidth: 2, tension: 0.4 } // Smooth curves
  }
};

const charts = {};

const throughputCtx = document.getElementById("throughputChart");
if (throughputCtx) {
  charts.throughput = new Chart(throughputCtx, {
    type: "line",
    data: { datasets: [] },
    options: {
      ...commonChartOptions,
      scales: {
        ...commonChartOptions.scales,
        y: {
          ...commonChartOptions.scales.y,
          suggestedMin: axisConfig.throughputMin,
          suggestedMax: axisConfig.throughputMax,
          title: { display: true, text: "Kbps", color: colors.text },
        },
      },
    },
  });
}

const allocationCtx = document.getElementById("allocationChart");
if (allocationCtx) {
  charts.allocation = new Chart(allocationCtx, {
    type: "line",
    data: { datasets: [] },
    options: {
      ...commonChartOptions,
      scales: {
        ...commonChartOptions.scales,
        y: {
          ...commonChartOptions.scales.y,
          suggestedMin: axisConfig.throughputMin,
          suggestedMax: axisConfig.throughputMax,
          title: { display: true, text: "Kbps", color: colors.text },
        },
      },
    },
  });
}

async function fetchJson(path) {
  try {
    const response = await fetch(path);
    if (!response.ok) throw new Error(`Request failed: ${path}`);
    return response.json();
  } catch (e) {
    console.error(e);
    return null;
  }
}

function formatNumber(value, digits = 1, suffix = "") {
  const num = Number(value);
  if (!Number.isFinite(num)) return `--${suffix}`;
  return `${num.toFixed(digits)}${suffix}`;
}

function updateStatus(status) {
  const connected = Boolean(status?.connected);
  elements.statusDot.classList.toggle("online", connected);
  elements.statusDot.classList.toggle("offline", !connected);
  elements.statusLabel.textContent = connected ? "Online" : "Offline";
  elements.deviceCount.textContent = status?.device_count ?? 0;

  const ricEnabled = Boolean(status?.ric_enabled);
  if (elements.ricModeLabel) {
    elements.ricModeLabel.textContent = ricEnabled ? "RIC Active" : "Monitoring";
    elements.ricModeLabel.style.color = ricEnabled ? "#38bdf8" : "#94a3b8";
  }
}

function pickColor(scenario) {
  const key = (scenario || "default").toLowerCase();
  return colors[key] || colors.default;
}

function renderAllocation(snapshot) {
  const devices = snapshot?.devices || [];
  
  // Calculate total allocated
  const totalAllocated = devices.reduce((sum, d) => sum + (d.ric_allocated_kbps || d.expected_kbps || 0), 0);

  // Calculate Total Bandwidth Utilization (Sum of min(Requested, Allocated))
  const totalUtilization = devices.reduce((sum, d) => {
      const requested = d.request_kbps || 0;
      const allocated = d.ric_allocated_kbps || d.expected_kbps || 0;
      return sum + Math.min(requested, allocated);
  }, 0);

  if (elements.totalUtilization) {
      elements.totalUtilization.textContent = `${formatNumber(totalUtilization, 0)} Kbps`;
  }

  // Update Stats
  elements.totalThroughput.textContent = `${formatNumber(totalAllocated, 0)} Kbps`;
  elements.latencyGap.textContent = `${formatNumber(snapshot?.avg_latency_ms || 0, 0)} ms`;
  elements.jitterGap.textContent = `${formatNumber(snapshot?.jitter_gap_ms || 0, 0)} ms`;

  // Clear previous allocation
  if (elements.allocationBar) elements.allocationBar.innerHTML = '';
  if (elements.allocationLegend) elements.allocationLegend.innerHTML = '';

  if (!devices.length) {
    return;
  }

  // Sort devices by ID for consistent ordering
  devices.sort((a, b) => a.device_id.localeCompare(b.device_id));

  const deviceColors = [
    "#ef4444", "#f59e0b", "#10b981", "#3b82f6", 
    "#8b5cf6", "#ec4899", "#06b6d4", "#84cc16"
  ];

  devices.forEach((device, index) => {
    const color = deviceColors[index % deviceColors.length];
    
    // Calculate share based on allocation vs total allocation
    let sharePct = 0;
    const allocated = device.ric_allocated_kbps || device.expected_kbps || 0;
    
    if (totalAllocated > 0) {
        sharePct = (allocated / totalAllocated) * 100;
    }
    
    // Create Bar Segment
    if (elements.allocationBar) {
      const segment = document.createElement("div");
      segment.className = "resource-segment";
      segment.style.width = `${sharePct}%`;
      segment.style.backgroundColor = color;
      segment.title = `${device.device_id}: ${formatNumber(sharePct, 1)}%`;
      elements.allocationBar.appendChild(segment);
    }

    // Create Legend Item
    if (elements.allocationLegend) {
      const legendItem = document.createElement("div");
      legendItem.className = "legend-item";
      legendItem.innerHTML = `
        <div class="legend-dot" style="background-color: ${color}"></div>
        <span>${device.device_id}: <strong style="color: var(--text-primary)">${formatNumber(sharePct, 1)}%</strong></span>
      `;
      elements.allocationLegend.appendChild(legendItem);
    }
  });
}

function buildMetric(label, value, sub) {
  const item = document.createElement("div");
  item.className = "metric-item";
  item.innerHTML = `
    <span class="metric-label">${label}</span>
    <span class="metric-value">${value}</span>
    ${sub ? `<span class="metric-sub">${sub}</span>` : ''}
  `;
  return item;
}

function getBadgeClass(scenario) {
  switch ((scenario || "").toLowerCase()) {
    case 'streaming': return 'badge-streaming';
    case 'gaming': return 'badge-gaming';
    case 'texting': return 'badge-texting';
    default: return 'badge-default';
  }
}

async function fetchHistories(deviceIds) {
  const results = await Promise.all(
    deviceIds.map((id) => fetchJson(`/api/history/${id}`))
  );
  return deviceIds.reduce((acc, id, index) => {
    acc[id] = results[index] || [];
    return acc;
  }, {});
}

function updateCharts(histories, devices, allocationMap) {
  const throughputDatasets = [];
  const allocationDatasets = [];

  Object.entries(histories).forEach(([deviceId, samples]) => {
    if (!samples.length) return;
    const scenario =
      devices[deviceId]?.scenario ||
      devices[deviceId]?.device_type ||
      "default";
    const color = pickColor(scenario);
    const recentSamples = samples.slice(-30); // Show more history
    
    // Use raw throughput for cleaner visualization
    const throughputPoints = recentSamples.map((sample, index) => ({
      x: index,
      y: Number(sample.throughput || 0) / 1000,
    }));
    
    const allocationPoints = recentSamples.map((sample, index) => ({
      x: index,
      y: Number(sample.ric_allocated_kbps || sample.expected_kbps || 0),
    }));

    throughputDatasets.push({
      label: deviceId,
      data: throughputPoints,
      borderColor: color,
      backgroundColor: color,
      borderWidth: 2,
      fill: false,
      tension: 0.4,
    });

    allocationDatasets.push({
      label: deviceId,
      data: allocationPoints,
      borderColor: color,
      backgroundColor: color,
      borderWidth: 2,
      fill: false,
      tension: 0.4,
    });
  });

  if (charts.throughput) {
    charts.throughput.data.datasets = throughputDatasets;
    charts.throughput.update("none");
  }
  
  if (charts.allocation) {
    charts.allocation.data.datasets = allocationDatasets;
    charts.allocation.update("none");
  }
}



async function refresh() {
  try {
    const [status, devicesMap] = await Promise.all([
      fetchJson("/api/status"),
      fetchJson("/api/devices"),
    ]);

    // If status endpoint doesn't exist, mock it from devices
    const deviceList = Object.values(devicesMap || {});
    const mockStatus = status || {
      connected: true,
      device_count: deviceList.length,
      ric_enabled: true // Assume true or fetch from somewhere else if needed
    };

    updateStatus(mockStatus);

    // Fetch snapshot (or build it)
    const snapshot = await fetchJson("/api/resources");
    if (snapshot) {
      renderAllocation(snapshot);
      
      // Update Device Grid
      if (snapshot.devices && snapshot.devices.length > 0) {
        const histories = await fetchHistories(snapshot.devices.map(d => d.device_id));
        
        // Map for chart updates
        const devMap = {};
        snapshot.devices.forEach(d => devMap[d.device_id] = d);
        updateCharts(histories, devMap, {});

        // Remove stale devices
        const currentIds = new Set(snapshot.devices.map(d => d.device_id));
        Array.from(elements.deviceGrid.children).forEach(card => {
          if (card.dataset.deviceId && !currentIds.has(card.dataset.deviceId)) {
            card.remove();
          }
        });

        // Remove empty state if devices exist
        const emptyState = elements.deviceGrid.querySelector('.empty-state');
        if (emptyState) emptyState.remove();

        snapshot.devices.forEach(device => {
          let card = elements.deviceGrid.querySelector(`[data-device-id="${device.device_id}"]`);
          
          if (!card) {
            const clone = elements.template.content.cloneNode(true);
            card = clone.querySelector(".device-card");
            card.dataset.deviceId = device.device_id;
            elements.deviceGrid.appendChild(card);
          }
          
          // Header
          card.querySelector("[data-field=name]").textContent = device.device_id;
          card.querySelector("[data-field=subtitle]").textContent = `${device.scenario_label || device.device_type} • ${device.priority}`;
          
          const badge = card.querySelector("[data-field=badge]");
          badge.textContent = device.scenario || "Unknown";
          badge.className = `device-badge ${getBadgeClass(device.scenario)}`;

          // Metrics
          const metrics = card.querySelector("[data-field=metrics]");
          metrics.innerHTML = ''; // Clear metrics to rebuild them
          
          // Request
          metrics.appendChild(buildMetric(
            "Request", 
            `${formatNumber(device.observed_kbps, 0)} Kbps`,
            null
          ));
          
          // Allocated
          metrics.appendChild(buildMetric(
            "Allocated", 
            `${formatNumber(device.ric_allocated_kbps || device.expected_kbps, 0)} Kbps`,
            null
          ));

          // Latency
          metrics.appendChild(buildMetric(
            "Latency", 
            `${formatNumber(device.latency_ms, 0)} ms`,
            null
          ));

          // Signal
          metrics.appendChild(buildMetric(
            "Signal", 
            `${device.rssi || '--'} dBm`,
            null
          ));
        });
      } else {
        if (!elements.deviceGrid.querySelector('.empty-state')) {
           elements.deviceGrid.innerHTML = '<div class="empty-state">Waiting for devices to connect...</div>';
        }
      }
    }

  } catch (err) {
    console.error("Refresh failed", err);
    elements.statusLabel.textContent = "Connection Error";
    elements.statusDot.className = "status-dot offline";
  }
}

// Initial load
refresh();
setInterval(refresh, REFRESH_MS);
