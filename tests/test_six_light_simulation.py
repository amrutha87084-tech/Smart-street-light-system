
from automation.light_simulation import StreetlightSimulation


simulation = StreetlightSimulation()

expected_ids = {
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
}

checks = {}


def display_result(title, result):

    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)

    for light_id, light in result["lights"].items():

        print(
            f"{light_id}: "
            f"Status={light['status']} | "
            f"Brightness={light['brightness']}% | "
            f"Target={light['target_brightness']}%"
        )

    print("Average brightness:", result["brightness"])
    print("Target brightness:", result["target_brightness"])


def run_frames(is_day, vehicles, pedestrians, density):

    for _ in range(75):

        result = simulation.simulate(
            is_day,
            vehicles,
            pedestrians,
            density,
            delta_time=1 / 25
        )

    return result


def all_brightness(result, expected):

    return all(
        abs(light["brightness"] - expected) < 0.01
        for light in result["lights"].values()
    )


# TEST 1: FIRST NIGHTTIME FRAME

result = simulation.simulate(
    False, 10, 2, "High",
    delta_time=1 / 25
)

display_result("TEST 1: FIRST NIGHTTIME FRAME", result)

checks["Exactly six correct streetlight IDs"] = (
    set(result["lights"]) == expected_ids
)

checks["Initial brightness exactly 5%"] = (
    all_brightness(result, 5)
)

checks["High traffic target is 100%"] = (
    result["target_brightness"] == 100
)


# TEST 2: SMOOTH BRIGHTNESS INCREASE

previous = result["brightness"]
smooth_increase = True

for _ in range(75):

    result = simulation.simulate(
        False, 10, 2, "High",
        delta_time=1 / 25
    )

    current = result["brightness"]

    if current < previous or current - previous > 3.61:
        smooth_increase = False

    previous = current

display_result("TEST 2: HIGH TRAFFIC", result)

checks["Smooth brightness increase"] = smooth_increase

checks["High traffic brightness reaches 100%"] = (
    all_brightness(result, 100)
)


# TEST 3: MEDIUM TRAFFIC

result = run_frames(False, 4, 1, "Medium")

display_result("TEST 3: MEDIUM TRAFFIC", result)

checks["Medium traffic brightness reaches 70%"] = (
    all_brightness(result, 70)
)


# TEST 4: LOW TRAFFIC

result = run_frames(False, 1, 0, "Low")

display_result("TEST 4: LOW TRAFFIC", result)

checks["Low traffic brightness reaches 40%"] = (
    all_brightness(result, 40)
)


# TEST 5: EMPTY ROAD

previous = result["brightness"]
smooth_decrease = True

for _ in range(75):

    result = simulation.simulate(
        False, 0, 0, "Low",
        delta_time=1 / 25
    )

    current = result["brightness"]

    if current > previous or previous - current > 4.81:
        smooth_decrease = False

    previous = current

display_result("TEST 5: EMPTY ROAD", result)

checks["Smooth brightness decrease"] = smooth_decrease

checks["Empty road brightness reaches 5%"] = (
    all_brightness(result, 5)
)


# TEST 6: DAYTIME

result = simulation.simulate(
    True, 10, 2, "High",
    delta_time=1 / 25
)

display_result("TEST 6: DAYTIME", result)

checks["Daytime brightness immediately becomes 0%"] = (
    all_brightness(result, 0)
)

checks["All six lights OFF during daytime"] = all(
    light["status"] == "OFF"
    for light in result["lights"].values()
)


# TEST 7: DAY TO NIGHT TRANSITION

result = simulation.simulate(
    False, 10, 2, "High",
    delta_time=1 / 25
)

display_result("TEST 7: DAY TO NIGHT TRANSITION", result)

checks["Nighttime restarts at exactly 5%"] = (
    all_brightness(result, 5)
)

checks["All six lights ON during nighttime"] = all(
    light["status"] == "ON"
    for light in result["lights"].values()
)


# FINAL VALIDATION

print("\n" + "=" * 65)
print("FINAL SIX-STREETLIGHT SIMULATION VALIDATION")
print("=" * 65)

for name, passed in checks.items():

    print(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )

total = len(checks)
passed = sum(checks.values())
failed = total - passed

print("\nTotal validation checks:", total)
print("Passed checks:", passed)
print("Failed checks:", failed)

print(
    "\nFINAL RESULT:",
    "PASS" if failed == 0 else "FAIL"
)

print("\nSix-streetlight simulation test completed.")

if failed:
    raise SystemExit(1)
