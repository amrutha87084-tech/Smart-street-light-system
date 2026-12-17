
class EnergyAnalyzer:

    def __init__(self, rated_power=100):
        self.rated_power = rated_power
        self.total_energy = 0
        self.total_baseline_energy = 0

    def calculate_energy(self, brightness, duration_hours=1):

        energy = (
            self.rated_power *
            (brightness / 100) *
            duration_hours
        ) / 1000

        baseline = (
            self.rated_power * duration_hours
        ) / 1000

        self.total_energy += energy
        self.total_baseline_energy += baseline

        return {
            "energy_consumed_kwh": round(energy, 8),
            "normal_energy_kwh": round(baseline, 8),
            "energy_saved_kwh": round(baseline - energy, 8)
        }

    def get_summary(self):

        saved = self.total_baseline_energy - self.total_energy

        savings_percentage = (
            (saved / self.total_baseline_energy) * 100
            if self.total_baseline_energy > 0 else 0
        )

        return {
            "total_energy_kwh": round(self.total_energy, 8),
            "baseline_energy_kwh": round(
                self.total_baseline_energy, 8
            ),
            "total_energy_saved_kwh": round(saved, 8),
            "savings_percentage": round(savings_percentage, 2)
        }
