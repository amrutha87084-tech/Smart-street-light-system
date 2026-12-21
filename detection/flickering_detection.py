import math

from collections import deque
from statistics import median


class FlickeringDetector:

    def __init__(
        self,
        fps=25,
        low_threshold=0.60,
        high_threshold=0.80,
        observation_window=3.0,
        minimum_cycles=3,
        minimum_state_duration=0.08,
        maximum_low_duration=0.5,
        recovery_duration=1.0
    ):

        self.fps = fps if fps > 0 else 25

        self.light_ids = [
            "SL1", "SL2", "SL3",
            "SR1", "SR2", "SR3"
        ]

        self.low_threshold = low_threshold
        self.high_threshold = high_threshold
        self.minimum_cycles = minimum_cycles

        self.window_frames = max(
            1,
            math.ceil(self.fps * observation_window)
        )

        self.minimum_state_frames = max(
            1,
            math.ceil(self.fps * minimum_state_duration)
        )

        self.maximum_low_frames = max(
            1,
            math.ceil(self.fps * maximum_low_duration)
        )

        self.recovery_frames = max(
            1,
            math.ceil(self.fps * recovery_duration)
        )

        self.sustained_non_high_frames = max(
            self.maximum_low_frames,
            math.ceil(self.fps * 1.0)
        )

        self.current_scene_id = None

        self.reset()


    # Reset monitoring for a new scene

    def reset(self):

        self.states = {}
        self.events = []

        for light_id in self.light_ids:

            self.states[light_id] = {

                "stable_state": None,

                "pending_state": None,

                "pending_count": 0,

                "pending_start": None,

                "low_start": None,

                "completed_cycles": deque(),

                "confirmed": False,

                "high_count": 0,

                "non_high_count": 0,

                "frequency": 0.0
            }


    # Classify brightness using hysteresis

    def classify_state(self, ratio):

        if ratio <= self.low_threshold:

            return "LOW"

        if ratio >= self.high_threshold:

            return "HIGH"

        return "INTERMEDIATE"


    # Estimate flickering frequency

    def estimate_frequency(self, cycles):

        if len(cycles) < 2:

            return 0.0

        periods = []

        cycle_list = list(cycles)

        for index in range(1, len(cycle_list)):

            difference = (

                cycle_list[index]["low_start"]

                -

                cycle_list[index - 1]["low_start"]

            ) / self.fps

            if difference > 0:

                periods.append(difference)

        if not periods:

            return 0.0

        return round(
            1.0 / median(periods),
            3
        )


    # Create fault, recovery or flickering-ended event

    def create_event(
        self,
        light_id,
        event_type,
        frame_number,
        brightness,
        baseline,
        frequency,
        start_frame
    ):

        if event_type == "FAULT":

            status = "FLICKERING"

        elif event_type == "FLICKERING_ENDED":

            status = "FLICKERING ENDED"

        else:

            status = "NORMAL"

        event = {

            "scene_id": self.current_scene_id,

            "light_id": light_id,

            "event_type": event_type,

            "status": status,

            "start_frame": start_frame,

            "confirmed_frame": frame_number,

            "time_seconds": round(
                frame_number / self.fps,
                3
            ),

            "brightness": brightness,

            "baseline": baseline,

            "frequency_hz": frequency
        }

        self.events.append(event)

        return event


    # Analyse one streetlight

    def update_light(
        self,
        light_id,
        brightness,
        baseline,
        frame_number
    ):

        state = self.states[light_id]

        new_events = []

        ratio = brightness / baseline

        raw_state = self.classify_state(ratio)


        # Remove expired cycles

        cycles = state["completed_cycles"]

        while (
            cycles
            and frame_number - cycles[0]["low_start"]
            >= self.window_frames
        ):

            cycles.popleft()


        # Track consecutive brightness states

        if raw_state == "HIGH":

            state["high_count"] += 1

            state["non_high_count"] = 0

        else:

            state["high_count"] = 0

            state["non_high_count"] += 1


        # Require minimum state duration

        if raw_state == "INTERMEDIATE":

            state["pending_state"] = None

            state["pending_count"] = 0

            state["pending_start"] = None

        elif raw_state == state["stable_state"]:

            state["pending_state"] = None

            state["pending_count"] = 0

            state["pending_start"] = None

        else:

            if raw_state == state["pending_state"]:

                state["pending_count"] += 1

            else:

                state["pending_state"] = raw_state

                state["pending_count"] = 1

                state["pending_start"] = frame_number


            # Confirm meaningful state transition

            if (
                state["pending_count"]
                >= self.minimum_state_frames
            ):

                previous_state = state["stable_state"]

                transition_frame = state["pending_start"]

                state["stable_state"] = raw_state

                state["pending_state"] = None

                state["pending_count"] = 0

                state["pending_start"] = None


                # HIGH to LOW transition

                if (
                    previous_state == "HIGH"
                    and raw_state == "LOW"
                ):

                    state["low_start"] = transition_frame


                # LOW to HIGH transition

                elif (
                    previous_state == "LOW"
                    and raw_state == "HIGH"
                ):

                    low_start = state["low_start"]

                    if low_start is not None:

                        low_duration = (
                            transition_frame - low_start
                        )


                        # Accept short low intervals only

                        if (
                            self.minimum_state_frames
                            <= low_duration
                            < self.maximum_low_frames
                        ):

                            cycles.append({

                                "low_start": low_start,

                                "high_start": transition_frame,

                                "low_duration": low_duration
                            })

                        else:

                            cycles.clear()

                    state["low_start"] = None


        # Sustained low brightness is not flickering

        sustained_low = (

            state["low_start"] is not None

            and raw_state != "HIGH"

            and frame_number - state["low_start"] + 1
            >= self.maximum_low_frames
        )

        if sustained_low:

            cycles.clear()

            state["low_start"] = None


        # Clear stale flickering during sustained darkness
        # or sustained reduced brightness.
        # This is not a normal streetlight recovery.

        if (
            state["non_high_count"]
            >= self.sustained_non_high_frames
        ):

            if state["confirmed"]:

                event = self.create_event(

                    light_id=light_id,

                    event_type="FLICKERING_ENDED",

                    frame_number=frame_number,

                    brightness=brightness,

                    baseline=baseline,

                    frequency=state["frequency"],

                    start_frame=(

                        frame_number

                        - state["non_high_count"]

                        + 1
                    )
                )

                new_events.append(event)


            state["confirmed"] = False

            cycles.clear()

            state["frequency"] = 0.0

            state["low_start"] = None


        # Estimate flickering frequency

        if len(cycles) >= 2:

            state["frequency"] = (
                self.estimate_frequency(cycles)
            )


        # Confirm repeated flickering

        if (
            not state["confirmed"]
            and len(cycles) >= self.minimum_cycles
        ):

            state["confirmed"] = True

            event = self.create_event(

                light_id=light_id,

                event_type="FAULT",

                frame_number=frame_number,

                brightness=brightness,

                baseline=baseline,

                frequency=state["frequency"],

                start_frame=cycles[0]["low_start"]
            )

            new_events.append(event)


        # Confirm normal recovery

        if (
            state["confirmed"]

            and state["high_count"]
            >= self.recovery_frames
        ):

            event = self.create_event(

                light_id=light_id,

                event_type="RECOVERY",

                frame_number=frame_number,

                brightness=brightness,

                baseline=baseline,

                frequency=state["frequency"],

                start_frame=(

                    frame_number

                    - state["high_count"]

                    + 1
                )
            )

            new_events.append(event)

            state["confirmed"] = False

            cycles.clear()

            state["frequency"] = 0.0

            state["low_start"] = None


        # Clear old flickering candidates

        if (
            not state["confirmed"]

            and state["high_count"]
            >= self.recovery_frames
        ):

            cycles.clear()

            state["frequency"] = 0.0


        # Determine current flickering status

        if state["confirmed"]:

            status = "FLICKERING"

        elif len(cycles) > 0:

            status = "VERIFYING FLICKERING"

        else:

            status = "NO FLICKERING"


        return {

            "status": status,

            "confirmed": state["confirmed"],

            "brightness_state": raw_state,

            "relative_brightness": round(
                ratio * 100,
                2
            ),

            "completed_cycles": len(cycles),

            "frequency_hz": state["frequency"],

            "new_events": new_events
        }


    # Analyse all six streetlights

    def update(
        self,
        monitoring_result,
        frame_number
    ):

        scene_id = monitoring_result["scene_id"]


        # Reset when camera scene changes

        if scene_id != self.current_scene_id:

            self.reset()

            self.current_scene_id = scene_id


        results = {}

        new_events = []


        for light_id in self.light_ids:

            baseline = monitoring_result[
                "baseline_brightness"
            ].get(light_id)

            brightness = monitoring_result[
                "brightness_readings"
            ][light_id]


            # Wait until baseline is established

            if (

                not monitoring_result["baseline_ready"]

                or baseline is None

                or baseline <= 0
            ):

                results[light_id] = {

                    "status": "CALIBRATING BASELINE",

                    "confirmed": False,

                    "brightness_state": None,

                    "relative_brightness": None,

                    "completed_cycles": 0,

                    "frequency_hz": 0.0
                }

                continue


            result = self.update_light(

                light_id=light_id,

                brightness=brightness,

                baseline=baseline,

                frame_number=frame_number
            )

            new_events.extend(
                result.pop("new_events")
            )

            results[light_id] = result


        return {

            "scene_id": scene_id,

            "streetlights": results,

            "flickering_lights": [

                light_id

                for light_id in self.light_ids

                if results[light_id]["confirmed"]
            ],

            "new_events": new_events,

            "events": self.events.copy()
        }