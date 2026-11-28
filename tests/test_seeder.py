import pytest
from django.core.management import call_command
from spk.models import CalculationSetting, Candidate, CandidateScore, Criteria, SubCriteria


@pytest.mark.django_db
class TestDatabaseSeeder:
    @pytest.fixture(autouse=True)
    def setup_seeder(self):
        call_command('seed_profile_matching')

    def test_it_seeds_four_criteria_with_excel_targets_and_factor_types(self):
        assert Criteria.objects.count() == 4

        expected = {
            'ipk': ('IPK', 'core', 3, '>= 3 dan < 3.5', 1),
            'penghasilan': ('Penghasilan Orang Tua', 'core', 3, '>= 1,500,000 dan <= 3,000,000', 2),
            'tanggungan': ('Jumlah Tanggungan', 'secondary', 3, 'Jumlah 3', 3),
            'semester': ('Semester', 'secondary', 4, 'Semester 4 dan 6', 4),
        }

        for code, (name, c_type, target, label, order) in expected.items():
            criteria = Criteria.objects.get(code=code)
            assert criteria.name == name, f"Nama kriteria {code}"
            assert criteria.type == c_type, f"Tipe kriteria {code}"
            assert criteria.target_value == target, f"Target kriteria {code}"
            assert criteria.target_label == label, f"Label target {code}"
            assert criteria.order == order, f"Urutan kriteria {code}"

    def test_it_seeds_sixteen_sub_criteria_with_excel_scales(self):
        assert SubCriteria.objects.count() == 16

        expected = {
            'ipk': {'< 2.5': 1, '>= 2.5 dan < 3': 2, '>= 3 dan < 3.5': 3, '>= 3.5': 4},
            'penghasilan': {
                '< 1,500,000': 4,
                '>= 1,500,000 dan <= 3,000,000': 3,
                '> 3,000,000 dan < 5,000,000': 2,
                '>= 5,000,000': 1,
            },
            'tanggungan': {'Jumlah <= 1': 1, 'Jumlah 2': 2, 'Jumlah 3': 3, 'Jumlah > 3': 4},
            'semester': {
                'Semester <= 2 atau > 8': 1,
                'Semester 7 dan 8': 2,
                'Semester 3': 3,
                'Semester 4 dan 6': 4,
            },
        }

        for code, subs in expected.items():
            criteria = Criteria.objects.get(code=code)
            assert criteria.sub_criteria.count() == 4, f"Jumlah sub kriteria {code}"

            for name, val in subs.items():
                assert SubCriteria.objects.filter(criteria=criteria, name=name, value=val).exists()

    def test_it_seeds_four_candidates_with_excel_profile_scores(self):
        assert Candidate.objects.count() == 4

        expected = {
            'IQBAL': {'ipk': 2, 'penghasilan': 1, 'tanggungan': 3, 'semester': 1},
            'IRMA': {'ipk': 4, 'penghasilan': 2, 'tanggungan': 2, 'semester': 3},
            'GHANA': {'ipk': 3, 'penghasilan': 1, 'tanggungan': 3, 'semester': 3},
            'NURIL': {'ipk': 2, 'penghasilan': 3, 'tanggungan': 2, 'semester': 4},
        }

        for name, values in expected.items():
            candidate = Candidate.objects.get(name=name)
            assert candidate.scores.count() == 4, f"Jumlah skor {name}"

            for code, val in values.items():
                criteria = Criteria.objects.get(code=code)
                score = CandidateScore.objects.get(candidate=candidate, criteria=criteria)
                assert score.score_value == val, f"Nilai {name}/{code}"
                assert score.sub_criteria.value == val, f"Sub kriteria {name}/{code} harus bernilai {val}"

    def test_it_seeds_calculation_weights_matching_excel(self):
        setting = CalculationSetting.objects.first()
        assert setting is not None
        assert abs(float(setting.core_weight) - 0.60) < 1e-9
        assert abs(float(setting.secondary_weight) - 0.40) < 1e-9

    def test_seeder_is_idempotent(self):
        call_command('seed_profile_matching')

        assert Criteria.objects.count() == 4
        assert SubCriteria.objects.count() == 16
        assert Candidate.objects.count() == 4
        assert CandidateScore.objects.count() == 16
        assert CalculationSetting.objects.count() == 1
