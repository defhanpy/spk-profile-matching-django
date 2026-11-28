import html
import pytest
from django.core.management import call_command
from django.urls import reverse
from spk.models import CalculationSetting, Candidate, CandidateScore, Criteria, SubCriteria
from spk.services import ProfileMatchingReportService


@pytest.mark.django_db
class TestCriteriaSettings:
    @pytest.fixture(autouse=True)
    def setup_data(self, client):
        call_command('seed_profile_matching')
        self.client = client

    def test_target_update_persists_value_label_and_factor_type(self):
        ipk = Criteria.objects.get(code='ipk')

        response = self.client.post(
            reverse('criteria_update', kwargs={'pk': ipk.pk}),
            {'target_value': 2, 'type': 'secondary'},
        )
        assert response.status_code == 302
        assert response.url == reverse('criteria_index')

        ipk.refresh_from_db()
        assert ipk.target_value == 2
        assert ipk.target_label == '>= 2.5 dan < 3'
        assert ipk.type == 'secondary'

    def test_target_must_be_a_valid_sub_criteria_of_the_criterion(self):
        ipk = Criteria.objects.get(code='ipk')

        response = self.client.post(
            reverse('criteria_update', kwargs={'pk': ipk.pk}),
            {'target_value': 9, 'type': 'core'},
            follow=True,
        )
        assert response.status_code == 200
        assert 'Nilai standar harus salah satu sub kriteria' in response.content.decode()

        ipk.refresh_from_db()
        assert ipk.target_value == 3
        assert ipk.target_label == '>= 3 dan < 3.5'

    def test_target_and_factor_type_are_required(self):
        ipk = Criteria.objects.get(code='ipk')

        response = self.client.post(
            reverse('criteria_update', kwargs={'pk': ipk.pk}),
            {},
            follow=True,
        )
        assert response.status_code == 200
        content = response.content.decode()
        assert 'Nilai standar (target) wajib dipilih' in content or 'Tipe faktor wajib dipilih' in content

    def test_factor_type_must_be_core_or_secondary(self):
        ipk = Criteria.objects.get(code='ipk')

        response = self.client.post(
            reverse('criteria_update', kwargs={'pk': ipk.pk}),
            {'target_value': 3, 'type': 'tersier'},
            follow=True,
        )
        assert response.status_code == 200
        assert 'Tipe faktor harus Core Factor atau Secondary Factor' in response.content.decode()

    def test_core_and_secondary_weights_are_updated_when_total_is_100_percent(self):
        response = self.client.post(
            reverse('criteria_settings_update'),
            {'core_weight': '0.70', 'secondary_weight': '0.30'},
        )
        assert response.status_code == 302
        assert response.url == reverse('criteria_index')

        setting = CalculationSetting.objects.first()
        assert abs(float(setting.core_weight) - 0.70) < 1e-9
        assert abs(float(setting.secondary_weight) - 0.30) < 1e-9

    def test_weights_are_rejected_when_total_is_not_100_percent(self):
        response = self.client.post(
            reverse('criteria_settings_update'),
            {'core_weight': '0.60', 'secondary_weight': '0.50'},
            follow=True,
        )
        assert response.status_code == 200
        assert 'Total bobot Core Factor dan Secondary Factor harus 100%' in response.content.decode()

        setting = CalculationSetting.objects.first()
        assert abs(float(setting.core_weight) - 0.60) < 1e-9
        assert abs(float(setting.secondary_weight) - 0.40) < 1e-9

    def test_weights_are_required_and_within_range(self):
        response = self.client.post(
            reverse('criteria_settings_update'),
            {'core_weight': '1.20', 'secondary_weight': '-0.20'},
            follow=True,
        )
        assert response.status_code == 200
        assert 'Bobot harus berada dalam rentang 0 sampai 1' in response.content.decode()

    def test_changing_target_recalculates_gaps_and_ranking_on_calculation_page(self):
        res = self.client.get(reverse('calculation_index'))
        assert res.status_code == 200
        content = res.content.decode()
        pos_nuril = content.find('NURIL')
        pos_ghana = content.find('GHANA')
        pos_irma = content.find('IRMA')
        pos_iqbal = content.find('IQBAL')
        assert pos_nuril < pos_ghana < pos_irma < pos_iqbal

        ipk = Criteria.objects.get(code='ipk')
        new_target = SubCriteria.objects.get(criteria=ipk, value=1)

        self.client.post(
            reverse('criteria_update', kwargs={'pk': ipk.pk}),
            {'target_value': new_target.value, 'type': 'core'},
        )

        calc_res = self.client.get(reverse('calculation_index'))
        assert calc_res.status_code == 200
        calc_content = calc_res.content.decode()
        assert 'Target 1' in calc_content

        pos_nuril = calc_content.find('NURIL')
        pos_ghana = calc_content.find('GHANA')
        pos_iqbal = calc_content.find('IQBAL')
        pos_irma = calc_content.find('IRMA')
        assert pos_nuril < pos_ghana < pos_iqbal < pos_irma

        report = ProfileMatchingReportService().build()
        results = {r['name']: r for r in report['results']}
        assert results['IRMA']['gaps']['ipk'] == 3
        assert results['IQBAL']['gaps']['ipk'] == 1
        assert [r['name'] for r in report['results']] == ['NURIL', 'GHANA', 'IQBAL', 'IRMA']

        dash_res = self.client.get(reverse('dashboard'))
        assert dash_res.status_code == 200
        assert '< 2.5' in html.unescape(dash_res.content.decode())

    def test_changing_factor_type_recalculates_ncf_nsf_and_ranking(self):
        ipk = Criteria.objects.get(code='ipk')

        self.client.post(
            reverse('criteria_update', kwargs={'pk': ipk.pk}),
            {'target_value': ipk.target_value, 'type': 'secondary'},
        )

        report = ProfileMatchingReportService().build()
        results = {r['name']: r for r in report['results']}

        assert abs(results['IRMA']['ncf'] - 4.0) < 1e-9
        assert abs(results['IRMA']['nsf'] - (12.5 / 3)) < 1e-9
        assert [r['name'] for r in report['results']] == ['NURIL', 'IRMA', 'GHANA', 'IQBAL']

        res = self.client.get(reverse('calculation_index'))
        assert res.status_code == 200
        content = res.content.decode()
        pos_nuril = content.find('NURIL')
        pos_irma = content.find('IRMA')
        pos_ghana = content.find('GHANA')
        pos_iqbal = content.find('IQBAL')
        assert pos_nuril < pos_irma < pos_ghana < pos_iqbal

    def test_changing_weights_recalculates_total_and_ranking(self):
        self.client.post(
            reverse('criteria_settings_update'),
            {'core_weight': '0.90', 'secondary_weight': '0.10'},
        )

        report = ProfileMatchingReportService().build()
        assert [r['name'] for r in report['results']] == ['NURIL', 'IRMA', 'GHANA', 'IQBAL']

        res = self.client.get(reverse('calculation_index'))
        assert res.status_code == 200
        content = res.content.decode()
        pos_nuril = content.find('NURIL')
        pos_irma = content.find('IRMA')
        pos_ghana = content.find('GHANA')
        pos_iqbal = content.find('IQBAL')
        assert pos_nuril < pos_irma < pos_ghana < pos_iqbal

    def test_sub_criteria_name_can_be_updated_and_is_rendered(self):
        ipk = Criteria.objects.get(code='ipk')
        sub = SubCriteria.objects.get(criteria=ipk, value=1)

        response = self.client.post(
            reverse('sub_criteria_update', kwargs={'pk': sub.pk}),
            {'name': 'Di bawah 2.5', 'value': 1},
        )
        assert response.status_code == 302

        sub.refresh_from_db()
        assert sub.name == 'Di bawah 2.5'
        assert sub.value == 1

        res = self.client.get(reverse('criteria_index'))
        assert 'Di bawah 2.5' in res.content.decode()

    def test_editing_active_target_sub_criteria_syncs_criteria_target_label(self):
        ipk = Criteria.objects.get(code='ipk')
        target = SubCriteria.objects.get(criteria=ipk, value=ipk.target_value)

        response = self.client.post(
            reverse('sub_criteria_update', kwargs={'pk': target.pk}),
            {'name': '>= 3.0 dan < 3.5', 'value': 3},
        )
        assert response.status_code == 302

        ipk.refresh_from_db()
        assert ipk.target_value == 3
        assert ipk.target_label == '>= 3.0 dan < 3.5'

        res = self.client.get(reverse('criteria_index'))
        assert '>= 3.0 dan < 3.5' in html.unescape(res.content.decode())

    def test_sub_criteria_value_must_be_unique_within_the_same_criteria(self):
        ipk = Criteria.objects.get(code='ipk')
        sub = SubCriteria.objects.get(criteria=ipk, value=1)

        response = self.client.post(
            reverse('sub_criteria_update', kwargs={'pk': sub.pk}),
            {'name': '< 2.5', 'value': 3},
            follow=True,
        )
        assert response.status_code == 200
        assert 'Nilai skala sudah dipakai sub kriteria lain' in response.content.decode()

        sub.refresh_from_db()
        assert sub.value == 1

    def test_updating_sub_criteria_value_syncs_candidate_scores_and_calculation(self):
        ipk = Criteria.objects.get(code='ipk')
        sub = SubCriteria.objects.get(criteria=ipk, value=4)

        response = self.client.post(
            reverse('sub_criteria_update', kwargs={'pk': sub.pk}),
            {'name': '>= 3.5', 'value': 5},
        )
        assert response.status_code == 302

        irma = Candidate.objects.get(code='C002')
        score = CandidateScore.objects.get(candidate=irma, criteria=ipk)
        assert score.score_value == 5

        report = ProfileMatchingReportService().build()
        results = {r['name']: r for r in report['results']}

        assert results['IRMA']['values']['ipk'] == 5
        assert results['IRMA']['gaps']['ipk'] == 2
        assert abs(results['IRMA']['total'] - 3.85) < 1e-9

        res = self.client.get(reverse('calculation_index'))
        assert res.status_code == 200
        content = res.content.decode()
        pos_nuril = content.find('NURIL')
        pos_ghana = content.find('GHANA')
        pos_irma = content.find('IRMA')
        pos_iqbal = content.find('IQBAL')
        assert pos_nuril < pos_ghana < pos_irma < pos_iqbal
