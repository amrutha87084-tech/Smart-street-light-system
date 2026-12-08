def calculate_brightness(is_day, vehicle_count, pedestrian_count, traffic_density):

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
    else:
        return 40


def smooth_brightness(current, target, step=5):

    if current < target:
        current = min(current + step, target)
    elif current > target:
        current = max(current - step, target)

    return current


def update_brightness(current, is_day, vehicle_count,
                      pedestrian_count, traffic_density):

    target = calculate_brightness(
        is_day, vehicle_count, pedestrian_count, traffic_density
    )

    brightness = smooth_brightness(current, target)

    return {
        "status": "ON" if brightness > 0 else "OFF",
        "brightness": brightness,
        "target_brightness": target
    }