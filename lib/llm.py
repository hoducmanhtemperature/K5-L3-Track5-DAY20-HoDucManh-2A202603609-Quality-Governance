from contextlib import contextmanager, nullcontext
from decimal import Decimal
import re
from urllib.parse import urlsplit
from urllib.request import urlopen

from lib.llm_client import PRICES, Client
from lib.paths import FIXTURES, ROOT
from run import lab_env

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
# Qwen3 vẫn trả khối <think> rỗng khi đã tắt suy luận, nên bỏ đúng khối mở đầu.
THINK = re.compile(r"\A\s*<think>.*?</think>\s*", re.DOTALL)


def is_local(base_url):
    return urlsplit(base_url).hostname in LOCAL_HOSTS


def no_think(messages):
    """Thêm soft switch /no_think vào tin nhắn user cuối, không sửa danh sách của người gọi.
    Áp dụng cho mọi chế độ để khóa cache của replay khớp với lượt gọi live.
    """
    for index in range(len(messages) - 1, -1, -1):
        if messages[index].get("role") == "user":
            patched = list(messages)
            patched[index] = messages[index] | {"content": messages[index]["content"] + " /no_think"}
            return patched
    return messages


@contextmanager
def local_price(model):
    """Đơn giá 0 chỉ trong một lượt gọi tới host cục bộ, rồi trả PRICES về như cũ.
    Nhờ vậy lượt gọi từ xa sau đó vẫn bị chặn khi model chưa có đơn giá.
    """
    missing = model not in PRICES
    saved = PRICES.get(model)
    PRICES[model] = (Decimal(0), Decimal(0))
    try:
        yield
    finally:
        if missing:
            PRICES.pop(model, None)
        else:
            PRICES[model] = saved


def draft(messages, out, *, transport=None):
    config = lab_env(ROOT)
    model = config.get("LLM_MODEL", "google/gemini-2.5-flash-lite")
    base_url = config.get("LLM_BASE_URL", "https://openrouter.ai/api/v1")
    if model.startswith("qwen3"):
        messages = no_think(messages)
    # Cần khai báo rõ LLM_PROVIDER=ollama: gateway Day 23 cũng chạy ở loopback nhưng chuyển tiếp
    # tới provider tính phí, nên host cục bộ thôi chưa đủ để coi lượt gọi là miễn phí.
    local = (config.get("LLM_MODE") == "live" and config.get("LLM_PROVIDER") == "ollama"
             and is_local(base_url))
    if local:
        # Ollama bỏ qua key. Không rơi về OPENROUTER_API_KEY để key thật không đi tới endpoint cục bộ.
        config = config | {"LLM_API_KEY": config.get("LLM_API_KEY") or "ollama", "OPENROUTER_API_KEY": ""}
    client = Client(config, ROOT / ".cache/llm", out / "llm_usage.jsonl",
                    transport=transport or urlopen)
    mock = (FIXTURES / "s5/draft.mock.odcs.yaml").read_text(encoding="utf-8")
    with local_price(model) if local else nullcontext():
        reply = client.complete(messages, mock)
    return THINK.sub("", reply)
