# vendored from _shared/llm_client.py v1.0.0 sha256=9d217974a67956ab856bbfd803a868f75cb988d1f62417cf8e55f5d4db9bb2fa
# SHA-256 is computed over the exact UTF-8 bytes following the vendoring header.
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

from lib.io import canonical, read_json, write_json

PRICES = {
    "google/gemini-2.5-flash-lite": (Decimal("0.10"), Decimal("0.40")),
    "openai/gpt-4.1-nano": (Decimal("0.10"), Decimal("0.40")),
}


class Client:
    def __init__(self, config, cache_dir, usage_path, *, clock=None, transport=urlopen):
        self.config = config
        self.cache_dir = Path(cache_dir)
        self.usage_path = Path(usage_path)
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.transport = transport
        self.cost = Decimal(0)
        self.calls = 0

    def complete(self, messages, mock_reply, *, max_tokens=1500):
        mode = self.config.get("LLM_MODE", "mock")
        model = self.config.get("LLM_MODEL", "google/gemini-2.5-flash-lite")
        if self.calls >= 10:
            raise ValueError("Đã đạt giới hạn 10 lượt gọi")
        if mode not in {"mock", "live", "replay"}:
            raise ValueError("LLM_MODE không hợp lệ")
        if not 1 <= max_tokens <= 1500:
            raise ValueError("Giới hạn token đầu ra phải nằm trong đoạn từ 1 đến 1.500")
        self.calls += 1
        body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0}
        request_data = canonical(body).encode()
        cache = self.cache_dir / (sha256(request_data).hexdigest() + ".json")
        tokens_in = tokens_out = 0
        cost = Decimal(0)
        if mode == "mock":
            reply = mock_reply
        elif mode == "replay":
            if not cache.is_file():
                raise ValueError("Thiếu cache LLM ở chế độ replay")
            cached = read_json(cache)
            reply, tokens_in, tokens_out = cached["reply"], cached["prompt_tokens"], cached["completion_tokens"]
        else:
            if self.config.get("LAB_DENY_NETWORK") == "1":
                raise ValueError("Mạng bị tắt cho phiên này")
            if model not in PRICES:
                raise ValueError("Thiếu đơn giá của model để kiểm ngân sách")
            in_price, out_price = PRICES[model]
            limit = min(Decimal(self.config.get("LLM_MAX_USD", "0.05")), Decimal("0.05"))
            estimate = ((len(request_data) + 256) * in_price + max_tokens * out_price) / 1_000_000
            if self.cost + estimate > limit:
                raise ValueError("Lượt gọi tiếp theo vượt ngân sách LLM")
            token = self.config.get("LLM_API_KEY") or self.config.get("OPENROUTER_API_KEY")
            if not token:
                raise ValueError("Thiếu key cho LLM_MODE=live")
            url = self.config.get("LLM_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
            request = Request(url + "/chat/completions", data=request_data, method="POST",
                              headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
            # Reserve the estimate before the request so retrying a timeout still counts.
            self.cost += estimate
            try:
                with self.transport(request, timeout=30) as response:
                    decoded = json.load(response, parse_float=Decimal)
                reply = decoded["choices"][0]["message"]["content"]
                usage = decoded.get("usage", {})
                tokens_in = usage.get("prompt_tokens", len(request_data))
                tokens_out = usage.get("completion_tokens", max_tokens)
                cost = Decimal(str(usage.get("cost", (tokens_in * in_price + tokens_out * out_price) / 1_000_000)))
                self.cost += cost - estimate
                write_json(cache, {"reply": reply, "prompt_tokens": tokens_in, "completion_tokens": tokens_out})
            except Exception:
                self.log(mode, model, 0, 0, estimate)
                raise ValueError("Lượt gọi LLM thất bại. Kiểm tra trạng thái nhà cung cấp.") from None
        self.log(mode, model, tokens_in, tokens_out, cost)
        return reply

    def log(self, mode, model, tokens_in, tokens_out, cost):
        self.usage_path.parent.mkdir(parents=True, exist_ok=True)
        row = {"call_id": str(uuid4()), "mode": mode, "model": model, "prompt_tokens": tokens_in,
               "completion_tokens": tokens_out, "cost_usd": format(cost, ".9f"),
               "cache_hit": mode == "replay", "ts": self.clock()}
        with self.usage_path.open("a", encoding="utf-8") as stream:
            stream.write(canonical(row) + "\n")
