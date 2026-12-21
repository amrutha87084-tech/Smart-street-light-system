
import cv2


class StreetlightMonitor:

    def __init__(self, calibration):
        self.calibration = calibration

        self.light_ids = [
            "SL1", "SL2", "SL3",
            "SR1", "SR2", "SR3"
        ]

        self.previous_brightness = {
            light_id: None for light_id in self.light_ids
        }

    def get_light_regions(self, frame):

        height, width = frame.shape[:2]

        regions = {}

        for light_id in self.light_ids:

            position = self.calibration[light_id]

            center_x = int(position["x"] * width)
            center_y = int(position["y"] * height)

            # Region around the selected lamp
            radius_x = max(8, int(width * 0.025))
            radius_y = max(8, int(height * 0.025))

            x1 = max(0, center_x - radius_x)
            y1 = max(0, center_y - radius_y)

            x2 = min(width, center_x + radius_x)
            y2 = min(height, center_y + radius_y)

            regions[light_id] = (x1, y1, x2, y2)

        return regions

    def measure_brightness(self, frame):

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        regions = self.get_light_regions(frame)

        readings = {}

        for light_id, (x1, y1, x2, y2) in regions.items():

            roi = gray[y1:y2, x1:x2]

            if roi.size == 0:
                readings[light_id] = 0
                continue

            brightness = float(roi.mean())

            readings[light_id] = round(brightness, 2)

            self.previous_brightness[light_id] = brightness

        return readings

    
    def update_brightness_history(self, readings):

        if not hasattr(self, "brightness_history"):
            self.brightness_history = {
                light_id: [] for light_id in self.light_ids
            }

        for light_id, brightness in readings.items():

            self.brightness_history[light_id].append(brightness)

            # Keep only the latest 100 readings
            if len(self.brightness_history[light_id]) > 100:
                self.brightness_history[light_id].pop(0)

        return self.brightness_history

    def classify_brightness(self, light_id, baseline, current):

        if baseline <= 0:
            return "INSUFFICIENT BASELINE"

        reduction = ((baseline - current) / baseline) * 100

        if reduction >= 90:
            return "POSSIBLE LIGHT FAILURE"

        elif reduction >= 40:
            return "POSSIBLE DIMMING"

        else:
            return "NORMAL"



    def draw_monitoring_positions(self, frame):

        output = frame.copy()

        regions = self.get_light_regions(frame)

        for light_id, (x1, y1, x2, y2) in regions.items():

            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2

            cv2.rectangle(
                output,
                (x1, y1),
                (x2, y2),
                (0, 255, 255),
                2
            )

            cv2.putText(
                output,
                light_id,
                (center_x + 10, center_y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 255),
                2
            )

        return output
