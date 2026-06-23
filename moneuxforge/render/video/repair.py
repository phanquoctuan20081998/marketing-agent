import json

from moneuxforge.llm.client import llm, parse_json_model
from moneuxforge.llm.schemas import RepairResult
from moneuxforge.render.video.assembler import RenderFailedError

SYSTEM_PROMPT = """Render thất bại. Đây là props/template + thông báo lỗi. Sửa TỐI THIỂU để render chạy, giữ nguyên nội dung.
Trả JSON: {"patched_props":{...},"changed":["..."],"reason":"..."}"""


def repair(error: RenderFailedError) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"props={json.dumps(error.props)} ; stderr={error.stderr[-4000:]}"},
    ]
    resp = llm("render_repair", messages)
    result = parse_json_model(RepairResult, resp.content)
    return result.patched_props
