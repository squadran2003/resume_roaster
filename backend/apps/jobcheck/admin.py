from django.contrib import admin

from .models import JobCheck


@admin.register(JobCheck)
class JobCheckAdmin(admin.ModelAdmin):
    list_display = ("id", "status", "ghost_risk", "scam_risk", "region", "source", "is_anonymous", "created_at")
    list_filter = ("status", "ghost_risk", "scam_risk", "job_description__source", "region")
    readonly_fields = [f.name for f in JobCheck._meta.fields]
    raw_id_fields = ("user", "job_description")

    @admin.display(description="Source")
    def source(self, obj):
        return obj.job_description.get_source_display()

    @admin.display(boolean=True, description="Anonymous")
    def is_anonymous(self, obj):
        return obj.user_id is None

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("job_description")
