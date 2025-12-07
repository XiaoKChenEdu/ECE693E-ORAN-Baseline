#!/usr/bin/env python3
"""
Example test/demonstration of RIC Controller allocation logic.

This script demonstrates the proportional allocation algorithm without requiring
MQTT or ESP32 devices. Useful for testing and understanding RIC behavior.
"""

import sys
from pathlib import Path

# Add src to path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

from core.ric_controller import RICController


def print_section(title):
    """Print formatted section header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def demo_equal_demand():
    """Demonstrate allocation with equal demands."""
    print_section("Scenario 1: Equal Demand (3 devices)")

    ric = RICController(total_bandwidth_kbps=1500.0)

    # Simulate equal buffer sizes
    devices = {
        "device-001": {"buffer_size": 1000, "throughput": 400000, "latency": 30},
        "device-002": {"buffer_size": 1000, "throughput": 400000, "latency": 35},
        "device-003": {"buffer_size": 1000, "throughput": 400000, "latency": 32},
    }

    allocations = ric.compute_allocations(devices)
    summary = ric.get_allocation_summary()

    print("\nDevice Telemetry:")
    for dev_id, data in devices.items():
        print(
            f"  {dev_id}: buffer={data['buffer_size']} bytes, "
            f"throughput={data['throughput']/1000:.1f} Kbps"
        )

    print("\nRIC Allocations:")
    for dev_id, alloc in allocations.items():
        demand = ric.get_demand(dev_id)
        print(f"  {dev_id}: Demand={demand:.2f} Kbps → Allocated={alloc:.2f} Kbps")

    print(
        f"\nTotal Allocated: {summary['allocated_bandwidth_kbps']:.2f} / "
        f"{summary['total_bandwidth_kbps']:.2f} Kbps "
        f"({summary['utilization_percent']:.1f}%)"
    )

    print("\n✓ Expected: Near-equal allocation (~500 Kbps each)")


def demo_asymmetric_demand():
    """Demonstrate allocation with asymmetric demands."""
    print_section("Scenario 2: Asymmetric Demand (High/Low/Medium)")

    ric = RICController(total_bandwidth_kbps=1500.0)

    # Simulate different buffer sizes (primary demand indicator)
    devices = {
        "device-001": {
            "buffer_size": 15000,
            "throughput": 300000,
            "latency": 45,
        },  # High demand
        "device-002": {
            "buffer_size": 2000,
            "throughput": 100000,
            "latency": 25,
        },  # Low demand
        "device-003": {
            "buffer_size": 5000,
            "throughput": 200000,
            "latency": 30,
        },  # Medium demand
    }

    allocations = ric.compute_allocations(devices)
    summary = ric.get_allocation_summary()

    print("\nDevice Telemetry:")
    for dev_id, data in devices.items():
        print(
            f"  {dev_id}: buffer={data['buffer_size']:5d} bytes, "
            f"throughput={data['throughput']/1000:5.1f} Kbps"
        )

    print("\nRIC Allocations:")
    total_demand = sum(ric.device_demands.values())
    for dev_id, alloc in allocations.items():
        demand = ric.get_demand(dev_id)
        proportion = (demand / total_demand) * 100
        print(
            f"  {dev_id}: Demand={demand:6.2f} Kbps ({proportion:5.1f}%) → "
            f"Allocated={alloc:6.2f} Kbps"
        )

    print(
        f"\nTotal Allocated: {summary['allocated_bandwidth_kbps']:.2f} / "
        f"{summary['total_bandwidth_kbps']:.2f} Kbps "
        f"({summary['utilization_percent']:.1f}%)"
    )

    print("\n✓ Expected: Proportional to demand (device-001 gets most)")


def demo_requested_rate():
    """Demonstrate allocation using requested_rate."""
    print_section("Scenario 3: Explicit Requested Rate")

    ric = RICController(total_bandwidth_kbps=1500.0)

    # Devices with explicit requested rates
    devices = {
        "device-001": {"requested_rate": 800, "throughput": 400000, "latency": 30},
        "device-002": {"requested_rate": 300, "throughput": 200000, "latency": 35},
        "device-003": {"requested_rate": 500, "throughput": 300000, "latency": 32},
    }

    allocations = ric.compute_allocations(devices)
    summary = ric.get_allocation_summary()

    print("\nDevice Telemetry:")
    for dev_id, data in devices.items():
        print(f"  {dev_id}: requested_rate={data['requested_rate']} Kbps")

    print("\nRIC Allocations:")
    for dev_id, alloc in allocations.items():
        demand = ric.get_demand(dev_id)
        requested = devices[dev_id]["requested_rate"]
        print(
            f"  {dev_id}: Requested={requested} Kbps, Demand={demand:.2f} Kbps → "
            f"Allocated={alloc:.2f} Kbps"
        )

    print(
        f"\nTotal Allocated: {summary['allocated_bandwidth_kbps']:.2f} / "
        f"{summary['total_bandwidth_kbps']:.2f} Kbps "
        f"({summary['utilization_percent']:.1f}%)"
    )

    print("\n✓ Expected: Proportional to requested rates")


def demo_device_join_leave():
    """Demonstrate allocation when devices join/leave."""
    print_section("Scenario 4: Device Join/Leave")

    ric = RICController(total_bandwidth_kbps=1500.0)

    # Initial: 3 devices
    print("\n[Initial] 3 devices active:")
    devices = {
        "device-001": {"buffer_size": 1000, "throughput": 400000},
        "device-002": {"buffer_size": 1000, "throughput": 400000},
        "device-003": {"buffer_size": 1000, "throughput": 400000},
    }

    allocations = ric.compute_allocations(devices)
    for dev_id, alloc in allocations.items():
        print(f"  {dev_id}: {alloc:.2f} Kbps")

    # Device leaves
    print("\n[Update] Device-003 disconnects:")
    devices = {
        "device-001": {"buffer_size": 1000, "throughput": 400000},
        "device-002": {"buffer_size": 1000, "throughput": 400000},
    }

    allocations = ric.compute_allocations(devices)
    for dev_id, alloc in allocations.items():
        print(f"  {dev_id}: {alloc:.2f} Kbps")

    # New device joins
    print("\n[Update] Device-004 joins:")
    devices = {
        "device-001": {"buffer_size": 1000, "throughput": 400000},
        "device-002": {"buffer_size": 1000, "throughput": 400000},
        "device-004": {"buffer_size": 1000, "throughput": 400000},
    }

    allocations = ric.compute_allocations(devices)
    for dev_id, alloc in allocations.items():
        print(f"  {dev_id}: {alloc:.2f} Kbps")

    print("\n✓ Expected: Bandwidth redistributed as devices join/leave")


def demo_formula_breakdown():
    """Show step-by-step formula calculation."""
    print_section("Formula Breakdown: T_i = (D_i / Σ D_j) × T_total")

    ric = RICController(total_bandwidth_kbps=1500.0)

    devices = {
        "device-001": {"buffer_size": 10000},
        "device-002": {"buffer_size": 5000},
        "device-003": {"buffer_size": 3000},
    }

    print("\nStep 1: Estimate Demands (D_i)")
    demands = {}
    for dev_id, data in devices.items():
        demand = ric.estimate_demand(dev_id, data)
        demands[dev_id] = demand
        print(
            f"  D_{dev_id[-1]} = buffer_size × 0.008 = {data['buffer_size']} × 0.008 = {demand:.2f} Kbps"
        )

    print("\nStep 2: Calculate Total Demand (Σ D_j)")
    total_demand = sum(demands.values())
    print(
        f"  Σ D_j = {' + '.join(f'{d:.2f}' for d in demands.values())} = {total_demand:.2f} Kbps"
    )

    print("\nStep 3: Compute Proportional Allocations")
    T_total = 1500.0
    print(f"  T_total = {T_total} Kbps")

    allocations = ric.compute_allocations(devices)
    for dev_id, alloc in allocations.items():
        demand = demands[dev_id]
        proportion = demand / total_demand
        print(f"\n  T_{dev_id[-1]} = (D_{dev_id[-1]} / Σ D_j) × T_total")
        print(f"       = ({demand:.2f} / {total_demand:.2f}) × {T_total}")
        print(f"       = {proportion:.4f} × {T_total}")
        print(f"       = {alloc:.2f} Kbps")

    print("\nStep 4: Verify Total")
    total_alloc = sum(allocations.values())
    print(f"  Σ T_i = {' + '.join(f'{a:.2f}' for a in allocations.values())}")
    print(f"        = {total_alloc:.2f} Kbps ✓")


def main():
    """Run all demonstration scenarios."""
    print("\n" + "█" * 70)
    print("█" + " " * 68 + "█")
    print(
        "█"
        + "  O-RAN RIC Controller - Allocation Algorithm Demonstration".center(68)
        + "█"
    )
    print("█" + " " * 68 + "█")
    print("█" * 70)

    try:
        demo_equal_demand()
        demo_asymmetric_demand()
        demo_requested_rate()
        demo_device_join_leave()
        demo_formula_breakdown()

        print("\n" + "=" * 70)
        print("  ✓ All demonstrations completed successfully!")
        print("=" * 70)
        print("\nNext Steps:")
        print("  1. Start RIC dashboard: uv run src/main.py --ric-dashboard")
        print("  2. Deploy ESP32 firmware (see ESP32_INTEGRATION.md)")
        print("  3. Monitor allocations in real-time")
        print()

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
