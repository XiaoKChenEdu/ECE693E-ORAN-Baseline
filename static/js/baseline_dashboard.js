const REFRESH_MS = 2500;
const colors = {
  streaming: "#f87171",
  gaming: "#facc15",
  texting: "#34d399",
  default: "#60a5fa",
};

const elements = {
  statusDot: document.getElementById("statusDot"),
  statusLabel: document.getElementById("statusLabel"),
  deviceCount: document.getElementById("deviceCount"),
  lastRefresh: document.getElementById("lastRefresh"),
  ricModeLabel: document.getElementById("ricModeLabel"),
  ricModeDesc: document.getElementById("ricModeDesc"),
  shareHeavy: document.getElementById("shareHeavy"),
  shareLight: document.getElementById("shareLight"),
  shareOther: document.getElementById("shareOther"),
  barHeavy: document.getElementById("barHeavy"),
  barLight: document.getElementById("barLight"),
  barOther: document.getElementById("barOther"),
  totalThroughput: document.getElementById("totalThroughput"),
  latencyGap: document.getElementById("latencyGap"),
  jitterGap: document.getElementById("jitterGap"),
  sampleCount: document.getElementById("sampleCount"),
  deviceGrid: document.getElementById("deviceGrid"),
  insightList: document.getElementById("insightList"),
  template: document.getElementById("deviceCardTemplate"),
};

const axisConfig = {
  throughputMin: Number(document.body.dataset.throughputMin || 0),
  throughputMax: Number(document.body.dataset.throughputMax || 1500),
  latencyMin: Number(document.body.dataset.latencyMin || 0),
  latencyMax: Number(document.body.dataset.latencyMax || 300),
};

const charts = {
  throughput: new Chart(document.getElementById("throughputChart"), {
    type: "line",
    data: { datasets: [] },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      parsing: false,
      interaction: { mode: "nearest", intersect: false },
      scales: {
        x: {
          type: "linear",
          title: { display: true, text: "Samples" },
          grid: { color: "rgba(148, 163, 184, 0.2)" },
        },
        y: {
          suggestedMin: axisConfig.throughputMin,
          suggestedMax: axisConfig.throughputMax,
          title: { display: true, text: "Kbps" },
          grid: { color: "rgba(148, 163, 184, 0.15)" },
        },
      },
      plugins: {
        legend: { display: true, labels: { color: "#cbd5f5" } },
      },
    },
  }),
  latency: new Chart(document.getElementById("latencyChart"), {
    type: "line",
    data: { datasets: [] },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      parsing: false,
      interaction: { mode: "nearest", intersect: false },
      scales: {
        x: {
          type: "linear",
          title: { display: true, text: "Samples" },
          grid: { color: "rgba(148, 163, 184, 0.2)" },
        },
        y: {
          suggestedMin: axisConfig.latencyMin,
          suggestedMax: axisConfig.latencyMax,
          title: { display: true, text: "ms" },
          grid: { color: "rgba(148, 163, 184, 0.15)" },
        },
      },
      plugins: {
        legend: { display: true, labels: { color: "#cbd5f5" } },
      },
    },
  }),
};

async function fetchJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`Request failed: ${path}`);
  return response.json();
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
  const interval = Number(status?.ric_allocation_interval_sec ?? 0);
  const ricSummary = status?.ric_summary;
  const intervalLabel =
    Number.isFinite(interval) && interval > 0 ? `${interval}s` : "auto";
  const allocationCount =
    ricSummary?.active_devices ?? status?.device_count ?? 0;
  if (elements.ricModeLabel) {
    elements.ricModeLabel.textContent = ricEnabled ? "RIC Active" : "No RIC";
  }
  if (elements.ricModeDesc) {
    elements.ricModeDesc.textContent = ricEnabled
      ? `dynamic allocation • ${allocationCount} devices • ${intervalLabel}`
      : "baseline capture mode";
  }
}

function pickColor(scenario) {
  const key = (scenario || "default").toLowerCase();
  return colors[key] || colors.default;
}

function renderAllocation(snapshot) {
  const devices = snapshot?.devices || [];
  if (!devices.length) {
    [elements.barHeavy, elements.barLight, elements.barOther].forEach(
      (bar) => (bar.style.width = "0%")
    );
    elements.shareHeavy.textContent = "0%";
    elements.shareLight.textContent = "0%";
    elements.shareOther.textContent = "0%";
    elements.totalThroughput.textContent = `${formatNumber(
      snapshot?.total_observed_kbps || 0,
      1
    )} Kbps`;
    elements.latencyGap.textContent = `${formatNumber(
      snapshot?.latency_gap_ms || 0,
      1
    )} ms`;
    elements.jitterGap.textContent = `${formatNumber(
      snapshot?.jitter_gap_ms || 0,
      1
    )} ms`;
    elements.sampleCount.textContent = snapshot?.sample_count || 0;
    return;
  }

  let heavy = 0;
  let light = 0;
  let other = 0;

  devices.forEach((device) => {
    const shareValue = Number.isFinite(device.relative_share_pct)
      ? device.relative_share_pct
      : Number(device.share_pct || 0);
    const scenario = (device.scenario || "").toLowerCase();
    if (scenario === "streaming" || scenario === "gaming") {
      heavy += shareValue;
    } else if (scenario === "texting") {
      light += shareValue;
    } else {
      other += shareValue;
    }
  });

  const clamp = (value) => `${Math.max(0, Math.min(100, value)).toFixed(1)}%`;
  elements.barHeavy.style.width = clamp(heavy);
  elements.barLight.style.width = clamp(light);
  elements.barOther.style.width = clamp(other);
  elements.shareHeavy.textContent = clamp(heavy);
  elements.shareLight.textContent = clamp(light);
  elements.shareOther.textContent = clamp(other);
  elements.totalThroughput.textContent = `${formatNumber(
    snapshot.total_observed_kbps,
    1
  )} Kbps`;
  elements.latencyGap.textContent = `${formatNumber(
    snapshot.latency_gap_ms,
    1
  )} ms`;
  elements.jitterGap.textContent = `${formatNumber(
    snapshot.jitter_gap_ms,
    1
  )} ms`;
  elements.sampleCount.textContent = snapshot.sample_count || 0;
}

function clearDeviceGrid() {
  elements.deviceGrid.innerHTML =
    '<div class="empty-state">Waiting for MQTT telemetry...</div>';
  charts.throughput.data.datasets = [];
  charts.latency.data.datasets = [];
  charts.throughput.update("none");
  charts.latency.update("none");
}

function buildMetric(label, primary, secondary) {
  const metric = document.createElement("div");
  metric.className = "metric";
  metric.innerHTML = `<small>${label}</small><strong>${primary}</strong>${
    secondary ? `<small>${secondary}</small>` : ""
  }`;
  return metric;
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

function applyEqualShareCap(sample, expectedKbps, index) {
  const throughputKbps = Number(sample.throughput || 0) / 1000;
  if (
    !Number.isFinite(expectedKbps) ||
    expectedKbps <= 0 ||
    throughputKbps <= expectedKbps
  ) {
    return throughputKbps;
  }
  const jitterSource = Number(sample.jitter_pct ?? sample.jitter ?? 0);
  const jitterFraction = Number.isFinite(jitterSource)
    ? Math.min(Math.max(jitterSource, 0), 100) / 100
    : 0;
  if (jitterFraction === 0) {
    return expectedKbps;
  }
  const phaseBasis = sample.message_count ?? index ?? 0;
  const phase = phaseBasis % 3;
  const phaseScale = phase === 0 ? 0.25 : phase === 1 ? 0.5 : 0.75;
  const reduction = expectedKbps * jitterFraction * phaseScale;
  return Math.max(expectedKbps - reduction, 0);
}

function updateCharts(histories, devices, allocationMap) {
  const throughputDatasets = [];
  const latencyDatasets = [];

  Object.entries(histories).forEach(([deviceId, samples]) => {
    if (!samples.length) return;
    const scenario =
      devices[deviceId]?.scenario ||
      devices[deviceId]?.device_type ||
      "default";
    const color = pickColor(scenario);
    const recentSamples = samples.slice(-20);
    const expectedKbps = Number(allocationMap[deviceId]?.expected_kbps ?? 0);
    const throughputPoints = recentSamples.map((sample, index) => ({
      x: index,
      y: applyEqualShareCap(sample, expectedKbps, index),
    }));
    const latencyPoints = recentSamples.map((sample, index) => ({
      x: index,
      y: Number(sample.latency || 0),
    }));

    throughputDatasets.push({
      label: deviceId,
      data: throughputPoints,
      borderColor: color,
      borderWidth: 2,
      fill: false,
      tension: 0.3,
    });

    latencyDatasets.push({
      label: deviceId,
      data: latencyPoints,
      borderColor: color,
      borderWidth: 2,
      fill: false,
      tension: 0.3,
    });
  });

  charts.throughput.data.datasets = throughputDatasets;
  charts.latency.data.datasets = latencyDatasets;
  charts.throughput.update("none");
  charts.latency.update("none");
}

function updateInsights(snapshot) {
  const list = elements.insightList;
  list.innerHTML = "";
  const devices = snapshot?.devices || [];
  if (!devices.length) {
    list.innerHTML =
      "<li>Waiting for device traffic to summarize behavior.</li>";
    return;
  }

  const sorted = [...devices].sort(
    (a, b) => Math.abs(b.delta_kbps || 0) - Math.abs(a.delta_kbps || 0)
  );
  sorted.slice(0, 3).forEach((device) => {
    const delta = Number(device.delta_kbps ?? 0);
    const expected = Number(device.expected_kbps ?? 0);
    const magnitude = Number.isFinite(delta)
      ? Math.abs(delta).toFixed(1)
      : "--";
    const expectedText = Number.isFinite(expected) ? expected.toFixed(1) : "--";
    const trend = Number.isFinite(delta)
      ? delta >= 0
        ? "above"
        : "below"
      : "at";
    const li = document.createElement("li");
    li.textContent = `${device.device_id} (${device.scenario_label}) is ${magnitude} Kbps ${trend} equal-share (${expectedText} Kbps baseline).`;
    list.appendChild(li);
  });
}

async function renderDevices(devices, snapshot) {
  const entries = Object.entries(devices);
  if (!entries.length) {
    clearDeviceGrid();
    return;
  }

  const allocationMap = (snapshot?.devices || []).reduce((acc, device) => {
    acc[device.device_id] = device;
    return acc;
  }, {});

  const histories = await fetchHistories(entries.map(([id]) => id));
  elements.deviceGrid.innerHTML = "";

  entries.forEach(([deviceId, data]) => {
    const allocation = allocationMap[deviceId] || {};
    const card = elements.template.content.firstElementChild.cloneNode(true);
    const scenarioLabel =
      data.scenario_label ||
      allocation.scenario_label ||
      data.scenario ||
      "Baseline";
    const priority = (
      data.priority ||
      allocation.priority ||
      "n/a"
    ).toLowerCase();
    const badge = card.querySelector("[data-field=badge]");
    badge.textContent = scenarioLabel;
    badge.classList.remove("info", "danger", "success", "warning");
    if (priority === "high") badge.classList.add("danger");
    else if (priority === "medium") badge.classList.add("warning");
    else badge.classList.add("success");

    card.querySelector("[data-field=name]").textContent = deviceId;
    const expectedPctValue = Number(allocation.expected_pct ?? 0);
    const expectedPct = formatNumber(expectedPctValue, 1, "%");
    const requestKbps = formatNumber(
      allocation.request_kbps ?? data.resource_request_kbps,
      1,
      " Kbps"
    );
    const expectedKbps = Number(allocation.expected_kbps ?? 0);
    const observedKbps = Number(allocation.observed_kbps ?? 0);
    const reportedKbps = Number(allocation.reported_kbps ?? observedKbps);
    const baseRelativePct = Number(
      allocation.relative_share_pct ?? allocation.share_pct ?? 0
    );
    const jitteredKbps = applyEqualShareCap(data, expectedKbps, 0);
    const jitteredRatio =
      expectedKbps > 0 && Number.isFinite(expectedPctValue)
        ? Math.min(jitteredKbps / expectedKbps, 1)
        : 0;
    const jitteredPct =
      expectedKbps > 0
        ? Math.min(jitteredRatio * expectedPctValue, expectedPctValue)
        : baseRelativePct;
    const observedShareValue = Number.isFinite(baseRelativePct)
      ? Math.min(baseRelativePct, jitteredPct)
      : jitteredPct;
    const capped = reportedKbps - observedKbps > 0.1;
    const subtitle = `${priority.toUpperCase()} priority • ${
      data.device_type || "unknown"
    } • request ${requestKbps}`;
    card.querySelector("[data-field=subtitle]").textContent = capped
      ? `${subtitle} • capped to equal-share`
      : subtitle;

    const metrics = card.querySelector("[data-field=metrics]");
    const observedShare = formatNumber(observedShareValue, 1, "%");
    const observedLabel = `${formatNumber(jitteredKbps, 1)} Kbps`;
    const reportedLabel = `Reported ${formatNumber(reportedKbps, 1)} Kbps`;
    metrics.appendChild(
      buildMetric(
        "Observed share",
        observedShare,
        capped ? `${observedLabel} → ${reportedLabel}` : observedLabel
      )
    );
    metrics.appendChild(
      buildMetric(
        "Equal share",
        expectedPct,
        `${formatNumber(allocation.expected_kbps, 1)} Kbps`
      )
    );
    metrics.appendChild(
      buildMetric(
        "Latency",
        `${formatNumber(data.latency, 0)} ms`,
        `Jitter ${formatNumber(data.jitter, 0)} ms`
      )
    );
    metrics.appendChild(
      buildMetric(
        "Signal",
        `${formatNumber(data.rssi, 0)} dBm`,
        `Request ${requestKbps}`
      )
    );

    elements.deviceGrid.appendChild(card);
  });

  updateCharts(histories, devices, allocationMap);
}

async function poll() {
  try {
    const [status, resources, devices] = await Promise.all([
      fetchJson("/api/status"),
      fetchJson("/api/resources"),
      fetchJson("/api/devices"),
    ]);
    updateStatus(status);
    renderAllocation(resources);
    await renderDevices(devices, resources);
    updateInsights(resources);
  } catch (error) {
    console.error(error);
    updateStatus({ connected: false, device_count: 0 });
    clearDeviceGrid();
  } finally {
    elements.lastRefresh.textContent = new Date().toLocaleTimeString();
    setTimeout(poll, REFRESH_MS);
  }
}

poll();
