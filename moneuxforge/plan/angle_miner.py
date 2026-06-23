import json

from moneuxforge.llm.client import llm, parse_json_model
from moneuxforge.llm.schemas import Angle, AngleMinerOutput

SYSTEM_PROMPT = """Bạn là growth strategist cho Moneux — app tài chính cá nhân (net worth, nợ, đầu tư, quỹ khẩn cấp, điểm sức khỏe tài chính).
Sinh các ANGLE nội dung chạm nỗi đau, hợp định dạng short-form, KHÔNG hứa làm giàu/lợi nhuận, KHÔNG khoe số tiền.

Mỗi angle phải gắn 1 trong 3 "style":
- "direct_pain": nói thẳng nỗi đau tài chính + Moneux là giải pháp (hợp image_card/score card).
- "indirect_narrative": KHÔNG nhắc app ngay, kể 1 câu chuyện/tình huống đời thường gây đồng cảm (vd: lỡ mua 1 món nhỏ mà cuối tháng âm tiền), Moneux chỉ xuất hiện nhẹ ở cuối như giải pháp — không phán xét nhân vật, đổ lỗi cho "không biết tiền đi đâu" chứ không đổ lỗi hành vi mua sắm. Hợp video_short/video_ai_short/video_stock.
- "listicle": dạng đếm số ("X dấu hiệu...", "X sai lầm..."), slide cuối là CTA nhẹ. Hợp image_carousel.

Trả về JSON: {"angles":[{"id":"kebab-case","pain":"...","hook_seed":"...","style":"direct_pain|indirect_narrative|listicle","format_fit":["video_short","image_carousel"],"region_fit":["VN","JP","US","EU"]}]}
Sinh đa dạng cả 3 style, không chỉ direct_pain. Chỉ JSON, không lời dẫn."""


def mine(region: str, winning_patterns: list[str], n: int, creative_brief: str = "") -> list[Angle]:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"region={region} ; winning_patterns={winning_patterns} ; n={n} ; "
                f"creative_brief={creative_brief or 'none'}"
            ),
        },
    ]
    resp = llm("angle_miner", messages)
    return parse_json_model(AngleMinerOutput, resp.content).angles
