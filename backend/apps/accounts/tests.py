from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase, override_settings
from rest_framework.exceptions import NotFound
from rest_framework.test import APIClient, APIRequestFactory

from apps.analysis.models import AnalysisResult, JobDescription
from apps.resumes.models import Resume
from config.brand import BRANDS, get_brand

from .attribution import clean_attribution
from .models import SignupAttribution, User
from .permissions import GhostJobsFeature

REGISTER_URL = "/api/v1/auth/register/"
CONFIG_URL = "/api/v1/auth/config/"
ME_URL = "/api/v1/auth/me/"


def register_payload(**extra):
    return {
        "email": "new@example.com",
        "password": "a-Strong-passw0rd!",
        "password_confirm": "a-Strong-passw0rd!",
        **extra,
    }


@override_settings(CLOUDFLARE_TURNSTILE_SECRET_KEY="")
class SignupAttributionTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_stores_attribution(self):
        resp = self.client.post(REGISTER_URL, register_payload(attribution={
            "utm_source": "reddit",
            "utm_medium": "social",
            "utm_campaign": "launch",
            "referrer_domain": "www.reddit.com",
            "landing_path": "/ats-resume-checker",
            "heard_about": "reddit",
        }), format="json")
        self.assertEqual(resp.status_code, 201)
        attr = User.objects.get(email="new@example.com").signup_attribution
        self.assertEqual(attr.utm_source, "reddit")
        self.assertEqual(attr.referrer_domain, "www.reddit.com")
        self.assertEqual(attr.landing_path, "/ats-resume-checker")
        self.assertEqual(attr.heard_about, "reddit")
        self.assertEqual(attr.signup_method, "email")

    def test_register_without_attribution_creates_empty_record(self):
        resp = self.client.post(REGISTER_URL, register_payload(), format="json")
        self.assertEqual(resp.status_code, 201)
        attr = User.objects.get(email="new@example.com").signup_attribution
        self.assertEqual(attr.utm_source, "")
        self.assertEqual(attr.referrer_domain, "")

    def test_malicious_attribution_never_blocks_signup(self):
        resp = self.client.post(REGISTER_URL, register_payload(attribution={
            "utm_source": "x" * 5000,
            "utm_medium": ["not", "a", "string"],
            "referrer_domain": "https://evil.com/path?email=victim@example.com",
            "landing_path": "/share/abc?token=secret",
            "heard_about": "<script>",
        }), format="json")
        self.assertEqual(resp.status_code, 201)
        attr = User.objects.get(email="new@example.com").signup_attribution
        self.assertEqual(len(attr.utm_source), 100)
        self.assertEqual(attr.utm_medium, "")
        self.assertEqual(attr.referrer_domain, "")  # full URLs rejected: domain only
        self.assertEqual(attr.landing_path, "/share/abc")  # query string dropped
        self.assertEqual(attr.heard_about, "")

    def test_non_dict_attribution_is_ignored(self):
        resp = self.client.post(
            REGISTER_URL, register_payload(attribution="garbage"), format="json"
        )
        self.assertEqual(resp.status_code, 201)

    @override_settings(GOOGLE_OAUTH_CLIENT_ID="test-client")
    def test_google_signup_records_attribution_once(self):
        idinfo = {"email": "g@example.com", "email_verified": True,
                  "given_name": "G", "family_name": "User"}
        with mock.patch(
            "apps.accounts.views.google_id_token.verify_oauth2_token", return_value=idinfo
        ):
            self.client.post("/api/v1/auth/google/", {
                "credential": "tok", "attribution": {"utm_source": "google"},
            }, format="json")
            # Second login must not overwrite first-touch attribution
            self.client.post("/api/v1/auth/google/", {
                "credential": "tok", "attribution": {"utm_source": "other"},
            }, format="json")
        attr = SignupAttribution.objects.get(user__email="g@example.com")
        self.assertEqual(attr.utm_source, "google")
        self.assertEqual(attr.signup_method, "google")


class CleanAttributionTests(TestCase):
    def test_strips_control_characters(self):
        self.assertEqual(clean_attribution({"utm_source": "a\x00b\nc"})["utm_source"], "abc")

    def test_lowercases_valid_domain(self):
        self.assertEqual(
            clean_attribution({"referrer_domain": "News.YCombinator.com"})["referrer_domain"],
            "news.ycombinator.com",
        )

    def test_rejects_relative_landing_path(self):
        self.assertEqual(clean_attribution({"landing_path": "javascript:alert(1)"})["landing_path"], "")


class FeatureFlagTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(email="u@example.com", password="pw-123456789")
        self.staff = User.objects.create_user(
            email="s@example.com", password="pw-123456789", is_staff=True
        )

    def _check_permission(self, user):
        request = APIRequestFactory().get("/")
        request.user = user
        return GhostJobsFeature().has_permission(request, None)

    @override_settings(GHOST_JOBS_ENABLED=False)
    def test_flag_off_hides_feature_from_users(self):
        with self.assertRaises(NotFound):
            self._check_permission(self.user)

    @override_settings(GHOST_JOBS_ENABLED=False)
    def test_flag_off_staff_can_still_use_feature(self):
        self.assertTrue(self._check_permission(self.staff))

    @override_settings(GHOST_JOBS_ENABLED=True)
    def test_flag_on_everyone_can_use_feature(self):
        self.assertTrue(self._check_permission(self.user))

    @override_settings(GHOST_JOBS_ENABLED=False, PAYMENTS_ENABLED=False)
    def test_public_config_exposes_flags_without_auth(self):
        resp = self.client.get(CONFIG_URL)
        self.assertEqual(resp.status_code, 200)
        self.assertIs(resp.data["ghost_jobs_enabled"], False)
        self.assertIs(resp.data["payments_enabled"], False)

    @override_settings(GHOST_JOBS_ENABLED=False)
    def test_me_reports_staff_override(self):
        self.client.force_authenticate(self.staff)
        self.assertIs(self.client.get(ME_URL).data["ghost_jobs_enabled"], True)
        self.client.force_authenticate(self.user)
        self.assertIs(self.client.get(ME_URL).data["ghost_jobs_enabled"], False)


class SiteUrlTests(TestCase):
    @override_settings(SITE_URL="https://callbackhq.com")
    def test_sitemap_and_robots_use_site_url(self):
        sitemap = self.client.get("/sitemap.xml").content.decode()
        robots = self.client.get("/robots.txt").content.decode()
        self.assertIn("<loc>https://callbackhq.com/</loc>", sitemap)
        self.assertNotIn("resume-roaster.com", sitemap)
        self.assertIn("Sitemap: https://callbackhq.com/sitemap.xml", robots)


class BrandTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(email="b@example.com", password="pw-123456789")
        resume = Resume.objects.create(
            user=user, file="x.pdf", original_filename="x.pdf", file_size=1,
            mime_type="application/pdf",
        )
        jd = JobDescription.objects.create(user=user, title="Engineer", raw_text="jd")
        AnalysisResult.objects.create(
            resume=resume, job_description=jd, status="done", match_score=80,
            share_token="brandtok",
        )

    def test_unknown_brand_fails_loudly(self):
        with self.assertRaises(ImproperlyConfigured):
            get_brand("nope")

    def test_default_brand_is_roaster(self):
        self.assertEqual(get_brand(None)["name"], "Resume Roaster")

    @override_settings(BRAND=BRANDS["callback"])
    def test_share_page_uses_brand_name(self):
        html = self.client.get("/share/brandtok/").content.decode()
        self.assertIn("— Callback HQ</title>", html)
        self.assertNotIn("Resume Roaster", html)

    @override_settings(BRAND=BRANDS["callback"])
    def test_score_card_renders_for_each_brand(self):
        resp = self.client.get("/api/v1/analysis/shared/brandtok/image.png")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "image/png")
