from django.urls import path
from .views import (
    CandidateCreateView,
    CandidateDeleteView,
    CandidateListView,
    CandidateUpdateView,
    CriteriaListView,
    CalculationView,
    DashboardView,
    ScoreListView,
    ScoreUpdateView,
    UpdateCriteriaView,
    UpdateSettingView,
    UpdateSubCriteriaView,
)

urlpatterns = [
    path('', DashboardView.as_view(), name='home'),
    path('dashboard/', DashboardView.as_view(), name='dashboard'),

    # Criteria
    path('kriteria/', CriteriaListView.as_view(), name='criteria_index'),
    path('kriteria/', CriteriaListView.as_view(), name='criteria.index'),
    path('kriteria/pengaturan/', UpdateSettingView.as_view(), name='criteria_settings_update'),
    path('kriteria/pengaturan/', UpdateSettingView.as_view(), name='criteria.settings.update'),
    path('kriteria/<int:pk>/', UpdateCriteriaView.as_view(), name='criteria_update'),
    path('kriteria/<int:pk>/', UpdateCriteriaView.as_view(), name='criteria.update'),
    path('sub-kriteria/<int:pk>/', UpdateSubCriteriaView.as_view(), name='sub_criteria_update'),
    path('sub-kriteria/<int:pk>/', UpdateSubCriteriaView.as_view(), name='sub-criteria.update'),

    # Candidates
    path('kandidat/', CandidateListView.as_view(), name='candidate_index'),
    path('kandidat/', CandidateListView.as_view(), name='candidates.index'),
    path('kandidat/tambah/', CandidateCreateView.as_view(), name='candidate_create'),
    path('kandidat/tambah/', CandidateCreateView.as_view(), name='candidates.create'),
    path('kandidat/<int:pk>/edit/', CandidateUpdateView.as_view(), name='candidate_update'),
    path('kandidat/<int:pk>/edit/', CandidateUpdateView.as_view(), name='candidates.edit'),
    path('kandidat/<int:pk>/hapus/', CandidateDeleteView.as_view(), name='candidate_delete'),
    path('kandidat/<int:pk>/hapus/', CandidateDeleteView.as_view(), name='candidates.destroy'),

    # Scores
    path('penilaian/', ScoreListView.as_view(), name='score_index'),
    path('penilaian/', ScoreListView.as_view(), name='scores.index'),
    path('penilaian/<int:candidate_id>/', ScoreUpdateView.as_view(), name='score_update'),
    path('penilaian/<int:candidate_id>/', ScoreUpdateView.as_view(), name='scores.update'),

    # Calculation
    path('perhitungan/', CalculationView.as_view(), name='calculation_index'),
    path('perhitungan/', CalculationView.as_view(), name='calculation.index'),
]
