import pytest
from django.core.management import call_command
from django.urls import reverse
from spk.models import Candidate, CandidateScore, Criteria, SubCriteria


@pytest.mark.django_db
class TestScores:
    @pytest.fixture(autouse=True)
    def setup_data(self, client):
        call_command('seed_profile_matching')
        self.client = client

    def test_score_list_view_renders(self):
        response = self.client.get(reverse('score_index'))
        assert response.status_code == 200
        content = response.content.decode()
        for cand in Candidate.objects.all():
            assert cand.name in content
        for crit in Criteria.objects.all():
            assert crit.name in content

    def test_score_update_persists_and_changes_ranking(self):
        candidate = Candidate.objects.get(name='IQBAL')
        ipk = Criteria.objects.get(code='ipk')
        best_ipk = SubCriteria.objects.get(criteria=ipk, value=4)

        payload = {}
        for criteria in Criteria.objects.all():
            first_sub = criteria.sub_criteria.first()
            payload[f'scores[{criteria.id}]'] = first_sub.id

        payload[f'scores[{ipk.id}]'] = best_ipk.id

        response = self.client.post(
            reverse('score_update', kwargs={'candidate_id': candidate.id}),
            payload,
        )
        assert response.status_code == 302
        assert response.url == reverse('score_index')

        score = CandidateScore.objects.get(candidate=candidate, criteria=ipk)
        assert score.sub_criteria_id == best_ipk.id
        assert score.score_value == 4

    def test_score_update_requires_all_criteria(self):
        candidate = Candidate.objects.get(name='IQBAL')
        response = self.client.post(
            reverse('score_update', kwargs={'candidate_id': candidate.id}),
            {},
            follow=True,
        )
        assert response.status_code == 200
        assert 'Seluruh kriteria wajib dinilai' in response.content.decode()

    def test_score_update_rejects_sub_criteria_from_another_criterion(self):
        candidate = Candidate.objects.get(name='IQBAL')
        ipk = Criteria.objects.get(code='ipk')
        semester = Criteria.objects.get(code='semester')
        semester_sub = SubCriteria.objects.filter(criteria=semester).first()

        payload = {}
        for crit in Criteria.objects.all():
            payload[f'scores[{crit.id}]'] = crit.sub_criteria.first().id

        # Pass semester sub criteria for IPK criteria
        payload[f'scores[{ipk.id}]'] = semester_sub.id

        response = self.client.post(
            reverse('score_update', kwargs={'candidate_id': candidate.id}),
            payload,
            follow=True,
        )
        assert response.status_code == 200
        assert 'Sub kriteria untuk kriteria' in response.content.decode()

    def test_score_update_rejects_missing_criterion(self):
        candidate = Candidate.objects.get(name='IQBAL')
        criteria_list = list(Criteria.objects.all())

        payload = {}
        # Only take first 3 criteria
        for crit in criteria_list[:3]:
            payload[f'scores[{crit.id}]'] = crit.sub_criteria.first().id

        response = self.client.post(
            reverse('score_update', kwargs={'candidate_id': candidate.id}),
            payload,
            follow=True,
        )
        assert response.status_code == 200
        assert 'Seluruh kriteria wajib dinilai' in response.content.decode()
