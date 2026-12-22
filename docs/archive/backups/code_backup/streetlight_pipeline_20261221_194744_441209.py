
from detection.scene_calibration import (
    calibrate_video_scenes,
    get_scene_for_frame
)

from detection.streetlight_monitor import (
    StreetlightMonitor
)

from detection.fault_confirmation import (
    FaultConfirmation
)

from detection.flickering_detection import (
    FlickeringDetector
)

from detection.communication_monitor import (
    CommunicationMonitor
)

from automation.heartbeat_simulation import (
    HeartbeatSimulator
)

from detection.combined_fault_manager import (
    CombinedFaultManager
)


# Extend the existing manager without changing
# its previously tested implementation.

class PipelineFaultManager(CombinedFaultManager):

    def __init__(self, fps=25):

        super().__init__(fps=fps)

        self.visual_override = None

    def classify_visual_status(
        self,
        baseline_ready,
        brightness_status,
        flickering_confirmed
    ):

        if self.visual_override is not None:

            return self.visual_override

        return super().classify_visual_status(
            baseline_ready,
            brightness_status,
            flickering_confirmed
        )


class StreetlightPipeline:

    LIGHT_IDS = [
        "SL1", "SL2", "SL3",
        "SR1", "SR2", "SR3"
    ]

    def __init__(
        self,
        video_path,
        is_day=False,
        communication_failures=None
    ):

        self.video_path = video_path
        self.is_day = is_day

        self.communication_failures = list(
            communication_failures or []
        )

        self.calibration = None
        self.monitor = None

        self.brightness_detector = None
        self.flickering_detector = None

        self.communication_monitor = None
        self.heartbeat_simulator = None
        self.combined_manager = None

        self.current_scene_id = None
        self.current_scene = None

        self.fps = 25.0
        self.total_frames = 0

        self.initialized = False

        self.processed_frames = 0
        self.scene_switches = 0

        self.total_brightness_measurements = 0

        self.latest_result = None


    # AUTOMATIC VIDEO CALIBRATION

    def initialize(self):

        self.initialized = False

        self.monitor = None

        self.current_scene_id = None
        self.current_scene = None

        self.processed_frames = 0
        self.scene_switches = 0

        self.total_brightness_measurements = 0

        self.latest_result = None

        print("\nInitializing streetlight pipeline...")

        self.calibration = calibrate_video_scenes(
            self.video_path
        )

        self.fps = float(
            self.calibration["fps"]
        )

        self.total_frames = int(
            self.calibration["total_frames"]
        )

        if self.fps <= 0:

            self.fps = 25.0

        # Initialize visual fault detectors

        self.brightness_detector = FaultConfirmation(
            fps=self.fps,
            failure_duration=0.5,
            dimming_duration=1.0,
            recovery_duration=0.5
        )

        self.flickering_detector = FlickeringDetector(
            fps=self.fps
        )

        # Initialize independent communication monitoring

        self.communication_monitor = CommunicationMonitor(
            fps=self.fps,
            heartbeat_interval=0.5,
            timeout=1.5,
            recovery_heartbeats=2
        )

        self.heartbeat_simulator = HeartbeatSimulator(
            fps=self.fps,
            heartbeat_interval=0.5
        )

        # Configure simulated communication failures

        for failure in self.communication_failures:

            self.heartbeat_simulator.add_failure(
                light_id=failure["light_id"],
                start_time=failure["start_time"],
                end_time=failure["end_time"]
            )

        # Initialize combined fault management

        self.combined_manager = PipelineFaultManager(
            fps=self.fps
        )

        self.initialized = True

        print(
            "Total scenes:",
            self.calibration["total_scenes"]
        )

        print(
            "Successful calibrations:",
            self.calibration["successful_scenes"]
        )

        print(
            "Failed calibrations:",
            self.calibration["failed_scenes"]
        )

        print("Fault detection modules initialized.")

        return {

            "initialized": self.initialized,

            "fps": self.fps,

            "total_frames": self.total_frames,

            "total_scenes":
                self.calibration["total_scenes"],

            "successful_scenes":
                self.calibration["successful_scenes"],

            "failed_scenes":
                self.calibration["failed_scenes"],

            "calibration": self.calibration
        }


    # CONFIGURE COMMUNICATION FAILURE

    def add_communication_failure(
        self,
        light_id,
        start_time,
        end_time
    ):

        if light_id not in self.LIGHT_IDS:

            raise ValueError(
                f"Invalid streetlight ID: {light_id}"
            )

        if start_time < 0 or end_time <= start_time:

            raise ValueError(
                "Invalid communication failure interval."
            )

        if (
            self.initialized
            and start_time < self.processed_frames / self.fps
        ):

            raise ValueError(
                "Failure must start at an unprocessed time."
            )

        failure = {

            "light_id": light_id,

            "start_time": start_time,

            "end_time": end_time
        }

        self.communication_failures.append(failure)

        if self.heartbeat_simulator is not None:

            self.heartbeat_simulator.add_failure(
                light_id=light_id,
                start_time=start_time,
                end_time=end_time
            )


    # HANDLE CAMERA SCENE CHANGES

    def update_scene(self, frame_number):

        scene = get_scene_for_frame(
            self.calibration,
            frame_number
        )

        if scene is None:

            scene_changed = (
                self.current_scene_id is not None
            )

            self.current_scene = None
            self.current_scene_id = None
            self.monitor = None

            if scene_changed:

                self.brightness_detector.reset()
                self.flickering_detector.reset()

            return {

                "scene_found": False,

                "scene_changed": scene_changed,

                "calibration_success": False,

                "scene": None
            }

        scene_id = scene["scene_id"]

        scene_changed = (
            scene_id != self.current_scene_id
        )

        if scene_changed:

            self.scene_switches += 1

            self.current_scene_id = scene_id
            self.current_scene = scene

            self.monitor = None

            # Reset visual monitoring only.
            # Communication monitoring continues.

            self.brightness_detector.reset()

            self.flickering_detector.reset()

            print(
                f"\nScene {scene_id} activated "
                f"at frame {frame_number}"
            )

            if scene["calibration_success"]:

                self.monitor = StreetlightMonitor(
                    calibration=scene["lights"],
                    fps=self.fps,
                    baseline_duration=0.5
                )

                self.monitor.switch_scene(scene)

        return {

            "scene_found": True,

            "scene_changed": scene_changed,

            "calibration_success":
                scene["calibration_success"],

            "scene": scene
        }


    # SAFE PLACEHOLDERS WHEN VISUAL MONITORING
    # IS DISABLED OR UNAVAILABLE

    def create_unavailable_visual_results(self, status):

        monitoring_result = {

            "scene_id": self.current_scene_id,

            "baseline_ready": False,

            "brightness_readings": {

                light_id: None

                for light_id in self.LIGHT_IDS
            },

            "baseline_brightness": {

                light_id: None

                for light_id in self.LIGHT_IDS
            },

            "brightness_reduction": {

                light_id: None

                for light_id in self.LIGHT_IDS
            },

            "light_status": {

                light_id: status

                for light_id in self.LIGHT_IDS
            }
        }

        brightness_result = {

            "scene_id": self.current_scene_id,

            "confirmed_status": {

                light_id: status

                for light_id in self.LIGHT_IDS
            },

            "display_status": {

                light_id: status

                for light_id in self.LIGHT_IDS
            },

            "new_events": []
        }

        flickering_result = {

            "scene_id": self.current_scene_id,

            "streetlights": {

                light_id: {

                    "status": status,

                    "confirmed": False,

                    "brightness_state": None,

                    "relative_brightness": None,

                    "completed_cycles": 0,

                    "frequency_hz": None
                }

                for light_id in self.LIGHT_IDS
            },

            "flickering_lights": [],

            "new_events": []
        }

        return (
            monitoring_result,
            brightness_result,
            flickering_result
        )


    # PROCESS ORIGINAL VIDEO FRAME

    def process_frame(
        self,
        original_frame,
        frame_number
    ):

        if not self.initialized:

            raise RuntimeError(
                "Initialize the pipeline first."
            )

        if original_frame is None:

            raise ValueError(
                "Original video frame is missing."
            )

        if frame_number != self.processed_frames:

            raise ValueError(
                "Frames must be processed consecutively "
                "using zero-based frame numbering."
            )

        scene_result = self.update_scene(
            frame_number
        )

        result = {

            "frame_number": frame_number,

            "time_seconds": round(
                frame_number / self.fps,
                3
            ),

            "scene_id": self.current_scene_id,

            "scene_changed":
                scene_result["scene_changed"],

            "calibration_success":
                scene_result["calibration_success"],

            "is_day": self.is_day,

            "baseline_ready": False,

            "light_positions": {},

            "brightness_readings": {},

            "monitoring_result": None,

            "monitoring_status": "NOT AVAILABLE",

            "brightness_result": None,

            "flickering_result": None,

            "heartbeat_result": None,

            "communication_result": None,

            "combined_result": None,

            "streetlights": {},

            "fault_summary": {},

            "new_events": [],

            "fault_events": []
        }

        # Preserve calibrated streetlight positions

        if (
            scene_result["calibration_success"]
            and self.current_scene is not None
        ):

            result["light_positions"] = (
                self.current_scene["lights"]
            )


        # COMMUNICATION MONITORING
        # Runs independently on every frame.

        heartbeat = self.heartbeat_simulator.generate(
            frame_number
        )

        communication = self.communication_monitor.update(
            frame_number=frame_number,
            received_heartbeats=heartbeat[
                "received_heartbeats"
            ]
        )

        result["heartbeat_result"] = heartbeat

        result["communication_result"] = communication


        # VISUAL FAULT MONITORING

        visual_override = None

        if self.is_day:

            visual_override = "OFF - DAY MODE"

            if not scene_result["calibration_success"]:

                result["monitoring_status"] = (
                    "MANUAL CALIBRATION REQUIRED"
                )

            else:

                result["monitoring_status"] = (
                    "DAY MODE - VISUAL FAULT MONITORING DISABLED"
                )

            (
                monitoring,
                brightness,
                flickering
            ) = self.create_unavailable_visual_results(
                visual_override
            )

        elif not scene_result["calibration_success"]:

            visual_override = "MONITORING UNAVAILABLE"

            result["monitoring_status"] = (
                "MANUAL CALIBRATION REQUIRED"
            )

            (
                monitoring,
                brightness,
                flickering
            ) = self.create_unavailable_visual_results(
                visual_override
            )

        elif self.monitor is None:

            visual_override = "MONITORING UNAVAILABLE"

            result["monitoring_status"] = (
                "MONITORING UNAVAILABLE"
            )

            (
                monitoring,
                brightness,
                flickering
            ) = self.create_unavailable_visual_results(
                visual_override
            )

        else:

            # Analyse untouched original video pixels

            monitoring = self.monitor.process_frame(
                original_frame
            )

            # Confirm complete failure and dimming

            brightness = self.brightness_detector.update(
                monitoring_result=monitoring,
                frame_number=frame_number
            )

            # Confirm repeated flickering

            flickering = self.flickering_detector.update(
                monitoring_result=monitoring,
                frame_number=frame_number
            )

            result["monitoring_result"] = monitoring

            result["brightness_readings"] = (
                monitoring["brightness_readings"]
            )

            result["baseline_ready"] = (
                monitoring["baseline_ready"]
            )

            self.total_brightness_measurements += len(
                result["brightness_readings"]
            )

            if monitoring["baseline_ready"]:

                result["monitoring_status"] = (
                    "MONITORING ACTIVE"
                )

            else:

                result["monitoring_status"] = (
                    "CALIBRATING BASELINE"
                )


        # COMBINE ALL FOUR FAULT TYPES

        self.combined_manager.visual_override = (
            visual_override
        )

        combined = self.combined_manager.update(

            monitoring_result=monitoring,

            brightness_result=brightness,

            flickering_result=flickering,

            communication_result=communication,

            frame_number=frame_number
        )

        result["brightness_result"] = brightness

        result["flickering_result"] = flickering

        result["combined_result"] = combined

        result["streetlights"] = combined[
            "streetlights"
        ]

        result["fault_summary"] = combined[
            "summary"
        ]

        result["new_events"] = combined[
            "new_events"
        ]

        result["fault_events"] = combined[
            "events"
        ]

        self.processed_frames += 1

        self.latest_result = result

        return result


    # DRAW INDIVIDUAL STREETLIGHT POSITIONS

    def draw_positions(self, frame):

        if self.monitor is None:

            return frame.copy()

        return self.monitor.draw_monitoring_positions(
            frame
        )


    # RETURN UNIFIED FAULT RECORDS

    def get_fault_records(self):

        if self.combined_manager is None:

            return []

        return self.combined_manager.events.copy()


    # PIPELINE SUMMARY

    def get_summary(self):

        heartbeat_statistics = (

            self.heartbeat_simulator.get_statistics()

            if self.heartbeat_simulator is not None

            else {}
        )

        fault_records = self.get_fault_records()

        return {

            "initialized": self.initialized,

            "fps": self.fps,

            "total_frames": self.total_frames,

            "processed_frames": self.processed_frames,

            "scene_switches": self.scene_switches,

            "current_scene_id": self.current_scene_id,

            "is_day": self.is_day,

            "total_scenes": (

                self.calibration["total_scenes"]

                if self.calibration is not None

                else 0
            ),

            "successful_scenes": (

                self.calibration["successful_scenes"]

                if self.calibration is not None

                else 0
            ),

            "failed_scenes": (

                self.calibration["failed_scenes"]

                if self.calibration is not None

                else 0
            ),

            "total_brightness_measurements":
                self.total_brightness_measurements,

            "heartbeat_statistics":
                heartbeat_statistics,

            "total_fault_events":
                len(fault_records),

            "visual_fault_events": sum(

                event["category"] == "VISUAL"

                for event in fault_records
            ),

            "communication_fault_events": sum(

                event["category"] == "COMMUNICATION"

                for event in fault_records
            ),

            "fault_summary": (

                self.latest_result["fault_summary"]

                if self.latest_result is not None

                else {}
            ),

            "fault_records": fault_records
        }
