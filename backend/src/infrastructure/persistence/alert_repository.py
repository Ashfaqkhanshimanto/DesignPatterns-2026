from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.persistence.models import AlertRow


class AlertRepository:
    """Save and retrieve greenhouse alerts."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def add(
        self,
        severity: str,
        message: str,
        event_type: str,
        device_id: UUID | None = None,
        location_id: UUID | None = None,
        zone_id: UUID | None = None,
    ) -> AlertRow:
        if severity not in {"info", "warning", "critical"}:
            raise ValueError(f"Invalid alert severity: {severity}")

        alert = AlertRow(
            severity=severity,
            message=message,
            event_type=event_type,
            status="active",
            device_id=device_id,
            location_id=location_id,
            zone_id=zone_id,
        )

        self._db.add(alert)
        self._db.commit()
        self._db.refresh(alert)

        return alert

    def get(self, alert_id: UUID) -> AlertRow | None:
        return self._db.get(AlertRow, alert_id)

    def set_status(self, alert: AlertRow, status: str) -> AlertRow:
        if status not in {"active", "resolved"}:
            raise ValueError(f"Invalid alert status: {status}")

        alert.status = status
        alert.acknowledged_at = (
            datetime.now(timezone.utc)
            if status == "resolved"
            else None
        )

        try:
            self._db.commit()
            self._db.refresh(alert)

            return alert

        except Exception:
            self._db.rollback()
            raise

    def list_recent(
        self,
        status: str = "active",
        limit: int = 50,
        location_id: UUID | None = None,
        zone_id: UUID | None = None,
        since=None,
    ) -> list[AlertRow]:
        statement = select(AlertRow)

        if status != "all":
            statement = statement.where(AlertRow.status == status)

        if location_id is not None:
            statement = statement.where(
                AlertRow.location_id == location_id
            )

        if zone_id is not None:
            statement = statement.where(
                AlertRow.zone_id == zone_id
            )

        if since is not None:
            statement = statement.where(
                AlertRow.created_at >= since
            )

        statement = (
            statement
            .order_by(
                AlertRow.created_at.desc(),
                AlertRow.id.desc(),
            )
            .limit(limit)
        )

        return list(self._db.scalars(statement).all())
