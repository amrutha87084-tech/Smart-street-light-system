from .brightness_control import update_brightness


class StreetlightSimulation:

    def __init__(self):
        self.current_brightness = 0
        self.light_status = "OFF"

    def simulate(self, is_day, vehicle_count,
                 pedestrian_count, traffic_density):

        result = update_brightness(
            self.current_brightness,
            is_day,
            vehicle_count,
            pedestrian_count,
            traffic_density
        )

        self.current_brightness = result["brightness"]
        self.light_status = result["status"]

        return {
            "status": self.light_status,
            "brightness": self.current_brightness,
            "target_brightness": result["target_brightness"],
            "condition": "Day" if is_day else "Night",
            "vehicles": vehicle_count,
            "pedestrians": pedestrian_count,
            "traffic_density": traffic_density
        }