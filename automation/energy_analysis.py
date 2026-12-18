
class EnergyAnalyzer:

    LIGHT_IDS = [
        "SL1", "SL2", "SL3", "SL4",
        "SR1", "SR2", "SR3", "SR4"
    ]

    def __init__(self, rated_power=100):

        self.rated_power = rated_power

        self.light_energy = {
            light_id: {
                "energy_consumed_kwh": 0.0,
                "baseline_energy_kwh": 0.0,
                "energy_saved_kwh": 0.0
            }
            for light_id in self.LIGHT_IDS
        }

    def calculate_energy(
        self,
        light_id,
        brightness,
        duration_hours
    ):

        if light_id not in self.light_energy:
            raise ValueError(
                f"Unknown streetlight ID: {light_id}"
            )

        brightness = max(0, min(100, brightness))

        energy = (
            self.rated_power
            * (brightness / 100)
            * duration_hours
        ) / 1000

        baseline = (
            self.rated_power * duration_hours
        ) / 1000

        saved = baseline - energy

        light = self.light_energy[light_id]

        light["energy_consumed_kwh"] += energy
        light["baseline_energy_kwh"] += baseline
        light["energy_saved_kwh"] += saved

        return {
            "energy_consumed_kwh": round(energy, 8),
            "normal_energy_kwh": round(baseline, 8),
            "energy_saved_kwh": round(saved, 8)
        }

    def get_summary(self):

        summary = {}

        total_energy = 0.0
        total_baseline = 0.0
        total_saved = 0.0

        for light_id, values in self.light_energy.items():

            energy = values["energy_consumed_kwh"]
            baseline = values["baseline_energy_kwh"]
            saved = values["energy_saved_kwh"]

            summary[light_id] = {
                "energy_consumed_kwh": round(energy, 8),
                "baseline_energy_kwh": round(baseline, 8),
                "energy_saved_kwh": round(saved, 8)
            }

            total_energy += energy
            total_baseline += baseline
            total_saved += saved

        savings_percentage = (
            (total_saved / total_baseline) * 100
            if total_baseline > 0 else 0
        )

        summary["total"] = {
            "total_energy_kwh": round(total_energy, 8),
            "baseline_energy_kwh": round(total_baseline, 8),
            "total_energy_saved_kwh": round(total_saved, 8),
            "savings_percentage": round(
                savings_percentage, 2
            )
        }

        return summary
