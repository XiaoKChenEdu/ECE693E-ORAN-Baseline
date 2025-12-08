#!/usr/bin/env python3
"""RIC-enabled dashboard - O-RAN dynamic throughput allocation with web interface."""

from flask import Flask, render_template, jsonify
import paho.mqtt.client as mqtt
from datetime import datetime
import json
import threading
import time
import logging

try:
    from ..core import Settings, DeviceRegistry, ResourceSnapshot, RICController
except ImportError:
    from core import Settings, DeviceRegistry, ResourceSnapshot, RICController

# Determine the correct paths for templates and static files
import os
from pathlib import Path

# Get the baseline root directory (two levels up from this file)
baseline_root = Path(__file__).parent.parent.parent
template_folder = baseline_root / "templates"
static_folder = baseline_root / "static"

app = Flask(
    __name__, template_folder=str(template_folder), static_folder=str(static_folder)
)

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)


class RICCollector:
    """
    RIC-enabled MQTT collector implementing closed-loop control.

    Closed-loop steps:
    1. Measurement: Subscribe to MQTT telemetry
    2. Demand Estimation: Estimate D_i from telemetry
    3. Allocation Computation: Calculate T_i using RIC controller
    4. Enforcement: Publish T_i to ESP32s via MQTT control topic
    """

    def __init__(self):
        self.settings = Settings
        self.registry = DeviceRegistry(
            history_maxlen=100,
            device_timeout_seconds=self.settings.DEVICE_TIMEOUT_SECONDS,
        )
        self.ric_controller = RICController(
            total_bandwidth_kbps=self.settings.RESOURCE_BUDGET_KBPS
        )

        self.connected = False
        self.mqtt_client = None
        self.allocation_thread = None
        self.running = True

        self.logger = logging.getLogger(__name__)

        self._print_config()

    def _print_config(self):
        """Print RIC dashboard configuration."""
        print("\n" + "=" * 60)
        print("🎯 RIC-ENABLED DASHBOARD (O-RAN)")
        print("=" * 60)
        print(
            f"Mode:         {'RIC-Enabled' if self.settings.RIC_ENABLED else 'Baseline'}"
        )
        print(f"MQTT Broker:  {self.settings.MQTT_BROKER}:{self.settings.MQTT_PORT}")
        print(f"Telemetry:    {self.settings.MQTT_TOPIC}")
        print(f"Control:      {self.settings.MQTT_CONTROL_TOPIC}")
        print(f"Total BW:     {self.settings.RESOURCE_BUDGET_KBPS} Kbps")
        print(f"Allocation:   Every {self.settings.RIC_ALLOCATION_INTERVAL_SEC}s")
        print(f"Web Server:   {self.settings.FLASK_HOST}:{self.settings.FLASK_PORT}")
        print("=" * 60 + "\n")

    def on_connect(self, client, userdata, flags, rc):
        """MQTT connection callback."""
        if rc == 0:
            self.connected = True
            self.logger.info("✓ RIC Dashboard connected to MQTT broker")

            # Subscribe to telemetry
            client.subscribe(self.settings.MQTT_TOPIC)
            self.logger.info(f"✓ Subscribed to {self.settings.MQTT_TOPIC}")
        else:
            self.logger.error(f"✗ Connection failed: {rc}")

    def on_message(self, client, userdata, msg):
        """
        MQTT message callback - Step 1: Measurement.

        Process incoming telemetry and update device registry.
        """
        try:
            data = json.loads(msg.payload.decode())
            device_id = data["device_id"]

            # Inject current allocation if available (for history tracking)
            if self.settings.RIC_ENABLED:
                allocation = self.ric_controller.get_allocation(device_id)
                if allocation is not None:
                    data["ric_allocated_kbps"] = allocation

            # Update device registry with telemetry
            self.registry.update_device(device_id, data, timestamp=datetime.utcnow())
            self.registry.prune_stale_devices(use_utc=True)

        except Exception as e:
            self.logger.debug(f"Error processing message: {e}")

    def allocation_loop(self):
        """
        Closed-loop control thread.

        Periodically:
        1. Get active device telemetry (Measurement)
        2. Estimate demands (Demand Estimation)
        3. Compute allocations (Allocation Computation)
        4. Publish to ESP32s (Enforcement)
        """
        self.logger.info("✓ RIC allocation loop started")

        while self.running:
            try:
                if self.connected and self.settings.RIC_ENABLED:
                    # Prune stale devices
                    self.registry.prune_stale_devices(use_utc=True)

                    # Get active devices
                    devices = self.registry.get_all_devices()

                    if devices:
                        # Step 2 & 3: Estimate demands and compute allocations
                        allocations = self.ric_controller.compute_allocations(devices)

                        # Step 4: Enforce allocations via MQTT
                        self.enforce_allocations(allocations)

                        # Log allocation
                        self.logger.info(
                            f"RIC Allocation: {len(allocations)} devices, "
                            f"Total: {sum(allocations.values()):.2f} Kbps"
                        )

                # Sleep until next allocation cycle
                time.sleep(self.settings.RIC_ALLOCATION_INTERVAL_SEC)

            except Exception as e:
                self.logger.error(f"Error in allocation loop: {e}")
                time.sleep(1)

    def enforce_allocations(self, allocations: dict):
        """
        Step 4: Enforcement - Publish allocated throughput to ESP32s.

        Publishes control messages to iot/control/<device_id> with format:
        {
            "device_id": "device-001",
            "allocated_throughput_kbps": 500.0,
            "timestamp": "2025-12-06T12:34:56.789Z"
        }

        Args:
            allocations: Dictionary mapping device_id -> allocated_kbps
        """
        if not self.mqtt_client or not self.connected:
            return

        for device_id, allocated_kbps in allocations.items():
            # Ensure minimum allocation
            final_allocation = max(
                allocated_kbps, self.settings.RIC_MIN_ALLOCATION_KBPS
            )

            # Build control message
            control_msg = {
                "device_id": device_id,
                "allocated_throughput_kbps": round(final_allocation, 2),
                "timestamp": datetime.utcnow().isoformat() + "Z",
            }

            # Publish to device-specific control topic
            control_topic = f"{self.settings.MQTT_CONTROL_TOPIC}/{device_id}"

            try:
                self.mqtt_client.publish(control_topic, json.dumps(control_msg), qos=1)
                self.logger.debug(
                    f"Published {final_allocation:.2f} Kbps to {device_id}"
                )
            except Exception as e:
                self.logger.error(f"Failed to publish to {device_id}: {e}")

    def build_resource_snapshot(self):
        """Build API snapshot with RIC allocation info."""
        self.registry.prune_stale_devices(use_utc=True)

        snapshot = ResourceSnapshot.build_snapshot(
            devices=self.registry.get_all_devices(),
            capacity_kbps=self.settings.RESOURCE_BUDGET_KBPS,
            history_dict=self.registry.history,
        )

        # Add RIC-specific information
        snapshot["ric_enabled"] = self.settings.RIC_ENABLED
        snapshot["baseline_assumption"] = (
            "ric-proportional" if self.settings.RIC_ENABLED else "equal-share"
        )

        if self.settings.RIC_ENABLED:
            # Add RIC allocation data
            ric_summary = self.ric_controller.get_allocation_summary()
            snapshot["ric_allocation"] = ric_summary

            # Annotate devices with their RIC allocations
            for device in snapshot["devices"]:
                device_id = device["device_id"]
                allocation = self.ric_controller.get_allocation(device_id)
                demand = self.ric_controller.get_demand(device_id)

                if allocation is not None:
                    device["ric_allocated_kbps"] = allocation
                    # Update expected values to match RIC allocation
                    device["expected_kbps"] = allocation
                    if self.settings.RESOURCE_BUDGET_KBPS > 0:
                        device["expected_pct"] = round((allocation / self.settings.RESOURCE_BUDGET_KBPS) * 100, 2)

                if demand is not None:
                    device["ric_demand_kbps"] = demand

                # FIX: Overwrite observed_kbps with actual throughput for RIC dashboard
                # ResourceSnapshot caps it at equal share, which is confusing for RIC
                raw_device_data = self.registry.get_device(device_id)
                if raw_device_data:
                    actual_throughput_kbps = raw_device_data.get('throughput', 0) / 1000.0
                    device['observed_kbps'] = round(actual_throughput_kbps, 2)
                    
                    # Update share_pct (share of observed total)
                    total_observed = snapshot.get('total_observed_kbps', 1)
                    if total_observed > 0:
                        device['share_pct'] = round((actual_throughput_kbps / total_observed) * 100, 2)
                    
                    # Update relative_share_pct (share of capacity)
                    if self.settings.RESOURCE_BUDGET_KBPS > 0:
                        device['relative_share_pct'] = round((actual_throughput_kbps / self.settings.RESOURCE_BUDGET_KBPS) * 100, 2)

        return snapshot

    def start(self):
        """Start MQTT client and RIC allocation loop."""
        self.mqtt_client = mqtt.Client()
        self.mqtt_client.on_connect = self.on_connect
        self.mqtt_client.on_message = self.on_message

        try:
            self.mqtt_client.connect(
                self.settings.MQTT_BROKER,
                self.settings.MQTT_PORT,
                self.settings.MQTT_KEEPALIVE,
            )
            self.mqtt_client.loop_start()
            self.logger.info("✓ MQTT client started")

            # Start RIC allocation thread if enabled
            if self.settings.RIC_ENABLED:
                self.allocation_thread = threading.Thread(
                    target=self.allocation_loop, daemon=True
                )
                self.allocation_thread.start()
                self.logger.info("✓ RIC allocation thread started")

        except Exception as e:
            self.logger.error(f"✗ Cannot connect to MQTT: {e}")

    def stop(self):
        """Stop MQTT client and allocation loop."""
        self.running = False
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
        self.logger.info("✓ RIC Collector stopped")


# Initialize collector
collector = RICCollector()
collector.start()


# Flask Routes


@app.before_request
def refresh_devices():
    """Prune stale devices before each request."""
    collector.registry.prune_stale_devices(use_utc=True)


@app.route("/")
def index():
    """Render main dashboard page."""
    axis_config = {
        "throughput_min": collector.settings.THROUGHPUT_MIN_KBPS,
        "throughput_max": collector.settings.THROUGHPUT_MAX_KBPS,
        "latency_min": collector.settings.LATENCY_MIN_MS,
        "latency_max": collector.settings.LATENCY_MAX_MS,
    }
    return render_template("baseline_dashboard.html", axis_config=axis_config)


@app.route("/api/devices")
def get_devices():
    """Get all active devices."""
    return jsonify(collector.registry.get_all_devices())


@app.route("/api/history/<device_id>")
def get_history(device_id):
    """Get historical data for a specific device (last 20 samples)."""
    history = collector.registry.get_history(device_id, limit=20)
    return jsonify(history)


@app.route("/api/status")
def get_status():
    """Get system status with RIC information."""
    status = {
        "connected": collector.connected,
        "device_count": collector.registry.device_count(),
        "resource_capacity_kbps": collector.settings.RESOURCE_BUDGET_KBPS,
        "ric_enabled": collector.settings.RIC_ENABLED,
    }

    if collector.settings.RIC_ENABLED:
        status["ric_allocation_interval_sec"] = (
            collector.settings.RIC_ALLOCATION_INTERVAL_SEC
        )
        status["ric_summary"] = collector.ric_controller.get_allocation_summary()

    return jsonify(status)


@app.route("/api/resources")
def get_resources():
    """Get resource allocation snapshot with RIC data."""
    return jsonify(collector.build_resource_snapshot())


@app.route("/api/ric/allocations")
def get_ric_allocations():
    """Get current RIC allocations."""
    if not collector.settings.RIC_ENABLED:
        return jsonify({"error": "RIC not enabled"}), 400

    return jsonify(collector.ric_controller.get_allocation_summary())


@app.route("/api/ric/demands")
def get_ric_demands():
    """Get current demand estimates."""
    if not collector.settings.RIC_ENABLED:
        return jsonify({"error": "RIC not enabled"}), 400

    return jsonify(
        {
            "demands": collector.ric_controller.device_demands,
            "total_bandwidth_kbps": collector.ric_controller.total_bandwidth_kbps,
        }
    )


if __name__ == "__main__":
    print("=" * 60)
    print(f"🌐 Starting RIC-Enabled Dashboard")
    print(f"   URL: http://{Settings.FLASK_HOST}:{Settings.FLASK_PORT}")
    print("=" * 60 + "\n")

    try:
        app.run(host=Settings.FLASK_HOST, port=Settings.FLASK_PORT, debug=False)
    finally:
        collector.stop()
