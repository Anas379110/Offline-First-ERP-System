from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .middleware import get_current_user
from .models import AuditLog

TRACKED_APPS = {"erp"}
SKIP_MODELS = {"AuditLog", "LogEntry"}


def _log(action, instance):
    model = instance._meta
    if model.app_label not in TRACKED_APPS or model.object_name in SKIP_MODELS:
        return
    AuditLog.objects.create(
        user=get_current_user(),
        action=action,
        model=model.object_name,
        object_id=str(instance.pk or ""),
        summary=str(instance)[:280],
    )


@receiver(post_save)
def log_save(sender, created, **kwargs):
    _log(AuditLog.Action.CREATE if created else AuditLog.Action.UPDATE, sender and kwargs["instance"])


@receiver(post_delete)
def log_delete(sender, **kwargs):
    _log(AuditLog.Action.DELETE, kwargs["instance"])
