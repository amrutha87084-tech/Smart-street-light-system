
import cv2
import numpy as np


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]


# OpenCV uses BGR colour format.

COLORS = {
    "HEALTHY": (80, 220, 80),
    "WARNING": (0, 210, 255),
    "CRITICAL": (50, 50, 255),
    "MONITORING": (180, 180, 180),
    "DAY": (200, 200, 200),
    "WHITE": (255, 255, 255),
    "BLACK": (15, 15, 15),
    "GLOW": (100, 200, 255)
}


class VideoAnnotator:

    def __init__(self):

        self.previous_glow = {}

        self.current_scene_id = None

    # ----------------------------------------
    # RESET WHEN CAMERA SCENE CHANGES
    # ----------------------------------------

    def reset(self):

        self.previous_glow = {}

        self.current_scene_id = None

    def update_scene(self, scene_id):

        if scene_id != self.current_scene_id:

            self.previous_glow = {}

            self.current_scene_id = scene_id

    # ----------------------------------------
    # VALIDATE STREETLIGHT POSITIONS
    # ----------------------------------------

    def get_pixel_position(self, frame, position):

        if not isinstance(position, dict):

            return None

        try:

            x = float(position["x"])

            y = float(position["y"])

        except (KeyError, TypeError, ValueError):

            return None

        if not (

            np.isfinite(x)

            and np.isfinite(y)

            and 0 <= x <= 1

            and 0 <= y <= 1

        ):

            return None

        height, width = frame.shape[:2]

        pixel_x = min(
            width - 1,
            max(0, int(x * width))
        )

        pixel_y = min(
            height - 1,
            max(0, int(y * height))
        )

        return pixel_x, pixel_y

    # ----------------------------------------
    # GET SIMULATED BRIGHTNESS
    # ----------------------------------------

    def get_brightness(self, light_id, light_states):

        state = light_states.get(light_id, {})

        value = state.get("brightness")

        if value is None:

            return None

        try:

            value = float(value)

        except (TypeError, ValueError):

            return None

        if not np.isfinite(value):

            return None

        return max(0.0, min(100.0, value))

    # ----------------------------------------
    # INDIVIDUAL STREETLIGHT GLOW
    # ----------------------------------------

    def apply_streetlight_glow(
        self,
        frame,
        light_positions,
        light_states,
        pipeline_result,
        is_day=False,
        delta_time=1 / 25
    ):

        result = frame.copy()

        if is_day or not light_positions:

            self.previous_glow = {}

            return result

        height, width = frame.shape[:2]

        glow_layer = np.zeros_like(
            frame,
            dtype=np.float32
        )

        radius = max(
            10,
            int(min(height, width) * 0.035)
        )

        alpha = 1.0 - np.exp(
            -max(0.0, delta_time) / 0.15
        )

        for light_id in LIGHT_IDS:

            position = light_positions.get(light_id)

            center = self.get_pixel_position(
                frame,
                position
            )

            if center is None:

                self.previous_glow.pop(
                    light_id,
                    None
                )

                continue

            brightness = self.get_brightness(
                light_id,
                light_states
            )

            if brightness is None:

                self.previous_glow.pop(
                    light_id,
                    None
                )

                continue

            fault_info = pipeline_result.get(
                "streetlights", {}
            ).get(light_id, {})

            visual_status = fault_info.get(
                "visual_status",
                "MONITORING"
            )

            previous = self.previous_glow.get(
                light_id,
                brightness
            )

            # Do not smooth intentional flickering
            # or complete light failure.

            if visual_status in [

                "COMPLETE LIGHT FAILURE",

                "FLICKERING"

            ]:

                smoothed = brightness

            else:

                smoothed = previous + alpha * (
                    brightness - previous
                )

            self.previous_glow[light_id] = smoothed

            if smoothed <= 0:

                continue

            x, y = center

            # Create a soft local glow.

            x1 = max(0, x - radius * 3)

            y1 = max(0, y - radius * 3)

            x2 = min(width, x + radius * 3 + 1)

            y2 = min(height, y + radius * 3 + 1)

            yy, xx = np.ogrid[y1:y2, x1:x2]

            distance_squared = (

                (xx - x) ** 2

                + (yy - y) ** 2
            )

            gaussian = np.exp(

                -distance_squared

                / (2 * radius ** 2)
            )

            intensity = (

                smoothed / 100.0

            ) * 0.45

            glow_color = np.array(

                COLORS["GLOW"],

                dtype=np.float32
            )

            local_glow = (

                gaussian[:, :, None]

                * glow_color

                * intensity
            )

            glow_layer[y1:y2, x1:x2] += local_glow

        result = np.clip(

            result.astype(np.float32)

            + glow_layer,

            0,

            255

        ).astype(np.uint8)

        return result

    # ----------------------------------------
    # DRAW TEXT WITH BACKGROUND
    # ----------------------------------------

    def draw_text_box(
        self,
        frame,
        text,
        x,
        y,
        color,
        font_scale=0.45,
        thickness=1
    ):

        height, width = frame.shape[:2]

        font = cv2.FONT_HERSHEY_SIMPLEX

        padding = 5

        text_size, baseline = cv2.getTextSize(

            text,

            font,

            font_scale,

            thickness
        )

        text_width, text_height = text_size

        # Reduce font size if text is too wide.

        while (

            text_width + padding * 2 > width

            and font_scale > 0.20

        ):

            font_scale -= 0.05

            text_size, baseline = cv2.getTextSize(

                text,

                font,

                font_scale,

                thickness
            )

            text_width, text_height = text_size

        box_width = text_width + padding * 2

        box_height = (

            text_height

            + baseline

            + padding * 2
        )

        x = max(

            0,

            min(int(x), width - box_width)
        )

        y = max(

            0,

            min(int(y), height - box_height)
        )

        cv2.rectangle(

            frame,

            (x, y),

            (

                min(width - 1, x + box_width),

                min(height - 1, y + box_height)
            ),

            COLORS["BLACK"],

            -1
        )

        cv2.rectangle(

            frame,

            (x, y),

            (

                min(width - 1, x + box_width),

                min(height - 1, y + box_height)
            ),

            color,

            1
        )

        cv2.putText(

            frame,

            text,

            (

                x + padding,

                y + padding + text_height
            ),

            font,

            font_scale,

            color,

            thickness,

            cv2.LINE_AA
        )

        return box_height

    # ----------------------------------------
    # STREETLIGHT STATUS COLOUR
    # ----------------------------------------

    def get_status_color(
        self,
        fault_info,
        is_day=False
    ):

        severity = fault_info.get(

            "severity",

            "MONITORING"
        )

        if severity == "CRITICAL":

            return COLORS["CRITICAL"]

        if severity == "WARNING":

            return COLORS["WARNING"]

        if is_day:

            return COLORS["DAY"]

        return COLORS.get(

            severity,

            COLORS["MONITORING"]
        )

    # ----------------------------------------
    # DRAW INDIVIDUAL STREETLIGHT LABELS
    # ----------------------------------------

    def draw_streetlight_labels(
        self,
        frame,
        light_positions,
        light_states,
        pipeline_result,
        is_day=False
    ):

        result = frame.copy()

        height, width = result.shape[:2]

        streetlights = pipeline_result.get(
            "streetlights", {}
        )

        font_scale = max(

            0.35,

            min(0.65, width / 1800)
        )

        for light_id in LIGHT_IDS:

            position = light_positions.get(light_id)

            center = self.get_pixel_position(

                result,

                position
            )

            if center is None:

                continue

            x, y = center

            fault_info = streetlights.get(

                light_id,

                {}
            )

            brightness = self.get_brightness(

                light_id,

                light_states
            )

            color = self.get_status_color(

                fault_info,

                is_day
            )

            if is_day:

                daytime_result = (
                    pipeline_result.get("daytime_result") or {}
                )

                daytime_state = daytime_result.get(
                    "streetlights", {}
                ).get(light_id)

                if daytime_state is not None:

                    observed = daytime_state.get(
                        "observed_status",
                        "UNKNOWN"
                    )

                    confirmed = daytime_state.get(
                        "confirmed_status",
                        "UNKNOWN"
                    )

                    if observed == "ON":

                        lamp_status = (
                            "ON" if confirmed == "ON"
                            else "ON?"
                        )

                    elif observed == "OFF":

                        lamp_status = (
                            "OFF" if confirmed == "OFF"
                            else "OFF?"
                        )

                    else:

                        lamp_status = "UNKNOWN"

                    brightness_text = (
                        f"{lamp_status} | CMD 0%"
                    )

                else:

                    # Preserve legacy daytime annotations

                    brightness_text = "OFF"

            elif brightness is None:

                brightness_text = "N/A"

            else:

                brightness_text = (

                    f"{brightness:.0f}%"
                )

            label = (

                f"{light_id} | {brightness_text}"
            )

            cv2.circle(

                result,

                (x, y),

                max(4, int(width * 0.005)),

                color,

                2,

                cv2.LINE_AA
            )

            label_x = x + 8

            label_y = y - 28

            box_height = self.draw_text_box(

                result,

                label,

                label_x,

                label_y,

                color,

                font_scale
            )

            active_faults = fault_info.get(

                "active_faults",

                []
            )

            next_y = max(

                0,

                label_y

            ) + box_height + 3

            for fault in active_faults:

                fault_color = (

                    COLORS["CRITICAL"]

                    if fault in [

                        "COMPLETE LIGHT FAILURE",

                        "COMMUNICATION FAILURE"

                    ]

                    else COLORS["WARNING"]
                )

                fault_height = self.draw_text_box(

                    result,

                    str(fault),

                    label_x,

                    next_y,

                    fault_color,

                    max(0.30, font_scale - 0.08)
                )

                next_y += fault_height + 3

        return result

    # ----------------------------------------
    # DRAW VIDEO INFORMATION PANEL
    # ----------------------------------------

    def draw_information_panel(
        self,
        frame,
        traffic_info,
        pipeline_result,
        target_brightness,
        is_day=False
    ):

        result = frame.copy()

        height, width = result.shape[:2]

        fault_summary = pipeline_result.get(

            "fault_summary",

            {}
        )

        scene_id = pipeline_result.get(

            "scene_id",

            None
        )

        monitoring_status = pipeline_result.get(

            "monitoring_status",

            "NOT AVAILABLE"
        )

        vehicles = traffic_info.get(

            "vehicle_count",

            0
        )

        pedestrians = traffic_info.get(

            "pedestrian_count",

            0
        )

        density = traffic_info.get(

            "traffic_density",

            "Unknown"
        )

        mode = "DAY" if is_day else "NIGHT"

        healthy = fault_summary.get(

            "healthy_count",

            0
        )

        faulty = fault_summary.get(

            "faulty_count",

            0
        )

        monitoring = fault_summary.get(

            "monitoring_count",

            0
        )

        font_scale = max(

            0.35,

            min(0.65, width / 1800)
        )

        lines = [

            (

                f"Vehicles: {vehicles} | "
                f"Pedestrians: {pedestrians}",

                COLORS["WHITE"]
            ),

            (

                f"Traffic: {density} | Mode: {mode}",

                COLORS["WHITE"]
            ),

            (

                f"Target brightness: "
                f"{target_brightness:.0f}%",

                COLORS["WARNING"]
            ),

            (

                f"Scene: {scene_id if scene_id is not None else 'N/A'}",

                COLORS["WHITE"]
            ),

            (

                f"Healthy: {healthy} | "
                f"Faulty: {faulty} | "
                f"Monitoring: {monitoring}",

                COLORS["CRITICAL"]

                if faulty > 0

                else COLORS["WHITE"]
            )
        ]

        y = 8

        for text, color in lines:

            box_height = self.draw_text_box(

                result,

                text,

                8,

                y,

                color,

                font_scale
            )

            y += box_height + 3

        status_color = (

            COLORS["HEALTHY"]

            if monitoring_status == "MONITORING ACTIVE"

            else COLORS["WARNING"]
        )

        if is_day and pipeline_result.get(

            "calibration_success",

            False

        ):

            status_color = COLORS["DAY"]

        self.draw_text_box(

            result,

            monitoring_status,

            8,

            max(0, height - 32),

            status_color,

            font_scale
        )

        return result

    # ----------------------------------------
    # MAIN ANNOTATION FUNCTION
    # ----------------------------------------

    def annotate_frame(
        self,
        frame,
        traffic_info,
        pipeline_result,
        light_states,
        target_brightness,
        is_day=False,
        delta_time=1 / 25
    ):

        if frame is None:

            raise ValueError(
                "Cannot annotate an empty frame."
            )

        self.update_scene(

            pipeline_result.get("scene_id")
        )

        light_positions = pipeline_result.get(

            "light_positions",

            {}
        )

        # Never draw unconfirmed positions.

        if not pipeline_result.get(

            "calibration_success",

            False

        ):

            light_positions = {}

        result = self.apply_streetlight_glow(

            frame=frame,

            light_positions=light_positions,

            light_states=light_states,

            pipeline_result=pipeline_result,

            is_day=is_day,

            delta_time=delta_time
        )

        result = self.draw_streetlight_labels(

            frame=result,

            light_positions=light_positions,

            light_states=light_states,

            pipeline_result=pipeline_result,

            is_day=is_day
        )

        result = self.draw_information_panel(

            frame=result,

            traffic_info=traffic_info,

            pipeline_result=pipeline_result,

            target_brightness=target_brightness,

            is_day=is_day
        )

        return result
