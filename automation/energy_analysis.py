
class EnergyAnalyzer:

    LIGHT_IDS = [
        "SL1", "SL2", "SL3",
        "SR1", "SR2", "SR3"
    ]

    def __init__(self, rated_power=100):

        self.rated_power = float(rated_power)

        if self.rated_power <= 0:
            raise ValueError(
                "Rated power must be positive."
            )

        self.light_energy = {
            light_id: {
                "energy_consumed_kwh": 0.0,
                "baseline_energy_kwh": 0.0,
                "energy_saved_kwh": 0.0,
                "automation_saved_kwh": 0.0,
                "fault_reduction_kwh": 0.0
            }
            for light_id in self.LIGHT_IDS
        }

    def calculate_energy(
        self,
        light_id,
        brightness,
        duration_hours,
        normal_brightness=None
    ):

        if light_id not in self.light_energy:
            raise ValueError(
                f"Unknown streetlight ID: {light_id}"
            )

        duration_hours = float(duration_hours)

        if duration_hours < 0:
            raise ValueError(
                "Duration cannot be negative."
            )

        brightness = max(
            0.0,
            min(100.0, float(brightness))
        )

        if normal_brightness is None:
            normal_brightness = brightness

        normal_brightness = max(
            0.0,
            min(100.0, float(normal_brightness))
        )

        # Actual simulated energy consumption

        energy = (
            self.rated_power
            * (brightness / 100)
            * duration_hours
        ) / 1000

        # Conventional full-brightness baseline

        baseline = (
            self.rated_power
            * duration_hours
        ) / 1000

        # Expected energy without faults

        normal_energy = (
            self.rated_power
            * (normal_brightness / 100)
            * duration_hours
        ) / 1000

        # Total reduction compared to baseline

        saved = baseline - energy

        # Savings caused by intelligent automation

        automation_saved = (
            baseline - normal_energy
        )

        # Additional reduction caused by faults

        fault_reduction = (
            normal_energy - energy
        )

        # Update individual streetlight records

        light = self.light_energy[light_id]

        light["energy_consumed_kwh"] += energy

        light["baseline_energy_kwh"] += baseline

        light["energy_saved_kwh"] += saved

        light["automation_saved_kwh"] += (
            automation_saved
        )

        light["fault_reduction_kwh"] += (
            fault_reduction
        )

        return {
            "energy_consumed_kwh": round(
                energy, 8
            ),
            "normal_energy_kwh": round(
                baseline, 8
            ),
            "energy_saved_kwh": round(
                saved, 8
            ),
            "expected_energy_kwh": round(
                normal_energy, 8
            ),
            "automation_saved_kwh": round(
                automation_saved, 8
            ),
            "fault_reduction_kwh": round(
                fault_reduction, 8
            )
        }

    def get_summary(self):

        summary = {}

        total_energy = 0.0
        total_baseline = 0.0
        total_saved = 0.0
        total_automation_saved = 0.0
        total_fault_reduction = 0.0

        for light_id, values in self.light_energy.items():

            energy = values[
                "energy_consumed_kwh"
            ]

            baseline = values[
                "baseline_energy_kwh"
            ]

            saved = values[
                "energy_saved_kwh"
            ]

            automation_saved = values[
                "automation_saved_kwh"
            ]

            fault_reduction = values[
                "fault_reduction_kwh"
            ]

            summary[light_id] = {
                "energy_consumed_kwh": round(
                    energy, 8
                ),
                "baseline_energy_kwh": round(
                    baseline, 8
                ),
                "energy_saved_kwh": round(
                    saved, 8
                ),
                "automation_saved_kwh": round(
                    automation_saved, 8
                ),
                "fault_reduction_kwh": round(
                    fault_reduction, 8
                )
            }

            total_energy += energy

            total_baseline += baseline

            total_saved += saved

            total_automation_saved += (
                automation_saved
            )

            total_fault_reduction += (
                fault_reduction
            )

        savings_percentage = (
            (total_saved / total_baseline) * 100
            if total_baseline > 0 else 0
        )

        automation_savings_percentage = (
            (total_automation_saved / total_baseline)
            * 100
            if total_baseline > 0 else 0
        )

        # Combined energy summary

        total_summary = {
            "total_streetlights": len(
                self.LIGHT_IDS
            ),
            "total_rated_power_w": (
                self.rated_power
                * len(self.LIGHT_IDS)
            ),
            "total_energy_kwh": round(
                total_energy, 8
            ),
            "baseline_energy_kwh": round(
                total_baseline, 8
            ),
            "total_energy_saved_kwh": round(
                total_saved, 8
            ),
            "total_automation_saved_kwh": round(
                total_automation_saved, 8
            ),
            "total_fault_reduction_kwh": round(
                total_fault_reduction, 8
            ),
            "savings_percentage": round(
                savings_percentage, 2
            ),
            "automation_savings_percentage": round(
                automation_savings_percentage, 2
            )
        }

        # Preserve the existing nested summary
        # for backward compatibility.

        summary["total"] = total_summary.copy()

        # Provide direct access to total values
        # for the integrated video processor
        # and upcoming dashboard integration.

        

        return summary
