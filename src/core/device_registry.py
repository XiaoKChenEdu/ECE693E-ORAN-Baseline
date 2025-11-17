#!/usr/bin/env python3
"""Device registry for tracking active devices and their telemetry history."""

from collections import defaultdict, deque
from datetime import datetime, timedelta


class DeviceRegistry:
    """Manages device state, history, and lifecycle."""
    
    def __init__(self, history_maxlen=1000, device_timeout_seconds=10):
        """
        Initialize device registry.
        
        Args:
            history_maxlen: Maximum number of historical samples per device
            device_timeout_seconds: Seconds before a device is considered stale
        """
        self.devices = {}
        self.history = defaultdict(lambda: deque(maxlen=history_maxlen))
        self.last_seen = {}
        self.device_timeout = device_timeout_seconds
    
    def update_device(self, device_id, data, timestamp=None):
        """
        Update device state with new telemetry data.
        
        Args:
            device_id: Unique device identifier
            data: Telemetry data dictionary
            timestamp: Optional timestamp (defaults to now)
        """
        self.devices[device_id] = data
        self.history[device_id].append(data)
        self.last_seen[device_id] = timestamp or datetime.now()
    
    def get_device(self, device_id):
        """Get current state for a device."""
        return self.devices.get(device_id)
    
    def get_history(self, device_id, limit=None):
        """
        Get historical data for a device.
        
        Args:
            device_id: Unique device identifier
            limit: Optional limit on number of samples (from end)
        
        Returns:
            List of historical data samples
        """
        hist = list(self.history[device_id])
        if limit:
            return hist[-limit:]
        return hist
    
    def get_all_devices(self):
        """Get all active devices."""
        return dict(self.devices)
    
    def device_count(self):
        """Get count of active devices."""
        return len(self.devices)
    
    def prune_stale_devices(self, use_utc=False):
        """
        Remove devices that haven't sent data within timeout period.
        
        Args:
            use_utc: Whether to use UTC time (for web dashboard)
        """
        if not self.last_seen:
            return
        
        now = datetime.utcnow() if use_utc else datetime.now()
        cutoff = now - timedelta(seconds=self.device_timeout)
        
        stale_devices = [
            device_id for device_id, seen in self.last_seen.items()
            if seen < cutoff
        ]
        
        for device_id in stale_devices:
            self.devices.pop(device_id, None)
            self.history.pop(device_id, None)
            self.last_seen.pop(device_id, None)
    
    def clear(self):
        """Clear all device data."""
        self.devices.clear()
        self.history.clear()
        self.last_seen.clear()
