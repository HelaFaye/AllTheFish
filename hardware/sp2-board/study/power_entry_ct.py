#!/usr/bin/env python3
"""Analytical screen for the TPS22917 CT timing capacitor (schematic C2).

For each candidate CT it reports the bracketed inrush current into the +3V3
capacitance and whether the ESP32-S3 CHIP_PU RC still releases reset only
after VDD has been at or above 2.8 V for at least 50 us. Datasheet-typical
constants and nominal parts; this is not a measurement or a circuit simulator.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DEFAULT_INPUT = HERE / "power-entry-ct.json"

SRON_MAX = 2300.0  # (mV/us)*pF, TPS22917 VIN = 5.0 V, highest listed
SRON_MIN = 1100.0  # (mV/us)*pF, TPS22917 VIN = 1.8 V, lowest listed
TON_PER_PF_3V6 = 3.8  # us/pF, TPS22917 VIN = 3.6 V
VDD_STABLE_V = 2.8  # ESP32-S3 Figure 2-3
T_STBL_US = 50.0  # ESP32-S3 Table 2-13
VIH_NRST_FRACTION = 0.75  # ESP32-S3 Table 5-4


def total_output_capacitance_uf(circuit: dict[str, Any]) -> float:
    return round(sum(v for group in circuit["vout_capacitors_nominal_uf"].values() for v in group.values()), 6)


def chip_pu_release(slew_mv_per_us: float, vin: float, tau_us: float, step_us: float = 1.0) -> dict[str, float]:
    """Integrate the CHIP_PU RC driven by a linear VOUT ramp; return key times in us."""
    slew = slew_mv_per_us / 1000.0  # V/us
    t = 0.0
    v_pu = 0.0
    t_vdd_ok = None
    t_release = None
    limit = 200 * tau_us + vin / slew * 4
    while t < limit:
        vdd = min(vin, slew * t)
        if t_vdd_ok is None and vdd >= VDD_STABLE_V:
            t_vdd_ok = t
        if vdd > 0 and v_pu >= VIH_NRST_FRACTION * vdd:
            t_release = t
            break
        # Forward-Euler step of dv/dt = (vdd - v) / tau; step << tau.
        v_pu += (vdd - v_pu) * (step_us / tau_us)
        t += step_us
    if t_release is None:
        raise RuntimeError("CHIP_PU never released")
    return {
        "t_vdd_2v8_us": round(t_vdd_ok, 1) if t_vdd_ok is not None else float("inf"),
        "t_release_us": round(t_release, 1),
        "vdd_at_release_v": round(min(vin, slew * t_release), 4),
    }


def holdup_bank(bank: dict[str, Any] | None, rows: list[dict[str, Any]], ct_pf: int) -> dict[str, Any] | None:
    """Derived figures for the daughterboard hold-up bank (R101 charge, U102 discharge)."""
    if not bank:
        return None
    c_nom = sum(bank["capacitors_nominal_uf"].values())
    tol = float(bank["capacitance_tolerance"])
    r = float(bank["charge_resistor_ohm"])
    peak_ma = round(1000.0 * float(bank["source_v"]) / r, 1)
    tau_ms = round(r * c_nom / 1000.0, 1)
    switch = next(row for row in rows if row["ct_pf"] == ct_pf)
    hold = {str(i): {"min_c_ms": round(c_nom * (1 - tol) * bank["hold_up_window_v"] / i, 2),
                     "nominal_c_ms": round(c_nom * bank["hold_up_window_v"] / i, 2)}
            for i in bank["deficit_currents_ma"]}
    return {
        "status": bank["status"],
        "capacitance_nominal_uf": round(c_nom, 1),
        "capacitance_range_uf": [round(c_nom * (1 - tol), 1), round(c_nom * (1 + tol), 1)],
        "charge_peak_ma": peak_ma,
        "charge_tau_ms_nominal": tau_ms,
        "charged_to_99pct_ms_max_c": round(4.6 * r * c_nom * (1 + tol) / 1000.0, 1),
        "power_up_console_peak_ma_bound": round(peak_ma + switch["inrush_max_ma"], 1),
        "hold_time_for_deficit_ms": hold,
    }


def evaluate(cfg: dict[str, Any]) -> dict[str, Any]:
    circuit = cfg["circuit"]
    vin = float(circuit["vin_nominal_v"])
    cl_max_uf = total_output_capacitance_uf(circuit) * (1 + float(circuit["capacitance_tolerance_upper"]))
    rc = circuit["chip_pu_rc"]
    tau_min_us = rc["R1_ohm"] * (1 - rc["R1_tolerance"]) * rc["C20_uf"] * rc["C20_min_fraction_assumed"]
    budget = float(cfg["inrush_budget_ma_provisional"])
    rows = []
    for ct in cfg["candidate_ct_pf"]:
        if ct < 100:
            raise ValueError("TPS22917 CT constants apply only for CT >= 100 pF")
        fast = SRON_MAX / ct  # mV/us
        slow = SRON_MIN / ct
        inrush_ma = round(cl_max_uf * fast, 1)  # uF * mV/us = mA
        timing = chip_pu_release(slow, vin, tau_min_us)
        margin_us = round(timing["t_release_us"] - timing["t_vdd_2v8_us"], 1)
        rows.append({
            "ct_pf": ct,
            "slew_fast_mv_per_us": round(fast, 4),
            "slew_slow_mv_per_us": round(slow, 4),
            "inrush_max_ma": inrush_ma,
            "turn_on_typ_ms_3v6": round(ct * TON_PER_PF_3V6 / 1000.0, 2),
            "chip_pu": timing,
            "reset_release_margin_us": margin_us,
            "inrush_within_budget": inrush_ma <= budget,
            "reset_timing_ok": margin_us >= T_STBL_US,
        })
    passing = [r["ct_pf"] for r in rows if r["inrush_within_budget"] and r["reset_timing_ok"]]
    bank = holdup_bank(cfg.get("holdup_bank"), rows, cfg["recommendation"]["ct_pf"])
    return {
        "status": cfg["status"],
        "cl_max_uf": round(cl_max_uf, 3),
        "chip_pu_tau_min_us": round(tau_min_us, 1),
        "inrush_budget_ma_provisional": budget,
        "rows": rows,
        "passing_ct_pf": passing,
        "recommended_ct_pf": cfg["recommendation"]["ct_pf"],
        "recommendation_passes": cfg["recommendation"]["ct_pf"] in passing,
        "holdup_bank": bank,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = evaluate(json.loads(args.input.read_text(encoding="utf-8")))
    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0 if report["recommendation_passes"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
