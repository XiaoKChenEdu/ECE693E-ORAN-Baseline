# Quick Start Guide - O-RAN RIC Implementation

## 🚀 Get Started in 5 Minutes

### Prerequisites

- Raspberry Pi with Python 3.13+
- Mosquitto MQTT broker
- ESP32 devices (optional for testing)

### Step 1: Setup (2 minutes)

```bash
# Clone/navigate to project
cd ECE693E-ORAN-Baseline

# Install dependencies
uv sync

# Configure environment
cp .env.example .env
echo "RIC_ENABLED=true" >> .env

# Start MQTT broker
sudo systemctl start mosquitto
```

### Step 2: Test RIC Logic (1 minute)

```bash
# Run test without hardware
uv run test_ric_allocation.py
```

**Expected output:**

```
Scenario 1: Equal Demand (3 devices)
Device Allocations:
  device-001: 500.00 Kbps
  device-002: 500.00 Kbps
  device-003: 500.00 Kbps
✓ Expected: Near-equal allocation
```

### Step 3: Start RIC Controller (1 minute)

**Option A: Web Dashboard**

```bash
uv run src/main.py --ric-dashboard
# Open: http://localhost:5000
```

**Option B: Terminal Logger**

```bash
uv run src/main.py --ric-logger
```

### Step 4: Deploy ESP32 Firmware (Next)

See **[ESP32_INTEGRATION.md](ESP32_INTEGRATION.md)** for complete firmware implementation.

**Key points:**

1. Install libraries: `PubSubClient`, `ArduinoJson`
2. Configure MQTT broker IP (Raspberry Pi)
3. Publish telemetry with `buffer_size`
4. Subscribe to `iot/control/<device_id>`
5. Implement rate limiting

## 📊 What You'll See

### Terminal Output

```
🎯 RIC-ENABLED DATA LOGGER (O-RAN)
====================================================
Mode:         RIC-Enabled
MQTT Broker:  localhost:1883
Telemetry:    iot/telemetry
Control:      iot/control
Total BW:     1500 Kbps
Allocation:   Every 2.0s
====================================================

✓ Connected to MQTT broker
✓ Subscribed to iot/telemetry
✓ RIC allocation loop started

🎯 RIC Allocations: 5 cycles
   Total Allocated: 1485.50 / 1500.00 Kbps (99.0%)
   Device Allocations:
     device-001: 750.25 Kbps (demand: 780.00)
     device-002: 450.50 Kbps (demand: 465.00)
     device-003: 284.75 Kbps (demand: 290.00)
```

### Web Dashboard

Navigate to http://localhost:5000/api/ric/allocations:

```json
{
  "total_bandwidth_kbps": 1500.0,
  "active_devices": 3,
  "allocated_bandwidth_kbps": 1485.5,
  "utilization_percent": 99.0,
  "allocations": {
    "device-001": 750.25,
    "device-002": 450.5,
    "device-003": 284.75
  }
}
```

## 🧪 Testing Scenarios

### Scenario 1: Baseline Mode (Equal Share)

```bash
# Disable RIC
sed -i 's/RIC_ENABLED=true/RIC_ENABLED=false/' .env

# Run baseline dashboard
uv run src/main.py --dashboard
```

Result: Each device gets 500 Kbps (1500 / 3)

### Scenario 2: RIC Mode (Proportional)

```bash
# Enable RIC
sed -i 's/RIC_ENABLED=false/RIC_ENABLED=true/' .env

# Run RIC dashboard
uv run src/main.py --ric-dashboard
```

Result: Bandwidth proportional to demand (buffer_size)

## 📈 Simulating Demand

### High Demand Device

In ESP32 firmware, increase buffer_size:

```cpp
currentBufferUsage = 15000;  // High demand
```

### Low Demand Device

```cpp
currentBufferUsage = 1000;   // Low demand
```

**RIC Response:**

- High demand device gets more bandwidth
- Low demand device gets less bandwidth
- Total always equals 1500 Kbps

## 🔧 Configuration Quick Reference

| Setting         | File   | Default       | Purpose                          |
| --------------- | ------ | ------------- | -------------------------------- |
| Enable RIC      | `.env` | `true`        | Turn RIC on/off                  |
| Total BW        | `.env` | `1500`        | Available bandwidth (Kbps)       |
| Allocation Rate | `.env` | `2.0`         | How often to recompute (seconds) |
| Min Allocation  | `.env` | `10.0`        | Minimum per device (Kbps)        |
| MQTT Broker     | `.env` | `localhost`   | Broker address                   |
| Control Topic   | `.env` | `iot/control` | Control message topic            |

## 🐛 Quick Troubleshooting

### Problem: "Cannot connect to MQTT broker"

**Solution:**

```bash
sudo systemctl status mosquitto
sudo systemctl start mosquitto
```

### Problem: No allocations appearing

**Check:**

1. `RIC_ENABLED=true` in `.env`
2. Devices are publishing telemetry
3. Look for "✓ RIC allocation loop started"

### Problem: ESP32 not receiving control

**Check:**

1. Correct topic: `iot/control/<device_id>`
2. Exact device_id match
3. MQTT callback registered
4. QoS = 1 for control topic

## 📚 Documentation

| Document                                                   | Purpose                                |
| ---------------------------------------------------------- | -------------------------------------- |
| **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** | Complete implementation overview       |
| **[RIC_DOCUMENTATION.md](RIC_DOCUMENTATION.md)**           | Detailed RIC architecture & algorithms |
| **[ESP32_INTEGRATION.md](ESP32_INTEGRATION.md)**           | C++ firmware implementation guide      |
| **[README.md](README.md)**                                 | General project documentation          |

## 🎯 The Allocation Formula

```
        D_i
T_i = ──────── × T_total
       N
       Σ D_j
      j=1
```

**Where:**

- `T_i` = Allocated throughput for device i (Kbps)
- `D_i` = Estimated demand for device i (Kbps)
- `T_total` = Total bandwidth (1500 Kbps)
- `N` = Number of active devices

**Example:**

- Device 1 demand: 800 Kbps
- Device 2 demand: 400 Kbps
- Device 3 demand: 200 Kbps
- Total demand: 1400 Kbps

**Allocations:**

- Device 1: (800/1400) × 1500 = **857 Kbps** (57%)
- Device 2: (400/1400) × 1500 = **429 Kbps** (29%)
- Device 3: (200/1400) × 1500 = **214 Kbps** (14%)
- **Total: 1500 Kbps** ✓

## 🎉 Success Checklist

- [ ] Dependencies installed (`uv sync`)
- [ ] MQTT broker running
- [ ] `.env` configured with `RIC_ENABLED=true`
- [ ] Test script runs successfully
- [ ] RIC dashboard/logger starts
- [ ] ESP32 firmware deployed (if using hardware)
- [ ] Telemetry received on Raspberry Pi
- [ ] Allocations computed and logged
- [ ] Control messages sent to ESP32s
- [ ] Rate limiting enforced on ESP32s

## 💡 Tips

1. **Start without hardware**: Use `test_ric_allocation.py` to verify logic
2. **Monitor MQTT**: Use `mosquitto_sub -t '#' -v` to see all messages
3. **Tune allocation interval**: Adjust `RIC_ALLOCATION_INTERVAL_SEC` for responsiveness
4. **Use buffer_size**: Primary demand indicator, reflect actual send queue
5. **Check logs**: Look for "RIC Allocation" messages in terminal

## 🚦 What's Next?

1. ✅ **Python controller working** → Deploy ESP32 firmware
2. ✅ **ESP32 firmware deployed** → Verify closed loop
3. ✅ **Closed loop verified** → Tune parameters
4. ✅ **System tuned** → Run long-term tests
5. ✅ **Tests complete** → Deploy to production

---

**Happy allocating! 🎯**

For detailed information, see the comprehensive documentation files listed above.
