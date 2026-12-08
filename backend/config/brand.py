"""Brand profiles for server-rendered output (share pages, score-card images).

Mirrors frontend/src/config/brands.js. Selected with the BRAND env var
(roaster | callback); keep it in sync with the frontend's VITE_BRAND.
"""
from django.core.exceptions import ImproperlyConfigured

BRANDS = {
    "roaster": {
        "key": "roaster",
        "name": "Resume Roaster",
        "default_site_url": "https://resume-roaster.com",
        # Score card (1200x630 PNG): accent on a dark vertical gradient.
        "card_accent": "#E64A19",
        "card_gradient": ((13, 13, 26), (28, 65, 122)),
    },
    "callback": {
        "key": "callback",
        "name": "Callback HQ",
        "default_site_url": "https://callbackhq.com",
        # Light teal: the brand teal (#0F766E) is too dark on the navy card.
        "card_accent": "#2DD4BF",
        "card_gradient": ((7, 19, 31), (15, 59, 74)),
    },
}


def get_brand(key):
    try:
        return BRANDS[key or "roaster"]
    except KeyError:
        raise ImproperlyConfigured(
            f"Unknown BRAND {key!r}. Expected one of: {', '.join(BRANDS)}"
        ) from None
