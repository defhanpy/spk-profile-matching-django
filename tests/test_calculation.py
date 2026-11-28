import pytest
from spk.services import ProfileMatchingService


class TestProfileMatchingCalculation:
    CRITERIA = {
        'ipk': 'core',
        'penghasilan': 'core',
        'tanggungan': 'secondary',
        'semester': 'secondary',
    }

    TARGETS = {
        'ipk': 3,
        'penghasilan': 3,
        'tanggungan': 3,
        'semester': 4,
    }

    def excel_alternatives(self):
        return [
            {'id': 1, 'name': 'IQBAL', 'values': {'ipk': 2, 'penghasilan': 1, 'tanggungan': 3, 'semester': 1}},
            {'id': 2, 'name': 'IRMA', 'values': {'ipk': 4, 'penghasilan': 2, 'tanggungan': 2, 'semester': 3}},
            {'id': 3, 'name': 'GHANA', 'values': {'ipk': 3, 'penghasilan': 1, 'tanggungan': 3, 'semester': 3}},
            {'id': 4, 'name': 'NURIL', 'values': {'ipk': 2, 'penghasilan': 3, 'tanggungan': 2, 'semester': 4}},
        ]

    def test_gap_and_gap_weights_match_excel(self):
        service = ProfileMatchingService()
        results_list = service.calculate(self.CRITERIA, self.TARGETS, self.excel_alternatives())
        results = {r['name']: r for r in results_list}

        expected = {
            'IQBAL': ([-1, -2, 0, -3], [4.0, 3.0, 5.0, 2.0]),
            'IRMA': ([1, -1, -1, -1], [4.5, 4.0, 4.0, 4.0]),
            'GHANA': ([0, -2, 0, -1], [5.0, 3.0, 5.0, 4.0]),
            'NURIL': ([-1, 0, -1, 0], [4.0, 5.0, 4.0, 5.0]),
        }

        codes = list(self.CRITERIA.keys())

        for name, (gaps, weights) in expected.items():
            res = results[name]
            for idx, code in enumerate(codes):
                assert res['gaps'][code] == gaps[idx], f"Gap {name}/{code}"
                assert res['weights'][code] == weights[idx], f"Bobot {name}/{code}"

    def test_ncf_nsf_and_total_match_excel(self):
        service = ProfileMatchingService()
        results_list = service.calculate(self.CRITERIA, self.TARGETS, self.excel_alternatives())
        results = {r['name']: r for r in results_list}

        expected = {
            'IQBAL': {'ncf': 3.5, 'nsf': 3.5, 'total': 3.5},
            'IRMA': {'ncf': 4.25, 'nsf': 4.0, 'total': 4.15},
            'GHANA': {'ncf': 4.0, 'nsf': 4.5, 'total': 4.2},
            'NURIL': {'ncf': 4.5, 'nsf': 4.5, 'total': 4.5},
        }

        for name, values in expected.items():
            res = results[name]
            assert abs(res['ncf'] - values['ncf']) < 1e-9, f"NCF {name}"
            assert abs(res['nsf'] - values['nsf']) < 1e-9, f"NSF {name}"
            assert abs(res['total'] - values['total']) < 1e-9, f"Total {name}"

    def test_ranking_matches_excel(self):
        service = ProfileMatchingService()
        results = service.calculate(self.CRITERIA, self.TARGETS, self.excel_alternatives())

        names = [r['name'] for r in results]
        ranks = [r['rank'] for r in results]

        assert names == ['NURIL', 'GHANA', 'IRMA', 'IQBAL']
        assert ranks == [1, 2, 3, 4]

    def test_total_value_rounded_to_two_decimals_matches_excel(self):
        service = ProfileMatchingService()
        results = service.calculate(self.CRITERIA, self.TARGETS, self.excel_alternatives())

        formatted_totals = [f"{r['total']:.2f}" for r in results]
        assert formatted_totals == ['4.50', '4.20', '4.15', '3.50']

    def test_gap_weight_table_matches_excel(self):
        service = ProfileMatchingService()
        expected = {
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

        for gap, weight in expected.items():
            assert service.gap_weight(gap) == weight, f"Gap {gap}"

    def test_gap_outside_conversion_table_is_rejected(self):
        service = ProfileMatchingService()
        with pytest.raises(ValueError):
            service.gap_weight(5)

        with pytest.raises(ValueError):
            service.gap_weight(-5)

    def test_unknown_criteria_type_is_rejected(self):
        service = ProfileMatchingService()
        with pytest.raises(ValueError):
            service.calculate(
                {'ipk': 'invalid_type'},
                {'ipk': 3},
                [{'id': 1, 'name': 'IQBAL', 'values': {'ipk': 2}}],
            )

    def test_missing_target_is_rejected(self):
        service = ProfileMatchingService()
        with pytest.raises(ValueError):
            service.calculate(
                {'ipk': 'core', 'penghasilan': 'core'},
                {'ipk': 3},
                [{'id': 1, 'name': 'IQBAL', 'values': {'ipk': 2, 'penghasilan': 2}}],
            )

    def test_missing_alternative_value_is_rejected(self):
        service = ProfileMatchingService()
        with pytest.raises(ValueError):
            service.calculate(
                {'ipk': 'core'},
                {'ipk': 3},
                [{'id': 1, 'name': 'IQBAL', 'values': {}}],
            )

    def test_missing_core_factor_is_rejected(self):
        service = ProfileMatchingService()
        with pytest.raises(ValueError):
            service.calculate(
                {'semester': 'secondary'},
                {'semester': 4},
                [{'id': 1, 'name': 'IQBAL', 'values': {'semester': 4}}],
            )

    def test_missing_secondary_factor_is_rejected(self):
        service = ProfileMatchingService()
        with pytest.raises(ValueError):
            service.calculate(
                {'ipk': 'core'},
                {'ipk': 3},
                [{'id': 1, 'name': 'IQBAL', 'values': {'ipk': 3}}],
            )
