"""The chat adapter against a local stand-in for an OpenAI-compatible server."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from wlao.agents import shorten
from wlao.model import ChatModel, ModelError


@pytest.fixture
def server() -> Iterator[tuple[str, list, list]]:
    replies, seen = [], []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers["Content-Length"]))
            seen.append((self.path, self.headers.get("Authorization"), json.loads(body)))
            status, payload = replies.pop(0)
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())

        def log_message(self, *args: object) -> None:
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}/v1", replies, seen
    httpd.shutdown()


def answer(message: dict, finish: str = "stop") -> tuple[int, dict]:
    return 200, {"model": "served", "choices": [{"message": message, "finish_reason": finish}],
                 "usage": {"prompt_tokens": 3, "completion_tokens": 2}}  # fmt: skip


def test_tool_call_round_trip(server, monkeypatch: pytest.MonkeyPatch) -> None:
    url, replies, seen = server
    monkeypatch.setenv("FAKE_KEY", "k-123")
    call = {"id": "c1", "type": "function", "function": {"name": "bash", "arguments": '{"command": "ls"}'}}
    replies.append(answer({"content": None, "tool_calls": [call]}, "tool_calls"))
    model = ChatModel("m", url, api_key_env="FAKE_KEY", params={"temperature": 0, "seed": 1})
    reply = model.complete([{"role": "user", "content": "hi"}], [{"type": "function"}])
    assert (reply.calls[0].name, reply.calls[0].arguments, reply.model) == ("bash", '{"command": "ls"}', "served")
    assert reply.message == {"role": "assistant", "content": "", "tool_calls": [call]}
    path, authorization, body = seen[0]
    assert (path, authorization, body["seed"]) == ("/v1/chat/completions", "Bearer k-123", 1)
    assert "k-123" not in json.dumps(model.describe())


def test_retries_then_succeeds_and_does_not_retry_bad_requests(server, monkeypatch: pytest.MonkeyPatch) -> None:
    url, replies, seen = server
    monkeypatch.setattr("time.sleep", lambda _: None)
    replies += [(503, {}), answer({"content": "ok"}), (400, {"error": "bad"})]
    model = ChatModel("m", url)
    assert model.complete([], []).text == "ok"
    with pytest.raises(ModelError, match="400"):
        model.complete([], [])
    assert len(seen) == 3


def test_shorten_keeps_both_ends() -> None:
    text = "A" * 9000 + "Z" * 9000
    short = shorten(text, 100)
    assert short.startswith("A" * 50) and short.endswith("Z" * 50) and "17900 characters omitted" in short


def test_reasoning_is_kept_for_the_next_turn(server) -> None:
    url, replies, _ = server
    replies.append(answer({"content": "ok", "reasoning_content": "think"}))
    reply = ChatModel("m", url).complete([], [])
    assert (reply.reasoning, reply.message["reasoning_content"], reply.text) == ("think", "think", "ok")
