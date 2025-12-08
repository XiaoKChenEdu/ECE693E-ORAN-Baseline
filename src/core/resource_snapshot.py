#!/usr/bin/env python3
"""Resource snapshot builder for baseline dashboard API."""

from datetime import datetime


class ResourceSnapshot:
    """Builds resource allocation snapshots for API endpoints."""
    
    @staticmethod
    def build_snapshot(devices, capacity_kbps, history_dict):
        """
        Build a complete resource allocation snapshot.
        
        Args:
            devices: Dictionary of device_id -> device_data
            capacity_kbps: Total resource capacity in Kbps
            history_dict: Dictionary mapping device_id -> deque of samples
        
        Returns:
            Dictionary containing snapshot data for API response
        """
        device_list = list(devices.values())
        device_count = len(device_list)
        
        # Calculate expected shares
        expected_share_kbps = capacity_kbps / device_count if device_count else capacity_kbps
        expected_share_pct = 100 / device_count if device_count else 0
        
        # Calculate total observed throughput
        total_observed_kbps = sum(max(d.get('throughput', 0), 0) for d in device_list) / 1000
        total_for_share = total_observed_kbps if total_observed_kbps > 0 else 1
        
        # Collect metrics from history
        sample_count = 0
        latency_values = []
        jitter_values = []
        
        for history in history_dict.values():
            sample_count += min(len(history), 20)
            latency_values.extend([h.get('latency', 0) for h in history if h.get('latency', 0) > 0])
            jitter_values.extend([h.get('jitter', 0) for h in history if h.get('jitter', 0) > 0])
        
        latency_gap = (max(latency_values) - min(latency_values)) if len(latency_values) >= 2 else 0
        jitter_gap = (max(jitter_values) - min(jitter_values)) if len(jitter_values) >= 2 else 0
        
        # Calculate averages
        avg_latency = sum(latency_values) / len(latency_values) if latency_values else 0
        
        # Build device snapshots
        snapshot_devices = []
        for data in device_list:
            device_snapshot = ResourceSnapshot._build_device_snapshot(
                data, 
                expected_share_kbps, 
                expected_share_pct,
                total_for_share,
                capacity_kbps,
                device_count
            )
            snapshot_devices.append(device_snapshot)
        
        return {
            'capacity_kbps': capacity_kbps,
            'device_count': device_count,
            'expected_share_kbps': round(expected_share_kbps, 2) if device_count else capacity_kbps,
            'expected_share_pct': round(expected_share_pct, 2) if device_count else 0,
            'total_observed_kbps': round(total_observed_kbps, 2),
            'sample_count': sample_count,
            'latency_gap_ms': round(latency_gap, 2),
            'avg_latency_ms': round(avg_latency, 2),
            'jitter_gap_ms': round(jitter_gap, 2),
            'baseline_assumption': 'equal-share',
            'devices': snapshot_devices,
            'last_updated': datetime.utcnow().isoformat() + 'Z'
        }
    
    @staticmethod
    def _build_device_snapshot(data, expected_share_kbps, expected_share_pct, 
                               total_for_share, capacity, device_count):
        """
        Build snapshot for a single device.
        
        Args:
            data: Device telemetry data
            expected_share_kbps: Expected equal share in Kbps
            expected_share_pct: Expected equal share percentage
            total_for_share: Total throughput for percentage calculations
            capacity: Total capacity in Kbps
            device_count: Number of active devices
        
        Returns:
            Dictionary containing device snapshot
        """
        observed_kbps = max(data.get('throughput', 0), 0) / 1000
        capped_kbps = min(observed_kbps, expected_share_kbps) if device_count else observed_kbps
        
        # Calculate share percentages
        raw_share_pct = (observed_kbps / total_for_share * 100) if total_for_share else 0
        share_pct = min(raw_share_pct, expected_share_pct) if device_count else raw_share_pct
        
        # Calculate relative share percentage
        if expected_share_kbps > 0:
            relative_share_pct = min(
                (capped_kbps / expected_share_kbps) * expected_share_pct, 
                expected_share_pct
            )
        elif capacity > 0:
            relative_share_pct = (capped_kbps / capacity) * 100
        else:
            relative_share_pct = 0
        
        scenario_key = data.get('scenario', data.get('device_type', 'unknown'))
        scenario_label = data.get('scenario_label') or scenario_key or 'Baseline'
        
        return {
            'device_id': data.get('device_id'),
            'device_type': data.get('device_type'),
            'scenario': scenario_key,
            'scenario_label': str(scenario_label).title(),
            'priority': data.get('priority', 'n/a'),
            'observed_kbps': round(capped_kbps, 2),
            'reported_kbps': round(observed_kbps, 2),
            'expected_kbps': round(expected_share_kbps, 2) if device_count else 0,
            'expected_pct': round(expected_share_pct, 2) if device_count else 0,
            'share_pct': round(share_pct, 2),
            'relative_share_pct': round(relative_share_pct, 2),
            'delta_kbps': round(capped_kbps - expected_share_kbps, 2) if device_count else round(capped_kbps, 2),
            'request_kbps': data.get('resource_request_kbps', observed_kbps),
            'latency_ms': data.get('latency', 0),
            'rssi': data.get('rssi', 0),
            'jitter_ms': data.get('jitter', 0)
        }
