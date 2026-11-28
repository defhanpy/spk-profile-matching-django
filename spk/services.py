from .models import CalculationSetting, Candidate, Criteria


class ProfileMatchingService:
    GAP_WEIGHTS = {
        0: 5.0,
        1: 4.5,
        -1: 4.0,
        2: 3.5,
        -2: 3.0,
        3: 2.5,
        -3: 2.0,
        4: 1.5,
        -4: 1.0,
    }

    GAP_DESCRIPTIONS = {
        0: 'Tidak ada selisih',
        1: 'Kelebihan 1 tingkat',
        -1: 'Kekurangan 1 tingkat',
        2: 'Kelebihan 2 tingkat',
        -2: 'Kekurangan 2 tingkat',
        3: 'Kelebihan 3 tingkat',
        -3: 'Kekurangan 3 tingkat',
        4: 'Kelebihan 4 tingkat',
        -4: 'Kekurangan 4 tingkat',
    }

    CORE_FACTOR_WEIGHT = 0.6
    SECONDARY_FACTOR_WEIGHT = 0.4

    def gap_weight(self, gap: int | float) -> float:
        gap_int = int(gap)
        if gap_int not in self.GAP_WEIGHTS:
            raise ValueError(f"Gap [{gap}] di luar tabel konversi (-4 s/d 4).")
        return self.GAP_WEIGHTS[gap_int]

    def calculate(
        self,
        criteria: dict[str, str],
        targets: dict,
        alternatives: list[dict],
        core_weight: float | None = None,
        secondary_weight: float | None = None,
    ) -> list[dict]:
        if core_weight is None:
            core_weight = self.CORE_FACTOR_WEIGHT
        if secondary_weight is None:
            secondary_weight = self.SECONDARY_FACTOR_WEIGHT

        core_weight = float(core_weight)
        secondary_weight = float(secondary_weight)

        results = []

        for alternative in alternatives:
            gaps = {}
            weights = {}
            core_weights = []
            secondary_weights = []

            for code, criteria_type in criteria.items():
                if criteria_type not in ('core', 'secondary'):
                    raise ValueError(f"Jenis kriteria [{code}] harus 'core' atau 'secondary'.")

                if code not in targets:
                    raise ValueError(f"Target profil untuk kriteria [{code}] tidak ditemukan.")

                if code not in alternative.get('values', {}):
                    raise ValueError(
                        f"Nilai kriteria [{code}] untuk alternatif [{alternative.get('name')}] tidak ditemukan."
                    )

                gap = alternative['values'][code] - targets[code]
                weight = self.gap_weight(gap)

                gaps[code] = gap
                weights[code] = weight

                if criteria_type == 'core':
                    core_weights.append(weight)
                else:
                    secondary_weights.append(weight)

            if not core_weights:
                raise ValueError("Tidak ada kriteria Core Factor yang dapat dirata-rata.")
            if not secondary_weights:
                raise ValueError("Tidak ada kriteria Secondary Factor yang dapat dirata-rata.")

            ncf = sum(core_weights) / len(core_weights)
            nsf = sum(secondary_weights) / len(secondary_weights)
            total = (core_weight * ncf) + (secondary_weight * nsf)

            results.append({
                'id': alternative['id'],
                'name': alternative['name'],
                'gaps': gaps,
                'weights': weights,
                'ncf': ncf,
                'nsf': nsf,
                'total': total,
            })

        # Python list.sort is stable
        results.sort(key=lambda x: x['total'], reverse=True)

        for index, item in enumerate(results, start=1):
            item['rank'] = index

        return results


class ProfileMatchingReportService:
    def __init__(self, calculator: ProfileMatchingService | None = None):
        self.calculator = calculator or ProfileMatchingService()

    def build(self) -> dict:
        criteria = Criteria.objects.prefetch_related('sub_criteria').order_by('order', 'id')
        setting = CalculationSetting.current()
        candidates = Candidate.objects.prefetch_related('scores__criteria').order_by('id')

        types = {c.code: c.type for c in criteria}
        targets = {c.code: c.target_value for c in criteria}

        alternatives = []
        missing = []

        for candidate in candidates:
            values = {
                score.criteria.code: score.score_value
                for score in candidate.scores.all()
            }

            if set(types.keys()) - set(values.keys()):
                missing.append(candidate.name)
                continue

            alternatives.append({
                'id': candidate.id,
                'name': candidate.name,
                'values': values,
            })

        if alternatives and criteria.exists():
            results = self.calculator.calculate(
                types,
                targets,
                alternatives,
                float(setting.core_weight),
                float(setting.secondary_weight),
            )
        else:
            results = []

        values_by_id = {alt['id']: alt['values'] for alt in alternatives}
        for res in results:
            res['values'] = values_by_id.get(res['id'], {})

        return {
            'criteria': criteria,
            'setting': setting,
            'candidates': candidates,
            'targets': targets,
            'results': results,
            'missing': missing,
            'gap_weights': ProfileMatchingService.GAP_WEIGHTS,
            'gap_descriptions': ProfileMatchingService.GAP_DESCRIPTIONS,
        }
