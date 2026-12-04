from hashlib import sha256
from importlib.metadata import version
import re
import sys

from lib.db import database
from lib.hashing import manifest_errors
from lib.paths import ROOT
from run import expected_versions


def test_versions_pinned():
    for name, pin in expected_versions(ROOT).items():
        assert version(name) == pin, f"Gói {name} phải dùng phiên bản {pin}"


def test_python_version():
    assert (3, 11) <= sys.version_info[:2] < (3, 14), "Dùng Python trong dải hỗ trợ"


def test_data_hashes():
    assert not manifest_errors(ROOT, ROOT / "data/SHA256SUMS"), "Dữ liệu phải khớp SHA-256"


def test_duckdb_select_one():
    with database() as con:
        assert con.execute("SELECT 1").fetchone() == (1,), "Không đọc được kết quả SELECT 1"


def test_work_dir_writable(tmp_path):
    target = tmp_path / "probe"
    target.write_bytes(b"ok")
    assert target.read_bytes() == b"ok", "Cần quyền ghi workspace"


def test_vendored_shared_headers():
    for name in ("orders_gen", "runevent", "llm_client"):
        header, body = (ROOT / "lib" / f"{name}.py").read_bytes().split(b"\n", 1)
        match = re.fullmatch(rb"# vendored from _shared/\S+ v1\.0\.0 sha256=([a-f0-9]{64})", header)
        assert match and match[1].decode() == sha256(body).hexdigest(), f"Sai SHA-256 của {name}"


def test_ollama_local_draft(monkeypatch, tmp_path):
    """Đường Qwen3 cục bộ qua Ollama: không cần mạng, không cần key, đơn giá 0."""
    import json
    from io import BytesIO
    from contextlib import contextmanager

    from lib import llm

    sent = []

    @contextmanager
    def fake_transport(request, timeout=None):
        sent.append(request)
        payload = {"choices": [{"message": {"content": "<think>\n\n</think>\n\nkind: DataContract"}}],
                   "usage": {"prompt_tokens": 11, "completion_tokens": 5}}
        yield BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(llm, "ROOT", tmp_path)
    monkeypatch.setenv("LLM_MODE", "live")
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("LLM_MODEL", "qwen3:1.7b")
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    monkeypatch.delenv("LAB_DENY_NETWORK", raising=False)

    out = tmp_path / "out"
    reply = llm.draft([{"role": "user", "content": "Soạn hợp đồng"}], out, transport=fake_transport)

    assert reply == "kind: DataContract", "Phải bỏ khối <think> mở đầu"
    assert sent[0].full_url == "http://127.0.0.1:11434/v1/chat/completions", "Gọi sai điểm cuối Ollama"
    body = json.loads(sent[0].data)
    assert body["messages"][-1]["content"].endswith(" /no_think"), "Qwen3 cần soft switch /no_think"
    usage = json.loads((out / "llm_usage.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert usage["cost_usd"] == "0.000000000", "Host cục bộ phải ghi chi phí 0"


def test_ollama_local_scope(monkeypatch, tmp_path):
    """Đơn giá 0 và key giữ chỗ chỉ áp cho lượt gọi cục bộ; key OpenRouter không đi tới Ollama."""
    import json
    from io import BytesIO
    from contextlib import contextmanager

    import pytest

    from lib import llm
    from lib.llm_client import PRICES

    sent = []

    @contextmanager
    def fake_transport(request, timeout=None):
        sent.append(request)
        payload = {"choices": [{"message": {"content": "kind: DataContract"}}],
                   "usage": {"prompt_tokens": 11, "completion_tokens": 5}}
        yield BytesIO(json.dumps(payload).encode())

    def broken_transport(request, timeout=None):
        raise OSError("Ollama chưa chạy")

    monkeypatch.setattr(llm, "ROOT", tmp_path)
    monkeypatch.setenv("LLM_MODE", "live")
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-khong-duoc-gui")
    monkeypatch.delenv("LAB_DENY_NETWORK", raising=False)
    before = dict(PRICES)
    messages = [{"role": "user", "content": "Soạn hợp đồng"}]

    monkeypatch.setenv("LLM_MODEL", "qwen3:1.7b")
    llm.draft(messages, tmp_path / "a", transport=fake_transport)
    assert sent[-1].get_header("Authorization") == "Bearer ollama", "Không gửi key OpenRouter tới host cục bộ"
    assert PRICES == before, "Đơn giá 0 chỉ tồn tại trong lượt gọi cục bộ"

    with pytest.raises(ValueError):
        llm.draft(messages, tmp_path / "b", transport=broken_transport)
    assert PRICES == before, "Lượt gọi lỗi cũng phải trả PRICES về như cũ"

    monkeypatch.setenv("LLM_MODEL", "google/gemini-2.5-flash-lite")
    llm.draft(messages, tmp_path / "c", transport=fake_transport)
    usage = json.loads((tmp_path / "c/llm_usage.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert usage["cost_usd"] == "0.000000000", "Model đã có giá vẫn tính 0 khi chạy cục bộ"
    assert PRICES == before, "Giá của model từ xa giữ nguyên"

    monkeypatch.setenv("LLM_MODEL", "qwen3:1.7b")
    monkeypatch.setenv("LLM_BASE_URL", "https://openrouter.ai/api/v1")
    with pytest.raises(ValueError, match="đơn giá"):
        llm.draft(messages, tmp_path / "d", transport=fake_transport)

    # Gateway Day 23 cũng ở loopback nhưng chuyển tiếp tới provider tính phí: giữ giá và trần ngân sách.
    monkeypatch.delenv("LLM_PROVIDER")
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:29230/v1")
    monkeypatch.setenv("LLM_MODEL", "google/gemini-2.5-flash-lite")
    monkeypatch.setenv("LLM_API_KEY", "vk-gateway")
    monkeypatch.setenv("LLM_MAX_USD", "0")
    count = len(sent)
    with pytest.raises(ValueError, match="ngân sách"):
        llm.draft(messages, tmp_path / "e", transport=fake_transport)
    assert len(sent) == count, "Gateway loopback thiếu LLM_PROVIDER=ollama không được coi là miễn phí"
