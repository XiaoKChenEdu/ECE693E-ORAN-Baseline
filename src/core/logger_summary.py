#!/usr/bin/env python3
"""Summary statistics generation for baseline data logger."""


class LoggerSummary:
    """Generates summary statistics for device telemetry."""
    
    @staticmethod
    def print_header():
        """Print summary header."""
        print("\n" + "=" * 80)
        print("📈 BASELINE SUMMARY STATISTICS")
        print("=" * 80)
    
    @staticmethod
    def print_device_summary(device_id, history_samples):
        """
        Print summary statistics for a single device.
        
        Args:
            device_id: Device identifier
            history_samples: List of all telemetry samples for this device
        """
        if len(history_samples) == 0:
            return
        
        latest = history_samples[-1]
        scenario = latest.get('scenario_label') or latest.get('scenario', 'baseline')
        priority = (latest.get('priority') or 'n/a').upper()
        request = latest.get('resource_request_kbps', 0)
        
        print(f"\n{device_id}:")
        print(f"  Total samples: {len(history_samples)}")
        print(f"  Scenario: {scenario} [{priority}] | Requested: {request:.1f} Kbps")
        
        # RSSI statistics
        rssi_values = [d['rssi'] for d in history_samples]
        print(f"  RSSI - Min: {min(rssi_values):>4} dBm, "
              f"Max: {max(rssi_values):>4} dBm, "
              f"Avg: {sum(rssi_values)/len(rssi_values):>5.1f} dBm")
        
        # Latency statistics
        latency_values = [d['latency'] for d in history_samples if d['latency'] > 0]
        if latency_values:
            print(f"  Latency - Min: {min(latency_values):>4} ms, "
                  f"Max: {max(latency_values):>4} ms, "
                  f"Avg: {sum(latency_values)/len(latency_values):>5.1f} ms")
        
        # Throughput statistics
        throughput_values = [d['throughput'] for d in history_samples]
        avg_tput = sum(throughput_values) / len(throughput_values)
        print(f"  Throughput - Avg: {avg_tput/1000:>6.1f} Kbps")
    
    @staticmethod
    def print_footer(log_file_path):
        """Print summary footer with instructions."""
        print("\n" + "=" * 80)
        print(f"✓ Full data saved to: {log_file_path}")
        print("  Run: uv run python src/analyze_baseline.py")
    
    @classmethod
    def generate_summary(cls, device_history, log_file_path):
        """
        Generate and print complete summary statistics.
        
        Args:
            device_history: Dictionary mapping device_id -> deque of samples
            log_file_path: Path to CSV log file
        """
        cls.print_header()
        
        for device_id, hist in device_history.items():
            history_samples = list(hist)
            cls.print_device_summary(device_id, history_samples)
        
        cls.print_footer(log_file_path)
