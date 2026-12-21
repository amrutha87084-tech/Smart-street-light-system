import cv2
import numpy as np


class SceneChangeDetector:

    def __init__(
        self,
        threshold=0.05,
        cooldown_frames=15
    ):

        self.threshold = threshold
        self.cooldown_frames = cooldown_frames

        self.previous_frame = None
        self.last_change_frame = -cooldown_frames


    def prepare_frame(self, frame):

        height, width = frame.shape[:2]

        # Focus on the upper portion of the scene
        upper_region = frame[:int(height * 0.45), :]

        gray = cv2.cvtColor(
            upper_region,
            cv2.COLOR_BGR2GRAY
        )

        resized = cv2.resize(
            gray,
            (160, 90)
        )

        blurred = cv2.GaussianBlur(
            resized,
            (5, 5),
            0
        )

        return blurred


    def detect(self, frame, frame_number):

        current_frame = self.prepare_frame(frame)

        if self.previous_frame is None:

            self.previous_frame = current_frame

            return {
                "scene_changed": False,
                "difference_score": 0.0
            }

        difference = cv2.absdiff(
            self.previous_frame,
            current_frame
        )

        difference_score = float(
            np.mean(difference) / 255.0
        )

        scene_changed = False

        cooldown_completed = (
            frame_number - self.last_change_frame
            >= self.cooldown_frames
        )

        if (
            difference_score >= self.threshold
            and cooldown_completed
        ):

            scene_changed = True

            self.last_change_frame = frame_number

        self.previous_frame = current_frame

        return {
            "scene_changed": scene_changed,
            "difference_score": difference_score
        }


    def reset(self):

        self.previous_frame = None

        self.last_change_frame = (
            -self.cooldown_frames
        )