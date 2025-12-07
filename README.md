# Baseline Network Monitoring System with O-RAN RIC

Modular data collection, visualization, and analysis for IoT device network monitoring with **O-RAN RIC (RAN Intelligent Controller)** support for dynamic throughput allocation.

## Overview

This system provides comprehensive IoT network monitoring with two operational modes:

### Baseline Mode

- **Data Logger**: MQTT telemetry collector with CSV logging and terminal display
- **Web Dashboard**: Real-time Flask web interface with charts and resource allocation
- **Data Analyzer**: Plot generation and statistical analysis from collected data

### RIC Mode (O-RAN)

- **RIC Logger**: Closed-loop control with dynamic throughput allocation
- **RIC Dashboard**: Web interface with real-time allocation monitoring
- **Proportional Allocation**: Demand-based bandwidth distribution using formula: **T_i = (D_i / Σ D_j) × T_total**

All components share a common modular architecture organized by use case (see [CODE_STRUCTURE.md](CODE_STRUCTURE.md) for details).

## Quick Start

### Baseline Mode

```bash
# 1. Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Copy and configure environment
cp .env.example .env
# For baseline mode: Set RIC_ENABLED=false (or leave default)

# 3. Install dependencies
uv sync

# 4. Start MQTT broker
sudo systemctl start mosquitto
sudo systemctl enable mosquitto

# 5. Run the system (interactive menu)
uv run src/main.py
```

### RIC Mode (O-RAN Dynamic Allocation)

```bash
# 1-4: Same as above

# 5. Enable RIC in .env
echo "RIC_ENABLED=true" >> .env

# 6. Run RIC-enabled dashboard or logger
uv run src/main.py --ric-dashboard
# or
uv run src/main.py --ric-logger

# 7. Deploy ESP32 firmware
# See ESP32_INTEGRATION.md for firmware implementation
```

**📖 For complete RIC documentation, see [RIC_DOCUMENTATION.md](RIC_DOCUMENTATION.md)**  
**🔧 For ESP32 firmware guide, see [ESP32_INTEGRATION.md](ESP32_INTEGRATION.md)**

## Usage

### Unified Entry Point

The main entry point provides both interactive and CLI modes:

```bash
# Interactive mode - choose from menu
uv run src/main.py

# Baseline Mode
uv run src/main.py --logger      # Data logger
uv run src/main.py --dashboard   # Web dashboard
uv run src/main.py --analyze     # Data analyzer (all devices)
uv run src/main.py --analyze device-000  # Specific device

# RIC Mode (O-RAN)
uv run src/main.py --ric-logger     # RIC-enabled logger
uv run src/main.py --ric-dashboard  # RIC-enabled dashboard
```

### Individual Components

#### 1. Data Logger (Terminal) - Baseline

```bash
uv run src/main.py --logger
```

- Collects telemetry from ESP32 devices via MQTT
- Saves to CSV in real-time
- Displays live terminal dashboard with device metrics
- Shows equal-share percentages and capped throughput
- Press Ctrl+C to stop and generate summary statistics

#### 2. Web Dashboard - Baseline

```bash
uv run src/main.py --dashboard
```

Access at `http://raspberry-pi-ip:5000`. Features:

- **Real-time Charts**: Throughput, latency, and RSSI over time
- **Equal-Share Enforcement**: Visual comparison of allocated vs. observed share
- **Live Resource Split**: Allocation bars showing relative device usage
- **Device Cards**: Per-device scenario, priority, and bandwidth metrics
- **Automatic Updates**: Charts update every second with latest data

#### 3. RIC Logger (Terminal) - O-RAN 🎯

```bash
uv run src/main.py --ric-logger
```

- **Closed-Loop Control**: Measurement → Demand Estimation → Allocation → Enforcement
- Collects telemetry and enforces dynamic throughput limits
- Shows RIC allocations and demand estimates in terminal
- Publishes control messages to ESP32s every 2 seconds
- See [RIC_DOCUMENTATION.md](RIC_DOCUMENTATION.md) for details

#### 4. RIC Dashboard (Web) - O-RAN 🎯

```bash
uv run src/main.py --ric-dashboard
```

Access at `http://raspberry-pi-ip:5000`. All baseline features plus:

- **RIC Allocations**: Real-time proportional bandwidth allocation
- **Demand Monitoring**: View estimated demand per device
- **Utilization Metrics**: Total bandwidth usage and efficiency
- **API Endpoints**: `/api/ric/allocations`, `/api/ric/demands`
- See [RIC_DOCUMENTATION.md](RIC_DOCUMENTATION.md) for API details

#### 5. Data Analyzer

```bash
# Analyze all devices
uv run src/main.py --analyze

# Analyze specific device
uv run src/main.py --analyze device-000

# Analyze all devices (explicit)
uv run src/main.py --analyze all
```

Generates plots from collected CSV data:

- Multi-device comparison charts (RSSI, latency, throughput)
- Per-device statistics (samples, averages, min/max)
- Automatic device type detection
- Output: `data/baseline_analysis_{device_id}.png` or `baseline_analysis_all_devices.png`

## Configuration

All settings are managed through `.env`:

### MQTT Configuration

```bash
MQTT_BROKER=localhost
MQTT_PORT=1883
MQTT_TOPIC=iot/telemetry
MQTT_KEEPALIVE=60
```

### Device Management

```bash
# Timeout before device is considered disconnected
DEVICE_TIMEOUT_SECONDS=10
```

### Data Storage

```bash
DATA_DIR=./data
LOG_FILE=baseline_data.csv
```

### Resource Budget

```bash
# Total network bandwidth budget in Kbps
RESOURCE_BUDGET_KBPS=1500
```

### RIC Controller (O-RAN)

```bash
# Enable/disable RIC dynamic allocation
RIC_ENABLED=true

# Allocation computation interval in seconds
RIC_ALLOCATION_INTERVAL_SEC=2.0

# Minimum guaranteed allocation per device in Kbps
RIC_MIN_ALLOCATION_KBPS=10.0

# Control message topic
MQTT_CONTROL_TOPIC=iot/control
```

### Web Dashboard

```bash
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
```

### Chart Axis Configuration

```bash
# Y-axis ranges for dashboard charts
THROUGHPUT_MIN_KBPS=0
THROUGHPUT_MAX_KBPS=1500
LATENCY_MIN_MS=0
LATENCY_MAX_MS=300
```

## Architecture

The codebase is organized into three main directories:

### `src/core/` - Shared Modules

- `settings.py` - Configuration management (including RIC settings)
- `device_registry.py` - Device state and history tracking
- `csv_logger.py` - CSV telemetry logging
- `logger_display.py` - Terminal dashboard display
- `logger_summary.py` - Summary statistics generation
- `resource_snapshot.py` - API resource snapshot builder
- `ric_controller.py` - **O-RAN RIC allocation logic**

### `src/apps/` - Applications

- `data_logger.py` - MQTT telemetry collector (baseline)
- `baseline_dashboard.py` - Web dashboard server (baseline)
- `ric_logger.py` - **RIC-enabled data logger**
- `ric_dashboard.py` - **RIC-enabled web dashboard**

### `src/tools/` - Utilities

- `analyze_baseline.py` - Data analysis and plotting

See [CODE_STRUCTURE.md](CODE_STRUCTURE.md) for detailed module documentation and design principles.

## Key Features

### Baseline Mode

- **Equal-Share Enforcement**: Automatic throughput capping with jitter-aware fluctuations
- **Device Lifecycle Management**: Automatic pruning of stale/disconnected devices
- **Real-time Visualization**: Live charts with Chart.js
- **Flexible Analysis**: Analyze all devices or specific device by ID
- **Modular Design**: Reusable components organized by use case
- **Single Entry Point**: Unified CLI for all functionality
- **Environment-Based Config**: Easy customization through `.env` file

### RIC Mode (O-RAN) 🎯

- **Dynamic Allocation**: Proportional throughput based on demand
- **Closed-Loop Control**: 4-step control loop (Measurement → Estimation → Allocation → Enforcement)
- **MQTT Enforcement**: Real-time control messages to ESP32 devices
- **Demand Estimation**: Multiple strategies (buffer, requested rate, throughput)
- **Utilization Optimization**: Efficient bandwidth distribution
- **Configurable**: Adjustable allocation interval and minimum guarantees
- **Monitoring APIs**: RESTful endpoints for allocation and demand metrics

## O-RAN RIC Documentation

### Core Documentation

- **[RIC_DOCUMENTATION.md](RIC_DOCUMENTATION.md)**: Complete RIC architecture, algorithms, and usage
- **[ESP32_INTEGRATION.md](ESP32_INTEGRATION.md)**: C++ firmware implementation guide

### Quick RIC Concepts

**Allocation Formula:**

```
T_i = (D_i / Σ D_j) × T_total
```

Where:

- T_i = Allocated throughput for device i
- D_i = Estimated demand for device i
- T_total = Total bandwidth (1500 Kbps default)

**Closed-Loop Steps:**

1. **Measurement**: Subscribe to ESP32 telemetry (MQTT)
2. **Demand Estimation**: Calculate D_i from buffer_size or requested_rate
3. **Allocation Computation**: Apply proportional formula
4. **Enforcement**: Publish T_i to ESP32s via MQTT control topic

**Example:**

- 3 devices with demands: 800, 200, 400 Kbps
- Total: 1400 Kbps demand, 1500 Kbps available
- Allocations: 857, 214, 429 Kbps (proportional to demand)
