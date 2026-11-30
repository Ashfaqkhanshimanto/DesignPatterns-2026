from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from application.alerts.dto import AlertDto
from infrastructure.persistence.alert_repository import AlertRepository
from infrastructure.persistence.session import get_db


router = APIRouter(
    prefix="/api/alerts",
    tags=["alerts"],
)


class AlertStatusUpdate(BaseModel):
    status: Literal["active", "resolved"]


@router.get(
    "",
    response_model=list[AlertDto],
)
def list_alerts(
    status: str = Query(default="active"),
    since: datetime | None = Query(default=None),
    location_id: UUID | None = Query(default=None),
    zone_id: UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[AlertDto]:

    if status not in {"active", "resolved", "all"}:
        raise HTTPException(
            status_code=400,
            detail="Invalid status. Use active, resolved, or all.",
        )

    repository = AlertRepository(db)

    alerts = repository.list_recent(
        status=status,
        since=since,
        location_id=location_id,
        zone_id=zone_id,
        limit=limit,
    )

    return [
        AlertDto.model_validate(alert)
        for alert in alerts
    ]


@router.patch(
    "/{alert_id}",
    response_model=AlertDto,
)
def update_alert(
    alert_id: UUID,
    request: AlertStatusUpdate,
    db: Session = Depends(get_db),
) -> AlertDto:
    repository = AlertRepository(db)

    alert = repository.get(alert_id)

    if alert is None:
        raise HTTPException(
            status_code=404,
            detail=f"Alert {alert_id} was not found.",
        )

    updated = repository.set_status(alert, request.status)

    return AlertDto.model_validate(updated)
