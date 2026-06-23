from moneuxforge.llm.client import llm, parse_json_model
from moneuxforge.llm.schemas import ArtDirectorOutput

SYSTEM_PROMPT = """Viết 1 prompt cho model sinh ảnh minh hoạ cho content Moneux.
Phong cách BẮT BUỘC: raw motivational street post, ảnh thật/grainy/found footage/phone-flash, typography mạnh và ngắn nằm vật lý trong cảnh: viết tay trên bảng giấy, in trên áo, hiện trên điện thoại giơ trước camera, viết trên gương/tường, bảng sau xe, hoặc tattoo-style trên da. Cảm giác như một post Instagram đáng lưu: đời thường, hơi thô, tối, tương phản cao, bố cục không quá hoàn hảo, cảm xúc trực diện.
Không dùng số tiền thật, không logo thật, không hứa lợi nhuận, không tục/chửi, không copy trực tiếp bất kỳ creator hay post cụ thể nào. Tránh flat 2D app illustration, dashboard fintech, corporate stock photo, ảnh quảng cáo bóng bẩy.
Bảng màu ưu tiên: black, white, charcoal, gray, muted skin tones, occasional harsh flash, small red/orange accent nếu cần; không dùng xanh tài chính generic.
Trả JSON: {"gen_prompt":"...","negative":"...","aspect_ratio":"...","model_hint":"flash-image|nano-banana-pro"}"""


def direct(scene_description: str, aspect_ratio: str = "4:5") -> ArtDirectorOutput:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"scene={scene_description} ; aspect_ratio={aspect_ratio}"},
    ]
    resp = llm("image_art_director", messages)
    return parse_json_model(ArtDirectorOutput, resp.content)
