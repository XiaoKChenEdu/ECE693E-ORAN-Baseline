#!/usr/bin/env python3
"""CSV logging functionality for baseline telemetry data."""

import csv
from datetime import datetime
from pathlib import Path


class CSVLogger:
    """Handles CSV file operations for telemetry logging."""
    
    CSV_HEADERS = [
        'timestamp', 'device_id', 'device_type',
        'rssi', 'latency', 'throughput', 'data_sent',
        'jitter', 'priority', 'scenario',
        'resource_request_kbps', 'message_count'
    ]
    
    def __init__(self, log_file_path):
        """
        Initialize CSV logger.
        
        Args:
            log_file_path: Path to the CSV log file
        """
        self.log_file = Path(log_file_path)
        self.init_csv()
    
    def init_csv(self):
        """Create CSV file with headers if it doesn't exist."""
        if not self.log_file.exists():
            # Ensure parent directory exists
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.log_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(self.CSV_HEADERS)
    
    def log_telemetry(self, data):
        """
        Append telemetry data to CSV file.
        
        Args:
            data: Dictionary containing device telemetry
        """
        with open(self.log_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                datetime.now().isoformat(),
                data.get('device_id', ''),
                data.get('device_type', ''),
                data.get('rssi', 0),
                data.get('latency', 0),
                data.get('throughput', 0),
                data.get('data_sent', 0),
                data.get('jitter', 0),
                data.get('priority', ''),
                data.get('scenario', ''),
                data.get('resource_request_kbps', 0),
                data.get('message_count', 0)
            ])
    
    def get_path(self):
        """Get the path to the log file."""
        return self.log_file
