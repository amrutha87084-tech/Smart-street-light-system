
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


    # COMPACT COLLISION-FREE ANNOTATIONS

    def protected_lamp_regions(
        self,
        frame,
        light_positions
    ):

        height, width = frame.shape[:2]

        radius = max(
            10,
            int(min(height, width) * 0.035)
        ) * 3

        regions = []

        for position in light_positions.values():

            center = self.get_pixel_position(
                frame,
                position
            )

            if center is None:
                continue

            x, y = center

            regions.append((
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ))

        return regions, radius


    def rectangles_overlap(self, a, b):

        return (
            a[0] < b[2]
            and a[2] > b[0]
            and a[1] < b[3]
            and a[3] > b[1]
        )



    def draw_safe_label(
        self,
        frame,
        text,
        candidates,
        blocked,
        color,
        font_scale,
        background=True
    ):

        height, width = frame.shape[:2]

        font = cv2.FONT_HERSHEY_SIMPLEX

        (tw, th), baseline = cv2.getTextSize(
            text,
            font,
            font_scale,
            1
        )

        box_width = tw + 8
        box_height = th + baseline + 6

        for x, y in candidates:

            x = int(x)
            y = int(y)

            rect = (
                x,
                y,
                x + box_width,
                y + box_height
            )

            if (
                x < 0
                or y < 0
                or rect[2] >= width
                or rect[3] >= height
            ):
                continue

            if any(
                self.rectangles_overlap(rect, region)
                for region in blocked
            ):
                continue

            if background:

                cv2.rectangle(
                    frame,
                    (x, y),
                    (rect[2], rect[3]),
                    (15, 15, 15),
                    -1
                )

            else:

                # Thin outline, not a background box.

                cv2.putText(
                    frame,
                    text,
                    (x + 4, y + th + 3),
                    font,
                    font_scale,
                    (15, 15, 15),
                    2,
                    cv2.LINE_AA
                )

            cv2.putText(
                frame,
                text,
                (x + 4, y + th + 3),
                font,
                font_scale,
                color,
                1,
                cv2.LINE_AA
            )

            blocked.append(rect)

            return True

        return False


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

        font_scale = max(
            0.30,
            min(0.45, width / 2400)
        )

        font = cv2.FONT_HERSHEY_SIMPLEX

        full_glow_regions, glow_radius = (
            self.protected_lamp_regions(
                result,
                light_positions
            )
        )

        core_radius = max(
            8,
            round(glow_radius / 3 * 1.1)
        )

        centers = {}
        blocked = []

        for light_id, position in light_positions.items():

            center = self.get_pixel_position(
                result,
                position
            )

            if center is None:
                continue

            centers[light_id] = center

            x, y = center

            blocked.append((
                x - core_radius,
                y - core_radius,
                x + core_radius,
                y + core_radius
            ))

        core_count = len(blocked)

        streetlights = pipeline_result.get(
            "streetlights",
            {}
        )

        daytime_states = (
            pipeline_result.get("daytime_result") or {}
        ).get("streetlights", {})

        fault_codes = {

            "COMPLETE LIGHT FAILURE": "FAIL",

            "INSUFFICIENT BRIGHTNESS": "DIM",

            "FLICKERING": "FLICKER",

            "COMMUNICATION FAILURE": "COMM",

            "DAYTIME LIGHT ON": "DAY ON"
        }

        for light_id in LIGHT_IDS:

            if light_id not in centers:
                continue

            x, y = centers[light_id]

            fault_info = streetlights.get(
                light_id,
                {}
            )

            color = self.get_status_color(
                fault_info,
                is_day
            )

            brightness = self.get_brightness(
                light_id,
                light_states
            )

            if is_day:

                state = daytime_states.get(
                    light_id,
                    {}
                )

                observed = state.get(
                    "observed_status",
                    "UNKNOWN"
                )

                confirmed = state.get(
                    "confirmed_status",
                    "UNKNOWN"
                )

                if observed == "UNKNOWN":

                    status = "?"

                elif observed != confirmed:

                    status = observed + "?"

                else:

                    status = observed

                label = (
                    f"{light_id} {status} CMD 0%"
                )

            elif brightness is not None:

                label = (
                    f"{light_id} {brightness:.0f}%"
                )

            else:

                label = f"{light_id} N/A"

            faults = fault_info.get(
                "active_faults",
                []
            )

            codes = [
                fault_codes.get(fault, fault)
                for fault in faults
            ]

            full_label = label

            if codes:

                full_label += (
                    " " + "/".join(codes)
                )

            # Prefer labels immediately above or
            # beside their respective streetlights.

            for text in [full_label, label]:

                (tw, th), baseline = cv2.getTextSize(
                    text,
                    font,
                    font_scale,
                    1
                )

                bw = tw + 8

                bh = th + baseline + 6

                candidates = []

                for extra in [3, 8, 15, 25, 40]:

                    gap = core_radius + extra

                    candidates.extend([

                        # Above the lamp

                        (x - bw // 2, y - gap - bh),

                        # Outside the roadway

                        (
                            x - gap - bw
                            if light_id.startswith("SL")
                            else x + gap,

                            y - bh // 2
                        ),

                        # Below the lamp

                        (x - bw // 2, y + gap),

                        # Alternative positions

                        (x + gap, y - bh - 4),

                        (x - gap - bw, y - bh - 4),

                        (x + gap, y + 4),

                        (x - gap - bw, y + 4)
                    ])

                placed = self.draw_safe_label(
                    result,
                    text,
                    candidates,
                    blocked,
                    color,
                    font_scale,
                    background=False
                )

                if placed:
                    break

        # Protect the full glow regions from
        # the separate bottom information panel.

        self.annotation_regions = (
            full_glow_regions
            + blocked[core_count:]
        )

        return result


    # COMPACT BOTTOM INFORMATION PANEL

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

        blocked = list(
            getattr(
                self,
                "annotation_regions",
                []
            )
        )

        summary = pipeline_result.get(
            "fault_summary",
            {}
        )

        mode = "DAY" if is_day else "NIGHT"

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

        scene = pipeline_result.get(
            "scene_id",
            "N/A"
        )

        healthy = summary.get(
            "healthy_count",
            0
        )

        faulty = summary.get(
            "faulty_count",
            0
        )

        monitoring = summary.get(
            "monitoring_count",
            0
        )

        lines = [

            (
                f"Vehicles: {vehicles} | People: {pedestrians} "
                f"| Traffic: {density} | {mode}",
                COLORS["WHITE"]
            ),

            (
                f"Target: {target_brightness:.0f}% "
                f"| Scene: {scene}",
                COLORS["WARNING"]
            ),

            (
                f"Healthy: {healthy} | Faulty: {faulty} "
                f"| Monitoring: {monitoring}",
                COLORS["CRITICAL"]
                if faulty > 0
                else COLORS["WHITE"]
            ),

            (
                pipeline_result.get(
                    "monitoring_status",
                    "MONITORING"
                ),
                COLORS["WHITE"]
            )
        ]

        font_scale = max(
            0.30,
            min(0.45, width / 2200)
        )

        for text, color in lines:

            candidates = []

            for offset in range(28, 180, 25):

                candidates.extend([

                    (6, height - offset),

                    (width // 3, height - offset),

                    (width // 2, height - offset)
                ])

            self.draw_safe_label(
                result,
                text,
                candidates,
                blocked,
                color,
                font_scale
            )

        return result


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
