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
        Estimate demand D_i for a device based on telemetry.

        Strategy: Use buffer status or requested rate as demand indicator.
        - If buffer_size is available: demand = buffer_size (bytes waiting)
        - If requested_rate is available: demand = requested_rate
        - Fallback: Use current throughput as demand proxy

        Args:
            device_id: Device identifier
            telemetry: Device telemetry data dictionary
                       Expected keys: 'buffer_size', 'requested_rate', 'throughput'

        Returns:
            Estimated demand in Kbps
        """
        # Priority 1: Current throughput as proxy (bps to Kbps)
        # User requested proportional distribution based on reported throughputs
        if "throughput" in telemetry and telemetry["throughput"] > 0:
            current_kbps = telemetry["throughput"] / 1000.0
            # Add headroom: assume device wants 20% more than current
            demand_kbps = current_kbps * 1.2
            return min(demand_kbps, self.total_bandwidth_kbps)

        # Priority 2: Explicit buffer size (convert bytes to Kbps equivalent)
        if "buffer_size" in telemetry and telemetry["buffer_size"] > 0:
            # Normalize buffer size to a demand metric
            # Assumption: buffer_size in bytes, scale to Kbps demand
            # Higher buffer = higher demand
            buffer_bytes = telemetry["buffer_size"]
            demand_kbps = min(
                buffer_bytes * 0.008, self.total_bandwidth_kbps
            )  # 8 bits/byte / 1000
            return max(demand_kbps, 1.0)  # Minimum 1 Kbps

        # Priority 3: Explicit requested rate
        if "requested_rate" in telemetry and telemetry["requested_rate"] > 0:
            requested = telemetry["requested_rate"]
            # Cap at total bandwidth
            return min(requested, self.total_bandwidth_kbps)

        # Fallback: Equal share demand
        return self.total_bandwidth_kbps / max(len(self.device_demands), 1)

    def compute_allocations(
        self, device_telemetry: Dict[str, Dict]
    ) -> Dict[str, float]:
        """
        Compute throughput allocations using Two-Pass Strategy with Safety Floor.
        
        Algorithm:
        1. Calculate tentative proportional share.
        2. Check for starvation (share < 10% of total bandwidth).
        3. If starvation detected:
           - Pass 1: Allocate full demand to starving devices.
           - Pass 2: Distribute remaining bandwidth proportionally to others.
        4. Else: Use standard proportional allocation.

        Args:
            device_telemetry: Dictionary mapping device_id -> telemetry_data

        Returns:
            Dictionary mapping device_id -> allocated_throughput_kbps
        """
        if not device_telemetry:
            return {}

        # Step 1: Estimate demands for all devices
        demands = {}
        for device_id, telemetry in device_telemetry.items():
            demand = self.estimate_demand(device_id, telemetry)
            demands[device_id] = demand

        self.device_demands = demands

        # Step 2: Calculate total demand
        total_demand = sum(demands.values())
        allocations = {}

        if total_demand == 0:
            # No demand - equal share
            equal_share = self.total_bandwidth_kbps / len(device_telemetry)
            allocations = {device_id: equal_share for device_id in device_telemetry}
        else:
            # Initial Proportional Calculation
            tentative_allocations = {}
            starving_devices = []
            safety_floor = 0.10 * self.total_bandwidth_kbps
            
            for device_id, demand in demands.items():
                share = (demand / total_demand) * self.total_bandwidth_kbps
                tentative_allocations[device_id] = share
                if share < safety_floor:
                    starving_devices.append(device_id)
            
            if not starving_devices:
                # No Starvation Case: Use standard proportional split
                allocations = {k: round(v, 2) for k, v in tentative_allocations.items()}
            else:
                # Two-Pass Re-allocation
                self.logger.info(f"Starvation detected for {len(starving_devices)} devices. Applying safety floor.")
                
                # Pass 1: Protection (Allocate full demand to starving devices)
                remaining_bandwidth = self.total_bandwidth_kbps
                remaining_devices = []
                
                for device_id in demands:
                    if device_id in starving_devices:
                        # Allocate full requested demand
                        alloc = demands[device_id]
                        allocations[device_id] = alloc
                        remaining_bandwidth -= alloc
                    else:
                        remaining_devices.append(device_id)
                
                # Ensure we don't have negative bandwidth
                remaining_bandwidth = max(0, remaining_bandwidth)
                
                # Pass 2: Proportional Split for non-starving devices
                if remaining_devices:
                    remaining_total_demand = sum(demands[d] for d in remaining_devices)
                    
                    if remaining_total_demand > 0:
                        for device_id in remaining_devices:
                            proportion = demands[device_id] / remaining_total_demand
                            alloc = proportion * remaining_bandwidth
                            allocations[device_id] = alloc
                    else:
                        # Edge case: Remaining devices have 0 demand
                        if remaining_bandwidth > 0:
                             share = remaining_bandwidth / len(remaining_devices)
                             for device_id in remaining_devices:
                                 allocations[device_id] = share
                        else:
                             for device_id in remaining_devices:
                                 allocations[device_id] = 0
                
                # Round allocations
                allocations = {k: round(v, 2) for k, v in allocations.items()}

        self.device_allocations = allocations
        self.last_allocation_time = datetime.utcnow()

        self.logger.info(f"RIC Allocation computed for {len(allocations)} devices")
        self.logger.debug(f"Demands: {demands}")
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
