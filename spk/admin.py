from django.contrib import admin
from .models import CalculationSetting, Candidate, CandidateScore, Criteria, SubCriteria


class SubCriteriaInline(admin.TabularInline):
    model = SubCriteria
    extra = 0


@admin.register(Criteria)
class CriteriaAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'type', 'target_value', 'target_label', 'order']
    inlines = [SubCriteriaInline]


@admin.register(SubCriteria)
class SubCriteriaAdmin(admin.ModelAdmin):
    list_display = ['criteria', 'name', 'value', 'order']
    list_filter = ['criteria']


class CandidateScoreInline(admin.TabularInline):
    model = CandidateScore
    extra = 0


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'notes']
    inlines = [CandidateScoreInline]


@admin.register(CandidateScore)
class CandidateScoreAdmin(admin.ModelAdmin):
    list_display = ['candidate', 'criteria', 'sub_criteria', 'score_value']
    list_filter = ['criteria', 'candidate']


@admin.register(CalculationSetting)
class CalculationSettingAdmin(admin.ModelAdmin):
    list_display = ['id', 'core_weight', 'secondary_weight', 'updated_at']
