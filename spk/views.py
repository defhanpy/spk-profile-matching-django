import re
from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from .forms import CandidateForm
from .models import CalculationSetting, Candidate, CandidateScore, Criteria, SubCriteria
from .services import ProfileMatchingReportService, ProfileMatchingService


class DashboardView(View):
    def get(self, request):
        service = ProfileMatchingReportService()
        context = service.build()
        return render(request, 'dashboard.html', context)


class CriteriaListView(View):
    def get(self, request):
        criteria = Criteria.objects.prefetch_related('sub_criteria').order_by('order', 'id')
        setting = CalculationSetting.current()
        return render(request, 'criteria/index.html', {
            'criteria': criteria,
            'setting': setting,
        })


class UpdateSettingView(View):
    def post(self, request):
        core_raw = request.POST.get('core_weight', '').strip()
        sec_raw = request.POST.get('secondary_weight', '').strip()

        if not core_raw or not sec_raw:
            messages.error(request, 'Bobot Core Factor dan Secondary Factor wajib diisi.')
            return redirect('criteria_index')

        try:
            core = float(core_raw)
            sec = float(sec_raw)
        except ValueError:
            messages.error(request, 'Bobot Core Factor dan Secondary Factor harus berupa angka.')
            return redirect('criteria_index')

        if not (0.0 <= core <= 1.0) or not (0.0 <= sec <= 1.0):
            messages.error(request, 'Bobot harus berada dalam rentang 0 sampai 1.')
            return redirect('criteria_index')

        if abs(round(core + sec, 2) - 1.0) > 0.0001:
            messages.error(request, 'Total bobot Core Factor dan Secondary Factor harus 100% (1.00).')
            return redirect('criteria_index')

        CalculationSetting.objects.update_or_create(
            id=1,
            defaults={
                'core_weight': Decimal(str(round(core, 2))),
                'secondary_weight': Decimal(str(round(sec, 2))),
            },
        )
        messages.success(request, 'Pengaturan bobot CF/SF berhasil diperbarui.')
        return redirect('criteria_index')


class UpdateCriteriaView(View):
    def post(self, request, pk):
        criteria = get_object_or_404(Criteria, pk=pk)

        target_value_raw = request.POST.get('target_value', '').strip()
        criteria_type = request.POST.get('type', '').strip()

        if not target_value_raw:
            messages.error(request, 'Nilai standar (target) wajib dipilih.')
            return redirect('criteria_index')

        if not criteria_type:
            messages.error(request, 'Tipe faktor wajib dipilih.')
            return redirect('criteria_index')

        if criteria_type not in (Criteria.TYPE_CORE, Criteria.TYPE_SECONDARY):
            messages.error(request, 'Tipe faktor harus Core Factor atau Secondary Factor.')
            return redirect('criteria_index')

        try:
            target_val = int(target_value_raw)
        except ValueError:
            messages.error(request, 'Nilai standar (target) harus berupa angka.')
            return redirect('criteria_index')

        sub_criteria = criteria.sub_criteria.filter(value=target_val).first()
        if not sub_criteria:
            messages.error(request, 'Nilai standar harus salah satu sub kriteria pada kriteria ini.')
            return redirect('criteria_index')

        criteria.target_value = sub_criteria.value
        criteria.target_label = sub_criteria.name
        criteria.type = criteria_type
        criteria.save()

        messages.success(request, f'Kriteria {criteria.name} berhasil diperbarui.')
        return redirect('criteria_index')


class UpdateSubCriteriaView(View):
    def post(self, request, pk):
        sub_criteria = get_object_or_404(SubCriteria, pk=pk)
        criteria = sub_criteria.criteria

        name = request.POST.get('name', '').strip()
        val_raw = request.POST.get('value', '').strip()

        if not name:
            messages.error(request, 'Nama / label rentang wajib diisi.')
            return redirect('criteria_index')

        if len(name) > 255:
            messages.error(request, 'Nama / label rentang maksimal 255 karakter.')
            return redirect('criteria_index')

        if not val_raw:
            messages.error(request, 'Nilai skala wajib diisi.')
            return redirect('criteria_index')

        try:
            val = int(val_raw)
        except ValueError:
            messages.error(request, 'Nilai skala harus berupa angka.')
            return redirect('criteria_index')

        if not (1 <= val <= 5):
            messages.error(request, 'Nilai skala harus antara 1 sampai 5.')
            return redirect('criteria_index')

        if SubCriteria.objects.filter(criteria=criteria, value=val).exclude(pk=sub_criteria.pk).exists():
            messages.error(request, 'Nilai skala sudah dipakai sub kriteria lain pada kriteria ini.')
            return redirect('criteria_index')

        old_val = sub_criteria.value
        is_active_target = criteria.target_value == old_val

        with transaction.atomic():
            sub_criteria.name = name
            sub_criteria.value = val
            sub_criteria.save()

            CandidateScore.objects.filter(sub_criteria=sub_criteria).update(score_value=val)

            if is_active_target:
                criteria.target_value = val
                criteria.target_label = name
                criteria.save()

        messages.success(request, 'Sub kriteria berhasil diperbarui.')
        return redirect('criteria_index')


class CandidateListView(View):
    def get(self, request):
        candidates = Candidate.objects.annotate(scores_count=Count('scores')).order_by('id')
        return render(request, 'candidates/index.html', {'candidates': candidates})


class CandidateCreateView(View):
    def get(self, request):
        form = CandidateForm()
        return render(request, 'candidates/form.html', {'form': form, 'candidate': None})

    def post(self, request):
        form = CandidateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Kandidat berhasil ditambahkan.')
            return redirect('candidate_index')
        for err_list in form.errors.values():
            for err in err_list:
                messages.error(request, err)
        return render(request, 'candidates/form.html', {'form': form, 'candidate': None}, status=400)


class CandidateUpdateView(View):
    def get(self, request, pk):
        candidate = get_object_or_404(Candidate, pk=pk)
        form = CandidateForm(instance=candidate)
        return render(request, 'candidates/form.html', {'form': form, 'candidate': candidate})

    def post(self, request, pk):
        candidate = get_object_or_404(Candidate, pk=pk)
        form = CandidateForm(request.POST, instance=candidate)
        if form.is_valid():
            form.save()
            messages.success(request, 'Kandidat berhasil diperbarui.')
            return redirect('candidate_index')
        for err_list in form.errors.values():
            for err in err_list:
                messages.error(request, err)
        return render(request, 'candidates/form.html', {'form': form, 'candidate': candidate}, status=400)


class CandidateDeleteView(View):
    def post(self, request, pk):
        candidate = get_object_or_404(Candidate, pk=pk)
        candidate.delete()
        messages.success(request, 'Kandidat berhasil dihapus.')
        return redirect('candidate_index')


class ScoreListView(View):
    def get(self, request):
        criteria = Criteria.objects.prefetch_related('sub_criteria').order_by('order', 'id')
        candidates = Candidate.objects.prefetch_related('scores__sub_criteria').order_by('id')
        return render(request, 'scores/index.html', {
            'criteria': criteria,
            'candidates': candidates,
        })


class ScoreUpdateView(View):
    def post(self, request, candidate_id):
        candidate = get_object_or_404(Candidate, pk=candidate_id)
        all_criteria = list(Criteria.objects.prefetch_related('sub_criteria').order_by('order', 'id'))

        # Parse submitted scores from request.POST
        # Can be scores[<criteria_id>] or scores_<criteria_id>
        submitted_scores = {}
        for key, value in request.POST.items():
            match = re.match(r'^scores\[(\d+)\]$', key)
            if match and str(value).strip():
                try:
                    submitted_scores[int(match.group(1))] = int(str(value).strip())
                except ValueError:
                    pass
            elif key.startswith('scores_') and str(value).strip():
                try:
                    crit_id = int(key.split('_', 1)[1])
                    submitted_scores[crit_id] = int(str(value).strip())
                except ValueError:
                    pass

        # Check if all criteria are filled
        missing_criteria = [crit for crit in all_criteria if crit.id not in submitted_scores]
        if missing_criteria:
            messages.error(request, 'Seluruh kriteria wajib dinilai.')
            return redirect('score_index')

        # Validate that each sub_criteria belongs to its criterion
        resolved_subs = {}
        for crit in all_criteria:
            sub_id = submitted_scores[crit.id]
            sub = crit.sub_criteria.filter(id=sub_id).first()
            if not sub:
                messages.error(request, f'Sub kriteria untuk kriteria {crit.name} tidak valid.')
                return redirect('score_index')
            resolved_subs[crit.id] = sub

        with transaction.atomic():
            for crit in all_criteria:
                sub = resolved_subs[crit.id]
                CandidateScore.objects.update_or_create(
                    candidate=candidate,
                    criteria=crit,
                    defaults={
                        'sub_criteria': sub,
                        'score_value': sub.value,
                    },
                )

        messages.success(request, f'Penilaian {candidate.name} berhasil disimpan.')
        return redirect('score_index')


class CalculationView(View):
    def get(self, request):
        service = ProfileMatchingReportService()
        context = service.build()
        context['gapWeightTable'] = ProfileMatchingService.GAP_WEIGHTS
        context['gapDescriptions'] = ProfileMatchingService.GAP_DESCRIPTIONS
        return render(request, 'calculation/index.html', context)
