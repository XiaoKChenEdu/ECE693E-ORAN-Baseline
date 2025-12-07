#!/usr/bin/env python3
"""RIC-enabled data logger - MQTT telemetry with dynamic allocation enforcement."""

import paho.mqtt.client as mqtt
import json
import signal
import sys
import threading
import time
from datetime import datetime

try:
    from ..core import (
        Settings,
        DeviceRegistry,
        CSVLogger,
        LoggerDisplay,
        LoggerSummary,
        RICController,
    )
except ImportError:
    from core import (
        Settings,
        DeviceRegistry,
        CSVLogger,
        LoggerDisplay,
        LoggerSummary,
        RICController,
    )


class RICDataLogger:
    """
    RIC-enabled data logger with closed-loop control.

    Implements:
    1. Measurement: MQTT telemetry collection
    2. Demand Estimation: From device telemetry
    3. Allocation Computation: Proportional throughput
    4. Enforcement: MQTT control message publishing
    """

    def __init__(self):
        # Initialize components
        self.settings = Settings
        self.registry = DeviceRegistry(
            history_maxlen=1000,
            device_timeout_seconds=self.settings.DEVICE_TIMEOUT_SECONDS,
        )
        self.csv_logger = CSVLogger(self.settings.get_log_path())
        self.ric_controller = RICController(
            total_bandwidth_kbps=self.settings.RESOURCE_BUDGET_KBPS
        )

        # State
        self.message_count = 0
        self.allocation_count = 0
        self.start_time = datetime.now()
        self.running = True
        self.mqtt_client = None

        # Setup signal handler
        signal.signal(signal.SIGINT, self.signal_handler)

        # Print configuration
        self._print_config()

    def _print_config(self):
        """Print RIC logger configuration."""
        print("\n" + "=" * 60)
        print("🎯 RIC-ENABLED DATA LOGGER (O-RAN)")
        print("=" * 60)
        print(
            f"Mode:         {'RIC-Enabled' if self.settings.RIC_ENABLED else 'Baseline'}"
        )
        print(f"MQTT Broker:  {self.settings.MQTT_BROKER}:{self.settings.MQTT_PORT}")
        print(f"Telemetry:    {self.settings.MQTT_TOPIC}")
        print(f"Control:      {self.settings.MQTT_CONTROL_TOPIC}")
        print(f"Total BW:     {self.settings.RESOURCE_BUDGET_KBPS} Kbps")
        print(f"Allocation:   Every {self.settings.RIC_ALLOCATION_INTERVAL_SEC}s")
        print(f"Log File:     {self.csv_logger.get_path()}")
        print("=" * 60 + "\n")

    def signal_handler(self, sig, frame):
        """Handle Ctrl+C gracefully."""
        print("\n\n🛑 Stopping RIC data logger...")
        self.running = False
        self.generate_summary()
        sys.exit(0)

    def on_connect(self, client, userdata, flags, rc):
        """MQTT connection callback."""
        if rc == 0:
            print("✓ Connected to MQTT broker")
            client.subscribe(self.settings.MQTT_TOPIC)
            print(f"✓ Subscribed to {self.settings.MQTT_TOPIC}")
            print("\nWaiting for device data...\n")
        else:
            print(f"✗ Connection failed with code {rc}")

    def on_message(self, client, userdata, msg):
        """
        MQTT message callback - Step 1: Measurement.

        Process incoming telemetry, update registry, and log to CSV.
        """
        self.message_count += 1

        try:
            data = json.loads(msg.payload.decode())
            device_id = data["device_id"]

            # Update device registry
            self.registry.update_device(device_id, data)
            self.registry.prune_stale_devices()

            # Log to CSV
            self.csv_logger.log_telemetry(data)

            # Update display every 10 messages
            if self.message_count % 10 == 0:
                self.display_dashboard()

        except json.JSONDecodeError:
            print(f"✗ Invalid JSON: {msg.payload}")
        except Exception as e:
            print(f"✗ Error: {e}")

    def allocation_loop(self):
        """
        RIC closed-loop control thread.

        Periodically compute and enforce allocations.
        """
        print("✓ RIC allocation loop started\n")

        while self.running:
            try:
                if self.settings.RIC_ENABLED and self.mqtt_client:
                    # Prune stale devices
                    self.registry.prune_stale_devices()

                    # Get active devices
                    devices = self.registry.get_all_devices()

                    if devices:
                        # Compute allocations
                        allocations = self.ric_controller.compute_allocations(devices)

                        # Enforce via MQTT
                        self.enforce_allocations(allocations)

                        self.allocation_count += 1

                # Sleep until next cycle
                time.sleep(self.settings.RIC_ALLOCATION_INTERVAL_SEC)

            except Exception as e:
                print(f"✗ Allocation error: {e}")
                time.sleep(1)

    def enforce_allocations(self, allocations: dict):
        """
        Step 4: Enforcement - Publish allocations to ESP32s.

        Args:
            allocations: Dictionary mapping device_id -> allocated_kbps
        """
        if not self.mqtt_client:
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
            except Exception as e:
                print(f"✗ Failed to publish to {device_id}: {e}")

    def display_dashboard(self):
        """Display terminal dashboard with RIC allocation info."""
        self.registry.prune_stale_devices()
        runtime = (datetime.now() - self.start_time).total_seconds()

        # Standard display
        LoggerDisplay.display_dashboard(
            devices=self.registry.get_all_devices(),
            device_count=self.registry.device_count(),
            log_file_path=self.csv_logger.get_path(),
            message_count=self.message_count,
            runtime_seconds=runtime,
        )

        # RIC allocation info
        if self.settings.RIC_ENABLED:
            summary = self.ric_controller.get_allocation_summary()
            print(f"\n🎯 RIC Allocations: {self.allocation_count} cycles")
            print(
                f"   Total Allocated: {summary['allocated_bandwidth_kbps']:.2f} / "
                f"{summary['total_bandwidth_kbps']:.2f} Kbps "
                f"({summary['utilization_percent']:.1f}%)"
            )

            if summary["allocations"]:
                print("   Device Allocations:")
                for dev_id, alloc in summary["allocations"].items():
                    demand = summary["demands"].get(dev_id, 0)
                    print(f"     {dev_id}: {alloc:.2f} Kbps (demand: {demand:.2f})")

        # Print device averages
        for device_id in self.registry.get_all_devices().keys():
            history = self.registry.get_history(device_id, limit=10)
            if len(history) >= 10:
                LoggerDisplay.print_device_averages(history)

    def generate_summary(self):
        """Generate and print summary statistics."""
        LoggerSummary.generate_summary(
            device_history=self.registry.history,
            log_file_path=self.csv_logger.get_path(),
        )

        # RIC summary
        if self.settings.RIC_ENABLED:
            print("\n" + "=" * 60)
            print("🎯 RIC ALLOCATION SUMMARY")
            print("=" * 60)
            summary = self.ric_controller.get_allocation_summary()
            print(f"Total Allocation Cycles: {self.allocation_count}")
            print(f"Final Utilization:       {summary['utilization_percent']:.2f}%")
            print(f"Active Devices:          {summary['active_devices']}")
            print("=" * 60 + "\n")

    def run(self):
        """Start the MQTT client and RIC control loop."""
        self.mqtt_client = mqtt.Client()
        self.mqtt_client.on_connect = self.on_connect
        self.mqtt_client.on_message = self.on_message

        try:
            self.mqtt_client.connect(
                self.settings.MQTT_BROKER,
                self.settings.MQTT_PORT,
                self.settings.MQTT_KEEPALIVE,
            )
        except Exception as e:
            print(f"✗ Cannot connect to MQTT broker: {e}")
            print(
                f"  Make sure Mosquitto is running on {self.settings.MQTT_BROKER}:{self.settings.MQTT_PORT}"
            )
            print("  sudo systemctl start mosquitto")
            return

        # Start RIC allocation thread if enabled
        if self.settings.RIC_ENABLED:
            allocation_thread = threading.Thread(
                target=self.allocation_loop, daemon=True
            )
            allocation_thread.start()

        print("📊 RIC Data Logger Started")
        self.mqtt_client.loop_forever()


if __name__ == "__main__":
    logger = RICDataLogger()
    logger.run()
