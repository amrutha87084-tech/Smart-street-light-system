import math


class CommunicationMonitor:

    def __init__(
        self,
        fps=25,
        heartbeat_interval=0.5,
        timeout=1.5,
        recovery_heartbeats=2
    ):

        self.fps = fps if fps > 0 else 25

        self.light_ids = [
            "SL1", "SL2", "SL3",
            "SR1", "SR2", "SR3"
        ]

        self.heartbeat_interval = heartbeat_interval

        self.timeout = timeout

        self.recovery_heartbeats = recovery_heartbeats

        self.heartbeat_frames = max(
            1,
            round(self.fps * heartbeat_interval)
        )

        self.timeout_frames = max(
            1,
            math.ceil(self.fps * timeout)
        )

        self.reset()


    # Reset communication monitoring

    def reset(self):

        self.states = {

            light_id: {

                "status": "WAITING FOR HEARTBEAT",

                "last_heartbeat": None,

                "recovery_count": 0,

                "recovery_start": None,

                "failure_start": None,

                "received_heartbeats": 0

            }

            for light_id in self.light_ids
        }

        self.events = []

        self.monitoring_start = None

        self.previous_frame = None


    # Check whether a heartbeat is scheduled

    def heartbeat_due(self, frame_number):

        return (
            frame_number % self.heartbeat_frames == 0
        )


    # Create communication event

    def create_event(
        self,
        light_id,
        event_type,
        status,
        frame_number,
        start_frame
    ):

        event = {

            "light_id": light_id,

            "event_type": event_type,

            "status": status,

            "start_frame": start_frame,

            "confirmed_frame": frame_number,

            "time_seconds": round(
                frame_number / self.fps,
                3
            ),

            "source": "SIMULATED IOT HEARTBEAT"
        }

        self.events.append(event)

        return event


    # Process heartbeat signals

    def update(self, frame_number, received_heartbeats):

        if (
            self.previous_frame is not None
            and frame_number != self.previous_frame + 1
        ):

            raise ValueError(
                "Communication monitoring requires "
                "consecutive video frames."
            )

        self.previous_frame = frame_number

        if self.monitoring_start is None:

            self.monitoring_start = frame_number

        received_heartbeats = set(
            received_heartbeats
        )

        unknown_ids = (
            received_heartbeats - set(self.light_ids)
        )

        if unknown_ids:

            raise ValueError(
                f"Unknown streetlight IDs: {unknown_ids}"
            )

        new_events = []

        results = {}


        for light_id in self.light_ids:

            state = self.states[light_id]

            heartbeat_received = (
                light_id in received_heartbeats
            )


            # Process received heartbeat

            if heartbeat_received:

                previous_heartbeat = (
                    state["last_heartbeat"]
                )

                state["last_heartbeat"] = frame_number

                state["received_heartbeats"] += 1


                # Verify communication recovery

                if state["status"] == "COMMUNICATION FAILURE":

                    consecutive = (

                        previous_heartbeat is not None

                        and frame_number - previous_heartbeat
                        == self.heartbeat_frames
                    )

                    if (
                        state["recovery_count"] > 0
                        and consecutive
                    ):

                        state["recovery_count"] += 1

                    else:

                        state["recovery_count"] = 1

                        state["recovery_start"] = frame_number


                    # Confirm recovery

                    if (
                        state["recovery_count"]
                        >= self.recovery_heartbeats
                    ):

                        state["status"] = "CONNECTED"

                        event = self.create_event(

                            light_id=light_id,

                            event_type="RECOVERY",

                            status="CONNECTED",

                            frame_number=frame_number,

                            start_frame=state["recovery_start"]
                        )

                        new_events.append(event)

                        state["recovery_count"] = 0

                        state["recovery_start"] = None

                        state["failure_start"] = None


                else:

                    state["status"] = "CONNECTED"


            # Calculate time since last heartbeat

            reference_frame = (

                state["last_heartbeat"]

                if state["last_heartbeat"] is not None

                else self.monitoring_start
            )

            missing_frames = (
                frame_number - reference_frame
            )


            # Reset incomplete recovery

            if (

                state["status"] == "COMMUNICATION FAILURE"

                and not heartbeat_received

                and missing_frames >= self.heartbeat_frames
            ):

                state["recovery_count"] = 0

                state["recovery_start"] = None


            # Confirm communication failure

            if (

                missing_frames >= self.timeout_frames

                and state["status"] != "COMMUNICATION FAILURE"
            ):

                state["status"] = "COMMUNICATION FAILURE"

                state["failure_start"] = (
                    reference_frame + self.heartbeat_frames
                )

                state["recovery_count"] = 0

                state["recovery_start"] = None

                event = self.create_event(

                    light_id=light_id,

                    event_type="FAULT",

                    status="COMMUNICATION FAILURE",

                    frame_number=frame_number,

                    start_frame=state["failure_start"]
                )

                new_events.append(event)


            # Determine display status

            if (

                state["status"] == "COMMUNICATION FAILURE"

                and state["recovery_count"] > 0
            ):

                display_status = "VERIFYING RECOVERY"

            else:

                display_status = state["status"]


            # Store individual streetlight results

            results[light_id] = {

                "status": state["status"],

                "display_status": display_status,

                "heartbeat_received": heartbeat_received,

                "last_heartbeat_frame":
                    state["last_heartbeat"],

                "seconds_since_heartbeat": round(
                    missing_frames / self.fps,
                    3
                ),

                "received_heartbeats":
                    state["received_heartbeats"],

                "recovery_count":
                    state["recovery_count"],

                "communication_failure": (
                    state["status"]
                    == "COMMUNICATION FAILURE"
                )
            }


        # Return monitoring results

        return {

            "streetlights": results,

            "connected_lights": [

                light_id

                for light_id in self.light_ids

                if results[light_id]["status"]
                == "CONNECTED"
            ],

            "failed_lights": [

                light_id

                for light_id in self.light_ids

                if results[light_id]["communication_failure"]
            ],

            "new_events": new_events,

            "events": self.events.copy()
        }