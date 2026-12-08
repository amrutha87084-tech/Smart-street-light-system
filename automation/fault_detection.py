from datetime import datetime


class FaultDetector:

    def __init__(self):
        self.fault_records = []

    def detect_faults(self, actual_brightness, expected_brightness,
                      communication_ok=True, brightness_history=None):

        faults = []

        if brightness_history is None:
            brightness_history = []

        # Complete light failure
        if expected_brightness > 0 and actual_brightness <= 0:
            faults.append("Complete Light Failure")

        # Insufficient brightness only when the output
        # remains low and stable, not during normal transitions.
        elif expected_brightness >= 0 and actual_brightness < expected_brightness * 0.7:

            recent = brightness_history[-4:]

            if len(recent) >= 4 and max(recent) - min(recent) <= 2:
                faults.append("Insufficient Brightness")

        # Flickering detection
        if len(brightness_history) >= 4:

            changes = [
                brightness_history[i] - brightness_history[i - 1]
                for i in range(1, len(brightness_history))
            ]

            reversals = sum(
                1 for i in range(1, len(changes))
                if changes[i] * changes[i - 1] < 0
                and abs(changes[i]) >= 15
                and abs(changes[i - 1]) >= 15
            )

            if reversals >= 2:
                faults.append("Streetlight Flickering")

        # Communication failure
        if not communication_ok:
            faults.append("Communication Failure")

        for fault in faults:
            self.fault_records.append({
                "fault": fault,
                "brightness": actual_brightness,
                "expected_brightness": expected_brightness,
                "timestamp": datetime.now().isoformat(timespec="seconds")
            })

        return faults

    def get_fault_records(self):
        return self.fault_records