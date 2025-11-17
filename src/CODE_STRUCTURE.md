# Baseline Monitoring - Code Organization

## Overview

The baseline monitoring system is organized into modular, maintainable components grouped by use case. Each module has a single responsibility and can be tested independently.

## Directory Structure

```
baseline/src/
├── __init__.py              # Package initialization
├── main.py                  # Main entry point (CLI)
│
├── core/                    # Core shared modules
│   ├── __init__.py
│   ├── settings.py          # Configuration management
│   ├── device_registry.py   # Device state and history tracking
│   ├── csv_logger.py        # CSV telemetry logging
│   ├── logger_display.py    # Terminal dashboard display
│   ├── logger_summary.py    # Summary statistics generation
│   └── resource_snapshot.py # API resource snapshot builder
│
├── apps/                    # Runnable applications
│   ├── __init__.py
│   ├── data_logger.py       # MQTT telemetry collector
│   └── baseline_dashboard.py # Web dashboard server
│
└── tools/                   # Utility tools
    ├── __init__.py
    └── analyze_baseline.py  # Data analysis and plotting
```

## Usage

### Unified Entry Point

```bash
# Interactive mode - choose what to run
uv run main.py

# Run specific application
uv run main.py --logger      # Data logger
uv run main.py --dashboard   # Web dashboard
uv run main.py --analyze     # Data analyzer
```

### Direct Module Access

```bash
# Run applications directly
uv run python src/apps/data_logger.py
uv run python src/apps/baseline_dashboard.py
uv run python src/tools/analyze_baseline.py
```

## Module Descriptions

### Core Modules (`src/core/`)

Shared functionality used across multiple applications.

#### `settings.py`
Centralized configuration management using environment variables.
- **Class**: `Settings`
- **Purpose**: Single source of truth for all configuration values
- **Key Features**:
  - MQTT connection parameters
  - Device timeout settings
  - File paths and data storage
  - Web dashboard configuration
  - Chart axis settings

#### `device_registry.py`
Manages active devices and their telemetry history.
- **Class**: `DeviceRegistry`
- **Purpose**: Track device state, history, and lifecycle
- **Key Features**:
  - Device state storage with configurable history length
  - Automatic pruning of stale/inactive devices
  - History retrieval with optional limiting
  - Thread-safe device updates

#### `csv_logger.py`
Handles CSV file operations for telemetry logging.
- **Class**: `CSVLogger`
- **Purpose**: Persist telemetry data to CSV files
- **Key Features**:
  - Automatic CSV initialization with headers
  - Append-only logging for performance
  - Standardized telemetry format

#### `logger_display.py`
Terminal UI rendering for the data logger.
- **Class**: `LoggerDisplay`
- **Purpose**: Display real-time telemetry in terminal
- **Key Features**:
  - Clear screen and formatted headers
  - Device-by-device telemetry display
  - Equal-share percentage calculations
  - Rolling averages for recent samples

#### `logger_summary.py`
Generates summary statistics from collected data.
- **Class**: `LoggerSummary`
- **Purpose**: Summarize telemetry when logger stops
- **Key Features**:
  - Min/max/average calculations
  - Per-device statistics
  - Formatted console output

#### `resource_snapshot.py`
Builds resource allocation snapshots for API responses.
- **Class**: `ResourceSnapshot`
- **Purpose**: Generate API-ready resource allocation data
- **Key Features**:
  - Equal-share calculations
  - Capped throughput enforcement
  - Relative and absolute percentage calculations
  - Latency/jitter gap analysis

---

### Applications (`src/apps/`)

Runnable programs that coordinate core modules.

#### `data_logger.py`
Main MQTT telemetry collector with CSV logging.
- **Class**: `DataLogger`
- **Dependencies**: All core modules
- **Purpose**: Coordinate MQTT collection, storage, and display
- **Usage**: `uv run main.py --logger`

#### `baseline_dashboard.py`
Flask web dashboard for real-time monitoring.
- **Class**: `BaselineCollector`
- **Dependencies**: `Settings`, `DeviceRegistry`, `ResourceSnapshot`
- **Purpose**: Provide web interface for telemetry visualization
- **Usage**: `uv run main.py --dashboard`

---

### Tools (`src/tools/`)

Utility scripts for analysis and processing.

#### `analyze_baseline.py`
Baseline data analysis and plotting tool.
- **Function**: `analyze_baseline()`
- **Dependencies**: `Settings`
- **Purpose**: Generate plots and statistics from collected CSV data
- **Key Features**:
  - Automatic device type detection
  - Multi-device comparison plots
  - Single-category analysis
  - Statistics generation
- **Usage**: `uv run main.py --analyze`

---

### Main Entry Point (`src/main.py`)

Unified CLI for running any application.
- **Interactive mode**: Presents menu to choose application
- **CLI flags**: Direct access via `--logger`, `--dashboard`, `--analyze`
- **Purpose**: Single entry point for all functionality

## Key Design Principles

### 1. Separation of Concerns by Directory
- **`core/`**: Reusable building blocks (no main entry points)
- **`apps/`**: Runnable applications (coordinate core modules)
- **`tools/`**: Utility scripts (specialized one-off tasks)

### 2. Single Responsibility
Each module has one clear purpose:
- Settings: Configuration only
- Registry: Device state only
- CSV Logger: File I/O only
- Display: Terminal rendering only
- Summary: Statistics generation only
- Snapshot: API data transformation only

### 3. Reusability
Components can be mixed and matched:
- `DeviceRegistry` is used by both logger and dashboard
- `Settings` provides consistent config across applications
- Display and summary modules are logger-specific
- Snapshot builder is dashboard-specific

### 4. Testability
Each module can be tested independently:
```python
# Test device registry
from src.core import DeviceRegistry
registry = DeviceRegistry()
registry.update_device('test-001', {'throughput': 1000})
assert registry.device_count() == 1

# Test CSV logger
from src.core import CSVLogger
logger = CSVLogger('/tmp/test.csv')
logger.log_telemetry({'device_id': 'test-001'})

# Test resource snapshot
from src.core import ResourceSnapshot
devices = {'dev1': {'throughput': 500000}}
snapshot = ResourceSnapshot.build_snapshot(devices, 1500, {})
assert 'devices' in snapshot
```

### 5. Easy Entry Point
Single unified command for all use cases:
```bash
uv run main.py              # Interactive menu
uv run main.py --logger     # Run specific app
uv run main.py --dashboard  # Run specific app
uv run main.py --analyze    # Run specific tool
```

## Migration Notes

### Before (Flat Structure)
```
src/
├── data_logger.py         # 250+ lines - everything
├── baseline_dashboard.py  # 200+ lines - everything
└── analyze_baseline.py    # 150+ lines - monolithic
```

### After (Organized by Use Case)
```
src/
├── main.py                # 110 lines - unified entry point
├── core/                  # Shared modules
│   ├── settings.py        # 70 lines
│   ├── device_registry.py # 90 lines
│   ├── csv_logger.py      # 60 lines
│   ├── logger_display.py  # 110 lines
│   ├── logger_summary.py  # 70 lines
│   └── resource_snapshot.py # 140 lines
├── apps/                  # Applications
│   ├── data_logger.py     # 120 lines (coordination only)
│   └── baseline_dashboard.py # 130 lines (coordination only)
└── tools/                 # Utilities
    └── analyze_baseline.py # 200 lines (enhanced with auto-detect)
```

## Benefits

1. **Organization**: Clear separation by use case (core/apps/tools)
2. **Maintainability**: Each module is small and focused
3. **Testability**: Components can be tested in isolation
4. **Reusability**: Shared components reduce duplication
5. **Discoverability**: Directory structure shows what's available
6. **Ease of Use**: Single entry point (`main.py`) for everything
7. **Extensibility**: Easy to add new apps or tools without touching core

## Quick Start

```bash
# Clone and navigate to baseline directory
cd /path/to/ECE693E_PROJECT/baseline

# Run interactively - choose from menu
uv run main.py

# Or run directly
uv run main.py --logger      # Collect telemetry data
uv run main.py --dashboard   # Start web interface
uv run main.py --analyze     # Analyze collected data
```

Both applications use the same shared modules for configuration and device management, ensuring consistency across the system.
