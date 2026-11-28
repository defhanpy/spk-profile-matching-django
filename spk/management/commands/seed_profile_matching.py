from decimal import Decimal
from django.core.management.base import BaseCommand
from spk.models import CalculationSetting, Candidate, CandidateScore, Criteria, SubCriteria


class Command(BaseCommand):
    help = 'Seed SPK Profile Matching data from Kelompok 6 Excel case study'

    CRITERIA_DATA = [
        {
            'code': 'ipk',
            'name': 'IPK',
            'type': 'core',
            'target_value': 3,
            'target_label': '>= 3 dan < 3.5',
            'order': 1,
            'sub_criteria': [
                {'name': '< 2.5', 'value': 1},
                {'name': '>= 2.5 dan < 3', 'value': 2},
                {'name': '>= 3 dan < 3.5', 'value': 3},
                {'name': '>= 3.5', 'value': 4},
            ],
        },
        {
            'code': 'penghasilan',
            'name': 'Penghasilan Orang Tua',
            'type': 'core',
            'target_value': 3,
            'target_label': '>= 1,500,000 dan <= 3,000,000',
            'order': 2,
            'sub_criteria': [
                {'name': '< 1,500,000', 'value': 4},
                {'name': '>= 1,500,000 dan <= 3,000,000', 'value': 3},
                {'name': '> 3,000,000 dan < 5,000,000', 'value': 2},
                {'name': '>= 5,000,000', 'value': 1},
            ],
        },
        {
            'code': 'tanggungan',
            'name': 'Jumlah Tanggungan',
            'type': 'secondary',
            'target_value': 3,
            'target_label': 'Jumlah 3',
            'order': 3,
            'sub_criteria': [
                {'name': 'Jumlah <= 1', 'value': 1},
                {'name': 'Jumlah 2', 'value': 2},
                {'name': 'Jumlah 3', 'value': 3},
                {'name': 'Jumlah > 3', 'value': 4},
            ],
        },
        {
            'code': 'semester',
            'name': 'Semester',
            'type': 'secondary',
            'target_value': 4,
            'target_label': 'Semester 4 dan 6',
            'order': 4,
            'sub_criteria': [
                {'name': 'Semester <= 2 atau > 8', 'value': 1},
                {'name': 'Semester 7 dan 8', 'value': 2},
                {'name': 'Semester 3', 'value': 3},
                {'name': 'Semester 4 dan 6', 'value': 4},
            ],
        },
    ]

    CANDIDATES_DATA = [
        {
            'code': 'C001',
            'name': 'IQBAL',
            'notes': 'Nilai profil mengikuti kolom H Excel (baris 34-37).',
            'values': {'ipk': 2, 'penghasilan': 1, 'tanggungan': 3, 'semester': 1},
        },
        {
            'code': 'C002',
            'name': 'IRMA',
            'notes': 'Nilai profil mengikuti kolom H Excel (baris 38-41).',
            'values': {'ipk': 4, 'penghasilan': 2, 'tanggungan': 2, 'semester': 3},
        },
        {
            'code': 'C003',
            'name': 'GHANA',
            'notes': 'Nilai profil mengikuti kolom H Excel (baris 42-45).',
            'values': {'ipk': 3, 'penghasilan': 1, 'tanggungan': 3, 'semester': 3},
        },
        {
            'code': 'C004',
            'name': 'NURIL',
            'notes': 'Nilai H48=2 dan H49=4 mengikuti Excel apa adanya (lihat spec §4.3).',
            'values': {'ipk': 2, 'penghasilan': 3, 'tanggungan': 2, 'semester': 4},
        },
    ]

    def handle(self, *args, **options):
        sub_criteria_map = {}

        for c_data in self.CRITERIA_DATA:
            criteria, _ = Criteria.objects.update_or_create(
                code=c_data['code'],
                defaults={
                    'name': c_data['name'],
                    'type': c_data['type'],
                    'target_value': c_data['target_value'],
                    'target_label': c_data['target_label'],
                    'order': c_data['order'],
                },
            )

            sub_criteria_map[c_data['code']] = {}
            for index, sub in enumerate(c_data['sub_criteria'], start=1):
                sub_obj, _ = SubCriteria.objects.update_or_create(
                    criteria=criteria,
                    value=sub['value'],
                    defaults={
                        'name': sub['name'],
                        'order': index,
                    },
                )
                sub_criteria_map[c_data['code']][sub['value']] = sub_obj

        for cand_data in self.CANDIDATES_DATA:
            candidate, _ = Candidate.objects.update_or_create(
                code=cand_data['code'],
                defaults={
                    'name': cand_data['name'],
                    'notes': cand_data['notes'],
                },
            )

            for crit_code, val in cand_data['values'].items():
                criteria = Criteria.objects.get(code=crit_code)
                sub_obj = sub_criteria_map[crit_code][val]
                CandidateScore.objects.update_or_create(
                    candidate=candidate,
                    criteria=criteria,
                    defaults={
                        'sub_criteria': sub_obj,
                        'score_value': val,
                    },
                )

        CalculationSetting.objects.update_or_create(
            id=1,
            defaults={
                'core_weight': Decimal('0.60'),
                'secondary_weight': Decimal('0.40'),
            },
        )

        self.stdout.write(self.style.SUCCESS("Successfully seeded Profile Matching Kelompok 6 data."))
