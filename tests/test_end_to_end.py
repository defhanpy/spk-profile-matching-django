import html
import pytest
from django.core.management import call_command
from spk.models import Candidate, Criteria


@pytest.mark.django_db
class TestEndToEnd:
    @pytest.fixture(autouse=True)
    def setup_data(self, client):
        call_command('seed_profile_matching')
        self.client = client

    def test_main_pages_return_http_200(self):
        for uri in ['/', '/dashboard/', '/kriteria/', '/kandidat/', '/penilaian/', '/perhitungan/']:
            res = self.client.get(uri)
            assert res.status_code == 200, f"URI {uri} failed with {res.status_code}"

    def test_criteria_page_lists_factor_types_targets_and_sub_criteria(self):
        response = self.client.get('/kriteria/')
        assert response.status_code == 200
        content = html.unescape(response.content.decode())

        assert 'IPK' in content
        assert 'Penghasilan Orang Tua' in content
        assert 'Core Factor' in content
        assert 'Secondary Factor' in content
        assert '>= 3 dan < 3.5' in content
        assert 'Semester 4 dan 6' in content
        assert 'Target' in content

    def test_candidate_page_lists_seeded_candidates(self):
        response = self.client.get('/kandidat/')
        assert response.status_code == 200
        content = response.content.decode()

        for name in ['IQBAL', 'IRMA', 'GHANA', 'NURIL']:
            assert name in content

    def test_score_page_shows_each_criterion_for_every_candidate(self):
        response = self.client.get('/penilaian/')
        assert response.status_code == 200
        content = response.content.decode()

        for candidate in Candidate.objects.all():
            assert candidate.name in content

        for criteria in Criteria.objects.all():
            assert criteria.name in content

        # Dropdown select2
        assert 'vendor/select2/css/select2.min.css' in content
        assert 'vendor/select2/js/select2.full.min.js' in content
        assert 'class="form-select select2' in content
        assert "placeholder: 'Pilih nilai...'" in content

    def test_calculation_page_shows_ranking_and_excel_totals(self):
        response = self.client.get('/perhitungan/')
        assert response.status_code == 200
        content = response.content.decode()

        # Urutan ranking final
        pos_nuril = content.find('NURIL')
        pos_ghana = content.find('GHANA')
        pos_irma = content.find('IRMA')
        pos_iqbal = content.find('IQBAL')
        assert pos_nuril < pos_ghana < pos_irma < pos_iqbal

        # Nilai total 2 desimal
        assert '4.50' in content
        assert '4.20' in content
        assert '4.15' in content
        assert '3.50' in content

        # Tabel transparansi
        assert 'Tabel Nilai Profil Kandidat' in content
        assert 'Tabel Pemetaan Gap' in content
        assert 'Tabel Konversi Bobot Gap' in content
        assert 'Core Factor (NCF)' in content
        assert 'Hasil Perangkingan Akhir' in content

    def test_ranking_order_matches_excel_after_rendering(self):
        response = self.client.get('/perhitungan/')
        assert response.status_code == 200
        content = response.content.decode()

        positions = [content.find(f'>{name}</td>') for name in ['NURIL', 'GHANA', 'IRMA', 'IQBAL']]
        assert all(p != -1 for p in positions), "Semua kandidat harus tampil di tabel ranking."
        assert positions == sorted(positions), "Urutan baris harus NURIL, GHANA, IRMA, IQBAL."
