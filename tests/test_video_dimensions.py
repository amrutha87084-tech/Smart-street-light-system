import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import cv2
import imageio_ffmpeg

from detection.video_processor import process_video


def make_video(width, height):
    path = Path(f"source-{width}x{height}.mp4")
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-f", "lavfi",
        "-i", "color=black:s=642x360:r=30000/1001", "-vf",
        f"format=yuv444p,crop={width}:{height}", "-frames:v", "5", "-c:v",
        "libx264", "-pix_fmt", "yuv444p", str(path),
    ], check=True, capture_output=True)
    return path


def read_video(path):
    capture = cv2.VideoCapture(str(path))
    try:
        fps = capture.get(cv2.CAP_PROP_FPS)
        sizes = []
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            sizes.append(frame.shape[1::-1])
        return fps, sizes
    finally:
        capture.release()


class VideoDimensionsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        original = Path.cwd()
        os.chdir(temp.name)
        self.addCleanup(os.chdir, original)

    def test_rejects_odd_dimensions_before_writing(self):
        output_dir = Path("output")
        output_dir.mkdir()
        existing = {
            output_dir / name: b"previous output"
            for name in ("processed_traffic.mp4", "traffic_results.csv", "streetlight_results.csv")
        }
        for path, contents in existing.items():
            path.write_bytes(contents)

        for width, height in ((641, 360), (642, 359), (641, 359)):
            with self.subTest(width=width, height=height):
                source = make_video(width, height)
                _, sizes = read_video(source)
                self.assertEqual(sizes, [(width, height)] * 5)
                with self.assertRaisesRegex(ValueError, f"{width}×{height}.*even"):
                    process_video(source, integrated_mode=True)
                self.assertEqual({path: path.read_bytes() for path in existing}, existing)

    def test_preserves_even_dimensions_at_fractional_fps(self):
        source = make_video(642, 360)
        details = process_video(source, return_details=True)
        source_fps, source_sizes = read_video(source)
        exported_fps, exported_sizes = read_video(details["output_path"])
        self.assertEqual(source_sizes, [(642, 360)] * 5)
        self.assertEqual(exported_sizes, source_sizes)
        self.assertAlmostEqual(exported_fps, source_fps, places=3)


if __name__ == "__main__":
    unittest.main()
