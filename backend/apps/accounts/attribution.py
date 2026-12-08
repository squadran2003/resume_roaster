"""Sanitise client-supplied signup attribution.

Attribution is best-effort marketing data: malformed values are dropped or
truncated, and must never cause a registration to fail.
"""
import re

from .models import SignupAttribution

_UTM_KEYS = ("utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_PATH_RE = re.compile(r"^/[A-Za-z0-9\-._~/%]*$")


def _clean_str(value, max_len):
    if not isinstance(value, str):
        return ""
    return _CONTROL_RE.sub("", value).strip()[:max_len]


def clean_attribution(raw):
    """Return a dict of safe SignupAttribution field values from untrusted input."""
    if not isinstance(raw, dict):
        return {}

    cleaned = {key: _clean_str(raw.get(key), 100) for key in _UTM_KEYS}

    domain = _clean_str(raw.get("referrer_domain"), 253).lower()
    cleaned["referrer_domain"] = domain if _DOMAIN_RE.match(domain) else ""

    path = _clean_str(raw.get("landing_path"), 200).split("?")[0].split("#")[0]
    cleaned["landing_path"] = path if _PATH_RE.match(path) else ""

    heard = _clean_str(raw.get("heard_about"), 20)
    cleaned["heard_about"] = heard if heard in SignupAttribution.HeardAbout.values else ""

    return cleaned


def record_attribution(user, raw, signup_method="email"):
    """Store first-touch attribution for a newly created user (no-op if one exists)."""
    SignupAttribution.objects.get_or_create(
        user=user,
        defaults={**clean_attribution(raw), "signup_method": signup_method},
    )
