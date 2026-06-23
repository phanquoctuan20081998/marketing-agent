import os

from moneuxforge.config import settings
from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.plan import angle_miner, copywriter
from moneuxforge.render.router import render as render_spec
from moneuxforge.ship import review_queue
from moneuxforge.statemachine import transition
from moneuxforge.worker.jobs import collect_metrics, process_scheduled


def test_full_pipeline_image_card(session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "assets_dir", str(tmp_path))

    angle = angle_miner.mine("VN", [], n=1)[0]
    llm_out = copywriter.write(angle, "image_card", "VN", "vi")

    spec = ContentSpec(
        campaign_id="e2e-test",
        region=llm_out.region,
        language=llm_out.language,
        format=llm_out.format,
        angle_id=llm_out.angle_id,
        hook=llm_out.hook,
        core_message=llm_out.core_message,
        cta=llm_out.cta,
        compliance=llm_out.compliance.model_dump(),
        image_plan=llm_out.image_plan.model_dump() if llm_out.image_plan else None,
        status=ContentSpecStatus.planned,
        platform="mock",
    )
    session.add(spec)
    session.commit()
    session.refresh(spec)
    transition(spec, ContentSpecStatus.drafted, session=session)

    spec = review_queue.approve_checkpoint_1(spec.id, session)
    assert spec.status == ContentSpecStatus.approved

    spec = render_spec(spec, session)
    assert spec.status == ContentSpecStatus.rendered
    assert os.path.exists(spec.assets[0]["url"])

    spec = review_queue.approve_checkpoint_2(spec.id, session)
    assert spec.status == ContentSpecStatus.scheduled

    process_scheduled(session)
    collect_metrics(session)
    session.refresh(spec)

    assert spec.status == ContentSpecStatus.posted
    assert spec.metrics["views"] > 0
