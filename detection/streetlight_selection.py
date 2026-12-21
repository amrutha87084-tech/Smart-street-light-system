def filter_streetlight_candidates(
    tracks,
    min_confidence=0.45,
    min_observations=3,
    min_visibility=0.60
):

    accepted = []
    rejected = []

    for track in tracks:

        confidence = track["average_confidence"]
        observations = track["observations"]
        visibility = track["visibility"]
        first_frame = track["first_frame"]

        stable_candidate = (
            confidence >= min_confidence
            and observations >= min_observations
            and visibility >= min_visibility
        )

        early_disappearing_candidate = (
            first_frame == 0
            and confidence >= 0.65
            and observations >= min_observations
            and visibility < min_visibility
        )

        candidate = track.copy()

        if stable_candidate:

            candidate["selection_status"] = (
                "STABLE CANDIDATE"
            )

            accepted.append(candidate)

        elif early_disappearing_candidate:

            candidate["selection_status"] = (
                "EARLY DISAPPEARING CANDIDATE"
            )

            accepted.append(candidate)

        else:

            candidate["selection_status"] = (
                "REJECTED CANDIDATE"
            )

            rejected.append(candidate)

    accepted.sort(key=lambda item: item["x"])
    rejected.sort(key=lambda item: item["x"])

    return {
        "accepted": accepted,
        "rejected": rejected,
        "accepted_count": len(accepted),
        "rejected_count": len(rejected)
    }


def select_six_streetlights(
    candidates,
    road_center=None,
    min_confidence=0.60,
    edge_margin=0.05,
    min_group_gap=0.03
):

    eligible = [
        candidate for candidate in candidates
        if candidate["average_confidence"] >= min_confidence
        and edge_margin <= candidate["x"] <= 1 - edge_margin
    ]

    eligible.sort(key=lambda item: item["x"])

    if len(eligible) < 6:

        return {
            "success": False,
            "message": (
                "Insufficient reliable streetlight candidates. "
                "Manual calibration required."
            ),
            "lights": {}
        }

    # Select three outermost candidates on the left
    left = eligible[:3]

    # Select three outermost candidates on the right
    right = list(reversed(eligible[-3:]))

    # Calculate separation between the two groups
    left_inner = left[-1]["x"]
    right_inner = right[-1]["x"]

    group_gap = right_inner - left_inner

    if group_gap < min_group_gap:

        return {
            "success": False,
            "message": (
                "Streetlight groups are too close. "
                "Manual calibration required."
            ),
            "lights": {}
        }

    estimated_center = (
        left_inner + right_inner
    ) / 2

    selected = {}

    for i in range(3):

        selected[f"SL{i + 1}"] = left[i].copy()

        selected[f"SR{i + 1}"] = right[i].copy()

    return {
        "success": True,
        "message": (
            "Six provisional streetlights selected "
            "using adaptive horizontal ordering. "
            "Visual validation required."
        ),
        "lights": selected,
        "estimated_center": estimated_center,
        "group_gap": group_gap,
        "left_candidates": 3,
        "right_candidates": 3,
        "eligible_candidates": len(eligible)
    }