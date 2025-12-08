#!/usr/bin/env python3
"""RIC (RAN Intelligent Controller) for O-RAN dynamic throughput allocation.

This module implements the closed-loop control logic:
1. Measurement: Subscribe to MQTT telemetry from ESP32 devices
2. Demand Estimation: Estimate demand D_i for each user
3. Allocation Computation: Calculate proportional throughput T_i
4. Enforcement: Publish allocated throughput back to ESP32s via MQTT
"""

from typing import Dict, Optional
from datetime import datetime
import logging


class RICController:
    """
    RAN Intelligent Controller for dynamic throughput allocation.

    Implements proportional demand-based allocation:
    T_i = (D_i / sum(D_j)) * T_total

    where:
    - T_i: Allocated throughput for user i
    - D_i: Estimated demand for user i
    - T_total: Total available bandwidth
    - N: Number of active users
    """

    def __init__(self, total_bandwidth_kbps: float = 1500.0):
        """
        Initialize RIC controller.

        Args:
            total_bandwidth_kbps: Total available bandwidth (default 1500 Kbps)
        """
        self.total_bandwidth_kbps = total_bandwidth_kbps
        self.device_allocations: Dict[str, float] = {}
        self.device_demands: Dict[str, float] = {}
        self.last_allocation_time: Optional[datetime] = None

        # Logging
        self.logger = logging.getLogger(__name__)

    def estimate_demand(self, device_id: str, telemetry: Dict) -> float:
        """
        Estimate Raw Demand D_i for a device based on telemetry.

        Returns:
            Raw demand in Kbps (without headroom or clamping)
        """
        # Priority 1: Current throughput as proxy (bps to Kbps)
        if "throughput" in telemetry and telemetry["throughput"] > 0:
            return telemetry["throughput"] / 1000.0

        # Priority 2: Explicit buffer size (convert bytes to Kbps equivalent)
        if "buffer_size" in telemetry and telemetry["buffer_size"] > 0:
            buffer_bytes = telemetry["buffer_size"]
            return buffer_bytes * 0.008  # 8 bits/byte / 1000

        # Priority 3: Explicit requested rate
        if "requested_rate" in telemetry and telemetry["requested_rate"] > 0:
            return telemetry["requested_rate"]

        # Fallback: Use a default small value or previous allocation
        return 100.0

    def compute_allocations(
        self, device_telemetry: Dict[str, Dict]
    ) -> Dict[str, float]:
        """
        Compute throughput allocations using Surplus Distribution Algorithm.
        
        Algorithm:
        1. Baseline Share: Equal_Share = Total / N
        2. Preprocess: Adjusted_Demand = min(Raw * 1.2, Total)
        3. Phase 1: 
           - If Adjusted <= Equal_Share: Alloc = Adjusted (Satisfied)
           - If Adjusted > Equal_Share: Alloc = Equal_Share (Unsatisfied)
        4. Phase 2: Distribute Surplus proportionally to Unsatisfied users.

        Args:
            device_telemetry: Dictionary mapping device_id -> telemetry_data

        Returns:
            Dictionary mapping device_id -> allocated_throughput_kbps
        """
        if not device_telemetry:
            return {}

        # Step 0: Get Raw Demands
        raw_demands = {}
        for device_id, telemetry in device_telemetry.items():
            raw_demands[device_id] = self.estimate_demand(device_id, telemetry)

        # Step 1: Determine Baseline Share
        num_users = len(device_telemetry)
        equal_share = self.total_bandwidth_kbps / num_users if num_users > 0 else 0

        # Step 2: Preprocess Demands (Headroom & Clamping)
        adjusted_demands = {}
        for device_id, raw in raw_demands.items():
            # Add 20% headroom and clamp
            adjusted = min(raw * 1.2, self.total_bandwidth_kbps)
            adjusted_demands[device_id] = adjusted
        
        self.device_demands = adjusted_demands

        # Step 3: Initial Allocation (Phase 1)
        allocations = {}
        unsatisfied_users = []
        used_bandwidth = 0.0

        for device_id, adjusted_demand in adjusted_demands.items():
            if adjusted_demand <= equal_share:
                # Case A: Satisfied
                alloc = adjusted_demand
                allocations[device_id] = alloc
            else:
                # Case B: Unsatisfied
                alloc = equal_share
                allocations[device_id] = alloc
                unsatisfied_users.append(device_id)
            
            used_bandwidth += alloc

        # Step 4: Distribute Surplus (Phase 2)
        remaining_bandwidth = self.total_bandwidth_kbps - used_bandwidth
        remaining_bandwidth = max(0.0, remaining_bandwidth)

        if unsatisfied_users and remaining_bandwidth > 0:
            # Calculate total adjusted demand of unsatisfied users for weighting
            total_unsatisfied_demand = sum(adjusted_demands[uid] for uid in unsatisfied_users)
            
            if total_unsatisfied_demand > 0:
                for device_id in unsatisfied_users:
                    weight = adjusted_demands[device_id]
                    extra_alloc = remaining_bandwidth * (weight / total_unsatisfied_demand)
                    allocations[device_id] += extra_alloc

        # Round allocations
        allocations = {k: round(v, 2) for k, v in allocations.items()}

        self.device_allocations = allocations
        self.last_allocation_time = datetime.utcnow()

        self.logger.info(f"RIC Allocation computed for {len(allocations)} devices")
        self.logger.debug(f"Allocations: {allocations}")

        return allocations

    def get_allocation(self, device_id: str) -> Optional[float]:
        """
        Get the current allocation for a specific device.

        Args:
            device_id: Device identifier

        Returns:
            Allocated throughput in Kbps, or None if not allocated
        """
        return self.device_allocations.get(device_id)

    def get_demand(self, device_id: str) -> Optional[float]:
        """
        Get the estimated demand for a specific device.

        Args:
            device_id: Device identifier

        Returns:
            Estimated demand in Kbps, or None if not estimated
        """
        return self.device_demands.get(device_id)

    def get_allocation_summary(self) -> Dict:
        """
        Get summary of current allocations.

        Returns:
            Dictionary with allocation summary statistics
        """
        if not self.device_allocations:
            return {
                "total_bandwidth_kbps": self.total_bandwidth_kbps,
                "active_devices": 0,
                "allocated_bandwidth_kbps": 0,
                "utilization_percent": 0,
                "last_allocation": None,
                "allocations": {},
            }

        total_allocated = sum(self.device_allocations.values())
        utilization = (total_allocated / self.total_bandwidth_kbps) * 100

        return {
            "total_bandwidth_kbps": self.total_bandwidth_kbps,
            "active_devices": len(self.device_allocations),
            "allocated_bandwidth_kbps": round(total_allocated, 2),
            "utilization_percent": round(utilization, 2),
            "last_allocation": (
                self.last_allocation_time.isoformat() + "Z"
                if self.last_allocation_time
                else None
            ),
            "allocations": self.device_allocations.copy(),
            "demands": self.device_demands.copy(),
        }

    def set_total_bandwidth(self, bandwidth_kbps: float):
        """
        Update total available bandwidth.

        Args:
            bandwidth_kbps: New total bandwidth in Kbps
        """
        self.total_bandwidth_kbps = bandwidth_kbps
        self.logger.info(f"Total bandwidth updated to {bandwidth_kbps} Kbps")

    def reset(self):
        """Reset all allocations and demands."""
        self.device_allocations.clear()
        self.device_demands.clear()
        self.last_allocation_time = None
        self.logger.info("RIC Controller reset")
