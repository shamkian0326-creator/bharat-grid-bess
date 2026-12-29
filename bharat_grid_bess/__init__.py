"""Bharat Grid BESS: India Solar + BESS dispatch optimization, ToD arbitrage, and carbon accounting."""

from bharat_grid_bess.models import (
    BatterySpec,
    DispatchInterval,
    LoadSolarPoint,
    SimulationResult,
    TariffProfile,
)
from bharat_grid_bess.optimizer import simulate_dispatch
from bharat_grid_bess.presets import (
    CEA_DEFAULT_EMISSION_FACTOR_KG_PER_KWH,
    TARIFF_PRESETS,
    generate_ci_solar_ev_day,
    get_tariff_preset,
)

__all__ = [
    "BatterySpec",
    "CEA_DEFAULT_EMISSION_FACTOR_KG_PER_KWH",
    "DispatchInterval",
    "LoadSolarPoint",
    "SimulationResult",
    "TARIFF_PRESETS",
    "TariffProfile",
    "generate_ci_solar_ev_day",
    "get_tariff_preset",
    "simulate_dispatch",
]

__version__ = "0.1.0"
