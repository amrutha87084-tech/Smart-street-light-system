
from datetime import datetime


class FaultDetector:

    def __init__(self):
        self.fault_records = []
        self.active_faults = set()

    def detect_faults(
        self,
        light_id,
        actual_brightness,
        expected_brightness,
        communication_ok=True,
        brightness_history=None,
        simulated_faults=None
    ):

        if brightness_history is None:
            brightness_history = []

        if simulated_faults is None:
            simulated_faults = []

        faults = list(dict.fromkeys(simulated_faults))

        # Complete light failure
        if (
            expected_brightness > 0
            and actual_brightness <= 0
        ):
            faults.append("Complete Light Failure")

        # Insufficient brightness
        if (
            expected_brightness > 0
            and actual_brightness < expected_brightness * 0.7
            and "Complete Light Failure" not in faults
        ):
            faults.append("Insufficient Brightness")

        # Flickering detection
        if len(brightness_history) >= 4:

            changes = [
                brightness_history[i] -
                brightness_history[i - 1]
                for i in range(1, len(brightness_history))
            ]

            reversals = sum(
                1
                for i in range(1, len(changes))
                if (
                    changes[i] * changes[i - 1] < 0
                    and abs(changes[i]) >= 15
                    and abs(changes[i - 1]) >= 15
                )
            )

            if reversals >= 2:
                faults.append("Streetlight Flickering")

        # Communication failure
        if not communication_ok:
            faults.append("Communication Failure")

        faults = list(dict.fromkeys(faults))

        # Identify active faults for this specific light
        current_faults = {
            (light_id, fault)
            for fault in faults
        }

        for fault in faults:

            fault_key = (light_id, fault)

            # Record only when a fault becomes active
            if fault_key not in self.active_faults:

                self.fault_records.append({
                    "streetlight_id": light_id,
                    "fault": fault,
                    "brightness": round(
                        actual_brightness, 2
                    ),
                    "expected_brightness": round(
                        expected_brightness, 2
                    ),
                    "timestamp": datetime.now().isoformat(
                        timespec="seconds"
                    )
                })

        self.active_faults.difference_update(
            {
                item for item in self.active_faults
                if item[0] == light_id
            }
        )

        self.active_faults.update(current_faults)

        return faults

    def get_fault_records(self):
        return self.fault_records
