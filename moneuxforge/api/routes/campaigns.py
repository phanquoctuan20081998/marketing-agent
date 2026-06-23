from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from moneuxforge.api.deps import get_session
from moneuxforge.plan.campaign_planner import plan_campaign

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


class PlanRequest(BaseModel):
    region_weights: dict[str, float]
    n: int


@router.post("/{campaign_id}/plan")
def plan(campaign_id: str, body: PlanRequest, session: Session = Depends(get_session)):
    specs = plan_campaign(campaign_id, body.region_weights, body.n, session)
    return [{"id": s.id, "status": s.status, "format": s.format, "region": s.region} for s in specs]
