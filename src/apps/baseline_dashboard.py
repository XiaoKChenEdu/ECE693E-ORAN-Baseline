#!/usr/bin/env python3
"""Baseline dashboard - Web interface for real-time telemetry monitoring."""

from flask import Flask, render_template, jsonify
import paho.mqtt.client as mqtt
from datetime import datetime
import json

try:
    from ..core import Settings, DeviceRegistry, ResourceSnapshot
except ImportError:
    from core import Settings, DeviceRegistry, ResourceSnapshot

# Determine the correct paths for templates and static files
import os
from pathlib import Path

# Get the baseline root directory (two levels up from this file)
baseline_root = Path(__file__).parent.parent.parent
template_folder = baseline_root / 'templates'
static_folder = baseline_root / 'static'

app = Flask(
    __name__,
    template_folder=str(template_folder),
    static_folder=str(static_folder)
)


class BaselineCollector:
    """MQTT collector for web dashboard with resource snapshot generation."""
    
    def __init__(self):
        self.settings = Settings
        self.registry = DeviceRegistry(
            history_maxlen=100,
            device_timeout_seconds=self.settings.DEVICE_TIMEOUT_SECONDS
        )
        self.connected = False
        
        self.settings.print_dashboard_config()
    
    def on_connect(self, client, userdata, flags, rc):
        """MQTT connection callback."""
        if rc == 0:
            self.connected = True
            print(f"✓ Dashboard connected to MQTT broker")
            client.subscribe(self.settings.MQTT_TOPIC)
        else:
            print(f"✗ Connection failed: {rc}")
    
    def on_message(self, client, userdata, msg):
        """MQTT message callback - update device registry."""
        try:
            data = json.loads(msg.payload.decode())
            device_id = data['device_id']
            self.registry.update_device(device_id, data, timestamp=datetime.utcnow())
            self.registry.prune_stale_devices(use_utc=True)
        except:
            pass

    def build_resource_snapshot(self):
        """Build API snapshot using ResourceSnapshot builder."""
        self.registry.prune_stale_devices(use_utc=True)
        
        return ResourceSnapshot.build_snapshot(
            devices=self.registry.get_all_devices(),
            capacity_kbps=self.settings.RESOURCE_BUDGET_KBPS,
            history_dict=self.registry.history
        )
    
    def start(self):
        """Start MQTT client in background thread."""
        client = mqtt.Client()
        client.on_connect = self.on_connect
        client.on_message = self.on_message
        
        try:
            client.connect(
                self.settings.MQTT_BROKER,
                self.settings.MQTT_PORT,
                self.settings.MQTT_KEEPALIVE
            )
            client.loop_start()
            print(f"✓ MQTT client started")
        except Exception as e:
            print(f"✗ Cannot connect to MQTT: {e}")


# Initialize collector
collector = BaselineCollector()
collector.start()


# Flask Routes

@app.before_request
def refresh_devices():
    """Prune stale devices before each request."""
    collector.registry.prune_stale_devices(use_utc=True)


@app.route('/')
def index():
    """Render main dashboard page."""
    axis_config = {
        'throughput_min': collector.settings.THROUGHPUT_MIN_KBPS,
        'throughput_max': collector.settings.THROUGHPUT_MAX_KBPS,
        'latency_min': collector.settings.LATENCY_MIN_MS,
        'latency_max': collector.settings.LATENCY_MAX_MS,
    }
    return render_template('baseline_dashboard.html', axis_config=axis_config)


@app.route('/api/devices')
def get_devices():
    """Get all active devices."""
    return jsonify(collector.registry.get_all_devices())


@app.route('/api/history/<device_id>')
def get_history(device_id):
    """Get historical data for a specific device (last 20 samples)."""
    history = collector.registry.get_history(device_id, limit=20)
    return jsonify(history)


@app.route('/api/status')
def get_status():
    """Get system status."""
    return jsonify({
        'connected': collector.connected,
        'device_count': collector.registry.device_count(),
        'resource_capacity_kbps': collector.settings.RESOURCE_BUDGET_KBPS
    })


@app.route('/api/resources')
def get_resources():
    """Get resource allocation snapshot."""
    return jsonify(collector.build_resource_snapshot())


if __name__ == '__main__':
    print("="*60)
    print(f"🌐 Starting Web Dashboard")
    print(f"   URL: http://{Settings.FLASK_HOST}:{Settings.FLASK_PORT}")
    print("="*60 + "\n")
    
    app.run(
        host=Settings.FLASK_HOST,
        port=Settings.FLASK_PORT,
        debug=False
    )