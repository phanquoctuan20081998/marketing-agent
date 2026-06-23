from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from moneuxforge.api.deps import get_session
from moneuxforge.models import ContentSpec
from moneuxforge.render.image.generative_renderer import QuotaExceededError
from moneuxforge.render.router import render as render_spec
from moneuxforge.render.video.assembler import RenderFailedError

router = APIRouter(prefix="/specs", tags=["render"])


@router.post("/{spec_id}/render")
def render_endpoint(spec_id: str, session: Session = Depends(get_session)):
    spec = session.get(ContentSpec, spec_id)
    if not spec:
        raise HTTPException(status_code=404, detail="spec not found")
    try:
        return render_spec(spec, session)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except RenderFailedError as e:
        # spec is already left at status="repair" by render_spec; surface the
        # failure instead of letting it bubble up as an unhandled 500
        raise HTTPException(status_code=502, detail=f"render failed after self-repair retry: {e.stderr[-500:]}")
    except QuotaExceededError as e:
        raise HTTPException(status_code=429, detail=str(e))
