from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from moneuxforge.api.deps import get_session
from moneuxforge.ship import review_queue
from moneuxforge.statemachine import InvalidTransitionError

router = APIRouter(prefix="/review", tags=["review"])


class RejectRequest(BaseModel):
    reason: str = ""


@router.get("/checkpoint1")
def get_checkpoint1(session: Session = Depends(get_session)):
    return review_queue.list_checkpoint_1(session)


@router.post("/checkpoint1/{spec_id}/approve")
def approve_checkpoint1(spec_id: str, session: Session = Depends(get_session)):
    try:
        return review_queue.approve_checkpoint_1(spec_id, session)
    except InvalidTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/checkpoint1/{spec_id}/reject")
def reject_checkpoint1(spec_id: str, body: RejectRequest, session: Session = Depends(get_session)):
    try:
        return review_queue.reject_checkpoint_1(spec_id, body.reason, session)
    except InvalidTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.get("/checkpoint2")
def get_checkpoint2(session: Session = Depends(get_session)):
    return review_queue.list_checkpoint_2(session)


@router.post("/checkpoint2/{spec_id}/approve")
def approve_checkpoint2(spec_id: str, session: Session = Depends(get_session)):
    try:
        return review_queue.approve_checkpoint_2(spec_id, session)
    except InvalidTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/checkpoint2/{spec_id}/reject")
def reject_checkpoint2(spec_id: str, body: RejectRequest, session: Session = Depends(get_session)):
    try:
        return review_queue.reject_checkpoint_2(spec_id, body.reason, session)
    except InvalidTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))
