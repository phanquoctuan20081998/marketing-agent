from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from moneuxforge.api.deps import get_session
from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.ship.scheduler import enqueue
from moneuxforge.statemachine import InvalidTransitionError, transition
from moneuxforge.worker.jobs import collect_metrics, process_scheduled

router = APIRouter(tags=["ship"])


@router.post("/specs/{spec_id}/schedule")
def schedule(spec_id: str, session: Session = Depends(get_session)):
    spec = session.get(ContentSpec, spec_id)
    if not spec:
        raise HTTPException(status_code=404, detail="spec not found")
    try:
        transition(spec, ContentSpecStatus.scheduled, session=session)
    except InvalidTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return enqueue(spec, session)


@router.post("/jobs/run-now")
def run_now(session: Session = Depends(get_session)):
    process_scheduled(session)
    collect_metrics(session)
    return {"status": "ok"}
