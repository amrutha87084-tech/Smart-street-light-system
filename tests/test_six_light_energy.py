
from automation.energy_analysis import EnergyAnalyzer
from math import isclose


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

checks = {}


def equal(actual, expected):

    return isclose(
        actual,
        expected,
        rel_tol=1e-7,
        abs_tol=1e-8
    )


def run_scenario(
    title,
    brightness,
    normal_brightness,
    duration_hours=1,
    fault_light=None,
    fault_brightness=0
):

    energy = EnergyAnalyzer(rated_power=100)

    for light_id in LIGHT_IDS:

        actual = brightness

        if light_id == fault_light:
            actual = fault_brightness

        energy.calculate_energy(
            light_id,
            actual,
            duration_hours,
            normal_brightness=normal_brightness
        )

    summary = energy.get_summary()

    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)

    for light_id in LIGHT_IDS:

        light = summary[light_id]

        print(
            f"{light_id}: "
            f"Consumed={light['energy_consumed_kwh']:.8f} kWh | "
            f"Automation saved={light['automation_saved_kwh']:.8f} kWh | "
            f"Fault reduction={light['fault_reduction_kwh']:.8f} kWh"
        )

    total = summary["total"]

    print("\nTotal streetlights:",
          total["total_streetlights"])

    print("Rated power:",
          total["total_rated_power_w"], "W")

    print("Total energy:",
          total["total_energy_kwh"], "kWh")

    print("Baseline energy:",
          total["baseline_energy_kwh"], "kWh")

    print("Automation savings:",
          total["total_automation_saved_kwh"], "kWh")

    print("Fault reduction:",
          total["total_fault_reduction_kwh"], "kWh")

    print("Total savings:",
          total["savings_percentage"], "%")

    print("Automation savings percentage:",
          total["automation_savings_percentage"], "%")

    return summary


# TEST 1: HIGH TRAFFIC

summary = run_scenario(
    "TEST 1: HIGH TRAFFIC - 100%",
    100, 100
)

total = summary["total"]

checks["Exactly six correct streetlight IDs"] = (
    set(summary) - {"total"} == set(LIGHT_IDS)
)

checks["Total rated power is 600 W"] = equal(
    total["total_rated_power_w"], 600
)

checks["High traffic consumes 0.6 kWh"] = equal(
    total["total_energy_kwh"], 0.6
)

checks["High traffic savings are 0%"] = equal(
    total["savings_percentage"], 0
)


# TEST 2: MEDIUM TRAFFIC

summary = run_scenario(
    "TEST 2: MEDIUM TRAFFIC - 70%",
    70, 70
)

total = summary["total"]

checks["Medium traffic consumes 0.42 kWh"] = equal(
    total["total_energy_kwh"], 0.42
)

checks["Medium traffic automation savings 30%"] = equal(
    total["automation_savings_percentage"], 30
)


# TEST 3: LOW TRAFFIC

summary = run_scenario(
    "TEST 3: LOW TRAFFIC - 40%",
    40, 40
)

total = summary["total"]

checks["Low traffic consumes 0.24 kWh"] = equal(
    total["total_energy_kwh"], 0.24
)

checks["Low traffic automation savings 60%"] = equal(
    total["automation_savings_percentage"], 60
)


# TEST 4: EMPTY ROAD

summary = run_scenario(
    "TEST 4: EMPTY ROAD - 5%",
    5, 5
)

total = summary["total"]

checks["Empty road consumes 0.03 kWh"] = equal(
    total["total_energy_kwh"], 0.03
)

checks["Empty road automation savings 95%"] = equal(
    total["automation_savings_percentage"], 95
)


# TEST 5: DAYTIME

summary = run_scenario(
    "TEST 5: DAYTIME - 0%",
    0, 0
)

total = summary["total"]

checks["Daytime consumes zero energy"] = equal(
    total["total_energy_kwh"], 0
)

checks["Daytime savings against full-power baseline 100%"] = equal(
    total["automation_savings_percentage"], 100
)

checks["Daytime has zero fault reduction"] = equal(
    total["total_fault_reduction_kwh"], 0
)


# TEST 6: COMPLETE LIGHT FAILURE

summary = run_scenario(
    "TEST 6: SL1 COMPLETE LIGHT FAILURE",
    70, 70,
    fault_light="SL1",
    fault_brightness=0
)

total = summary["total"]

checks["Complete failure consumption is 0.35 kWh"] = equal(
    total["total_energy_kwh"], 0.35
)

checks["Automation savings remain 0.18 kWh"] = equal(
    total["total_automation_saved_kwh"], 0.18
)

checks["Failure reduction is 0.07 kWh"] = equal(
    total["total_fault_reduction_kwh"], 0.07
)

checks["Only SL1 has fault-related reduction"] = (
    equal(summary["SL1"]["fault_reduction_kwh"], 0.07)
    and all(
        equal(summary[light_id]["fault_reduction_kwh"], 0)
        for light_id in LIGHT_IDS
        if light_id != "SL1"
    )
)

checks["Automation savings remain 30% despite failure"] = equal(
    total["automation_savings_percentage"], 30
)


# TEST 7: INSUFFICIENT BRIGHTNESS

summary = run_scenario(
    "TEST 7: SR2 INSUFFICIENT BRIGHTNESS",
    70, 70,
    fault_light="SR2",
    fault_brightness=35
)

total = summary["total"]

checks["Dimming consumption is 0.385 kWh"] = equal(
    total["total_energy_kwh"], 0.385
)

checks["Dimming fault reduction is 0.035 kWh"] = equal(
    total["total_fault_reduction_kwh"], 0.035
)

checks["Dimming automation savings remain 30%"] = equal(
    total["automation_savings_percentage"], 30
)


# TEST 8: VIDEO FRAME ENERGY ACCUMULATION

print("\n" + "=" * 70)
print("TEST 8: FRAME-BASED ENERGY ACCUMULATION")
print("=" * 70)

fps = 24
duration_seconds = 10
total_frames = fps * duration_seconds

frame_duration = 1 / (fps * 3600)

energy = EnergyAnalyzer(rated_power=100)

for frame_number in range(total_frames):

    for light_id in LIGHT_IDS:

        energy.calculate_energy(
            light_id,
            40,
            frame_duration,
            normal_brightness=40
        )

summary = energy.get_summary()
total = summary["total"]

expected_energy = 0.24 * (10 / 3600)

expected_baseline = 0.6 * (10 / 3600)

print("FPS:", fps)
print("Total frames:", total_frames)
print("Video duration:", duration_seconds, "seconds")
print("Individual energy calculations:",
      total_frames * len(LIGHT_IDS))

print("Actual energy:",
      total["total_energy_kwh"])

print("Expected energy:",
      round(expected_energy, 8))

checks["Frame-based energy accumulation correct"] = equal(
    total["total_energy_kwh"],
    expected_energy
)

checks["Frame-based baseline correct"] = equal(
    total["baseline_energy_kwh"],
    expected_baseline
)

checks["Frame-based automation savings 60%"] = equal(
    total["automation_savings_percentage"], 60
)

checks["Energy accounting remains consistent"] = equal(
    total["total_energy_saved_kwh"],
    total["total_automation_saved_kwh"]
    + total["total_fault_reduction_kwh"]
)


# FINAL VALIDATION

print("\n" + "=" * 70)
print("FINAL SIX-STREETLIGHT ENERGY VALIDATION")
print("=" * 70)

for name, passed in checks.items():

    print(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )

total_checks = len(checks)
passed_checks = sum(checks.values())
failed_checks = total_checks - passed_checks

print("\nTotal validation checks:", total_checks)
print("Passed checks:", passed_checks)
print("Failed checks:", failed_checks)

print(
    "\nFINAL RESULT:",
    "PASS" if failed_checks == 0 else "FAIL"
)

print("\nSix-streetlight energy test completed.")

if failed_checks:
    raise SystemExit(1)
