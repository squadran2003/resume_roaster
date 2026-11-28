from django.conf import settings
from rest_framework.exceptions import NotFound
from rest_framework.permissions import BasePermission


def ghost_jobs_enabled_for(user):
    """Ghost-job features are visible when the flag is on, or always for staff."""
    if settings.GHOST_JOBS_ENABLED:
        return True
    return bool(user and user.is_authenticated and user.is_staff)


class GhostJobsFeature(BasePermission):
    """Hide ghost-job endpoints entirely (404, not 403) while the flag is off."""

    def has_permission(self, request, view):
        if not ghost_jobs_enabled_for(request.user):
            raise NotFound()
        return True
