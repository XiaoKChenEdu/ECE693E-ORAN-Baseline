# O-RAN RIC Dynamic Throughput Allocation

## Overview

This implementation adds **RAN Intelligent Controller (RIC)** functionality based on the O-RAN architecture to enable dynamic, demand-based throughput allocation across IoT devices.

## Architecture

### Closed-Loop Control

The RIC controller operates in a closed loop with 4 steps:

```
┌─────────────────────────────────────────────────────────────┐
│                    CLOSED-LOOP CONTROL                      │
└─────────────────────────────────────────────────────────────┘

    ┌──────────────────────────────────────────────────┐
    │  1. MEASUREMENT                                  │
    │  ─────────────                                   │
    │  ESP32s publish telemetry via MQTT               │
    │  Topic: iot/telemetry                            │
    │  Metrics: throughput, latency, buffer_size, etc. │
    └──────────────┬───────────────────────────────────┘
                   │
                   ▼
    ┌──────────────────────────────────────────────────┐
    │  2. DEMAND ESTIMATION                            │
    │  ──────────────────                              │
    │  Estimate D_i for each device i                  │
    │  Primary indicator: buffer_size                  │
    │  Fallback: requested_rate or current throughput  │
    └──────────────┬───────────────────────────────────┘
                   │
                   ▼
    ┌──────────────────────────────────────────────────┐
    │  3. ALLOCATION COMPUTATION                       │
    │  ───────────────────────                         │
    │  Calculate proportional allocation:              │
    │                                                  │
    │      T_i = (D_i / Σ D_j) × T_total               │
    │                                                  │
    │  Where:                                          │
    │    T_i = Allocated throughput for device i       │
    │    D_i = Estimated demand for device i           │
    │    T_total = Total available bandwidth           │
    └──────────────┬───────────────────────────────────┘
                   │
                   ▼
    ┌──────────────────────────────────────────────────┐
    │  4. ENFORCEMENT                                  │
    │  ────────────                                    │
    │  Publish T_i to ESP32s via MQTT                  │
    │  Topic: iot/control/<device_id>                  │
    │  ESP32 adjusts sending rate to T_i               │
    └──────────────────────────────────────────────────┘
                   │
                   │ (Repeat every 2 seconds)
                   └─────────────────────────────────>
```

## Allocation Formula

The proportional demand-based allocation formula:

```
        D_i
T_i = ──────── × T_total
      N
      Σ D_j
     j=1
```

Where:

- **T_i**: Allocated throughput for device i (Kbps)
- **D_i**: Estimated demand for device i (Kbps)
- **T_total**: Total available bandwidth (default: 1500 Kbps)
- **N**: Number of active devices

### Example Calculation

Given:

- T_total = 1500 Kbps
- 3 active devices with demands:
  - Device-001: D_1 = 800 Kbps (high buffer)
  - Device-002: D_2 = 200 Kbps (low buffer)
  - Device-003: D_3 = 400 Kbps (medium buffer)

Total demand: Σ D_j = 800 + 200 + 400 = 1400 Kbps

Allocations:

- T_1 = (800 / 1400) × 1500 = 857.14 Kbps
- T_2 = (200 / 1400) × 1500 = 214.29 Kbps
- T_3 = (400 / 1400) × 1500 = 428.57 Kbps

Total: 857.14 + 214.29 + 428.57 = 1500 Kbps ✓

## Components

### 1. RIC Controller (`src/core/ric_controller.py`)

**Key Methods:**

- `estimate_demand(device_id, telemetry)`: Estimates demand D_i from telemetry
- `compute_allocations(device_telemetry)`: Computes T_i for all devices
- `get_allocation_summary()`: Returns current allocation state

**Demand Estimation Strategy:**

1. **Priority 1**: `buffer_size` - Bytes waiting in send buffer
2. **Priority 2**: `requested_rate` - Explicitly requested rate
3. **Priority 3**: `throughput` - Current throughput × 1.2 (20% headroom)
4. **Fallback**: Equal share

### 2. RIC Dashboard (`src/apps/ric_dashboard.py`)

Web-based interface with:

- Real-time telemetry visualization
- RIC allocation monitoring
- Device demand/allocation comparison
- Utilization metrics

**New API Endpoints:**

- `GET /api/ric/allocations` - Current allocations
- `GET /api/ric/demands` - Demand estimates
- `GET /api/resources` - Enhanced with RIC data

### 3. RIC Logger (`src/apps/ric_logger.py`)

Terminal-based data logger with:

- MQTT telemetry collection
- CSV logging
- RIC allocation enforcement
- Terminal dashboard with allocation info

## Configuration

### Environment Variables (`.env`)

```bash
# RIC Controller Configuration
RIC_ENABLED=true                      # Enable/disable RIC
RIC_ALLOCATION_INTERVAL_SEC=2.0       # Allocation frequency
RIC_MIN_ALLOCATION_KBPS=10.0          # Minimum per device

# MQTT Topics
MQTT_TOPIC=iot/telemetry              # Telemetry from ESP32s
MQTT_CONTROL_TOPIC=iot/control        # Control to ESP32s

# Resource Budget
RESOURCE_BUDGET_KBPS=1500             # Total bandwidth
```

### Settings (`src/core/settings.py`)

All RIC configuration is centralized in `Settings` class:

- `RIC_ENABLED`: Toggle RIC mode
- `RIC_ALLOCATION_INTERVAL_SEC`: Control loop frequency
- `RIC_MIN_ALLOCATION_KBPS`: Guaranteed minimum per device
- `MQTT_CONTROL_TOPIC`: Base control topic

## Usage

### Option 1: RIC-Enabled Dashboard

```bash
# Start web dashboard with RIC control
uv run src/main.py --ric-dashboard

# Or interactive mode
uv run src/main.py
# Choose option 5: RIC Dashboard
```

Access: http://localhost:5000

### Option 2: RIC-Enabled Logger

```bash
# Start terminal logger with RIC control
uv run src/main.py --ric-logger

# Or interactive mode
uv run src/main.py
# Choose option 4: RIC Logger
```

### Baseline Mode (No RIC)

To run in baseline equal-share mode:

```bash
# Set in .env
RIC_ENABLED=false

# Or use original apps
uv run src/main.py --dashboard
uv run src/main.py --logger
```

## MQTT Message Flow

### Telemetry (ESP32 → RIC)

**Topic**: `iot/telemetry`

```json
{
  "device_id": "device-001",
  "timestamp": "2025-12-06T12:34:56.789Z",
  "throughput": 450000,
  "latency": 35.2,
  "jitter": 4.1,
  "packet_loss": 0.01,
  "buffer_size": 12288,
  "requested_rate": 600
}
```

### Control (RIC → ESP32)

**Topic**: `iot/control/<device_id>`

```json
{
  "device_id": "device-001",
  "allocated_throughput_kbps": 575.25,
  "timestamp": "2025-12-06T12:34:57.123Z"
}
```

## Demand Estimation Logic

The RIC controller estimates demand using a priority cascade:

### 1. Buffer-Based (Preferred)

```python
buffer_bytes = telemetry['buffer_size']
demand_kbps = buffer_bytes * 0.008  # bytes to Kbps
```

**Rationale**: High buffer indicates congestion → higher demand

### 2. Requested Rate

```python
demand_kbps = telemetry['requested_rate']
```

**Rationale**: Device explicitly requests specific rate

### 3. Throughput-Based (Fallback)

```python
current_kbps = telemetry['throughput'] / 1000
demand_kbps = current_kbps * 1.2  # 20% headroom
```

**Rationale**: Current usage indicates future demand

### 4. Equal Share (Default)

```python
demand_kbps = total_bandwidth / num_devices
```

**Rationale**: No information available, assume fairness

## Testing Scenarios

### Scenario 1: Equal Demand

**Setup**: 3 ESP32s with equal buffer sizes (~1000 bytes)

**Expected**: Near-equal allocation (500 Kbps each)

```
Device-001: 500 Kbps (1500/3)
Device-002: 500 Kbps (1500/3)
Device-003: 500 Kbps (1500/3)
```

### Scenario 2: Asymmetric Demand

**Setup**:

- Device-001: buffer_size=15000 (high)
- Device-002: buffer_size=2000 (low)
- Device-003: buffer_size=5000 (medium)

**Expected**: Proportional to demand

```
Total demand: 120 + 16 + 40 = 176 Kbps (after conversion)
Device-001: (120/176) × 1500 = 1023 Kbps
Device-002: (16/176) × 1500 = 136 Kbps
Device-003: (40/176) × 1500 = 341 Kbps
```

### Scenario 3: Device Join/Leave

**Setup**: Device-003 disconnects after 30 seconds

**Expected**: Bandwidth redistributed to remaining devices

```
Before: 500 + 500 + 500 = 1500 Kbps (3 devices)
After:  750 + 750 = 1500 Kbps (2 devices)
```

## Monitoring

### Terminal Output (RIC Logger)

```
🎯 RIC Allocations: 42 cycles
   Total Allocated: 1487.50 / 1500.00 Kbps (99.2%)
   Device Allocations:
     device-001: 625.00 Kbps (demand: 650.00)
     device-002: 437.50 Kbps (demand: 450.00)
     device-003: 425.00 Kbps (demand: 430.00)
```

### Web Dashboard

Navigate to `/api/ric/allocations`:

```json
{
  "total_bandwidth_kbps": 1500.0,
  "active_devices": 3,
  "allocated_bandwidth_kbps": 1487.5,
  "utilization_percent": 99.17,
  "last_allocation": "2025-12-06T12:45:30.123Z",
  "allocations": {
    "device-001": 625.0,
    "device-002": 437.5,
    "device-003": 425.0
  },
  "demands": {
    "device-001": 650.0,
    "device-002": 450.0,
    "device-003": 430.0
  }
}
```

## Comparison: Baseline vs RIC

| Aspect         | Baseline             | RIC-Enabled                   |
| -------------- | -------------------- | ----------------------------- |
| **Allocation** | Equal share (static) | Proportional demand (dynamic) |
| **Formula**    | T_i = T_total / N    | T_i = (D_i / Σ D_j) × T_total |
| **Adaptation** | None                 | Every 2 seconds               |
| **Fairness**   | Always equal         | Weighted by demand            |
| **Efficiency** | May waste bandwidth  | Optimizes utilization         |
| **MQTT**       | Telemetry only       | Telemetry + Control           |

## Performance Considerations

### CPU Impact

- Allocation computation: O(N) where N = device count
- Runs every 2 seconds in separate thread
- Minimal impact (<1% CPU for typical scenarios)

### Network Impact

- Control messages: N messages per allocation cycle
- Message size: ~100 bytes per control message
- Total overhead: ~150 bytes/sec for 3 devices

### Latency

- Measurement → Enforcement: < 100ms
- Allocation interval: 2 seconds (configurable)
- MQTT QoS 1 ensures delivery

## Troubleshooting

### Issue: Allocations not being sent

**Check:**

1. `RIC_ENABLED=true` in `.env`
2. MQTT client connected: Look for "✓ RIC allocation loop started"
3. Active devices: Check device count in status

### Issue: ESP32 not receiving allocations

**Check:**

1. Subscribed to correct topic: `iot/control/<device_id>`
2. MQTT callback registered: `mqttClient.setCallback()`
3. QoS level: Should be 1 for reliable delivery

### Issue: Incorrect allocations

**Check:**

1. Telemetry units: `throughput` in bps, `buffer_size` in bytes
2. Demand estimation: Review `estimate_demand()` logic
3. Total bandwidth: Verify `RESOURCE_BUDGET_KBPS` setting

## Future Enhancements

1. **QoS Classes**: Priority tiers for different device types
2. **Predictive Allocation**: ML-based demand prediction
3. **Latency-Aware**: Factor latency/jitter into allocation
4. **Multi-Cell**: Coordinate across multiple base stations
5. **History-Based**: Long-term usage patterns

## References

- [O-RAN Alliance](https://www.o-ran.org/)
- [O-RAN Architecture](https://www.o-ran.org/specifications)
- [RIC xApp Development](https://docs.o-ran-sc.org/)
- [MQTT Protocol](https://mqtt.org/)

## Code Structure

```
src/
├── core/
│   ├── ric_controller.py      # RIC allocation logic
│   └── settings.py             # RIC configuration
├── apps/
│   ├── ric_dashboard.py        # Web UI with RIC
│   └── ric_logger.py           # Terminal logger with RIC
└── main.py                     # Entry point (updated)

ESP32_INTEGRATION.md            # C++ firmware guide
RIC_DOCUMENTATION.md            # This file
```

## License

Same as parent project.
