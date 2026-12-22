import cv2
import math
import numpy as np


class DaytimeLightDetector:

    LIGHT_IDS = [
        "SL1", "SL2", "SL3",
        "SR1", "SR2", "SR3"
    ]

    def __init__(
        self,
        fps=25,
        confirmation_duration=0.5,
        on_threshold=220,
        off_threshold=195,
        bright_pixel_threshold=10,
        contrast_threshold=40
    ):

        self.fps = fps if fps > 0 else 25

        self.required_frames = max(
            1,
            math.ceil(
                self.fps * confirmation_duration
            )
        )

        self.on_threshold = on_threshold
        self.off_threshold = off_threshold

        self.bright_pixel_threshold = (
            bright_pixel_threshold
        )

        self.contrast_threshold = contrast_threshold

        self.reset()

    def reset(self):

        self.states = {
            light_id: {
                "confirmed_status": "UNKNOWN",
                "pending_status": None,
                "pending_count": 0,
                "start_frame": None,
                "active_fault": False
            }
            for light_id in self.LIGHT_IDS
        }

        self.events = []

    def measure_brightness(
        self,
        gray,
        light_id,
        position
    ):

        height, width = gray.shape

        x_normalized = float(position["x"])
        y_normalized = float(position["y"])

        if not (
            0 <= x_normalized < 1
            and 0 <= y_normalized < 1
        ):

            return None

        x = min(
            width - 1,
            round(x_normalized * width)
        )

        y = min(
            height - 1,
            round(y_normalized * height)
        )

        base_radius = {
            1: 7,
            2: 5,
            3: 3
        }[int(light_id[-1])]

        radius = max(
            2,
            round(base_radius * width / 1280)
        )

        # Extract a small region around the lamp.

        outer_radius = radius * 3

        x1 = max(0, x - outer_radius)
        y1 = max(0, y - outer_radius)

        x2 = min(
            width,
            x + outer_radius + 1
        )

        y2 = min(
            height,
            y + outer_radius + 1
        )

        region = gray[y1:y2, x1:x2]

        if region.size == 0:
            return None

        center = (x - x1, y - y1)

        lamp_mask = np.zeros_like(region)

        cv2.circle(
            lamp_mask,
            center,
            radius,
            255,
            -1
        )

        background_mask = np.zeros_like(region)

        cv2.circle(
            background_mask,
            center,
            outer_radius,
            255,
            -1
        )

        cv2.circle(
            background_mask,
            center,
            radius * 2,
            0,
            -1
        )

        lamp_pixels = region[lamp_mask > 0]

        background_pixels = region[
            background_mask > 0
        ]

        if (
            lamp_pixels.size == 0
            or background_pixels.size == 0
        ):

            return None

        mean_brightness = float(
            np.mean(lamp_pixels)
        )

        p95_brightness = float(
            np.percentile(lamp_pixels, 95)
        )

        background = float(
            np.median(background_pixels)
        )

        contrast = p95_brightness - background

        bright_pixels = float(
            np.mean(
                lamp_pixels >= self.on_threshold
            ) * 100
        )

        return {
            "mean_brightness": round(
                mean_brightness, 2
            ),
            "p95_brightness": round(
                p95_brightness, 2
            ),
            "background_brightness": round(
                background, 2
            ),
            "contrast": round(contrast, 2),
            "bright_pixels_percentage": round(
                bright_pixels, 2
            )
        }

    def classify(self, measurements):

        if measurements is None:
            return "UNKNOWN"

        p95 = measurements["p95_brightness"]

        contrast = measurements["contrast"]

        bright_pixels = measurements[
            "bright_pixels_percentage"
        ]

        # Strong visible evidence of illumination.

        if (
            p95 >= self.on_threshold
            and bright_pixels >= self.bright_pixel_threshold
            and contrast >= self.contrast_threshold
        ):

            return "ON"

        # No strong visible evidence of illumination.

        if (
            p95 <= self.off_threshold
            and bright_pixels <= 2
        ):

            return "OFF"

        # Ambiguous sunlight, reflection or illumination.

        return "UNKNOWN"

    def update(
        self,
        frame,
        positions,
        frame_number
    ):

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        results = {}

        new_events = []

        for light_id in self.LIGHT_IDS:

            position = positions.get(light_id)

            measurements = None

            if position is not None:

                measurements = (
                    self.measure_brightness(
                        gray,
                        light_id,
                        position
                    )
                )

            observed_status = self.classify(
                measurements
            )

            state = self.states[light_id]

            # Unknown measurements must not
            # confirm a fault or a recovery.

            if observed_status == "UNKNOWN":

                state["pending_status"] = None
                state["pending_count"] = 0
                state["start_frame"] = None

            else:

                if (
                    state["pending_status"]
                    == observed_status
                ):

                    state["pending_count"] += 1

                else:

                    state["pending_status"] = (
                        observed_status
                    )

                    state["pending_count"] = 1

                    state["start_frame"] = (
                        frame_number
                    )

                if (
                    state["pending_count"]
                    >= self.required_frames
                ):

                    state["confirmed_status"] = (
                        observed_status
                    )

                    event = None

                    # Confirm daytime lighting violation.

                    if (
                        observed_status == "ON"
                        and not state["active_fault"]
                    ):

                        state["active_fault"] = True

                        event = {
                            "light_id": light_id,
                            "event_type": "FAULT",
                            "status": "DAYTIME LIGHT ON"
                        }

                    # Confirm recovery only when OFF.

                    elif (
                        observed_status == "OFF"
                        and state["active_fault"]
                    ):

                        state["active_fault"] = False

                        event = {
                            "light_id": light_id,
                            "event_type": "RECOVERY",
                            "status": "OFF"
                        }

                    if event is not None:

                        event.update({
                            "start_frame":
                                state["start_frame"],

                            "confirmed_frame":
                                frame_number,

                            "time_seconds": round(
                                frame_number / self.fps,
                                3
                            ),

                            "source":
                                "DAYTIME VIDEO ANALYSIS",

                            "target_brightness": 0.0
                        })

                        self.events.append(event)
                        new_events.append(event)

            if observed_status == "UNKNOWN":

                display_status = "MONITORING UNCERTAIN"

            elif (
                observed_status
                != state["confirmed_status"]
            ):

                display_status = (
                    f"VERIFYING {observed_status}"
                )

            elif state["active_fault"]:

                display_status = "DAYTIME LIGHT ON"

            elif state["confirmed_status"] == "OFF":

                display_status = "OFF - DAY MODE"

            else:

                display_status = "MONITORING"

            results[light_id] = {
                "observed_status": observed_status,

                "confirmed_status":
                    state["confirmed_status"],

                "display_status": display_status,

                "daytime_fault":
                    state["active_fault"],

                "target_brightness": 0.0,

                "simulated_brightness": 0.0,

                "measurements": measurements
            }

        return {
            "streetlights": results,

            "new_events": new_events,

            "events": self.events.copy(),

            "active_faults": [
                light_id
                for light_id in self.LIGHT_IDS
                if self.states[light_id]["active_fault"]
            ]
        }