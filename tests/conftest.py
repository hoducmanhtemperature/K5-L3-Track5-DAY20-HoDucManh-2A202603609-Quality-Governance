import os
import socket

import pytest


@pytest.fixture(autouse=True)
def offline(request, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("LLM_MODE", "mock")
    monkeypatch.setenv("LAB_DENY_NETWORK", "1")
    if request.node.get_closest_marker("docker") or request.node.get_closest_marker("live"):
        return

    def denied(*args, **kwargs):
        raise OSError("Mạng bị tắt trong kiểm thử offline")

    for name in ("connect", "connect_ex", "sendto"):
        monkeypatch.setattr(socket.socket, name, denied)
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
