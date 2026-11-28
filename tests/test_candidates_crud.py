import pytest
from django.core.management import call_command
from django.urls import reverse
from spk.models import Candidate


@pytest.mark.django_db
class TestCandidatesCrud:
    @pytest.fixture(autouse=True)
    def setup_data(self, client):
        call_command('seed_profile_matching')
        self.client = client

    def test_candidate_list_view_renders_all_candidates(self):
        response = self.client.get(reverse('candidate_index'))
        assert response.status_code == 200
        content = response.content.decode()
        for name in ['IQBAL', 'IRMA', 'GHANA', 'NURIL']:
            assert name in content

    def test_candidate_create_view_renders(self):
        response = self.client.get(reverse('candidate_create'))
        assert response.status_code == 200
        assert 'Form Kandidat' in response.content.decode()

    def test_candidate_crud_flow(self):
        # Create
        response = self.client.post(
            reverse('candidate_create'),
            {'code': 'C005', 'name': 'DEWI', 'notes': 'Kandidat tambahan'},
        )
        assert response.status_code == 302
        assert response.url == reverse('candidate_index')

        assert Candidate.objects.filter(code='C005', name='DEWI').exists()

        candidate = Candidate.objects.get(code='C005')

        # Edit form view
        edit_page = self.client.get(reverse('candidate_update', kwargs={'pk': candidate.pk}))
        assert edit_page.status_code == 200

        # Update
        update_res = self.client.post(
            reverse('candidate_update', kwargs={'pk': candidate.pk}),
            {'code': 'C005', 'name': 'DEWI LESTARI', 'notes': ''},
        )
        assert update_res.status_code == 302
        candidate.refresh_from_db()
        assert candidate.name == 'DEWI LESTARI'

        # Delete
        del_res = self.client.post(reverse('candidate_delete', kwargs={'pk': candidate.pk}))
        assert del_res.status_code == 302
        assert not Candidate.objects.filter(pk=candidate.pk).exists()

    def test_candidate_validation_rejects_duplicate_code(self):
        response = self.client.post(
            reverse('candidate_create'),
            {'code': 'C001', 'name': 'DUPLIKAT'},
        )
        assert response.status_code == 400
        assert Candidate.objects.filter(name='DUPLIKAT').count() == 0

    def test_candidate_validation_requires_name(self):
        response = self.client.post(
            reverse('candidate_create'),
            {'code': 'C099', 'name': ''},
        )
        assert response.status_code == 400
        assert not Candidate.objects.filter(code='C099').exists()
