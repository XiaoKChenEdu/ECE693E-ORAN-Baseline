# Baseline Network Monitoring System

Modular data collection, visualization, and analysis for IoT device network monitoring.

## Overview

This system provides three main components:
- **Data Logger**: MQTT telemetry collector with CSV logging and terminal display
- **Web Dashboard**: Real-time Flask web interface with charts and resource allocation
- **Data Analyzer**: Plot generation and statistical analysis from collected data

All components share a common modular architecture organized by use case (see [CODE_STRUCTURE.md](CODE_STRUCTURE.md) for details).

## Quick Start

```bash
# 1. Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Copy and configure environment
cp .env.example .env
# Edit .env if needed (defaults work for local setup)

# 3. Install dependencies
uv sync

# 4. Start MQTT broker
sudo systemctl start mosquitto
sudo systemctl enable mosquitto

# 5. Run the system (interactive menu)
uv run src/main.py
```

## Usage

### Unified Entry Point

The main entry point provides both interactive and CLI modes:

```bash
# Interactive mode - choose from menu
uv run src/main.py

# Direct access via CLI flags
uv run src/main.py --logger      # Data logger
uv run src/main.py --dashboard   # Web dashboard
uv run src/main.py --analyze     # Data analyzer (all devices)
uv run src/main.py --analyze device-000  # Specific device
```

### Individual Components

#### 1. Data Logger (Terminal)
```bash
uv run src/main.py --logger
```

- Collects telemetry from ESP32 devices via MQTT
- Saves to CSV in real-time
- Displays live terminal dashboard with device metrics
- Shows equal-share percentages and capped throughput
- Press Ctrl+C to stop and generate summary statistics

#### 2. Web Dashboard
```bash
uv run src/main.py --dashboard
```

Access at `http://raspberry-pi-ip:5000`. Features:
- **Real-time Charts**: Throughput, latency, and RSSI over time
- **Equal-Share Enforcement**: Visual comparison of allocated vs. observed share
- **Live Resource Split**: Allocation bars showing relative device usage
- **Device Cards**: Per-device scenario, priority, and bandwidth metrics
- **Automatic Updates**: Charts update every second with latest data

#### 3. Data Analyzer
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
- `settings.py` - Configuration management
- `device_registry.py` - Device state and history tracking
- `csv_logger.py` - CSV telemetry logging
- `logger_display.py` - Terminal dashboard display
- `logger_summary.py` - Summary statistics generation
- `resource_snapshot.py` - API resource snapshot builder

### `src/apps/` - Applications
- `data_logger.py` - MQTT telemetry collector
- `baseline_dashboard.py` - Web dashboard server

### `src/tools/` - Utilities
- `analyze_baseline.py` - Data analysis and plotting

See [CODE_STRUCTURE.md](CODE_STRUCTURE.md) for detailed module documentation and design principles.

## Key Features

- **Equal-Share Enforcement**: Automatic throughput capping with jitter-aware fluctuations
- **Device Lifecycle Management**: Automatic pruning of stale/disconnected devices
- **Real-time Visualization**: Live charts with Chart.js
- **Flexible Analysis**: Analyze all devices or specific device by ID
- **Modular Design**: Reusable components organized by use case
- **Single Entry Point**: Unified CLI for all functionality
- **Environment-Based Config**: Easy customization through `.env` file