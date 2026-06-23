from fastapi import APIRouter, Depends
from sqlmodel import Session

from moneuxforge.api.deps import get_session
from moneuxforge.ship.analytics.analyst import analyze

router = APIRouter(prefix="/campaigns", tags=["analytics"])


@router.post("/{campaign_id}/analyze")
def analyze_campaign(campaign_id: str, session: Session = Depends(get_session)):
    return analyze(campaign_id, session)
