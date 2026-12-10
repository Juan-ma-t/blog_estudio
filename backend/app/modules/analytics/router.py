from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.analytics import service
from app.modules.analytics.schemas import AnalyticsSummaryRead
from app.modules.auth.service import require_admin_role

router = APIRouter(
    prefix="/api/analytics",
    tags=["analytics"],
    dependencies=[Depends(require_admin_role)],
)


@router.get("/summary", response_model=AnalyticsSummaryRead)
def analytics_summary(
    days: int = Query(default=30, ge=7, le=90),
    db: Session = Depends(get_db),
) -> AnalyticsSummaryRead:
    return service.get_analytics_summary(db, days=days)
