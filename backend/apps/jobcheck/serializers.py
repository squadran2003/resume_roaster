from datetime import date, timedelta

from rest_framework import serializers

from apps.analysis.models import JobDescription

from . import rules
from .models import JobCheck


class JobCheckCreateSerializer(serializers.Serializer):
    # Either paste a job description, or (signed in) check the JD of an existing analysis.
    job_description = serializers.CharField(min_length=100, max_length=20000, required=False)
    analysis_id = serializers.UUIDField(required=False)
    source = serializers.ChoiceField(choices=JobDescription.Source.choices)
    source_url = serializers.URLField(max_length=500, required=False, allow_blank=True, default="")
    posted_date = serializers.DateField(required=False, allow_null=True, default=None)
    job_title = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    company = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def validate_source_url(self, value):
        # Stored for later verification phases; never fetched here.
        if value and not value.lower().startswith(("https://", "http://")):
            raise serializers.ValidationError("Enter an http(s) link.")
        return value

    def validate_posted_date(self, value):
        if value is None:
            return value
        if value > date.today() + timedelta(days=1):
            raise serializers.ValidationError("Posted date can't be in the future.")
        if value < date(2000, 1, 1):
            raise serializers.ValidationError("Enter a valid posted date.")
        return value

    def validate(self, attrs):
        has_text = bool(attrs.get("job_description"))
        has_analysis = bool(attrs.get("analysis_id"))
        if has_text == has_analysis:
            raise serializers.ValidationError(
                "Provide either a job description or an analysis, not both."
                if has_text else "Paste the job description to check."
            )
        return attrs


class JobCheckSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job_description.title", read_only=True)
    company = serializers.CharField(source="job_description.company", read_only=True)
    source = serializers.CharField(source="job_description.source", read_only=True)
    posted_date = serializers.DateField(source="job_description.posted_date", read_only=True)
    location_hint = serializers.CharField(source="job_description.location_hint", read_only=True)
    report_links = serializers.SerializerMethodField()
    red_flags = serializers.SerializerMethodField()

    class Meta:
        model = JobCheck
        fields = [
            "id",
            "status",
            "ghost_risk",
            "ghost_score",
            "scam_risk",
            "scam_score",
            "red_flags",
            "green_flags",
            "questions_to_ask",
            "region",
            "location_hint",
            "report_links",
            "job_title",
            "company",
            "source",
            "posted_date",
            "error_message",
            "created_at",
            "completed_at",
        ]
        read_only_fields = fields

    def get_red_flags(self, obj):
        # Strongest first; "origin" (rule vs AI) is internal.
        flags = sorted(obj.red_flags or [], key=lambda f: -f.get("weight", 0))
        return [{k: f.get(k) for k in ("type", "signal", "quote", "weight")} for f in flags]

    def get_report_links(self, obj):
        if obj.scam_risk in (JobCheck.Risk.MEDIUM, JobCheck.Risk.HIGH):
            return rules.report_links(obj.region)
        return []
