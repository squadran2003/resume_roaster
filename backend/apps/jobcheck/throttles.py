from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class JobCheckThrottle(UserRateThrottle):
    """Per signed-in user, per hour. Anonymous requests are left to AnonJobCheckThrottle."""

    scope = "job_check"

    def get_cache_key(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return None
        return super().get_cache_key(request, view)


class AnonJobCheckThrottle(AnonRateThrottle):
    """Anonymous checks: per IP, per day (sign up to check more)."""

    scope = "job_check_anon"

