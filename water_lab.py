"""Project SCRAM v0.1: offline, non-boiling water energy accounting.

Educational model only. No equipment, communications or actuator interfaces.
"""
import argparse
import csv
import json
from pathlib import Path

SCENARIOS = ("normal", "overheat", "cooling_loss", "power_loss", "sensor_fault")


def simulate(scenario="normal"):
    """Return 601 synthetic measurements, one per simulated second."""
    if scenario not in SCENARIOS:
        raise ValueError("Unknown scenario")
    temperature = 20.0
    energy_in = energy_loss = 0.0
    capacity = 10.0 * 4186.0  # illustrative mass and water heat capacity
    alarm = ""
    rows = []
    for second in range(601):
        injected = scenario != "normal" and 300 <= second < 360
        if injected and not alarm:
            alarm = scenario
        power_available = not (injected and scenario == "power_loss")
        cooling_a = power_available and not (injected and scenario == "cooling_loss")
        cooling_b = power_available
        sensor_valid = not (injected and scenario == "sensor_fault")
        # These are synthetic observations, never commands to equipment.
        heat_w = 500.0 if not alarm and second < 600 else 0.0
        loss_w = 5.0 * max(0.0, temperature - 20.0)
        rows.append({
            "time_s": second, "water_c": temperature if sensor_valid else None,
            "synthetic_power_w": heat_w, "energy_in_kwh": energy_in / 3600000,
            "energy_loss_kwh": energy_loss / 3600000,
            "model_stored_kwh": capacity * (temperature - 20.0) / 3600000,
            "cooling_a_available": cooling_a, "cooling_b_available": cooling_b,
            "sensor_valid": sensor_valid, "alarm_latched": alarm,
        })
        if second == 600:
            break
        energy_in += heat_w
        energy_loss += loss_w
        temperature += (heat_w - loss_w) / capacity
    return rows


def summarize(rows):
    final = rows[-1]
    residual = final["energy_in_kwh"] - final["energy_loss_kwh"] - final["model_stored_kwh"]
    return {
        "samples": len(rows), "duration_s": final["time_s"] - rows[0]["time_s"],
        "final_water_c": final["water_c"], "energy_in_kwh": final["energy_in_kwh"],
        "energy_loss_kwh": final["energy_loss_kwh"], "energy_balance_residual_kwh": residual,
        "first_alarm_s": next((r["time_s"] for r in rows if r["alarm_latched"]), None),
        "alarm_latched": final["alarm_latched"],
    }


def write_report(rows, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "telemetry.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    report = summarize(rows)
    (directory / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=SCENARIOS, default="normal")
    parser.add_argument("--out", default="scram_output")
    args = parser.parse_args()
    print(json.dumps(write_report(simulate(args.scenario), args.out), indent=2))