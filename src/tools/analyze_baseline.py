#!/usr/bin/env python3
"""Baseline data analysis tool - generates plots and statistics from CSV logs."""

import pandas as pd
import matplotlib.pyplot as plt
import sys
from pathlib import Path

try:
    from ..core import Settings
except ImportError:
    from core import Settings


def analyze_baseline(device_id='all', csv_file=None, output_dir=None):
    """
    Analyze baseline telemetry data and generate plots.
    
    Args:
        device_id: Device ID to analyze, or 'all' for all devices (default: 'all')
        csv_file: Path to CSV file (defaults to Settings.get_log_path())
        output_dir: Output directory for plots (defaults to Settings.DATA_DIR)
    """
    # Use Settings or defaults
    if csv_file is None:
        csv_file = Settings.get_log_path()
    else:
        csv_file = Path(csv_file)
    
    if output_dir is None:
        output_dir = Settings.DATA_DIR
    else:
        output_dir = Path(output_dir)
    
    if not csv_file.exists():
        print(f"✗ File not found: {csv_file}")
        print("  Run data_logger.py first to collect data")
        return
    
    print(f"📊 Analyzing {csv_file}...")
    df = pd.read_csv(csv_file)
    
    if len(df) == 0:
        print("✗ No data in CSV file")
        return
    
    # Get unique devices
    device_ids = df['device_id'].unique()
    
    if len(device_ids) == 0:
        print("✗ No devices found in data")
        return
    
    # Filter by device_id if specified
    if device_id != 'all':
        if device_id not in device_ids:
            print(f"✗ Device '{device_id}' not found in data")
            print(f"  Available devices: {', '.join(device_ids)}")
            return
        df = df[df['device_id'] == device_id]
        device_ids = [device_id]
        print(f"Analyzing device: {device_id}")
    else:
        print(f"Found {len(device_ids)} device(s): {', '.join(device_ids)}")
    
    # Try to identify device types for plotting
    heavy = df[df['device_id'].str.contains('heavy|streaming|gaming', case=False, na=False)]
    light = df[df['device_id'].str.contains('light|text|message', case=False, na=False)]
    
    # If specific device types not found, use all devices
    if len(heavy) == 0 and len(light) == 0:
        if device_id == 'all':
            print("⚠️  Device type classification not detected, analyzing all devices collectively")
        devices = [(device_id, df[df['device_id'] == device_id]) for device_id in device_ids]
        _plot_multi_device(devices, output_dir, csv_file, device_id)
        return
    
    if len(heavy) == 0 or len(light) == 0:
        print("⚠️  Only one device type found")
        print(f"   Heavy/streaming devices: {len(heavy)} samples")
        print(f"   Light/messaging devices: {len(light)} samples")
        if len(heavy) > 0:
            _plot_single_category(heavy, "Heavy/Streaming", output_dir, csv_file, device_id)
        else:
            _plot_single_category(light, "Light/Messaging", output_dir, csv_file, device_id)
        return
    
    # Standard two-device analysis
    _plot_comparison(heavy, light, output_dir, csv_file)


def _plot_comparison(heavy, light, output_dir, csv_file):
    """Plot comparison between heavy and light devices."""
    # Create figure
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Baseline Network Performance (No RIC Control)', 
                 fontsize=16, fontweight='bold')
    
    # RSSI
    axes[0, 0].plot(heavy.index, heavy['rssi'], 
                    label='Heavy (Streaming)', color='red', linewidth=2)
    axes[0, 0].plot(light.index, light['rssi'], 
                    label='Light (Messaging)', color='green', linewidth=2)
    axes[0, 0].set_title('Signal Strength (RSSI)', fontsize=14)
    axes[0, 0].set_ylabel('RSSI (dBm)')
    axes[0, 0].set_xlabel('Sample')
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)
    
    # Latency
    axes[0, 1].plot(heavy.index, heavy['latency'], 
                    label='Heavy', color='red', linewidth=2)
    axes[0, 1].plot(light.index, light['latency'], 
                    label='Light', color='green', linewidth=2)
    axes[0, 1].set_title('Network Latency', fontsize=14)
    axes[0, 1].set_ylabel('Latency (ms)')
    axes[0, 1].set_xlabel('Sample')
    axes[0, 1].legend()
    axes[0, 1].grid(True, alpha=0.3)
    
    # Throughput
    axes[1, 0].plot(heavy.index, heavy['throughput']/1000, 
                    label='Heavy', color='red', linewidth=2)
    axes[1, 0].plot(light.index, light['throughput']/1000, 
                    label='Light', color='green', linewidth=2)
    axes[1, 0].set_title('Throughput', fontsize=14)
    axes[1, 0].set_ylabel('Throughput (Kbps)')
    axes[1, 0].set_xlabel('Sample')
    axes[1, 0].legend()
    axes[1, 0].grid(True, alpha=0.3)
    
    # Statistics
    stats_text = f"""
BASELINE STATISTICS (NO RIC CONTROL)

Heavy Device (Streaming):
  Samples:        {len(heavy)}
  Avg RSSI:       {heavy['rssi'].mean():.1f} dBm
  Min RSSI:       {heavy['rssi'].min()} dBm
  Max RSSI:       {heavy['rssi'].max()} dBm
  Avg Latency:    {heavy['latency'].mean():.1f} ms
  Max Latency:    {heavy['latency'].max()} ms
  Avg Throughput: {heavy['throughput'].mean()/1000:.1f} Kbps

Light Device (Messaging):
  Samples:        {len(light)}
  Avg RSSI:       {light['rssi'].mean():.1f} dBm
  Min RSSI:       {light['rssi'].min()} dBm
  Max RSSI:       {light['rssi'].max()} dBm
  Avg Latency:    {light['latency'].mean():.1f} ms
  Max Latency:    {light['latency'].max()} ms
  Avg Throughput: {light['throughput'].mean()/1000:.1f} Kbps

⚠️ No intelligent RIC control applied
"""
    axes[1, 1].text(0.05, 0.5, stats_text, 
                    fontsize=10, family='monospace',
                    verticalalignment='center')
    axes[1, 1].axis('off')
    
    plt.tight_layout()
    
    output_file = output_dir / 'baseline_analysis.png'
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"✓ Analysis saved to {output_file}")
    
    # Console output
    print("\n" + "="*60)
    print(stats_text)
    print("="*60)


def _plot_single_category(data, category_name, output_dir, csv_file, device_id='all'):
    """Plot single device category."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(f'Baseline Network Performance - {category_name}', 
                 fontsize=16, fontweight='bold')
    
    axes[0, 0].plot(data.index, data['rssi'], color='blue', linewidth=2)
    axes[0, 0].set_title('Signal Strength (RSSI)', fontsize=14)
    axes[0, 0].set_ylabel('RSSI (dBm)')
    axes[0, 0].set_xlabel('Sample')
    axes[0, 0].grid(True, alpha=0.3)
    
    axes[0, 1].plot(data.index, data['latency'], color='orange', linewidth=2)
    axes[0, 1].set_title('Network Latency', fontsize=14)
    axes[0, 1].set_ylabel('Latency (ms)')
    axes[0, 1].set_xlabel('Sample')
    axes[0, 1].grid(True, alpha=0.3)
    
    axes[1, 0].plot(data.index, data['throughput']/1000, color='green', linewidth=2)
    axes[1, 0].set_title('Throughput', fontsize=14)
    axes[1, 0].set_ylabel('Throughput (Kbps)')
    axes[1, 0].set_xlabel('Sample')
    axes[1, 0].grid(True, alpha=0.3)
    
    stats_text = f"""
{category_name} Statistics:
  Samples:        {len(data)}
  Avg RSSI:       {data['rssi'].mean():.1f} dBm
  Min RSSI:       {data['rssi'].min()} dBm
  Max RSSI:       {data['rssi'].max()} dBm
  Avg Latency:    {data['latency'].mean():.1f} ms
  Max Latency:    {data['latency'].max()} ms
  Avg Throughput: {data['throughput'].mean()/1000:.1f} Kbps
"""
    axes[1, 1].text(0.05, 0.5, stats_text, 
                    fontsize=12, family='monospace',
                    verticalalignment='center')
    axes[1, 1].axis('off')
    
    plt.tight_layout()
    
    if device_id == 'all':
        filename = f'baseline_analysis_{category_name.lower().replace("/", "_")}.png'
    else:
        filename = f'baseline_analysis_{device_id}.png'
    output_file = output_dir / filename
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"✓ Analysis saved to {output_file}")
    print(stats_text)


def _plot_multi_device(devices, output_dir, csv_file, device_id='all'):
    """Plot multiple devices on same charts."""
    colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown']
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Baseline Network Performance - All Devices', 
                 fontsize=16, fontweight='bold')
    
    for idx, (device_id, data) in enumerate(devices):
        color = colors[idx % len(colors)]
        axes[0, 0].plot(data.index, data['rssi'], 
                       label=device_id, color=color, linewidth=2)
        axes[0, 1].plot(data.index, data['latency'], 
                       label=device_id, color=color, linewidth=2)
        axes[1, 0].plot(data.index, data['throughput']/1000, 
                       label=device_id, color=color, linewidth=2)
    
    axes[0, 0].set_title('Signal Strength (RSSI)', fontsize=14)
    axes[0, 0].set_ylabel('RSSI (dBm)')
    axes[0, 0].set_xlabel('Sample')
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)
    
    axes[0, 1].set_title('Network Latency', fontsize=14)
    axes[0, 1].set_ylabel('Latency (ms)')
    axes[0, 1].set_xlabel('Sample')
    axes[0, 1].legend()
    axes[0, 1].grid(True, alpha=0.3)
    
    axes[1, 0].set_title('Throughput', fontsize=14)
    axes[1, 0].set_ylabel('Throughput (Kbps)')
    axes[1, 0].set_xlabel('Sample')
    axes[1, 0].legend()
    axes[1, 0].grid(True, alpha=0.3)
    
    stats_lines = []
    for device_id, data in devices:
        stats_lines.append(f"{device_id}:")
        stats_lines.append(f"  Samples: {len(data)}")
        stats_lines.append(f"  Avg RSSI: {data['rssi'].mean():.1f} dBm")
        stats_lines.append(f"  Avg Latency: {data['latency'].mean():.1f} ms")
        stats_lines.append(f"  Avg Tput: {data['throughput'].mean()/1000:.1f} Kbps")
        stats_lines.append("")
    
    stats_text = "\n".join(stats_lines)
    axes[1, 1].text(0.05, 0.5, stats_text, 
                    fontsize=10, family='monospace',
                    verticalalignment='center')
    axes[1, 1].axis('off')
    
    plt.tight_layout()
    
    if device_id == 'all' or len(devices) > 1:
        filename = 'baseline_analysis_all_devices.png'
    else:
        filename = f'baseline_analysis_{devices[0][0]}.png'
    output_file = output_dir / filename
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"✓ Analysis saved to {output_file}")
    print(stats_text)


if __name__ == '__main__':
    csv_file = sys.argv[1] if len(sys.argv) > 1 else None
    analyze_baseline(csv_file)
  