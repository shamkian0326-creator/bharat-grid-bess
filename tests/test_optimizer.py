"""Unit tests for bharat-grid-bess models, presets, and dispatch optimizer."""

import unittest

from bharat_grid_bess import (
    BatterySpec,
    LoadSolarPoint,
    generate_ci_solar_ev_day,
    get_tariff_preset,
    simulate_dispatch,
)


class BharatGridBESSTests(unittest.TestCase):
    def test_battery_spec_validation(self) -> None:
        with self.assertRaises(ValueError):
            BatterySpec(capacity_kwh=-10, max_charge_kw=50, max_discharge_kw=50)
        with self.assertRaises(ValueError):
            BatterySpec(
                capacity_kwh=100,
                max_charge_kw=50,
                max_discharge_kw=50,
                min_soc_pct=20,
                max_soc_pct=90,
                initial_soc_pct=10,
            )

    def test_solar_capture_and_evening_peak_shaving(self) -> None:
        tariff = get_tariff_preset("msedcl_ci")
        battery = BatterySpec(
            capacity_kwh=300.0,
            max_charge_kw=120.0,
            max_discharge_kw=120.0,
            initial_soc_pct=25.0,
        )
        day = generate_ci_solar_ev_day(
            solar_peak_kw=160.0,
            base_load_kw=75.0,
            ev_evening_peak_kw=95.0,
        )
        result = simulate_dispatch(day, battery, tariff)

        self.assertGreater(result.energy_savings_inr, 0.0)
        self.assertGreater(result.peak_reduction_kw, 0.0)
        self.assertGreater(result.estimated_monthly_demand_savings_inr, 0.0)
        self.assertGreater(result.solar_self_consumption_pct, 80.0)

        for interval in result.intervals:
            self.assertGreaterEqual(interval.soc_pct, battery.min_soc_pct - 0.01)
            self.assertLessEqual(interval.soc_pct, battery.max_soc_pct + 0.01)

    def test_surplus_solar_charges_before_export(self) -> None:
        tariff = get_tariff_preset("gujarat_ind")
        battery = BatterySpec(
            capacity_kwh=200.0,
            max_charge_kw=100.0,
            max_discharge_kw=100.0,
            initial_soc_pct=20.0,
        )
        points = [
            LoadSolarPoint(interval_index=0, hour=12, load_kw=20.0, solar_kw=100.0),
            LoadSolarPoint(interval_index=1, hour=19, load_kw=120.0, solar_kw=0.0),
        ]
        result = simulate_dispatch(points, battery, tariff)
        noon, evening = result.intervals
        self.assertEqual(noon.battery_charge_kw, 80.0)
        self.assertEqual(noon.optimized_grid_export_kw, 0.0)
        self.assertGreater(evening.battery_discharge_kw, 0.0)
        self.assertLess(evening.optimized_grid_import_kw, evening.baseline_grid_import_kw)


if __name__ == "__main__":
    unittest.main()
