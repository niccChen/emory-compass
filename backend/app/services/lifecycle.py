# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.models import CatalogRecordResponse, LifecycleStatus, OpportunityRecord


EMORY_TIMEZONE = ZoneInfo("America/New_York")
REVERIFICATION_DAYS = 45


def get_current_time() -> datetime:
    return datetime.now(EMORY_TIMEZONE)


def get_lifecycle_status(record: OpportunityRecord, now: datetime | None = None) -> LifecycleStatus:
    """Compute status at read time without changing records or index fingerprints."""
    now = now if now is not None else get_current_time()
    if now.utcoffset() is None:
        raise ValueError("now must include a timezone offset.")
    if record.record_type in {"academic_event", "career_event"}:
        # Event dates are validated by OpportunityRecord before reaching this service.
        if record.event_end is None:
            raise ValueError("Events require event_end.")
        return "expired" if now.astimezone(timezone.utc) >= record.event_end.astimezone(timezone.utc) else "active"
    age_days = (now.astimezone(EMORY_TIMEZONE).date() - record.last_verified_at).days
    return "stale" if age_days > REVERIFICATION_DAYS else "active"


def to_catalog_response(record: OpportunityRecord, now: datetime) -> CatalogRecordResponse:
    return CatalogRecordResponse(**record.model_dump(), lifecycle_status=get_lifecycle_status(record, now))
