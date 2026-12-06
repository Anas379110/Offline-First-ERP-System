from rest_framework.routers import DefaultRouter

from .views import AuditLogViewSet, UserViewSet

router = DefaultRouter()
router.register("audit-log", AuditLogViewSet, basename="audit-log")
router.register("users", UserViewSet, basename="user")

urlpatterns = router.urls
