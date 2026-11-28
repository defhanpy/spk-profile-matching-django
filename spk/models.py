from decimal import Decimal
from django.db import models


class Criteria(models.Model):
    TYPE_CORE = 'core'
    TYPE_SECONDARY = 'secondary'
    TYPE_CHOICES = [
        (TYPE_CORE, 'Core Factor'),
        (TYPE_SECONDARY, 'Secondary Factor'),
    ]

    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    target_value = models.PositiveSmallIntegerField()
    target_label = models.CharField(max_length=255)
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'criteria'
        ordering = ['order', 'id']
        verbose_name_plural = 'Criteria'

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def is_core(self) -> bool:
        return self.type == self.TYPE_CORE

    def isCore(self) -> bool:
        return self.is_core


class SubCriteria(models.Model):
    criteria = models.ForeignKey(
        Criteria,
        related_name='sub_criteria',
        on_delete=models.CASCADE,
    )
    name = models.CharField(max_length=255)
    value = models.PositiveSmallIntegerField()
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'sub_criteria'
        ordering = ['order', 'id']
        unique_together = ['criteria', 'value']
        verbose_name_plural = 'Sub Criteria'

    def __str__(self):
        return f"{self.criteria.name} - {self.name} ({self.value})"


class Candidate(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'candidates'
        ordering = ['id']

    def __str__(self):
        return f"{self.code} - {self.name}"


class CandidateScore(models.Model):
    candidate = models.ForeignKey(
        Candidate,
        related_name='scores',
        on_delete=models.CASCADE,
    )
    criteria = models.ForeignKey(
        Criteria,
        related_name='candidate_scores',
        on_delete=models.CASCADE,
    )
    sub_criteria = models.ForeignKey(
        SubCriteria,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    score_value = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'candidate_scores'
        ordering = ['id']
        unique_together = ['candidate', 'criteria']

    def __str__(self):
        return f"{self.candidate.name} - {self.criteria.code}: {self.score_value}"


class CalculationSetting(models.Model):
    core_weight = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal('0.60'),
    )
    secondary_weight = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal('0.40'),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'calculation_settings'

    def __str__(self):
        return f"CF: {self.core_weight}, SF: {self.secondary_weight}"

    @classmethod
    def current(cls):
        setting = cls.objects.first()
        if setting is None:
            setting, _ = cls.objects.get_or_create(
                id=1,
                defaults={
                    'core_weight': Decimal('0.60'),
                    'secondary_weight': Decimal('0.40'),
                },
            )
        return setting
