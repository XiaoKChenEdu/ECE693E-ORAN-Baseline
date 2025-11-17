#!/usr/bin/env python3
"""Baseline data logger - MQTT telemetry collector with CSV logging."""

import paho.mqtt.client as mqtt
import json
import signal
import sys
from datetime import datetime

try:
    from ..core import Settings, DeviceRegistry, CSVLogger, LoggerDisplay, LoggerSummary
except ImportError:
    from core import Settings, DeviceRegistry, CSVLogger, LoggerDisplay, LoggerSummary


class DataLogger:
    """Main data logger coordinating MQTT collection, storage, and display."""
    
    def __init__(self):
        # Initialize components
        self.settings = Settings
        self.registry = DeviceRegistry(
            history_maxlen=1000,
            device_timeout_seconds=self.settings.DEVICE_TIMEOUT_SECONDS
        )
        self.csv_logger = CSVLogger(self.settings.get_log_path())
        
        # State
        self.message_count = 0
        self.start_time = datetime.now()
        
        # Setup signal handler
        signal.signal(signal.SIGINT, self.signal_handler)
        
        # Print configuration
        self.settings.print_mqtt_config("DATA LOGGER CONFIGURATION")
        print(f"Log File:       {self.csv_logger.get_path()}\n")
    
    def signal_handler(self, sig, frame):
        """Handle Ctrl+C gracefully."""
        print("\n\n🛑 Stopping data logger...")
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
        """MQTT message callback - process incoming telemetry."""
        self.message_count += 1
        
        try:
            data = json.loads(msg.payload.decode())
            device_id = data['device_id']
            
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
    
    def display_dashboard(self):
        """Display terminal dashboard with current device stats."""
        self.registry.prune_stale_devices()
        runtime = (datetime.now() - self.start_time).total_seconds()
        
        LoggerDisplay.display_dashboard(
            devices=self.registry.get_all_devices(),
            device_count=self.registry.device_count(),
            log_file_path=self.csv_logger.get_path(),
            message_count=self.message_count,
            runtime_seconds=runtime
        )
        
        # Print device averages
        for device_id in self.registry.get_all_devices().keys():
            history = self.registry.get_history(device_id, limit=10)
            if len(history) >= 10:
                LoggerDisplay.print_device_averages(history)
    
    def generate_summary(self):
        """Generate and print summary statistics."""
        LoggerSummary.generate_summary(
            device_history=self.registry.history,
            log_file_path=self.csv_logger.get_path()
        )
    
    def run(self):
        """Start the MQTT client and begin collecting data."""
        client = mqtt.Client()
        client.on_connect = self.on_connect
        client.on_message = self.on_message
        
        try:
            client.connect(
                self.settings.MQTT_BROKER,
                self.settings.MQTT_PORT,
                self.settings.MQTT_KEEPALIVE
            )
        except Exception as e:
            print(f"✗ Cannot connect to MQTT broker: {e}")
            print(f"  Make sure Mosquitto is running on {self.settings.MQTT_BROKER}:{self.settings.MQTT_PORT}")
            print("  sudo systemctl start mosquitto")
            return
        
        print("📊 Data Logger Started")
        client.loop_forever()


if __name__ == '__main__':
    logger = DataLogger()
    logger.run()