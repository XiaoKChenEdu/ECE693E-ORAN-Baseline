# O-RAN RIC Implementation Summary

## What Was Implemented

This implementation adds **O-RAN RAN Intelligent Controller (RIC)** functionality to your existing IoT monitoring system, enabling **dynamic throughput allocation** based on real-time device demand.

## Files Created/Modified

### New Files

#### Core Logic

- **`src/core/ric_controller.py`**: RIC controller with proportional allocation algorithm
  - `estimate_demand()`: Estimates demand from telemetry (buffer, requested rate, throughput)
  - `compute_allocations()`: Implements T_i = (D_i / Σ D_j) × T_total
  - `get_allocation_summary()`: Returns allocation state and metrics

#### Applications

- **`src/apps/ric_dashboard.py`**: Web dashboard with closed-loop RIC control

  - Telemetry collection (MQTT subscription)
  - Periodic allocation computation (every 2 seconds)
  - Control message publishing (MQTT enforcement)
  - Enhanced API endpoints (`/api/ric/allocations`, `/api/ric/demands`)

- **`src/apps/ric_logger.py`**: Terminal logger with RIC control
  - Same closed-loop functionality as dashboard
  - Terminal display with allocation info
  - CSV logging maintained

#### Documentation

- **`ESP32_INTEGRATION.md`**: Complete C++ firmware implementation guide

  - MQTT setup and configuration
  - Telemetry message format and publishing
  - Control message reception and parsing
  - Rate limiting enforcement code
  - Testing and troubleshooting

- **`RIC_DOCUMENTATION.md`**: Comprehensive RIC documentation

  - Architecture and closed-loop flow
  - Allocation formula with examples
  - Configuration options
  - API reference
  - Comparison with baseline mode
  - Testing scenarios

- **`test_ric_allocation.py`**: Standalone test script
  - Demonstrates allocation algorithm without MQTT
  - Multiple scenarios (equal, asymmetric, join/leave)
  - Formula breakdown

### Modified Files

#### Configuration

- **`src/core/settings.py`**: Added RIC configuration parameters

  - `RIC_ENABLED`: Enable/disable RIC mode
  - `RIC_ALLOCATION_INTERVAL_SEC`: Control loop frequency
  - `RIC_MIN_ALLOCATION_KBPS`: Minimum per-device allocation
  - `MQTT_CONTROL_TOPIC`: Control message topic

- **`.env.example`**: Added RIC environment variables

#### Integration

- **`src/core/__init__.py`**: Exported RICController
- **`src/main.py`**: Added RIC application options
  - `--ric-logger`: Run RIC-enabled logger
  - `--ric-dashboard`: Run RIC-enabled dashboard
  - Updated interactive menu (options 4 & 5)

#### Documentation

- **`README.md`**: Updated with RIC mode documentation
  - Quick start for RIC mode
  - New application descriptions
  - RIC configuration section
  - Key features comparison

## How It Works

### Closed-Loop Control (4 Steps)

```
1. MEASUREMENT
   ↓
   ESP32s → MQTT (iot/telemetry) → Raspberry Pi
   Telemetry: throughput, latency, buffer_size, requested_rate

2. DEMAND ESTIMATION
   ↓
   RIC estimates D_i for each device using:
   - Priority 1: buffer_size (bytes waiting)
   - Priority 2: requested_rate (explicit request)
   - Priority 3: throughput × 1.2 (current + headroom)
   - Fallback: equal share

3. ALLOCATION COMPUTATION
   ↓
   RIC calculates proportional allocation:
   T_i = (D_i / Σ D_j) × T_total

4. ENFORCEMENT
   ↓
   Raspberry Pi → MQTT (iot/control/<device_id>) → ESP32
   Control message: {"allocated_throughput_kbps": 575.25}
   ESP32 adjusts sending rate to match allocation

   ↓ (Repeat every 2 seconds)
```

### Example Scenario

**Setup:**

- 3 ESP32 devices
- Total bandwidth: 1500 Kbps
- Device demands (from buffer_size):
  - device-001: 800 Kbps (high buffer)
  - device-002: 200 Kbps (low buffer)
  - device-003: 400 Kbps (medium buffer)

**Computation:**

```
Total demand: 800 + 200 + 400 = 1400 Kbps

T_1 = (800 / 1400) × 1500 = 857.14 Kbps
T_2 = (200 / 1400) × 1500 = 214.29 Kbps
T_3 = (400 / 1400) × 1500 = 428.57 Kbps

Total: 857.14 + 214.29 + 428.57 = 1500.00 Kbps ✓
```

**Result:**
Device-001 gets 57% of bandwidth (highest demand)
Device-002 gets 14% of bandwidth (lowest demand)
Device-003 gets 29% of bandwidth (medium demand)

## Usage Instructions

### Step 1: Configure Environment

```bash
cd ECE693E-ORAN-Baseline
cp .env.example .env

# Edit .env to enable RIC
echo "RIC_ENABLED=true" >> .env
```

### Step 2: Start Raspberry Pi Controller

**Option A: Web Dashboard**

```bash
uv run src/main.py --ric-dashboard
# Access: http://raspberry-pi-ip:5000
```

**Option B: Terminal Logger**

```bash
uv run src/main.py --ric-logger
# View allocations in terminal
```

### Step 3: Deploy ESP32 Firmware

See `ESP32_INTEGRATION.md` for complete C++ implementation:

1. Install libraries (PubSubClient, ArduinoJson)
2. Configure WiFi and MQTT broker IP
3. Implement telemetry publishing (with buffer_size)
4. Implement control message subscription
5. Implement rate limiting enforcement
6. Flash to ESP32s with unique device IDs

### Step 4: Monitor

**Terminal Output:**

```
🎯 RIC Allocations: 42 cycles
   Total Allocated: 1487.50 / 1500.00 Kbps (99.2%)
   Device Allocations:
     device-001: 625.00 Kbps (demand: 650.00)
     device-002: 437.50 Kbps (demand: 450.00)
     device-003: 425.00 Kbps (demand: 430.00)
```

**API Endpoint:**

```bash
curl http://raspberry-pi-ip:5000/api/ric/allocations
```

## Testing Without ESP32

Run the test script to verify RIC logic:

```bash
uv run test_ric_allocation.py
```

This demonstrates:

- Equal demand allocation
- Asymmetric demand allocation
- Requested rate allocation
- Device join/leave scenarios
- Step-by-step formula calculation

## Configuration Options

| Setting                       | Default         | Description                      |
| ----------------------------- | --------------- | -------------------------------- |
| `RIC_ENABLED`                 | `true`          | Enable RIC dynamic allocation    |
| `RIC_ALLOCATION_INTERVAL_SEC` | `2.0`           | Allocation computation frequency |
| `RIC_MIN_ALLOCATION_KBPS`     | `10.0`          | Minimum guaranteed per device    |
| `RESOURCE_BUDGET_KBPS`        | `1500`          | Total available bandwidth        |
| `MQTT_TOPIC`                  | `iot/telemetry` | Telemetry topic (ESP32 → Pi)     |
| `MQTT_CONTROL_TOPIC`          | `iot/control`   | Control topic base (Pi → ESP32)  |

## Key Differences: Baseline vs RIC

| Feature            | Baseline             | RIC                           |
| ------------------ | -------------------- | ----------------------------- |
| **Allocation**     | Equal share (static) | Proportional demand (dynamic) |
| **Formula**        | T_i = T_total / N    | T_i = (D_i / Σ D_j) × T_total |
| **Adaptation**     | None                 | Every 2 seconds               |
| **MQTT Flow**      | Telemetry only       | Telemetry + Control           |
| **ESP32 Firmware** | Send only            | Send + Receive + Rate limit   |
| **Efficiency**     | May underutilize     | Optimizes for demand          |
| **Fairness**       | Always equal         | Weighted by need              |

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      RASPBERRY PI                           │
│                                                             │
│  ┌────────────────────────────────────────────────────┐    │
│  │              RIC Controller                        │    │
│  │  - Demand Estimation                               │    │
│  │  - Allocation Computation (T_i formula)            │    │
│  │  - Enforcement Logic                               │    │
│  └────────────────────────────────────────────────────┘    │
│                          ↕                                  │
│  ┌────────────────────────────────────────────────────┐    │
│  │         MQTT Client (paho-mqtt)                    │    │
│  │  - Subscribe: iot/telemetry                        │    │
│  │  - Publish: iot/control/<device_id>                │    │
│  └────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                          ↕ MQTT
┌─────────────────────────────────────────────────────────────┐
│                   Mosquitto MQTT Broker                     │
└─────────────────────────────────────────────────────────────┘
                          ↕ MQTT
         ┌────────────────┴────────────────┬───────────────┐
         ↓                 ↓                ↓
    ┌─────────┐       ┌─────────┐     ┌─────────┐
    │ ESP32-1 │       │ ESP32-2 │     │ ESP32-3 │
    │         │       │         │     │         │
    │ • Pub:  │       │ • Pub:  │     │ • Pub:  │
    │   telem │       │   telem │     │   telem │
    │ • Sub:  │       │ • Sub:  │     │ • Sub:  │
    │   ctrl  │       │   ctrl  │     │   ctrl  │
    │ • Rate  │       │ • Rate  │     │ • Rate  │
    │   limit │       │   limit │     │   limit │
    └─────────┘       └─────────┘     └─────────┘
```

## Next Steps

1. **Test RIC Logic** (No hardware required)

   ```bash
   uv run test_ric_allocation.py
   ```

2. **Start RIC Dashboard**

   ```bash
   uv run src/main.py --ric-dashboard
   ```

3. **Implement ESP32 Firmware**

   - Follow `ESP32_INTEGRATION.md`
   - Focus on `buffer_size` telemetry
   - Implement control message handler
   - Add rate limiting

4. **Verify Closed Loop**

   - Check telemetry arrives at Pi
   - Verify allocations computed
   - Confirm control messages sent
   - Validate ESP32 rate adjustment

5. **Tune Parameters**
   - Adjust `RIC_ALLOCATION_INTERVAL_SEC` for responsiveness
   - Set `RIC_MIN_ALLOCATION_KBPS` for QoS guarantees
   - Modify demand estimation strategy if needed

## Troubleshooting

### RIC not computing allocations

- Check `RIC_ENABLED=true` in `.env`
- Verify devices are sending telemetry
- Look for "✓ RIC allocation loop started" in logs

### ESP32 not receiving control messages

- Verify subscription: `iot/control/<device_id>`
- Check device_id matches exactly
- Use QoS 1 for control topic

### Allocations seem incorrect

- Verify telemetry units (throughput in bps, buffer in bytes)
- Check demand estimation logic in `ric_controller.py`
- Review `buffer_size` values from ESP32

### Rate limiting not working on ESP32

- Ensure `canSendPacket()` called before transmit
- Verify `allocatedThroughputKbps` updated in callback
- Check unit conversions (Kbps → bytes/sec)

## Files Reference

```
ECE693E-ORAN-Baseline/
├── src/
│   ├── core/
│   │   ├── ric_controller.py      ← RIC allocation algorithm
│   │   └── settings.py             ← RIC configuration
│   ├── apps/
│   │   ├── ric_dashboard.py        ← Web UI with RIC
│   │   └── ric_logger.py           ← Terminal with RIC
│   └── main.py                     ← Entry point (updated)
├── ESP32_INTEGRATION.md            ← C++ firmware guide
├── RIC_DOCUMENTATION.md            ← Complete RIC docs
├── README.md                       ← Project overview (updated)
├── test_ric_allocation.py          ← Test script
└── .env.example                    ← Config template (updated)
```

## Support

For questions or issues:

1. Review `RIC_DOCUMENTATION.md` for detailed architecture
2. Check `ESP32_INTEGRATION.md` for firmware implementation
3. Run `test_ric_allocation.py` to verify logic
4. Check MQTT broker connectivity
5. Verify device_id consistency across system

---

**Implementation Complete** ✓

You now have a fully functional O-RAN RIC controller for dynamic throughput allocation across your IoT network!
