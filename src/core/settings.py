#!/usr/bin/env python3
"""Configuration settings management for baseline monitoring."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings:
    """Centralized configuration settings."""

    # MQTT Configuration
    MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
    MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
    MQTT_TOPIC = os.getenv("MQTT_TOPIC", "iot/telemetry")
    MQTT_CONTROL_TOPIC = os.getenv("MQTT_CONTROL_TOPIC", "iot/control")
    MQTT_KEEPALIVE = int(os.getenv("MQTT_KEEPALIVE", "60"))

    # Device Management
    DEVICE_TIMEOUT_SECONDS = int(os.getenv("DEVICE_TIMEOUT_SECONDS", "10"))

    # Data Storage
    DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
    LOG_FILE = os.getenv("LOG_FILE", "baseline_data.csv")

    # Resource Budget
    RESOURCE_BUDGET_KBPS = float(os.getenv("RESOURCE_BUDGET_KBPS", "1500"))

    # RIC Controller Configuration
    RIC_ENABLED = os.getenv("RIC_ENABLED", "true").lower() == "true"
    RIC_ALLOCATION_INTERVAL_SEC = float(os.getenv("RIC_ALLOCATION_INTERVAL_SEC", "2.0"))
    RIC_MIN_ALLOCATION_KBPS = float(os.getenv("RIC_MIN_ALLOCATION_KBPS", "10.0"))

    # Web Dashboard
    FLASK_HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))

    # Chart Axis Configuration
    THROUGHPUT_MIN_KBPS = float(os.getenv("THROUGHPUT_MIN_KBPS", "0"))
    THROUGHPUT_MAX_KBPS = float(os.getenv("THROUGHPUT_MAX_KBPS", "1500"))
    LATENCY_MIN_MS = float(os.getenv("LATENCY_MIN_MS", "0"))
    LATENCY_MAX_MS = float(os.getenv("LATENCY_MAX_MS", "300"))

    @classmethod
    def get_log_path(cls):
        """Get the full path to the log file."""
        cls.DATA_DIR.mkdir(exist_ok=True)
        return cls.DATA_DIR / cls.LOG_FILE

    @classmethod
    def print_mqtt_config(cls, title="MQTT CONFIGURATION"):
        """Print MQTT configuration in a formatted box."""
        print("\n" + "=" * 60)
        print(f"📡 {title}")
        print("=" * 60)
        print(f"MQTT Broker:    {cls.MQTT_BROKER}:{cls.MQTT_PORT}")
        print(f"MQTT Topic:     {cls.MQTT_TOPIC}")
        print(f"Device Timeout: {cls.DEVICE_TIMEOUT_SECONDS}s")
        print("=" * 60 + "\n")

    @classmethod
    def print_dashboard_config(cls):
        """Print dashboard configuration."""
        print("\n" + "=" * 60)
        print("🌐 DASHBOARD CONFIGURATION")
        print("=" * 60)
        print(f"MQTT Broker:  {cls.MQTT_BROKER}:{cls.MQTT_PORT}")
        print(f"MQTT Topic:   {cls.MQTT_TOPIC}")
        print(f"Resource Cap: {cls.RESOURCE_BUDGET_KBPS} Kbps")
        print(f"Web Server:   {cls.FLASK_HOST}:{cls.FLASK_PORT}")
        print("=" * 60 + "\n")
