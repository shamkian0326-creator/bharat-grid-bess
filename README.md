# Bharat Grid BESS

Zero-dependency **India Solar + Battery Energy Storage System (BESS) dispatch optimizer, DISCOM Time-of-Day (ToD) tariff arbitrage simulator, and CEA-aligned Scope 2 CO₂e accounting CLI**.

---

## Problem Statement

Commercial & Industrial (C&I) facilities, EV fleet depots, and microgrids across India face steep evening peak tariffs under **state DISCOM Time-of-Day (ToD) schedules**, monthly kW/kVA demand-charge penalties, and low net-metering export credits for midday rooftop solar surplus.

`bharat-grid-bess` lets energy engineers, CleanTech startups, and analysts rapidly simulate 24-hour solar + EV load curves against LFP/BESS constraints (`SoC`, charge/discharge kW caps, round-trip efficiency) to quantify:

- **Daily ToD energy bill savings (₹)**
- **Peak-demand shaving (kW) & estimated monthly demand-charge savings (₹)**
- **Solar self-consumption percentage**
- **Grid-import CO₂e avoided (kg)** using CEA emission factors (default `0.716 kg CO₂/kWh`)

---

## India Market & Tech Context (December 2026)

- **BESS & FDRE Acceleration:** Utility-scale and C&I Battery Energy Storage Systems (supported by VGF tenders and public deep-tech backing such as late-2026 RDI Fund allocations to EV/storage players like Lohum Magnets and Chara Technologies) are transitioning from pilots into bankable peak-shaving infrastructure.
- **EV Fleet Depots & PM E-DRIVE:** Evening charging surges at EV depots collide with DISCOM peak tariffs (`₹10–₹12/kWh`). Shifting midday solar and off-peak night energy into evening peak windows directly improves unit economics.
- **Carbon Accounting Readiness:** Exports structured JSON/CSV schedules to feed internal BRSR and EU CBAM Scope 2 reporting workflows.

---

## Tech Stack

- **Language:** Python 3.10+ (100% standard library — zero external runtime dependencies)
- **Built-in Presets:** Illustrative ToD tariff profiles for Maharashtra (`msedcl_ci`), Karnataka (`bescom_ev`), and Gujarat (`gujarat_ind`)
- **Testing:** `unittest`

---

## Setup & Usage

### 1. Clone & Run Tests

```bash
git clone https://github.com/shamkian0326-creator/bharat-grid-bess.git
cd bharat-grid-bess
python3 -m unittest discover -s tests -v
```

### 2. Run the EV Depot Demo

```bash
python3 examples/ev_depot_demo.py
```

### 3. CLI Examples

```bash
# List built-in Indian DISCOM ToD tariff presets
python3 -m bharat_grid_bess.cli presets

# Simulate a 300 kWh / 120 kW BESS under Maharashtra C&I ToD tariff and export hourly CSV
python3 -m bharat_grid_bess.cli simulate \
  --tariff msedcl_ci \
  --capacity-kwh 300 \
  --max-kw 120 \
  --solar-peak-kw 160 \
  --ev-peak-kw 95 \
  --csv dispatch_schedule.csv
```

*(Optionally install editable with `pip install -e .` to invoke `bharat-bess` directly.)*

---

## License

MIT License — see [LICENSE](LICENSE).
