#!/usr/bin/env python3
"""Terminal dashboard display for baseline data logger."""

import os
from datetime import datetime


class LoggerDisplay:
    """Handles terminal UI for the data logger."""
    
    @staticmethod
    def clear_screen():
        """Clear the terminal screen."""
        os.system('clear' if os.name == 'posix' else 'cls')
    
    @staticmethod
    def print_header(message_count, runtime_seconds):
        """Print the dashboard header."""
        print("=" * 80)
        print(f"📊 BASELINE DATA LOGGER - {datetime.now().strftime('%H:%M:%S')}")
        print(f"Runtime: {int(runtime_seconds)}s | Messages: {message_count}")
        print("=" * 80)
        print("⚠️  NO RIC CONTROL - Collecting baseline performance data")
        print("=" * 80)
    
    @staticmethod
    def print_device_info(device_id, data, expected_share_pct, total_throughput):
        """
        Print detailed information for a single device.
        
        Args:
            device_id: Device identifier
            data: Device telemetry data
            expected_share_pct: Expected equal share percentage
            total_throughput: Total throughput across all devices
        """
        device_type = data.get('device_type', 'unknown')
        scenario = data.get('scenario_label') or data.get('scenario', 'baseline')
        priority = (data.get('priority') or 'n/a').upper()
        request = data.get('resource_request_kbps', 0)
        
        # Select icon based on priority
        icon = "🎮" if priority == 'HIGH' else ("🕹️" if priority == 'MEDIUM' else "💬")
        
        # Calculate share percentages
        raw_share_pct = (max(data.get('throughput', 0), 0) / total_throughput) * 100
        observed_share_pct = min(raw_share_pct, expected_share_pct) if expected_share_pct > 0 else 0
        
        # Print device info
        print(f"\n{icon} Device: {device_id} ({device_type})")
        print(f"   Scenario:      {scenario} [{priority}]")
        print(f"   Signal (RSSI):  {data.get('rssi', 0):>4} dBm")
        print(f"   Latency:        {data.get('latency', 0):>4} ms")
        print(f"   Throughput:     {data.get('throughput', 0)/1000:>6.1f} Kbps")
        print(f"   Data Sent:      {data.get('data_sent', 0):>6} bytes")
        print(f"   Jitter:         {data.get('jitter', 0):>4} ms")
        print(f"   Priority:       {priority}")
        print(f"   Requested Tput: {request:>6.1f} Kbps")
        print(f"   Fair Share vs Observed: {expected_share_pct:>5.1f}% | {observed_share_pct:>5.1f}%")
    
    @staticmethod
    def print_device_averages(history_samples):
        """
        Print 10-sample averages for a device.
        
        Args:
            history_samples: List of recent telemetry samples (last 10)
        """
        if len(history_samples) < 10:
            return
        
        avg_rssi = sum(d['rssi'] for d in history_samples) / len(history_samples)
        avg_latency = sum(d['latency'] for d in history_samples) / len(history_samples)
        avg_throughput = sum(d['throughput'] for d in history_samples) / len(history_samples)
        
        print(f"   10s Avg RSSI:   {avg_rssi:>4.1f} dBm")
        print(f"   10s Avg Latency:{avg_latency:>4.1f} ms")
        print(f"   10s Avg Tput:   {avg_throughput/1000:>6.1f} Kbps")
    
    @staticmethod
    def print_footer(log_file_path):
        """Print the dashboard footer."""
        print(f"\n📝 Logging to: {log_file_path}")
        print("=" * 80)
        print("Press Ctrl+C to stop and generate summary")
    
    @classmethod
    def display_dashboard(cls, devices, device_count, log_file_path, message_count, runtime_seconds):
        """
        Display full terminal dashboard.
        
        Args:
            devices: Dictionary of device_id -> device_data
            device_count: Number of active devices
            log_file_path: Path to CSV log file
            message_count: Total messages received
            runtime_seconds: Runtime in seconds
        """
        cls.clear_screen()
        cls.print_header(message_count, runtime_seconds)
        
        expected_share_pct = (100 / device_count) if device_count else 0
        total_throughput = sum(max(d.get('throughput', 0), 0) for d in devices.values())
        total_throughput = total_throughput if total_throughput > 0 else 1
        
        # Print each device
        for device_id, data in sorted(devices.items()):
            cls.print_device_info(device_id, data, expected_share_pct, total_throughput)
        
        cls.print_footer(log_file_path)
