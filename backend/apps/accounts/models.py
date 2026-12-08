from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    # Kept for future subscription tiers
    subscription_tier = models.CharField(
        max_length=20,
        default="free",
        choices=[("free", "Free"), ("pro", "Pro")],
    )
    credits_remaining = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile({self.user.email})"


class SignupAttribution(models.Model):
    """First-touch marketing attribution captured at signup.

    Contains no PII: UTM tags, the referring *domain* only (never a full URL),
    and the landing path without its query string.
    """

    class HeardAbout(models.TextChoices):
        SEARCH = "search", "Search engine"
        LINKEDIN = "linkedin", "LinkedIn"
        REDDIT = "reddit", "Reddit"
        TIKTOK = "tiktok", "TikTok"
        YOUTUBE = "youtube", "YouTube"
        FRIEND = "friend", "Friend or colleague"
        AI_ASSISTANT = "ai_assistant", "AI assistant (ChatGPT, Claude, etc.)"
        OTHER = "other", "Other"

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="signup_attribution"
    )
    utm_source = models.CharField(max_length=100, blank=True)
    utm_medium = models.CharField(max_length=100, blank=True)
    utm_campaign = models.CharField(max_length=100, blank=True)
    utm_term = models.CharField(max_length=100, blank=True)
    utm_content = models.CharField(max_length=100, blank=True)
    referrer_domain = models.CharField(max_length=253, blank=True)
    landing_path = models.CharField(max_length=200, blank=True)
    heard_about = models.CharField(max_length=20, choices=HeardAbout.choices, blank=True)
    signup_method = models.CharField(
        max_length=10, choices=[("email", "Email"), ("google", "Google")], default="email"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Attribution({self.utm_source or self.referrer_domain or 'direct'})"
