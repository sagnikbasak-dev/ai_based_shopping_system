from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.d1_users import NotificationLog
from app.models.d2_ai import FraudAndAuditLog


def localized_greeting(full_name: str, language: str = "en") -> str:
    """Return a personalized greeting in English, Hindi, or Bengali (SRS 3.2.1 / 3.3.4)."""
    first_name = full_name.strip().split()[0] if full_name.strip() else "Shopper"
    greetings = {
        "en": f"Welcome back, {first_name}! Ready to discover personalized picks?",
        "hi": f"वापसी पर स्वागत है, {first_name}! क्या आप अपने लिए चुने गए उत्पाद देखना चाहेंगे?",
        "bn": f"স্বাগতম, {first_name}! আপনার পছন্দের পণ্যগুলো দেখতে প্রস্তুত?",
    }
    return greetings.get(language, greetings["en"])


def log_notification(
    db: Session,
    *,
    user_id: int,
    channel: str,
    event_type: str,
    title: str,
    message: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> NotificationLog:
    """Persist a simulated SMS, Email, or Push notification event (SRS 4.4)."""
    entry = NotificationLog(
        user_id=user_id,
        channel=channel,
        event_type=event_type,
        title=title,
        message=message,
        status="sent",
        metadata_json=metadata or {},
    )
    db.add(entry)
    return entry


def log_audit(
    db: Session,
    *,
    user_id: Optional[int],
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    severity: str = "info",
    details: Optional[Dict[str, Any]] = None,
) -> FraudAndAuditLog:
    """Record an activity or security/fraud audit log entry in D2."""
    entry = FraudAndAuditLog(
        user_id=user_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        severity=severity,
        details_json=details or {},
        is_resolved=(severity == "info"),
    )
    db.add(entry)
    return entry
