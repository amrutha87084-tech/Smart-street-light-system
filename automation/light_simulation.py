
from automation.brightness_control import (
    calculate_brightness,
    smooth_brightness
)


class StreetlightSimulation:

    LIGHT_IDS = [
        "SL1", "SL2", "SL3", "SL4",
        "SR1", "SR2", "SR3", "SR4"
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

        target = calculate_brightness(
            is_day,
            vehicle_count,
            pedestrian_count,
            traffic_density
        )

        # Daytime: all lights OFF
        if is_day:

            for light_id in self.LIGHT_IDS:

                self.lights[light_id]["brightness"] = 0.0
                self.lights[light_id]["target_brightness"] = 0.0
                self.lights[light_id]["status"] = "OFF"

            self.first_night_frame = True

        else:

            # Start nighttime at exactly 5%
            if self.first_night_frame:

                for light_id in self.LIGHT_IDS:

                    self.lights[light_id]["brightness"] = 5.0

                self.first_night_frame = False

            # Independently update all eight lights
            for light_id in self.LIGHT_IDS:

                light = self.lights[light_id]

                current = light["brightness"]

                light["previous_brightness"] = current

                updated = smooth_brightness(
                    current,
                    target,
                    delta_time=delta_time
                )

                light["brightness"] = updated
                light["target_brightness"] = target

                light["status"] = (
                    "ON" if updated > 0 else "OFF"
                )

        self.previous_is_day = is_day

        # Return individual light information
        light_results = {}

        for light_id in self.LIGHT_IDS:

            light = self.lights[light_id]

            light_results[light_id] = {
                "status": light["status"],
                "brightness": round(
                    light["brightness"], 2
                ),
                "target_brightness": light["target_brightness"]
            }

        average_brightness = sum(
            item["brightness"]
            for item in light_results.values()
        ) / len(light_results)

        return {
            "lights": light_results,
            "brightness": round(average_brightness, 2),
            "target_brightness": target,
            "condition": "Day" if is_day else "Night",
            "vehicles": vehicle_count,
            "pedestrians": pedestrian_count,
            "traffic_density": traffic_density
        }
