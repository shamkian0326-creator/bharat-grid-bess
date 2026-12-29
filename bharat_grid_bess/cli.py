"""Command-line interface for bharat-grid-bess."""

from __future__ import annotations

import argparse
import csv
import json
import sys

from bharat_grid_bess.models import BatterySpec
from bharat_grid_bess.optimizer import simulate_dispatch
from bharat_grid_bess.presets import (
    CEA_DEFAULT_EMISSION_FACTOR_KG_PER_KWH,
    TARIFF_PRESETS,
    generate_ci_solar_ev_day,
    get_tariff_preset,
)


def _cmd_presets(_: argparse.Namespace) -> int:
    payload = {
        key: {
            "description": prof.description,
            "min_inr_kwh": min(prof.hourly_import_inr_per_kwh),
            "max_inr_kwh": max(prof.hourly_import_inr_per_kwh),
            "export_inr_kwh": prof.export_inr_per_kwh,
            "peak_demand_limit_kw": prof.peak_demand_limit_kw,
        }
        for key, prof in TARIFF_PRESETS.items()
    }
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_simulate(args: argparse.Namespace) -> int:
    tariff = get_tariff_preset(args.tariff)
    battery = BatterySpec(
        capacity_kwh=args.capacity_kwh,
        max_charge_kw=args.max_kw,
        max_discharge_kw=args.max_kw,
        initial_soc_pct=args.initial_soc,
    )
    day_profile = generate_ci_solar_ev_day(
        solar_peak_kw=args.solar_peak_kw,
        base_load_kw=args.base_load_kw,
        ev_evening_peak_kw=args.ev_peak_kw,
    )
    result = simulate_dispatch(
        day_profile,
        battery,
        tariff,
        emission_factor_kg_per_kwh=args.emission_factor,
    )

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(
                [
                    "hour",
                    "tariff_inr_kwh",
                    "load_kw",
                    "solar_kw",
                    "baseline_import_kw",
                    "optimized_import_kw",
                    "optimized_export_kw",
                    "charge_kw",
                    "discharge_kw",
                    "soc_pct",
                    "baseline_cost_inr",
                    "optimized_cost_inr",
                ]
            )
            for row in result.intervals:
                writer.writerow(
                    [
                        row.hour,
                        row.tariff_inr_per_kwh,
                        row.load_kw,
                        row.solar_kw,
                        row.baseline_grid_import_kw,
                        row.optimized_grid_import_kw,
                        row.optimized_grid_export_kw,
                        row.battery_charge_kw,
                        row.battery_discharge_kw,
                        row.soc_pct,
                        row.baseline_cost_inr,
                        row.optimized_cost_inr,
                    ]
                )

    print(json.dumps(result.to_dict(), indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bharat-bess",
        description="India Solar + BESS dispatch optimizer & DISCOM ToD tariff simulator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_presets = sub.add_parser("presets", help="List built-in Indian DISCOM ToD tariff presets.")
    p_presets.set_defaults(func=_cmd_presets)

    p_sim = sub.add_parser("simulate", help="Simulate a 24-hour C&I solar + EV depot BESS dispatch.")
    p_sim.add_argument("--tariff", default="msedcl_ci", choices=sorted(TARIFF_PRESETS))
    p_sim.add_argument("--capacity-kwh", type=float, default=300.0)
    p_sim.add_argument("--max-kw", type=float, default=120.0)
    p_sim.add_argument("--initial-soc", type=float, default=25.0)
    p_sim.add_argument("--solar-peak-kw", type=float, default=160.0)
    p_sim.add_argument("--base-load-kw", type=float, default=75.0)
    p_sim.add_argument("--ev-peak-kw", type=float, default=95.0)
    p_sim.add_argument(
        "--emission-factor",
        type=float,
        default=CEA_DEFAULT_EMISSION_FACTOR_KG_PER_KWH,
    )
    p_sim.add_argument("--csv", default="", help="Optional path to export hourly CSV schedule.")
    p_sim.set_defaults(func=_cmd_simulate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
