"""Runnable demo comparing baseline vs BESS-optimized dispatch for an Indian EV depot."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bharat_grid_bess import (
    BatterySpec,
    generate_ci_solar_ev_day,
    get_tariff_preset,
    simulate_dispatch,
)


def main() -> None:
    tariff = get_tariff_preset("bescom_ev")
    battery = BatterySpec(
        capacity_kwh=320.0,
        max_charge_kw=120.0,
        max_discharge_kw=120.0,
        initial_soc_pct=25.0,
    )
    day = generate_ci_solar_ev_day(
        solar_peak_kw=180.0,
        base_load_kw=70.0,
        ev_evening_peak_kw=110.0,
    )
    result = simulate_dispatch(day, battery, tariff)

    print("=== Bharat Grid BESS — Bengaluru EV Depot Simulation ===")
    print(json.dumps(result.to_dict(), indent=2))
    print("\nPeak Evening Hours (18:00 - 21:00):")
    for row in result.intervals[18:22]:
        print(
            f"  {row.hour:02d}:00 | Tariff ₹{row.tariff_inr_per_kwh:4.1f} | "
            f"Base {row.baseline_grid_import_kw:6.1f} kW -> Opt {row.optimized_grid_import_kw:6.1f} kW | "
            f"Discharge {row.battery_discharge_kw:5.1f} kW | SoC {row.soc_pct:5.1f}%"
        )


if __name__ == "__main__":
    main()
