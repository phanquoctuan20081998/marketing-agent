from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from moneuxforge.api.deps import get_session
from moneuxforge.models import ContentSpec

router = APIRouter(prefix="/specs", tags=["specs"])


@router.get("/{spec_id}")
def get_spec(spec_id: str, session: Session = Depends(get_session)):
    spec = session.get(ContentSpec, spec_id)
    if not spec:
        raise HTTPException(status_code=404, detail="spec not found")
    return spec


@router.get("")
def list_specs(
    status: str | None = None,
    region: str | None = None,
    campaign_id: str | None = None,
    session: Session = Depends(get_session),
):
    query = select(ContentSpec)
    if status:
        query = query.where(ContentSpec.status == status)
    if region:
        query = query.where(ContentSpec.region == region)
    if campaign_id:
        query = query.where(ContentSpec.campaign_id == campaign_id)
    return list(session.exec(query))
