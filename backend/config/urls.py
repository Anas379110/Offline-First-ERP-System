from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health(_request):
    return JsonResponse({"status": "ok", "service": "offline-erp-api"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health),
    path("api/v1/auth/", include("core.auth_urls")),
    path("api/v1/", include("core.urls")),
    path("api/v1/", include("erp.urls")),
]
