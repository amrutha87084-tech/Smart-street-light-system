class CombinedFaultManager:

    def __init__(self, fps=25):

        self.fps = fps if fps > 0 else 25

        self.light_ids = [
            "SL1", "SL2", "SL3",
            "SR1", "SR2", "SR3"
        ]

        self.visual_fault_types = [
            "COMPLETE LIGHT FAILURE",
            "INSUFFICIENT BRIGHTNESS",
            "FLICKERING"
        ]

        self.reset()


    # Reset combined monitoring

    def reset(self):

        self.current_scene_id = None

        self.previous_visual_status = {
            light_id: "CALIBRATING"
            for light_id in self.light_ids
        }

        self.previous_communication_status = {
            light_id: "WAITING FOR HEARTBEAT"
            for light_id in self.light_ids
        }

        self.events = []

        self.active_visual_faults = {}

        self.active_communication_faults = {}


    # Determine final visual status

    def classify_visual_status(
        self,
        baseline_ready,
        brightness_status,
        flickering_confirmed
    ):

        if not baseline_ready:

            return "CALIBRATING"

        # Priority 1: Complete light failure

        if brightness_status == "COMPLETE LIGHT FAILURE":

            return "COMPLETE LIGHT FAILURE"

        # Priority 2: Flickering

        if flickering_confirmed:

            return "FLICKERING"

        # Priority 3: Insufficient brightness

        if brightness_status == "INSUFFICIENT BRIGHTNESS":

            return "INSUFFICIENT BRIGHTNESS"

        # Healthy streetlight

        if brightness_status == "NORMAL":

            return "NORMAL"

        return "MONITORING"


    # Determine severity level

    def classify_severity(
        self,
        visual_status,
        communication_status
    ):

        if (

            visual_status == "COMPLETE LIGHT FAILURE"

            or communication_status
            == "COMMUNICATION FAILURE"
        ):

            return "CRITICAL"

        if visual_status in [

            "FLICKERING",

            "INSUFFICIENT BRIGHTNESS",

            "DAYTIME LIGHT ON"
        ]:

            return "WARNING"

        if (

            visual_status == "NORMAL"

            and communication_status == "CONNECTED"
        ):

            return "HEALTHY"

        return "MONITORING"


    # Create unified event record

    def create_event(
        self,
        light_id,
        category,
        event_type,
        status,
        previous_status,
        frame_number,
        source,
        details=None
    ):

        event = {

            "event_id": len(self.events) + 1,

            "scene_id": self.current_scene_id,

            "light_id": light_id,

            "category": category,

            "event_type": event_type,

            "status": status,

            "previous_status": previous_status,

            "frame_number": frame_number,

            "time_seconds": round(
                frame_number / self.fps,
                3
            ),

            "source": source,

            "details": details or {}
        }

        self.events.append(event)

        return event


    # Handle camera scene changes

    def switch_scene(self, scene_id, frame_number):

        new_events = []

        if scene_id != self.current_scene_id:

            # Close previous scene's visual records
            # without incorrectly reporting recovery

            for light_id, fault in (
                self.active_visual_faults.items()
            ):

                event = self.create_event(

                    light_id=light_id,

                    category="VISUAL",

                    event_type="SCENE_ENDED",

                    status="MONITORING ENDED",

                    previous_status=fault["status"],

                    frame_number=frame_number,

                    source="CCTV VIDEO ANALYSIS"
                )

                new_events.append(event)


            self.current_scene_id = scene_id

            self.previous_visual_status = {

                light_id: "CALIBRATING"

                for light_id in self.light_ids
            }

            self.active_visual_faults.clear()

            # Communication state remains independent
            # of CCTV camera scene changes

        return new_events


    # Update visual fault records

    def update_visual_fault(
        self,
        light_id,
        visual_status,
        frame_number,
        details
    ):

        new_events = []

        previous_status = (
            self.previous_visual_status[light_id]
        )

        previous_fault = (
            previous_status in self.visual_fault_types
        )

        current_fault = (
            visual_status in self.visual_fault_types
        )


        # Ignore unchanged status

        if visual_status == previous_status:

            return new_events


        # New visual fault

        if current_fault and not previous_fault:

            event = self.create_event(

                light_id=light_id,

                category="VISUAL",

                event_type="FAULT",

                status=visual_status,

                previous_status=previous_status,

                frame_number=frame_number,

                source=details.get(
                    "monitoring_source",
                    "CCTV VIDEO ANALYSIS"
                ),

                details=details
            )

            new_events.append(event)

            self.active_visual_faults[light_id] = event


        # Transition between visual fault types

        elif current_fault and previous_fault:

            event = self.create_event(

                light_id=light_id,

                category="VISUAL",

                event_type="FAULT_TRANSITION",

                status=visual_status,

                previous_status=previous_status,

                frame_number=frame_number,

                source=details.get(
                    "monitoring_source",
                    "CCTV VIDEO ANALYSIS"
                ),

                details=details
            )

            new_events.append(event)

            self.active_visual_faults[light_id] = event


        # Confirmed visual recovery

        elif previous_fault and (
            visual_status == "NORMAL"
            or (
                previous_status == "DAYTIME LIGHT ON"
                and visual_status == "OFF - DAY MODE"
            )
        ):

            event = self.create_event(

                light_id=light_id,

                category="VISUAL",

                event_type="RECOVERY",

                status=visual_status,

                previous_status=previous_status,

                frame_number=frame_number,

                source=details.get(
                    "monitoring_source",
                    "CCTV VIDEO ANALYSIS"
                ),

                details=details
            )

            new_events.append(event)

            self.active_visual_faults.pop(
                light_id,
                None
            )


        # Monitoring becomes uncertain

        elif previous_fault:

            event = self.create_event(

                light_id=light_id,

                category="VISUAL",

                event_type="MONITORING_INTERRUPTED",

                status=visual_status,

                previous_status=previous_status,

                frame_number=frame_number,

                source=details.get(
                    "monitoring_source",
                    "CCTV VIDEO ANALYSIS"
                ),

                details=details
            )

            new_events.append(event)

            self.active_visual_faults.pop(
                light_id,
                None
            )


        self.previous_visual_status[light_id] = (
            visual_status
        )

        return new_events


    # Update communication fault records

    def update_communication_fault(
        self,
        light_id,
        communication_status,
        frame_number,
        details
    ):

        new_events = []

        previous_status = (
            self.previous_communication_status[
                light_id
            ]
        )


        if communication_status == previous_status:

            return new_events


        # Confirm communication failure

        if communication_status == "COMMUNICATION FAILURE":

            event = self.create_event(

                light_id=light_id,

                category="COMMUNICATION",

                event_type="FAULT",

                status=communication_status,

                previous_status=previous_status,

                frame_number=frame_number,

                source="SIMULATED IOT HEARTBEAT",

                details=details
            )

            new_events.append(event)

            self.active_communication_faults[
                light_id
            ] = event


        # Confirm communication recovery

        elif (

            previous_status == "COMMUNICATION FAILURE"

            and communication_status == "CONNECTED"
        ):

            event = self.create_event(

                light_id=light_id,

                category="COMMUNICATION",

                event_type="RECOVERY",

                status="CONNECTED",

                previous_status=previous_status,

                frame_number=frame_number,

                source="SIMULATED IOT HEARTBEAT",

                details=details
            )

            new_events.append(event)

            self.active_communication_faults.pop(
                light_id,
                None
            )


        self.previous_communication_status[
            light_id
        ] = communication_status

        return new_events


    # Combine all fault detection results

    def update(
        self,
        monitoring_result,
        brightness_result,
        flickering_result,
        communication_result,
        frame_number,
        daytime_result=None
    ):

        if daytime_result is not None:

            if "DAYTIME LIGHT ON" not in self.visual_fault_types:

                self.visual_fault_types.append(
                    "DAYTIME LIGHT ON"
                )

        scene_id = monitoring_result["scene_id"]

        new_events = self.switch_scene(
            scene_id,
            frame_number
        )

        streetlights = {}


        for light_id in self.light_ids:

            brightness_status = brightness_result[
                "confirmed_status"
            ][light_id]

            flickering_state = flickering_result[
                "streetlights"
            ][light_id]

            communication_state = communication_result[
                "streetlights"
            ][light_id]


            # Determine combined visual classification

            visual_status = self.classify_visual_status(

                baseline_ready=monitoring_result[
                    "baseline_ready"
                ],

                brightness_status=brightness_status,

                flickering_confirmed=flickering_state[
                    "confirmed"
                ]
            )


            daytime_state = None

            if daytime_result is not None:

                daytime_state = daytime_result[
                    "streetlights"
                ][light_id]

                if daytime_state["daytime_fault"]:

                    visual_status = "DAYTIME LIGHT ON"

                elif (
                    daytime_state["confirmed_status"] == "OFF"
                    and daytime_state["observed_status"] == "OFF"
                ):

                    visual_status = "OFF - DAY MODE"

                else:

                    visual_status = daytime_state[
                        "display_status"
                    ]


            # Preserve independent communication status

            communication_status = (
                communication_state["status"]
            )


            severity = self.classify_severity(

                visual_status,

                communication_status
            )


            if (
                daytime_state is not None
                and visual_status == "OFF - DAY MODE"
                and communication_status == "CONNECTED"
            ):

                severity = "HEALTHY"


            # Collect visual measurements

            visual_details = {

                "measured_brightness":
                    monitoring_result[
                        "brightness_readings"
                    ][light_id],

                "baseline_brightness":
                    monitoring_result[
                        "baseline_brightness"
                    ][light_id],

                "brightness_reduction":
                    monitoring_result[
                        "brightness_reduction"
                    ][light_id],

                "flickering_frequency_hz":
                    flickering_state["frequency_hz"]
            }


            if daytime_state is not None:

                measurements = (
                    daytime_state.get("measurements") or {}
                )

                visual_details.update({

                    "measured_brightness":
                        measurements.get("mean_brightness"),

                    "observed_status":
                        daytime_state["observed_status"],

                    "confirmed_status":
                        daytime_state["confirmed_status"],

                    "display_status":
                        daytime_state["display_status"],

                    "daytime_fault":
                        daytime_state["daytime_fault"],

                    "target_brightness": 0.0,

                    "simulated_brightness": 0.0,

                    "daytime_measurements":
                        measurements,

                    "monitoring_source":
                        "DAYTIME VIDEO ANALYSIS"
                })


            # Collect communication measurements

            communication_details = {

                "last_heartbeat_frame":
                    communication_state[
                        "last_heartbeat_frame"
                    ],

                "seconds_since_heartbeat":
                    communication_state[
                        "seconds_since_heartbeat"
                    ],

                "received_heartbeats":
                    communication_state[
                        "received_heartbeats"
                    ]
            }


            # Update visual event history

            new_events.extend(

                self.update_visual_fault(

                    light_id,

                    visual_status,

                    frame_number,

                    visual_details
                )
            )


            # Update communication event history

            new_events.extend(

                self.update_communication_fault(

                    light_id,

                    communication_status,

                    frame_number,

                    communication_details
                )
            )


            # Determine active faults

            active_faults = []

            if visual_status in self.visual_fault_types:

                active_faults.append(
                    visual_status
                )

            if communication_status == "COMMUNICATION FAILURE":

                active_faults.append(
                    communication_status
                )


            # Prepare unified streetlight result

            streetlights[light_id] = {

                "light_id": light_id,

                "scene_id": scene_id,

                "visual_status": visual_status,

                "communication_status":
                    communication_status,

                "communication_display_status":
                    communication_state[
                        "display_status"
                    ],

                "severity": severity,

                "active_faults": active_faults,

                "fault_count": len(active_faults),

                "has_fault": bool(active_faults),

                "visual_details": visual_details,

                "communication_details":
                    communication_details
            }


        # Calculate dashboard summary

        faulty_lights = [

            light_id

            for light_id in self.light_ids

            if streetlights[light_id]["has_fault"]
        ]


        healthy_lights = [

            light_id

            for light_id in self.light_ids

            if streetlights[light_id]["severity"]
            == "HEALTHY"
        ]


        monitoring_lights = [

            light_id

            for light_id in self.light_ids

            if streetlights[light_id]["severity"]
            == "MONITORING"
        ]


        critical_lights = [

            light_id

            for light_id in self.light_ids

            if streetlights[light_id]["severity"]
            == "CRITICAL"
        ]


        warning_lights = [

            light_id

            for light_id in self.light_ids

            if streetlights[light_id]["severity"]
            == "WARNING"
        ]


        fault_counts = {

            fault_type: sum(

                fault_type in light["active_faults"]

                for light in streetlights.values()
            )

            for fault_type in (
                self.visual_fault_types
                + ["COMMUNICATION FAILURE"]
            )
        }


        return {

            "scene_id": scene_id,

            "frame_number": frame_number,

            "time_seconds": round(
                frame_number / self.fps,
                3
            ),

            "streetlights": streetlights,

            "summary": {

                "total_streetlights":
                    len(self.light_ids),

                "healthy_count":
                    len(healthy_lights),

                "faulty_count":
                    len(faulty_lights),

                "monitoring_count":
                    len(monitoring_lights),

                "critical_count":
                    len(critical_lights),

                "warning_count":
                    len(warning_lights),

                "total_active_faults":
                    sum(fault_counts.values()),

                "fault_counts": fault_counts
            },

            "healthy_lights": healthy_lights,

            "faulty_lights": faulty_lights,

            "monitoring_lights": monitoring_lights,

            "critical_lights": critical_lights,

            "warning_lights": warning_lights,

            "new_events": new_events,

            "events": self.events.copy(),

            "active_visual_faults":
                self.active_visual_faults.copy(),

            "active_communication_faults":
                self.active_communication_faults.copy()
        }