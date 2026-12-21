import cv2
import math

from statistics import median


class StreetlightMonitor:

    def __init__(
        self,
        calibration,
        fps=25,
        baseline_duration=0.5
    ):

        self.light_ids = [
            "SL1", "SL2", "SL3",
            "SR1", "SR2", "SR3"
        ]

        self.fps = fps if fps > 0 else 25

        self.baseline_duration = baseline_duration

        self.baseline_required_frames = max(
            5,
            math.ceil(
                self.fps * self.baseline_duration
            )
        )

        self.calibration = None

        self.current_scene_id = None

        self.set_calibration(calibration)


    def validate_calibration(self, calibration):

        if not isinstance(calibration, dict):

            raise ValueError(
                "Calibration must be a dictionary."
            )

        for light_id in self.light_ids:

            if light_id not in calibration:

                raise ValueError(
                    f"Missing calibration: {light_id}"
                )

            position = calibration[light_id]

            if "x" not in position or "y" not in position:

                raise ValueError(
                    f"Invalid coordinates: {light_id}"
                )

            x = float(position["x"])
            y = float(position["y"])

            if not (0 <= x <= 1 and 0 <= y <= 1):

                raise ValueError(
                    f"Coordinates out of range: {light_id}"
                )

        return True


    def reset_monitoring(self):

        self.previous_brightness = {
            light_id: None
            for light_id in self.light_ids
        }

        self.brightness_history = {
            light_id: []
            for light_id in self.light_ids
        }

        self.baseline_brightness = {
            light_id: None
            for light_id in self.light_ids
        }

        self.baseline_samples = {
            light_id: []
            for light_id in self.light_ids
        }

        self.baseline_ready = False

        self.monitored_frames = 0


    def set_calibration(
        self,
        calibration,
        scene_id=None
    ):

        self.validate_calibration(calibration)

        self.calibration = {
            light_id: {
                "x": float(calibration[light_id]["x"]),
                "y": float(calibration[light_id]["y"])
            }
            for light_id in self.light_ids
        }

        self.current_scene_id = scene_id

        self.reset_monitoring()


    def switch_scene(self, scene):

        if not scene["calibration_success"]:

            raise ValueError(
                "Scene calibration is not available."
            )

        scene_id = scene["scene_id"]

        if self.current_scene_id == scene_id:

            return False

        self.set_calibration(
            scene["lights"],
            scene_id=scene_id
        )

        return True


    def get_light_regions(self, frame):

        height, width = frame.shape[:2]

        regions = {}

        for light_id in self.light_ids:

            position = self.calibration[light_id]

            center_x = int(position["x"] * width)
            center_y = int(position["y"] * height)

            center_x = min(width - 1, center_x)
            center_y = min(height - 1, center_y)

            radius_x = max(8, int(width * 0.025))
            radius_y = max(8, int(height * 0.025))

            x1 = max(0, center_x - radius_x)
            y1 = max(0, center_y - radius_y)

            x2 = min(width, center_x + radius_x)
            y2 = min(height, center_y + radius_y)

            regions[light_id] = (
                x1, y1, x2, y2
            )

        return regions


    def measure_brightness(self, frame):

        if frame is None or frame.size == 0:

            raise ValueError("Invalid video frame.")

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        regions = self.get_light_regions(frame)

        readings = {}

        for light_id, region in regions.items():

            x1, y1, x2, y2 = region

            roi = gray[y1:y2, x1:x2]

            if roi.size == 0:

                readings[light_id] = 0

                continue

            brightness = float(roi.mean())

            readings[light_id] = round(
                brightness,
                2
            )

            self.previous_brightness[light_id] = (
                brightness
            )

        return readings


    def update_brightness_history(self, readings):

        for light_id, brightness in readings.items():

            self.brightness_history[light_id].append(
                brightness
            )

            if len(
                self.brightness_history[light_id]
            ) > 100:

                self.brightness_history[
                    light_id
                ].pop(0)

        return self.brightness_history


    def update_baseline(self, readings):

        if self.baseline_ready:

            return True

        for light_id in self.light_ids:

            self.baseline_samples[light_id].append(
                readings[light_id]
            )

        enough_samples = all(

            len(samples) >= self.baseline_required_frames

            for samples in self.baseline_samples.values()
        )

        if enough_samples:

            for light_id in self.light_ids:

                self.baseline_brightness[light_id] = round(
                    float(
                        median(
                            self.baseline_samples[light_id]
                        )
                    ),
                    2
                )

            self.baseline_ready = True

        return self.baseline_ready


    def calculate_brightness_reduction(
        self,
        baseline,
        current
    ):

        if baseline is None or baseline <= 0:

            return None

        reduction = (
            (baseline - current) / baseline
        ) * 100

        return round(
            max(0.0, reduction),
            2
        )


    def classify_brightness(
        self,
        light_id,
        baseline,
        current
    ):

        reduction = self.calculate_brightness_reduction(
            baseline,
            current
        )

        if reduction is None:

            return "INSUFFICIENT BASELINE"

        if reduction >= 90:

            return "POSSIBLE LIGHT FAILURE"

        elif reduction >= 40:

            return "POSSIBLE DIMMING"

        else:

            return "NORMAL"


    def process_frame(self, frame):

        readings = self.measure_brightness(frame)

        self.update_brightness_history(readings)

        self.monitored_frames += 1

        self.update_baseline(readings)

        light_status = {}

        brightness_reduction = {}

        for light_id in self.light_ids:

            if not self.baseline_ready:

                light_status[light_id] = (
                    "CALIBRATING BASELINE"
                )

                brightness_reduction[light_id] = None

                continue

            baseline = self.baseline_brightness[light_id]

            current = readings[light_id]

            brightness_reduction[light_id] = (
                self.calculate_brightness_reduction(
                    baseline,
                    current
                )
            )

            light_status[light_id] = (
                self.classify_brightness(
                    light_id,
                    baseline,
                    current
                )
            )

        return {

            "scene_id": self.current_scene_id,

            "monitored_frames":
                self.monitored_frames,

            "brightness_readings":
                readings,

            "baseline_ready":
                self.baseline_ready,

            "baseline_required_frames":
                self.baseline_required_frames,

            "baseline_brightness":
                self.baseline_brightness.copy(),

            "brightness_reduction":
                brightness_reduction,

            "light_status":
                light_status,

            "history_lengths": {
                light_id: len(history)

                for light_id, history in
                self.brightness_history.items()
            }
        }


    def draw_monitoring_positions(self, frame):

        output = frame.copy()

        regions = self.get_light_regions(frame)

        for light_id, region in regions.items():

            x1, y1, x2, y2 = region

            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2

            color = (
                (0, 255, 255)
                if light_id.startswith("SL")
                else (0, 255, 0)
            )

            cv2.rectangle(
                output,
                (x1, y1),
                (x2, y2),
                color,
                2
            )

            cv2.putText(
                output,
                light_id,
                (
                    center_x + 10,
                    max(15, center_y - 10)
                ),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

        return output