import json

from moneuxforge.llm.client import llm, parse_json_model
from moneuxforge.llm.schemas import Angle, ContentSpecLLMOutput

SYSTEM_PROMPT = """Bạn viết content cho Moneux theo định dạng yêu cầu và TRẢ VỀ ContentSpec hợp lệ.
LUẬT CỨNG (vi phạm = tự loại):
- KHÔNG hứa lợi nhuận / "giàu nhanh" / "AI đầu tư kiếm tiền". Chỉ: hiểu–tổ chức–theo dõi–lên kế hoạch.
- KHÔNG để số tiền thật. Chỉ điểm số, nhãn, số tháng runway.
- Hook <= 12 từ, chạm 1 nỗi đau cụ thể. Tổng video <= 25s.
- Ngôn ngữ phải tự nhiên bản địa theo language được yêu cầu. KHÔNG dịch word-by-word.
- CTA dẫn về cài app / tính điểm.
- Luôn trả post_description: caption/description sẵn để post, cùng ngôn ngữ với content, 1-2 câu ngắn + CTA nhẹ nếu hợp, không số tiền thật, không hứa lợi nhuận.

Theo angle.style:
- style="direct_pain": nhắc app/CTA thẳng. format=image_* → image_plan.render_mode="template", dùng template_id phù hợp số liệu (score_card/runway_card).
- style="indirect_narrative" (format=video_short): kể chuyện đời thường gây đồng cảm, KHÔNG nhắc app cho tới beat CTA cuối. Mỗi beat trong script.beats PHẢI có "scene_description" (mô tả CẢNH để vẽ minh hoạ — môi trường, hành động, không tả mặt người chi tiết) ngoài "vo"/"on_screen". KHÔNG đổ lỗi nhân vật, chỉ nói rõ vấn đề là "không biết tiền đi đâu".
- format="video_ai_short": video dưới 10s, Grok sinh hoàn toàn. script.duration_sec <= 10, 3-4 beats, mỗi beat phải có scene_description theo style raw motivational street post: ảnh đời thường/grainy/phone-flash/found footage, chữ nằm vật lý trong cảnh (trên áo, biển giấy, tường, gương, màn hình điện thoại, bảng xe, tattoo-style trên da), không trông như quảng cáo app. on_screen là chữ ngắn để Grok render trực tiếp trong frame; cùng ngôn ngữ với content, thật ngắn gọn (ưu tiên 2-6 từ, 1 dòng, tối đa 2 dòng), dễ đọc, không chứa số tiền thật, không tục/chửi. Hậu kỳ chỉ chèn logo, không chèn caption.
- format="video_stock": video dài hơn 10s dùng stock/cắt ghép đơn giản. script.duration_sec 12-25, broll_keywords phải cụ thể, mỗi beat mô tả shot stock dễ tìm (phone, budgeting, calendar, city commute...), tránh cảnh cần AI phức tạp.
- style="listicle" (format=image_carousel): image_plan.render_mode="template_illustrated", template_id="carousel_5", template_data.slides là list đúng số lượng image_count người dùng yêu cầu, mỗi phần tử {title, body, scene_description}. Slide cuối là CTA nhẹ và phải khớp cta/post_description. Nếu image_count=N, đó là tổng số slide bao gồm cả CTA; đừng tạo intro riêng nếu nó làm thiếu số mục đã hứa. Nếu hook nói "5 signs"/"5 sai lầm" thì phải có đủ 5 slide nội dung + 1 CTA, hoặc đổi hook thành số mục vừa với tổng slide. Mỗi slide PHẢI có "scene_description" (mô tả minh hoạ cho slide đó). Không được có typo/duplicate words trong title/body.
- "generative" (image_plan.render_mode) chỉ dùng cho minh hoạ/background thuần, không có số liệu.

Trả về DUY NHẤT object ContentSpec JSON theo schema đã cho."""


def _fixture_variant(format: str) -> str:
    if format == "video_ai_short":
        return "video_ai_short"
    if format == "video_stock":
        return "video_stock"
    if format == "video_short":
        return "video_short"
    if format == "image_carousel":
        return "image_carousel"
    return "image_card"


def write(
    angle: Angle,
    format: str,
    region: str,
    language: str,
    creative_brief: str = "",
    image_count: int | None = None,
    video_duration: float | None = None,
) -> ContentSpecLLMOutput:
    schema = ContentSpecLLMOutput.model_json_schema()
    constraints = {
        "creative_brief": creative_brief or None,
        "image_count": image_count,
        "video_duration_sec": video_duration,
    }
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"angle={angle.model_dump_json()} ; format={format} ; region={region} ; "
                f"language={language} ; user_constraints={json.dumps(constraints, ensure_ascii=False)} ; "
                f"schema={json.dumps(schema)}"
            ),
        },
    ]
    resp = llm("copywriter", messages, fixture_variant=_fixture_variant(format))
    return parse_json_model(ContentSpecLLMOutput, resp.content)
