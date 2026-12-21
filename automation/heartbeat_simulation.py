class HeartbeatSimulator:

    def __init__(
        self,
        fps=25,
        heartbeat_interval=0.5
    ):

        self.fps = fps if fps > 0 else 25

        self.light_ids = [
            "SL1", "SL2", "SL3",
            "SR1", "SR2", "SR3"
        ]

        self.heartbeat_frames = max(
            1,
            round(self.fps * heartbeat_interval)
        )

        self.failure_intervals = []

        self.reset_statistics()


    # Reset heartbeat statistics

    def reset_statistics(self):

        self.sent_heartbeats = {
            light_id: 0
            for light_id in self.light_ids
        }

        self.missed_heartbeats = {
            light_id: 0
            for light_id in self.light_ids
        }


    # Configure communication interruption

    def add_failure(
        self,
        light_id,
        start_time,
        end_time
    ):

        if light_id not in self.light_ids:

            raise ValueError(
                f"Invalid streetlight ID: {light_id}"
            )

        if start_time < 0 or end_time <= start_time:

            raise ValueError(
                "Invalid failure time interval."
            )

        self.failure_intervals.append({

            "light_id": light_id,

            "start_time": start_time,

            "end_time": end_time
        })


    # Remove configured failures

    def clear_failures(self):

        self.failure_intervals.clear()


    # Check whether communication is interrupted

    def is_interrupted(
        self,
        light_id,
        time_seconds
    ):

        for failure in self.failure_intervals:

            if (

                failure["light_id"] == light_id

                and failure["start_time"]
                <= time_seconds

                < failure["end_time"]
            ):

                return True

        return False


    # Generate heartbeat signals

    def generate(self, frame_number):

        time_seconds = frame_number / self.fps

        heartbeat_due = (
            frame_number % self.heartbeat_frames == 0
        )

        received_heartbeats = []

        missing_heartbeats = []


        if heartbeat_due:

            for light_id in self.light_ids:

                interrupted = self.is_interrupted(
                    light_id,
                    time_seconds
                )

                if interrupted:

                    missing_heartbeats.append(
                        light_id
                    )

                    self.missed_heartbeats[
                        light_id
                    ] += 1

                else:

                    received_heartbeats.append(
                        light_id
                    )

                    self.sent_heartbeats[
                        light_id
                    ] += 1


        return {

            "frame_number": frame_number,

            "time_seconds": round(
                time_seconds,
                3
            ),

            "heartbeat_due": heartbeat_due,

            "received_heartbeats":
                received_heartbeats,

            "missing_heartbeats":
                missing_heartbeats
        }


    # Return heartbeat statistics

    def get_statistics(self):

        return {

            "sent_heartbeats":
                self.sent_heartbeats.copy(),

            "missed_heartbeats":
                self.missed_heartbeats.copy(),

            "total_sent":
                sum(self.sent_heartbeats.values()),

            "total_missed":
                sum(self.missed_heartbeats.values())
        }