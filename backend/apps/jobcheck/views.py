from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import GhostJobsFeature
from apps.analysis.models import AnalysisResult, JobDescription

from .models import JobCheck
from .serializers import JobCheckCreateSerializer, JobCheckSerializer
from .tasks import run_job_check_task
from .throttles import AnonJobCheckThrottle, JobCheckThrottle


class JobCheckCreateView(APIView):
    """Start a ghost/scam check. Public (anonymous: 1/day per IP), free at launch."""

    permission_classes = [AllowAny, GhostJobsFeature]
    throttle_classes = [JobCheckThrottle, AnonJobCheckThrottle]

    def check_throttles(self, request):
        # Deferred to post(): a typo in the form shouldn't use up an anonymous
        # visitor's one check per day.
        pass

    def post(self, request):
        serializer = JobCheckCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        user = request.user if request.user.is_authenticated else None

        if d.get("analysis_id"):
            if user is None:
                raise NotAuthenticated()
            analysis = get_object_or_404(
                AnalysisResult.objects.select_related("job_description"),
                id=d["analysis_id"], resume__user=user,
            )
            jd = analysis.job_description
            existing = JobCheck.objects.filter(job_description=jd, user=user).exclude(
                status=JobCheck.Status.FAILED
            ).first()
            if existing:
                return Response(JobCheckSerializer(existing).data, status=status.HTTP_200_OK)
            super().check_throttles(request)
            jd.source = d["source"]
            jd.source_url = d["source_url"]
            jd.posted_date = d["posted_date"]
            jd.save(update_fields=["source", "source_url", "posted_date"])
        else:
            super().check_throttles(request)
            jd = JobDescription.objects.create(
                user=user,
                title=d["job_title"],
                company=d["company"],
                raw_text=d["job_description"],
                source=d["source"],
                source_url=d["source_url"],
                posted_date=d["posted_date"],
            )

        check = JobCheck.objects.create(user=user, job_description=jd)
        run_job_check_task.delay(str(check.id))
        return Response(JobCheckSerializer(check).data, status=status.HTTP_202_ACCEPTED)


class JobCheckDetailView(APIView):
    """Poll a check. Signed-in users' checks are private; anonymous ones are
    readable by their unguessable UUID."""

    permission_classes = [AllowAny, GhostJobsFeature]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "job_check_poll"

    def get(self, request, pk):
        check = get_object_or_404(JobCheck.objects.select_related("job_description"), id=pk)
        if check.user_id is not None and check.user_id != request.user.id:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(JobCheckSerializer(check).data)


def job_check_summary_for(analysis, user):
    """Latest check of an analysis' JD by this user (None if never checked).
    Callers must gate on ghost_jobs_enabled_for(user)."""
    check = JobCheck.objects.filter(job_description_id=analysis.job_description_id, user=user).first()
    return JobCheckSerializer(check).data if check else None
