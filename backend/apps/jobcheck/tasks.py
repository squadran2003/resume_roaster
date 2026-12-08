import logging

import sentry_sdk
from celery import shared_task
from django.utils import timezone

from apps.analysis.ai_service import MAX_JD_CHARS, run_job_check, sanitize_text
from apps.analysis.tasks import _safe_error_message

from . import rules
from .models import JobCheck

logger = logging.getLogger(__name__)


def evaluate(jd, ai_data: dict) -> dict:
    """Merge deterministic rules with validated AI output into JobCheck fields."""
    text = jd.raw_text
    # The model saw the sanitized text, so accept quotes found in either version.
    haystacks = (text, sanitize_text(text, MAX_JD_CHARS))

    region = rules.normalize_region(ai_data.get("country_code"), ai_data.get("subdivision_code"))
    red = rules.run_rules(text, posted_date=jd.posted_date)
    if not rules.has_salary(text) and ai_data.get("has_salary") is not True:
        red.append(rules.salary_flag(region))
    red = rules.merge_ai_flags(red, ai_data.get("red_flags"), *haystacks)
    green = rules.clean_green_flags(ai_data.get("green_flags"), *haystacks)

    ghost_score, ghost_risk = rules.score(red, green, rules.GHOST)
    scam_score, scam_risk = rules.score(red, green, rules.SCAM)
    return {
        "region": region,
        "location_hint": str(ai_data.get("location_hint") or "").strip()[:255],
        "red_flags": red,
        "green_flags": green,
        "questions_to_ask": rules.clean_questions(ai_data.get("questions_to_ask")),
        "ghost_score": ghost_score,
        "ghost_risk": ghost_risk,
        "scam_score": scam_score,
        "scam_risk": scam_risk,
    }


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def run_job_check_task(self, check_id: str):
    try:
        check = JobCheck.objects.select_related("job_description").get(id=check_id)
    except JobCheck.DoesNotExist:
        logger.error("JobCheck %s not found — task aborted", check_id)
        return

    check.status = JobCheck.Status.PROCESSING
    check.save(update_fields=["status"])
    jd = check.job_description

    try:
        result = evaluate(jd, run_job_check(jd.raw_text, jd.get_source_display() if jd.source else ""))
    except Exception as exc:
        sentry_sdk.capture_exception(exc)
        logger.exception("Job check task failed for %s", check_id)
        check.status = JobCheck.Status.FAILED
        check.error_message = _safe_error_message(exc)
        check.save(update_fields=["status", "error_message"])
        return

    if result["location_hint"] and not jd.location_hint:
        jd.location_hint = result["location_hint"]
        jd.save(update_fields=["location_hint"])
    for field in ("region", "red_flags", "green_flags", "questions_to_ask",
                  "ghost_score", "ghost_risk", "scam_score", "scam_risk"):
        setattr(check, field, result[field])
    check.status = JobCheck.Status.DONE
    check.completed_at = timezone.now()
    check.save()
