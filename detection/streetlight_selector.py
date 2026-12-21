
import cv2

LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]


def select_streetlights(video_path):
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError("Unable to open video.")

    ret, frame = cap.read()
    cap.release()

    if not ret:
        raise ValueError("Unable to read video frame.")

    selected_points = []
    display_frame = frame.copy()

    def mouse_callback(event, x, y, flags, param):
        nonlocal display_frame

        if event == cv2.EVENT_LBUTTONDOWN:
            if len(selected_points) >= 6:
                return

            selected_points.append((x, y))

            light_id = LIGHT_IDS[len(selected_points) - 1]

            cv2.circle(
                display_frame,
                (x, y),
                10,
                (0, 255, 0),
                3
            )

            cv2.putText(
                display_frame,
                light_id,
                (x + 12, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            print(f"{light_id} selected at X={x}, Y={y}")

    window_name = "Select 6 Streetlights"

    cv2.namedWindow(window_name)
    cv2.setMouseCallback(window_name, mouse_callback)

    print("\nClick six streetlights in this order:")
    print("SL1, SL2, SL3, SR1, SR2, SR3")
    print("Press ENTER after selecting all six.")
    print("Press ESC to cancel.")

    while True:
        cv2.imshow(window_name, display_frame)

        key = cv2.waitKey(20) & 0xFF

        if key == 27:
            selected_points.clear()
            break

        if key == 13 and len(selected_points) == 6:
            break

    cv2.destroyAllWindows()

    if len(selected_points) != 6:
        print("Selection cancelled or incomplete.")
        return None

    height, width = frame.shape[:2]

    selected_lights = {}

    for light_id, (x, y) in zip(LIGHT_IDS, selected_points):
        selected_lights[light_id] = {
            "x": x / width,
            "y": y / height
        }

    print("\nAll six streetlights selected successfully.")

    return selected_lights
