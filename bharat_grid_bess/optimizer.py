"""Rule-based ToD arbitrage, solar self-consumption, and peak-shaving BESS dispatch simulator."""

from __future__ import annotations

from collections.abc import Sequence

from bharat_grid_bess.models import (
    BatterySpec,
    DispatchInterval,
    LoadSolarPoint,
    SimulationResult,
    TariffProfile,
)
from bharat_grid_bess.presets import CEA_DEFAULT_EMISSION_FACTOR_KG_PER_KWH


def simulate_dispatch(
    profile: Sequence[LoadSolarPoint],
    battery: BatterySpec,
    tariff: TariffProfile,
    *,
    emission_factor_kg_per_kwh: float = CEA_DEFAULT_EMISSION_FACTOR_KG_PER_KWH,
    off_peak_percentile: float = 0.25,
    peak_percentile: float = 0.75,
    grid_charge_soc_cap_pct: float = 40.0,
) -> SimulationResult:
    """Simulate BESS dispatch across load/solar intervals under an Indian ToD tariff.

    Strategy priority per interval:
    1. Store surplus onsite solar into BESS before exporting at low net-metering credit.
    2. Discharge BESS to shave grid import above `tariff.peak_demand_limit_kw` (if set).
    3. Discharge BESS during high-tariff peak hours to avoid expensive grid import.
    4. Charge BESS from the grid during low-tariff off-peak hours (up to `max_soc_pct`
       and respecting `peak_demand_limit_kw`).
    """
    if not profile:
        raise ValueError("profile must contain at least one LoadSolarPoint.")

    sorted_rates = sorted(tariff.hourly_import_inr_per_kwh)
    low_idx = min(len(sorted_rates) - 1, max(0, int(len(sorted_rates) * off_peak_percentile)))
    high_idx = min(len(sorted_rates) - 1, max(0, int(len(sorted_rates) * peak_percentile)))
    off_peak_threshold = sorted_rates[low_idx]
    peak_threshold = sorted_rates[high_idx]

    energy_kwh = battery.capacity_kwh * (battery.initial_soc_pct / 100.0)
    intervals: list[DispatchInterval] = []

    total_solar_kwh = 0.0
    total_export_kwh = 0.0
    base_cost_total = 0.0
    opt_cost_total = 0.0
    base_import_total_kwh = 0.0
    opt_import_total_kwh = 0.0
    base_peak_kw = 0.0
    opt_peak_kw = 0.0

    for point in profile:
        dt = point.duration_hours
        rate = tariff.rate_for_hour(point.hour)
        net_load_kw = point.load_kw - point.solar_kw

        # Baseline (no battery): import deficit, export surplus.
        base_import_kw = max(0.0, net_load_kw)
        base_export_kw = max(0.0, -net_load_kw)
        base_cost = (
            base_import_kw * rate - base_export_kw * tariff.export_inr_per_kwh
        ) * dt

        charge_kw = 0.0
        discharge_kw = 0.0

        # Available headroom inside battery state-of-charge limits.
        max_charge_by_soc_kw = (
            (battery.max_energy_kwh - energy_kwh) / (battery.charge_efficiency * dt)
        )
        max_discharge_by_soc_kw = (
            (energy_kwh - battery.min_energy_kwh) * battery.discharge_efficiency / dt
        )
        charge_cap_kw = max(0.0, min(battery.max_charge_kw, max_charge_by_soc_kw))
        discharge_cap_kw = max(0.0, min(battery.max_discharge_kw, max_discharge_by_soc_kw))

        if net_load_kw < 0:
            # Step 1: Absorb surplus rooftop solar first.
            surplus_kw = -net_load_kw
            charge_kw = min(surplus_kw, charge_cap_kw)
        else:
            # Step 2: Peak-demand shaving above contracted limit.
            shave_needed_kw = 0.0
            if tariff.peak_demand_limit_kw is not None and net_load_kw > tariff.peak_demand_limit_kw:
                shave_needed_kw = net_load_kw - tariff.peak_demand_limit_kw

            if shave_needed_kw > 0:
                discharge_kw = min(shave_needed_kw, discharge_cap_kw)
            # Step 3: ToD peak arbitrage discharge.
            elif rate >= peak_threshold:
                discharge_kw = min(net_load_kw, discharge_cap_kw)
            # Step 4: Off-peak grid arbitrage charging (reserve headroom for rooftop solar).
            elif rate <= off_peak_threshold:
                grid_cap_energy_kwh = min(
                    battery.max_energy_kwh,
                    battery.capacity_kwh * (grid_charge_soc_cap_pct / 100.0),
                )
                grid_headroom_by_soc_kw = max(
                    0.0,
                    (grid_cap_energy_kwh - energy_kwh) / (battery.charge_efficiency * dt),
                )
                demand_headroom_kw = min(charge_cap_kw, grid_headroom_by_soc_kw)
                if tariff.peak_demand_limit_kw is not None:
                    demand_headroom_kw = max(
                        0.0, min(demand_headroom_kw, tariff.peak_demand_limit_kw - net_load_kw)
                    )
                charge_kw = demand_headroom_kw

        # Update battery stored energy.
        energy_kwh += charge_kw * battery.charge_efficiency * dt
        energy_kwh -= (discharge_kw / battery.discharge_efficiency) * dt
        energy_kwh = min(battery.max_energy_kwh, max(battery.min_energy_kwh, energy_kwh))

        # Compute resulting grid import/export.
        opt_net_kw = net_load_kw + charge_kw - discharge_kw
        opt_import_kw = max(0.0, opt_net_kw)
        opt_export_kw = max(0.0, -opt_net_kw)
        opt_cost = (
            opt_import_kw * rate - opt_export_kw * tariff.export_inr_per_kwh
        ) * dt

        soc_pct = (energy_kwh / battery.capacity_kwh) * 100.0
        intervals.append(
            DispatchInterval(
                interval_index=point.interval_index,
                hour=point.hour,
                tariff_inr_per_kwh=rate,
                load_kw=point.load_kw,
                solar_kw=point.solar_kw,
                baseline_grid_import_kw=round(base_import_kw, 3),
                optimized_grid_import_kw=round(opt_import_kw, 3),
                optimized_grid_export_kw=round(opt_export_kw, 3),
                battery_charge_kw=round(charge_kw, 3),
                battery_discharge_kw=round(discharge_kw, 3),
                soc_pct=round(soc_pct, 2),
                baseline_cost_inr=round(base_cost, 2),
                optimized_cost_inr=round(opt_cost, 2),
            )
        )

        total_solar_kwh += point.solar_kw * dt
        total_export_kwh += opt_export_kw * dt
        base_cost_total += base_cost
        opt_cost_total += opt_cost
        base_import_total_kwh += base_import_kw * dt
        opt_import_total_kwh += opt_import_kw * dt
        base_peak_kw = max(base_peak_kw, base_import_kw)
        opt_peak_kw = max(opt_peak_kw, opt_import_kw)

    peak_reduction_kw = max(0.0, base_peak_kw - opt_peak_kw)
    monthly_demand_savings = peak_reduction_kw * tariff.demand_charge_inr_per_kw_month
    co2_avoided_kg = max(0.0, base_import_total_kwh - opt_import_total_kwh) * emission_factor_kg_per_kwh
    solar_self_consumption_pct = (
        max(0.0, (total_solar_kwh - total_export_kwh) / total_solar_kwh * 100.0)
        if total_solar_kwh > 0
        else 0.0
    )

    return SimulationResult(
        tariff_name=tariff.name,
        battery_capacity_kwh=battery.capacity_kwh,
        emission_factor_kg_per_kwh=emission_factor_kg_per_kwh,
        intervals=tuple(intervals),
        baseline_energy_cost_inr=base_cost_total,
        optimized_energy_cost_inr=opt_cost_total,
        energy_savings_inr=base_cost_total - opt_cost_total,
        baseline_peak_kw=base_peak_kw,
        optimized_peak_kw=opt_peak_kw,
        peak_reduction_kw=peak_reduction_kw,
        estimated_monthly_demand_savings_inr=monthly_demand_savings,
        baseline_grid_import_kwh=base_import_total_kwh,
        optimized_grid_import_kwh=opt_import_total_kwh,
        co2_avoided_kg=co2_avoided_kg,
        solar_self_consumption_pct=solar_self_consumption_pct,
    )
