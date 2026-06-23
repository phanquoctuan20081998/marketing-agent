from moneuxforge.llm.client import llm, parse_json_model
from moneuxforge.llm.schemas import QAResult
from moneuxforge.models import ContentSpec

SYSTEM_PROMPT = """Bạn là QA. Kiểm ContentSpec theo checklist, KHÔNG sửa, chỉ chấm.
Checklist: (1) tự nhiên bản địa? (2) hook<=12 từ & chạm đau? (3) không hứa lợi nhuận? (4) không lộ tiền thật? (5) CTA rõ? (6) post_description sẵn để post, cùng ngôn ngữ, không quá dài? (7) image data-card dùng template (không gen-AI cho số)?
Trả JSON: {"pass":true|false,"violations":["..."],"fix_hint":"...","native_score":0-100}"""


def review(spec: ContentSpec) -> QAResult:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"region={spec.region} ; language={spec.language} ; hook={spec.hook} ; "
                f"core_message={spec.core_message} ; cta={spec.cta} ; "
                f"post_description={spec.post_description} ; "
                f"image_plan={spec.image_plan} ; script={spec.script}"
            ),
        },
    ]
    resp = llm("localize_qa", messages)
    return parse_json_model(QAResult, resp.content)
