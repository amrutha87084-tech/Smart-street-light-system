
def calculate_brightness(
    is_day,
    vehicle_count,
    pedestrian_count,
    traffic_density
):
    """
    Calculate the target brightness based on traffic conditions.
    """

    if is_day:
        return 0

    total_objects = vehicle_count + pedestrian_count

    if total_objects == 0:
        return 5

    density = str(traffic_density).strip().lower()

    if density == "high":
        return 100

    elif density == "medium":
        return 70

    return 40


def smooth_brightness(
    current,
    target,
    delta_time=1 / 25,
    rise_rate=90,
    fall_rate=120
):
    """
    Smoothly adjust brightness using elapsed time.

    rise_rate and fall_rate are percentage points per second.
    """

    if current < target:
        current = min(
            current + rise_rate * delta_time,
            target
        )

    elif current > target:
        current = max(
            current - fall_rate * delta_time,
            target
        )

    return round(current, 2)


def update_brightness(
    current,
    is_day,
    vehicle_count,
    pedestrian_count,
    traffic_density,
    delta_time=1 / 25
):
    """
    Calculate and smoothly update brightness.
    """

    target = calculate_brightness(
        is_day,
        vehicle_count,
        pedestrian_count,
        traffic_density
    )

    brightness = smooth_brightness(
        current,
        target,
        delta_time
    )

    return {
        "status": "ON" if brightness > 0 else "OFF",
        "brightness": brightness,
        "target_brightness": target
    }
