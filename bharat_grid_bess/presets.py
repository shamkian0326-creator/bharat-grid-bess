"""Illustrative Indian DISCOM Time-of-Day (ToD) tariff presets and load/solar generators."""

from __future__ import annotations

import math

from bharat_grid_bess.models import LoadSolarPoint, TariffProfile

# Central Electricity Authority (CEA) baseline weighted average grid emission factor (kg CO2/kWh).
CEA_DEFAULT_EMISSION_FACTOR_KG_PER_KWH = 0.716

TARIFF_PRESETS: dict[str, TariffProfile] = {
    "msedcl_ci": TariffProfile(
        name="msedcl_ci",
        description="Illustrative Maharashtra C&I ToD profile (INR/kWh): off-peak night, solar rebate, evening peak.",
        hourly_import_inr_per_kwh=(
            7.2, 7.2, 7.2, 7.2, 7.2, 7.2,   # 00-05 off-peak
            8.7, 8.7, 8.7,                  # 06-08 normal
            7.8, 7.8, 7.8, 7.8, 7.8, 7.8,   # 09-14 solar-hour normal/rebate
            9.2, 9.2, 9.2,                  # 15-17 normal
            11.4, 11.4, 11.4, 11.4,         # 18-21 evening peak
            8.7, 7.2,                       # 22-23 transition/off-peak
        ),
        export_inr_per_kwh=3.25,
        peak_demand_limit_kw=120.0,
        demand_charge_inr_per_kw_month=450.0,
    ),
    "bescom_ev": TariffProfile(
        name="bescom_ev",
        description="Illustrative Karnataka EV depot/charging ToD profile (INR/kWh).",
        hourly_import_inr_per_kwh=(
            5.8, 5.8, 5.8, 5.8, 5.8, 5.8,   # 00-05 off-peak
            7.4, 7.4, 7.4,                  # 06-08 normal
            6.9, 6.9, 6.9, 6.9, 6.9, 6.9,   # 09-14 solar hours
            8.1, 8.1, 8.1,                  # 15-17 shoulder
            10.5, 10.5, 10.5, 10.5,         # 18-21 evening peak
            7.4, 5.8,                       # 22-23 night
        ),
        export_inr_per_kwh=3.00,
        peak_demand_limit_kw=100.0,
        demand_charge_inr_per_kw_month=380.0,
    ),
    "gujarat_ind": TariffProfile(
        name="gujarat_ind",
        description="Illustrative Gujarat industrial HT ToD profile (INR/kWh).",
        hourly_import_inr_per_kwh=(
            6.4, 6.4, 6.4, 6.4, 6.4, 6.4,   # 00-05 off-peak
            7.9, 7.9, 7.9, 7.9, 7.9, 7.9,   # 06-11 normal
            7.5, 7.5, 7.5, 7.5, 7.5,        # 12-16 solar/day
            9.8, 9.8, 9.8, 9.8, 9.8,        # 17-21 peak
            7.9, 6.4,                       # 22-23 transition/off-peak
        ),
        export_inr_per_kwh=2.85,
        peak_demand_limit_kw=150.0,
        demand_charge_inr_per_kw_month=420.0,
    ),
}


def get_tariff_preset(name: str) -> TariffProfile:
    """Look up a built-in Indian DISCOM ToD tariff profile by name."""
    key = name.strip().lower()
    if key not in TARIFF_PRESETS:
        available = ", ".join(sorted(TARIFF_PRESETS))
        raise KeyError(f"Unknown tariff preset '{name}'. Available: {available}.")
    return TARIFF_PRESETS[key]


def generate_ci_solar_ev_day(
    *,
    solar_peak_kw: float = 160.0,
    base_load_kw: float = 75.0,
    ev_evening_peak_kw: float = 95.0,
) -> list[LoadSolarPoint]:
    """Generate a realistic 24-hour Indian C&I + EV fleet depot load and solar curve."""
    points: list[LoadSolarPoint] = []
    for hour in range(24):
        # Bell-shaped daytime solar generation (06:00 to 18:00).
        if 6 <= hour <= 18:
            solar_kw = solar_peak_kw * math.sin(math.pi * (hour - 6) / 12.0)
        else:
            solar_kw = 0.0

        # Commercial daytime load + EV depot charging spike during 18:00-21:00.
        if 0 <= hour <= 5:
            load_kw = base_load_kw * 0.55
        elif 9 <= hour <= 17:
            load_kw = base_load_kw * 1.15
        elif 18 <= hour <= 21:
            load_kw = base_load_kw + ev_evening_peak_kw
        else:
            load_kw = base_load_kw * 0.85

        points.append(
            LoadSolarPoint(
                interval_index=hour,
                hour=hour,
                load_kw=round(load_kw, 2),
                solar_kw=round(solar_kw, 2),
                duration_hours=1.0,
            )
        )
    return points
