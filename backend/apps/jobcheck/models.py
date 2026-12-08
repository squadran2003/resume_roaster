import uuid

from django.conf import settings
from django.db import models

from apps.analysis.models import JobDescription


class JobCheck(models.Model):
    """Ghost-job and scam risk signals for one job description.

    Ghost (real company, no intent to hire) and scam (fraud) are separate
    verdicts and are never merged into one score.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    class Risk(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    # UUID ids are unguessable: anonymous checks are readable by id alone.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_checks",
        null=True,
        blank=True,
        help_text="Null for anonymous checks",
    )
    job_description = models.ForeignKey(
        JobDescription, on_delete=models.CASCADE, related_name="job_checks"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    ghost_risk = models.CharField(max_length=10, choices=Risk.choices, blank=True)
    ghost_score = models.PositiveSmallIntegerField(null=True, blank=True, help_text="0-100")
    scam_risk = models.CharField(max_length=10, choices=Risk.choices, blank=True)
    scam_score = models.PositiveSmallIntegerField(null=True, blank=True, help_text="0-100")
    red_flags = models.JSONField(
        default=list, blank=True,
        help_text='[{"type": "ghost"|"scam", "signal": str, "quote": str, "weight": int, "origin": "rule"|"ai"}]',
    )
    green_flags = models.JSONField(
        default=list, blank=True,
        help_text='[{"type": "ghost"|"scam", "signal": str, "quote": str}]',
    )
    questions_to_ask = models.JSONField(default=list, blank=True)
    region = models.CharField(
        max_length=10, blank=True,
        help_text='ISO country code, optionally with subdivision, e.g. "US-CO", "DE"',
    )

    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"JobCheck {self.id} [{self.status}]"
