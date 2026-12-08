from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Profile, SignupAttribution, User


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False


class SignupAttributionInline(admin.StackedInline):
    model = SignupAttribution
    can_delete = False
    readonly_fields = [f.name for f in SignupAttribution._meta.fields if f.name != "id"]


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["-date_joined"]
    list_display = ["email", "date_joined", "is_active", "is_staff"]
    list_filter = ["is_active", "is_staff", "date_joined"]
    search_fields = ["email"]
    inlines = [ProfileInline, SignupAttributionInline]

    # AbstractUser with no username — override fieldsets
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "password1", "password2")}),
    )


@admin.register(SignupAttribution)
class SignupAttributionAdmin(admin.ModelAdmin):
    """'Where do signups come from?' — filter by source/medium/channel."""
    list_display = ["created_at", "signup_method", "utm_source", "utm_medium",
                    "utm_campaign", "referrer_domain", "landing_path", "heard_about"]
    list_filter = ["signup_method", "heard_about", "utm_source", "utm_medium",
                   "referrer_domain", "created_at"]
    date_hierarchy = "created_at"
    readonly_fields = [f.name for f in SignupAttribution._meta.fields]

    def has_add_permission(self, request):
        return False
