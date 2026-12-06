from django.contrib.auth import get_user_model
from rest_framework import filters, mixins, viewsets

from .models import AuditLog
from .serializers import AuditLogSerializer, UserSerializer


class AuditLogViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Read-only audit trail."""

    queryset = AuditLog.objects.select_related("user")
    serializer_class = AuditLogSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["model", "summary", "user__username"]
    ordering_fields = ["created_at", "id"]


class UserViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Read-only user/role directory; accounts are managed via Django admin."""

    queryset = get_user_model().objects.prefetch_related("groups").order_by("username")
    serializer_class = UserSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["username", "email", "first_name", "last_name"]
