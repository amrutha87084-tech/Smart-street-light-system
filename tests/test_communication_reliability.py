import json

from pathlib import Path

from automation.heartbeat_simulation import HeartbeatSimulator
from detection.communication_monitor import CommunicationMonitor


FPS = 24

LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

OUTPUT_DIR = Path(
    "output/streetlight_tests/communication_reliability"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# Define communication test scenarios

TEST_CASES = [

    {
        "name": "Normal communication",
        "failures": [],
        "expected_events": [],
        "expected_failed_lights": []
    },

    {
        "name": "Single missing heartbeat",
        "failures": [
            ("SR1", 2.0, 2.5)
        ],
        "expected_events": [],
        "expected_failed_lights": []
    },

    {
        "name": "Two missing heartbeats",
        "failures": [
            ("SR1", 2.0, 3.0)
        ],
        "expected_events": [],
        "expected_failed_lights": []
    },

    {
        "name": "Prolonged communication interruption",
        "failures": [
            ("SR1", 2.0, 10.0)
        ],
        "expected_events": [
            ("SR1", "FAULT", 72)
        ],
        "expected_failed_lights": ["SR1"]
    },

    {
        "name": "Interrupted recovery",
        "failures": [
            ("SR1", 2.0, 5.0),
            ("SR1", 5.5, 7.0)
        ],
        "expected_events": [
            ("SR1", "FAULT", 72),
            ("SR1", "RECOVERY", 180)
        ],
        "expected_failed_lights": []
    },

    {
        "name": "Successful communication recovery",
        "failures": [
            ("SR1", 2.0, 7.0)
        ],
        "expected_events": [
            ("SR1", "FAULT", 72),
            ("SR1", "RECOVERY", 180)
        ],
        "expected_failed_lights": []
    },

    {
        "name": "Multiple disconnected streetlights",
        "failures": [
            ("SL1", 2.0, 5.0),
            ("SR2", 3.0, 7.0)
        ],
        "expected_events": [
            ("SL1", "FAULT", 72),
            ("SR2", "FAULT", 96),
            ("SL1", "RECOVERY", 132),
            ("SR2", "RECOVERY", 180)
        ],
        "expected_failed_lights": []
    },

    {
        "name": "Repeated communication failures",
        "failures": [
            ("SR1", 1.0, 3.0),
            ("SR1", 5.0, 7.0)
        ],
        "expected_events": [
            ("SR1", "FAULT", 48),
            ("SR1", "RECOVERY", 84),
            ("SR1", "FAULT", 144),
            ("SR1", "RECOVERY", 180)
        ],
        "expected_failed_lights": []
    },

    {
        "name": "Missing heartbeat from startup",
        "failures": [
            ("SL3", 0.0, 4.0)
        ],
        "expected_events": [
            ("SL3", "FAULT", 36),
            ("SL3", "RECOVERY", 108)
        ],
        "expected_failed_lights": []
    }
]


# Execute individual test scenario

def run_test(test_case):

    print("\n" + "=" * 75)

    print("TEST:", test_case["name"])

    print("=" * 75)


    simulator = HeartbeatSimulator(
        fps=FPS,
        heartbeat_interval=0.5
    )

    monitor = CommunicationMonitor(
        fps=FPS,
        heartbeat_interval=0.5,
        timeout=1.5,
        recovery_heartbeats=2
    )


    # Configure simulated failures

    for light_id, start_time, end_time in (
        test_case["failures"]
    ):

        simulator.add_failure(
            light_id,
            start_time,
            end_time
        )

        print(
            f"Interruption: {light_id} | "
            f"{start_time}s to {end_time}s"
        )


    events = []

    failure_frames = {
        light_id: 0
        for light_id in LIGHT_IDS
    }

    final_status = {}

    premature_recovery = False

    previous_status = {}

    total_frames = FPS * 10


    # Process a complete 10-second sequence

    for frame_number in range(total_frames):

        heartbeat_result = simulator.generate(
            frame_number
        )

        result = monitor.update(

            frame_number=frame_number,

            received_heartbeats=heartbeat_result[
                "received_heartbeats"
            ]
        )


        # Record individual communication states

        for light_id in LIGHT_IDS:

            light_result = result[
                "streetlights"
            ][light_id]

            status = light_result["status"]

            final_status[light_id] = status


            if light_result["communication_failure"]:

                failure_frames[light_id] += 1


            # Verify recovery requires a recovery event

            if (

                previous_status.get(light_id)
                == "COMMUNICATION FAILURE"

                and status == "CONNECTED"
            ):

                recovery_event_found = any(

                    event["light_id"] == light_id

                    and event["event_type"]
                    == "RECOVERY"

                    for event in result["new_events"]
                )

                if not recovery_event_found:

                    premature_recovery = True


            previous_status[light_id] = status


        # Collect communication events

        for event in result["new_events"]:

            events.append(event)

            print(

                f"{event['event_type']} | "

                f"{event['light_id']} | "

                f"{event['status']} | "

                f"Frame={event['confirmed_frame']} | "

                f"Time={event['time_seconds']}s"
            )


    # Convert events into comparable records

    actual_events = [

        (
            event["light_id"],
            event["event_type"],
            event["confirmed_frame"]
        )

        for event in events
    ]


    # Determine final disconnected lights

    failed_lights = [

        light_id

        for light_id in LIGHT_IDS

        if final_status.get(light_id)
        == "COMMUNICATION FAILURE"
    ]


    expected_failed_lights = (
        test_case["expected_failed_lights"]
    )


    # Validate final status of every light

    final_status_correct = all(

        final_status.get(light_id)

        == (

            "COMMUNICATION FAILURE"

            if light_id in expected_failed_lights

            else "CONNECTED"
        )

        for light_id in LIGHT_IDS
    )


    # Check heartbeat accounting

    statistics = simulator.get_statistics()

    scheduled_heartbeat_rounds = len(

        range(
            0,
            total_frames,
            simulator.heartbeat_frames
        )
    )

    expected_total_heartbeats = (

        scheduled_heartbeat_rounds

        * len(LIGHT_IDS)
    )


    # Confirm all signals are accounted for

    heartbeat_accounting_correct = (

        statistics["total_sent"]

        + statistics["total_missed"]

        == expected_total_heartbeats
    )


    # Final test validation

    checks = {

        "Expected events detected":

            actual_events
            == test_case["expected_events"],

        "Correct final disconnected lights":

            sorted(failed_lights)
            == sorted(expected_failed_lights),

        "Correct final communication statuses":

            final_status_correct,

        "No premature recovery":

            not premature_recovery,

        "Heartbeat accounting correct":

            heartbeat_accounting_correct
    }


    # Display test results

    print("\nExpected events:")

    print(test_case["expected_events"])

    print("\nActual events:")

    print(actual_events)


    print("\nFINAL STREETLIGHT STATUS")

    for light_id in LIGHT_IDS:

        print(

            f"{light_id}: "

            f"{final_status[light_id]} | "

            f"Failure frames="
            f"{failure_frames[light_id]}"
        )


    print("\nVALIDATION")

    for name, passed in checks.items():

        print(

            f"{name}: "

            f"{'PASS' if passed else 'FAIL'}"
        )


    passed = all(checks.values())

    print(

        "\nTEST RESULT:",

        "PASS" if passed else "FAIL"
    )


    return {

        "test_name": test_case["name"],

        "total_frames": total_frames,

        "configured_failures":
            test_case["failures"],

        "expected_events":
            test_case["expected_events"],

        "actual_events": actual_events,

        "event_details": events,

        "failure_frames": failure_frames,

        "final_status": final_status,

        "heartbeat_statistics": statistics,

        "validation": checks,

        "passed": passed
    }


# Execute all reliability tests

print("\nCOMMUNICATION RELIABILITY TEST")
print("=" * 75)

print("FPS:", FPS)

print("Heartbeat interval: 0.5 seconds")

print("Timeout: 1.5 seconds")

print("Recovery heartbeats: 2")


results = []


for test_case in TEST_CASES:

    results.append(
        run_test(test_case)
    )


# Calculate overall results

passed_tests = sum(

    result["passed"]

    for result in results
)

failed_tests = len(results) - passed_tests

total_frames = sum(

    result["total_frames"]

    for result in results
)

total_checks = sum(

    len(result["validation"])

    for result in results
)

passed_checks = sum(

    sum(result["validation"].values())

    for result in results
)


print("\n" + "=" * 75)

print("OVERALL COMMUNICATION RELIABILITY SUMMARY")

print("=" * 75)


for result in results:

    print(

        f"{result['test_name']}: "

        f"{'PASS' if result['passed'] else 'FAIL'}"
    )


print("\nTotal test scenarios:", len(results))

print("Passed scenarios:", passed_tests)

print("Failed scenarios:", failed_tests)

print("Total processed frames:", total_frames)

print("Total validation checks:", total_checks)

print("Passed validation checks:", passed_checks)


final_result = (

    "PASS"

    if failed_tests == 0

    else "FAIL"
)

print("\nFINAL RESULT:", final_result)


# Save final reliability report

report_path = OUTPUT_DIR / (
    "communication_reliability_report.json"
)

report = {

    "fps": FPS,

    "total_tests": len(results),

    "passed_tests": passed_tests,

    "failed_tests": failed_tests,

    "total_frames": total_frames,

    "total_checks": total_checks,

    "passed_checks": passed_checks,

    "test_results": results,

    "final_result": final_result
}


with open(
    report_path,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        report,
        file,
        indent=4
    )


print("\nReport saved:", report_path)

print("\nCommunication reliability test completed.")

if final_result != "PASS":
    raise SystemExit(1)
