"""Data models for solar + BESS dispatch simulation and Indian DISCOM ToD tariffs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BatterySpec:
    """Physical and operational constraints for a Battery Energy Storage System (LFP/BESS)."""

    capacity_kwh: float
    max_charge_kw: float
    max_discharge_kw: float
    min_soc_pct: float = 10.0
    max_soc_pct: float = 95.0
    initial_soc_pct: float = 30.0
    charge_efficiency: float = 0.95
    discharge_efficiency: float = 0.95

    def __post_init__(self) -> None:
        if self.capacity_kwh <= 0:
            raise ValueError("capacity_kwh must be > 0.")
        if self.max_charge_kw <= 0 or self.max_discharge_kw <= 0:
            raise ValueError("max_charge_kw and max_discharge_kw must be > 0.")
        if not (0.0 <= self.min_soc_pct < self.max_soc_pct <= 100.0):
            raise ValueError("Require 0 <= min_soc_pct < max_soc_pct <= 100.")
        if not (self.min_soc_pct <= self.initial_soc_pct <= self.max_soc_pct):
            raise ValueError("initial_soc_pct must lie within [min_soc_pct, max_soc_pct].")
        if not (0.0 < self.charge_efficiency <= 1.0 and 0.0 < self.discharge_efficiency <= 1.0):
            raise ValueError("Efficiencies must lie in (0, 1].")

    @property
    def min_energy_kwh(self) -> float:
        return self.capacity_kwh * (self.min_soc_pct / 100.0)

    @property
    def max_energy_kwh(self) -> float:
        return self.capacity_kwh * (self.max_soc_pct / 100.0)


@dataclass(frozen=True)
class TariffProfile:
    """24-hour Time-of-Day (ToD) tariff schedule in INR/kWh for an Indian DISCOM."""

    name: str
    description: str
    hourly_import_inr_per_kwh: tuple[float, ...]
    export_inr_per_kwh: float = 3.0
    peak_demand_limit_kw: float | None = None
    demand_charge_inr_per_kw_month: float = 400.0

    def __post_init__(self) -> None:
        if len(self.hourly_import_inr_per_kwh) != 24:
            raise ValueError("hourly_import_inr_per_kwh must contain exactly 24 hourly rates.")

    def rate_for_hour(self, hour: int) -> float:
        return self.hourly_import_inr_per_kwh[hour % 24]


@dataclass(frozen=True)
class LoadSolarPoint:
    """Single interval input for site load and rooftop/onsite solar generation."""

    interval_index: int
    hour: int
    load_kw: float
    solar_kw: float
    duration_hours: float = 1.0


@dataclass(frozen=True)
class DispatchInterval:
    """Per-interval dispatch output comparing baseline grid usage with BESS-optimized usage."""

    interval_index: int
    hour: int
    tariff_inr_per_kwh: float
    load_kw: float
    solar_kw: float
    baseline_grid_import_kw: float
    optimized_grid_import_kw: float
    optimized_grid_export_kw: float
    battery_charge_kw: float
    battery_discharge_kw: float
    soc_pct: float
    baseline_cost_inr: float
    optimized_cost_inr: float


@dataclass(frozen=True)
class SimulationResult:
    """Summary metrics and full schedule from a dispatch simulation run."""

    tariff_name: str
    battery_capacity_kwh: float
    emission_factor_kg_per_kwh: float
    intervals: tuple[DispatchInterval, ...]
    baseline_energy_cost_inr: float
    optimized_energy_cost_inr: float
    energy_savings_inr: float
    baseline_peak_kw: float
    optimized_peak_kw: float
    peak_reduction_kw: float
    estimated_monthly_demand_savings_inr: float
    baseline_grid_import_kwh: float
    optimized_grid_import_kwh: float
    co2_avoided_kg: float
    solar_self_consumption_pct: float

    def to_dict(self) -> dict[str, object]:
        return {
            "tariff_name": self.tariff_name,
            "battery_capacity_kwh": self.battery_capacity_kwh,
            "emission_factor_kg_per_kwh": self.emission_factor_kg_per_kwh,
            "baseline_energy_cost_inr": round(self.baseline_energy_cost_inr, 2),
            "optimized_energy_cost_inr": round(self.optimized_energy_cost_inr, 2),
            "energy_savings_inr": round(self.energy_savings_inr, 2),
            "savings_pct": round(
                (self.energy_savings_inr / self.baseline_energy_cost_inr * 100.0)
                if self.baseline_energy_cost_inr > 0
                else 0.0,
                2,
            ),
            "baseline_peak_kw": round(self.baseline_peak_kw, 2),
            "optimized_peak_kw": round(self.optimized_peak_kw, 2),
            "peak_reduction_kw": round(self.peak_reduction_kw, 2),
            "estimated_monthly_demand_savings_inr": round(
                self.estimated_monthly_demand_savings_inr, 2
            ),
            "baseline_grid_import_kwh": round(self.baseline_grid_import_kwh, 2),
            "optimized_grid_import_kwh": round(self.optimized_grid_import_kwh, 2),
            "co2_avoided_kg": round(self.co2_avoided_kg, 2),
            "solar_self_consumption_pct": round(self.solar_self_consumption_pct, 2),
        }
