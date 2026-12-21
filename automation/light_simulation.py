
from automation.brightness_control import (
    calculate_brightness,
    smooth_brightness
)


class StreetlightSimulation:

    LIGHT_IDS = [
        "SL1", "SL2", "SL3",
        "SR1", "SR2", "SR3"
    ]

    def __init__(self):

        self.lights = {
            light_id: {
                "brightness": 5.0,
                "status": "ON",
                "target_brightness": 5.0,
                "previous_brightness": 5.0
            }
            for light_id in self.LIGHT_IDS
        }

        self.first_night_frame = True
        self.previous_is_day = None

    def simulate(
        self,
        is_day,
        vehicle_count,
        pedestrian_count,
        traffic_density,
        delta_time=1 / 25
    ):

        delta_time = max(0.0, float(delta_time))

        target = calculate_brightness(
            is_day,
            vehicle_count,
            pedestrian_count,
            traffic_density
        )

        # DAYTIME: ALL SIX STREETLIGHTS OFF

        if is_day:

            for light_id in self.LIGHT_IDS:

                light = self.lights[light_id]

                light["previous_brightness"] = (
                    light["brightness"]
                )

                light["brightness"] = 0.0
                light["target_brightness"] = 0.0
                light["status"] = "OFF"

            self.first_night_frame = True

        # NIGHTTIME OPERATION

        else:

            # First nighttime frame starts at exactly 5%

            if self.first_night_frame:

                for light_id in self.LIGHT_IDS:

                    light = self.lights[light_id]

                    light["previous_brightness"] = (
                        light["brightness"]
                    )

                    light["brightness"] = 5.0
                    light["target_brightness"] = target
                    light["status"] = "ON"

                self.first_night_frame = False

            # Smooth brightness adjustment

            else:

                for light_id in self.LIGHT_IDS:

                    light = self.lights[light_id]

                    current = light["brightness"]

                    light["previous_brightness"] = current

                    updated = smooth_brightness(
                        current,
                        target,
                        delta_time=delta_time
                    )

                    updated = max(
                        0.0,
                        min(100.0, updated)
                    )

                    light["brightness"] = updated
                    light["target_brightness"] = target

                    light["status"] = (
                        "ON" if updated > 0 else "OFF"
                    )

        self.previous_is_day = is_day

        # INDIVIDUAL STREETLIGHT RESULTS

        light_results = {}

        for light_id in self.LIGHT_IDS:

            light = self.lights[light_id]

            light_results[light_id] = {
                "status": light["status"],
                "brightness": round(
                    light["brightness"], 2
                ),
                "target_brightness": (
                    light["target_brightness"]
                ),
                "previous_brightness": round(
                    light["previous_brightness"], 2
                )
            }

        # AVERAGE BRIGHTNESS

        average_brightness = sum(
            item["brightness"]
            for item in light_results.values()
        ) / len(light_results)

        return {
            "lights": light_results,
            "brightness": round(
                average_brightness, 2
            ),
            "target_brightness": target,
            "condition": "Day" if is_day else "Night",
            "vehicles": vehicle_count,
            "pedestrians": pedestrian_count,
            "traffic_density": traffic_density
        }
