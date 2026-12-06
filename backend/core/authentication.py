from rest_framework_simplejwt.authentication import JWTAuthentication

from .middleware import set_current_user


class AuditingJWTAuthentication(JWTAuthentication):
    """JWT auth that also records the user for the audit-log signals."""

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is not None:
            set_current_user(result[0])
        return result
