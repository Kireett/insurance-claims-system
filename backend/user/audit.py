"""Small audit-trail helper shared by business views.

Only business metadata is recorded here; passwords, card numbers and CVV are never logged.
"""
import logging

from .models import AuditLog

logger = logging.getLogger(__name__)


def get_client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip() or None
    return request.META.get("REMOTE_ADDR") or None


def log_action(request, action, target_type="", target_id="", detail=None, actor=None):
    actor = actor or getattr(request, "app_user", None)
    try:
        return AuditLog.objects.create(
            actor=actor,
            actor_name=getattr(actor, "username", "") or "",
            actor_role=getattr(actor, "role", "") or "",
            action=action,
            target_type=target_type,
            target_id=str(target_id or ""),
            detail=detail or {},
            ip_address=get_client_ip(request),
        )
    except Exception:  # Auditing must never expose credentials or break the response path.
        logger.exception("Unable to persist audit log for action %s", action)
        return None
