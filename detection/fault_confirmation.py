import math


class FaultConfirmation:

    def __init__(
        self,
        fps=25,
        failure_duration=0.5,
        dimming_duration=1.0,
        recovery_duration=0.5
    ):

        self.fps = fps if fps > 0 else 25

        self.light_ids = [
            "SL1", "SL2", "SL3",
            "SR1", "SR2", "SR3"
        ]

        self.required_frames = {

            "COMPLETE LIGHT FAILURE": max(
                1,
                math.ceil(
                    self.fps * failure_duration
                )
            ),

            "INSUFFICIENT BRIGHTNESS": max(
                1,
                math.ceil(
                    self.fps * dimming_duration
                )
            ),

            "NORMAL": max(
                1,
                math.ceil(
                    self.fps * recovery_duration
                )
            )
        }

        self.current_scene_id = None

        self.reset()


    def reset(self):

        self.confirmed_status = {
            light_id: "MONITORING"
            for light_id in self.light_ids
        }

        self.pending_status = {
            light_id: None
            for light_id in self.light_ids
        }

        self.pending_count = {
            light_id: 0
            for light_id in self.light_ids
        }

        self.pending_start_frame = {
            light_id: None
            for light_id in self.light_ids
        }

        self.fault_events = []


    def convert_status(self, raw_status):

        status_mapping = {

            "POSSIBLE LIGHT FAILURE":
                "COMPLETE LIGHT FAILURE",

            "POSSIBLE DIMMING":
                "INSUFFICIENT BRIGHTNESS",

            "NORMAL":
                "NORMAL"
        }

        return status_mapping.get(raw_status)


    def update(
        self,
        monitoring_result,
        frame_number
    ):

        scene_id = monitoring_result["scene_id"]

        if scene_id != self.current_scene_id:

            self.reset()

            self.current_scene_id = scene_id

        new_events = []

        display_status = {}

        for light_id in self.light_ids:

            raw_status = monitoring_result[
                "light_status"
            ][light_id]

            target_status = self.convert_status(
                raw_status
            )

            if target_status is None:

                self.pending_status[light_id] = None

                self.pending_count[light_id] = 0

                self.pending_start_frame[light_id] = None

                display_status[light_id] = raw_status

                continue

            if (
                self.pending_status[light_id]
                == target_status
            ):

                self.pending_count[light_id] += 1

            else:

                self.pending_status[light_id] = (
                    target_status
                )

                self.pending_count[light_id] = 1

                self.pending_start_frame[light_id] = (
                    frame_number
                )

            required = self.required_frames[
                target_status
            ]

            if (
                self.pending_count[light_id] >= required
                and self.confirmed_status[light_id]
                != target_status
            ):

                previous_status = (
                    self.confirmed_status[light_id]
                )

                self.confirmed_status[light_id] = (
                    target_status
                )

                is_fault = target_status in [
                    "COMPLETE LIGHT FAILURE",
                    "INSUFFICIENT BRIGHTNESS"
                ]

                is_recovery = (
                    target_status == "NORMAL"
                    and previous_status in [
                        "COMPLETE LIGHT FAILURE",
                        "INSUFFICIENT BRIGHTNESS"
                    ]
                )

                if is_fault or is_recovery:

                    event = {

                        "scene_id": scene_id,

                        "light_id": light_id,

                        "event_type":
                            "FAULT"
                            if is_fault
                            else "RECOVERY",

                        "status": target_status,

                        "previous_status":
                            previous_status,

                        "start_frame":
                            self.pending_start_frame[
                                light_id
                            ],

                        "confirmed_frame":
                            frame_number,

                        "time_seconds": round(
                            frame_number / self.fps,
                            3
                        ),

                        "brightness":
                            monitoring_result[
                                "brightness_readings"
                            ][light_id],

                        "baseline":
                            monitoring_result[
                                "baseline_brightness"
                            ][light_id],

                        "reduction":
                            monitoring_result[
                                "brightness_reduction"
                            ][light_id]
                    }

                    self.fault_events.append(event)

                    new_events.append(event)

            if (
                self.confirmed_status[light_id]
                == target_status
            ):

                display_status[light_id] = (
                    target_status
                )

            else:

                display_status[light_id] = (
                    f"VERIFYING {target_status}"
                )

        return {

            "scene_id": scene_id,

            "confirmed_status":
                self.confirmed_status.copy(),

            "display_status":
                display_status,

            "pending_count":
                self.pending_count.copy(),

            "new_events":
                new_events,

            "fault_events":
                self.fault_events.copy()
        }