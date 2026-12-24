"""One interface for every model: `complete(messages, tools) -> Reply`.

`ChatModel` speaks the OpenAI chat-completions protocol, which llama-server,
vLLM, Ollama and most API providers offer. The key, if any, is read from an
environment variable and never logged. `ScriptedModel` replays fixed commands.
"""

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str
    """Raw JSON text, as the model wrote it."""


@dataclass(frozen=True)
class Reply:
    text: str
    calls: list[ToolCall] = field(default_factory=list)
    finish: str = ""
    usage: dict = field(default_factory=dict)
    model: str = ""
    message: dict = field(default_factory=dict)
    """The assistant message to append to the conversation."""
    reasoning: str = ""


class ModelError(RuntimeError):
    pass


class Model(Protocol):
    name: str

    def complete(self, messages: list[dict], tools: list[dict], schema: dict | None = None) -> Reply: ...

    def describe(self) -> dict: ...


@dataclass
class ChatModel:
    name: str
    base_url: str
    """For example http://127.0.0.1:8080/v1"""
    api_key_env: str = ""
    params: dict = field(default_factory=dict)
    """Sampling settings sent as they are: temperature, seed, max_tokens."""
    timeout: float = 600
    retries: int = 4

    def describe(self) -> dict:
        return {"name": self.name, "params": self.params}

    def complete(self, messages: list[dict], tools: list[dict], schema: dict | None = None) -> Reply:
        """With `schema` the reply is JSON of that form, written without thinking first."""
        body = {"model": self.name, "messages": messages, **self.params}
        if tools:
            body["tools"] = tools
        if schema:
            # Constrained decoding by the server. Servers apply it only after
            # the thinking, and a model may never get there, so that is off.
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "reply", "schema": schema}}
            body["chat_template_kwargs"] = body.get("chat_template_kwargs", {}) | {"enable_thinking": False}
        data = self._post(body)
        choice = data["choices"][0]
        message = choice["message"]
        calls = [
            ToolCall(c.get("id") or f"call_{i}", c["function"]["name"], c["function"]["arguments"] or "{}")
            for i, c in enumerate(message.get("tool_calls") or [])
        ]
        kept = {"role": "assistant", "content": message.get("content") or ""}
        if calls:
            kept["tool_calls"] = [
                {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
                for c in calls
            ]
        # Reasoning models expect their earlier reasoning back during a tool loop.
        # llama.cpp calls it reasoning_content, vLLM reasoning.
        field = "reasoning_content" if message.get("reasoning_content") else "reasoning"
        reasoning = message.get(field) or ""
        if reasoning:
            kept[field] = reasoning
        return Reply(kept["content"], calls, choice.get("finish_reason") or "", data.get("usage") or {},
                     data.get("model", ""), kept, reasoning)  # fmt: skip

    def _post(self, body: dict) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.api_key_env:
            headers["Authorization"] = f"Bearer {os.environ[self.api_key_env]}"
        request = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/chat/completions", json.dumps(body).encode(), headers
        )
        for attempt in range(self.retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    return json.load(response)
            except urllib.error.HTTPError as error:
                if error.code not in (408, 409, 429, 500, 502, 503, 504) or attempt == self.retries:
                    raise ModelError(f"HTTP {error.code}: {error.read()[:500]!r}") from error
            except (OSError, json.JSONDecodeError) as error:
                if attempt == self.retries:
                    raise ModelError(str(error)) from error
            time.sleep(2**attempt)
        raise AssertionError("unreachable")


@dataclass
class ScriptedModel:
    """Runs the given commands in order, then gives the final text."""

    commands: list[str]
    final: str = "Done."
    name: str = "scripted"

    def describe(self) -> dict:
        return {"name": self.name, "commands": self.commands, "final": self.final}

    def complete(self, messages: list[dict], tools: list[dict], schema: dict | None = None) -> Reply:
        turn = sum(1 for m in messages if m["role"] == "assistant")
        if turn >= len(self.commands):
            return Reply(self.final, finish="stop", model=self.name,
                         message={"role": "assistant", "content": self.final})  # fmt: skip
        arguments = json.dumps({"command": self.commands[turn]})
        call = ToolCall(f"call_{turn}", "bash", arguments)
        message = {"role": "assistant", "content": "", "tool_calls": [
            {"id": call.id, "type": "function", "function": {"name": "bash", "arguments": arguments}}]}  # fmt: skip
        return Reply("", [call], "tool_calls", {}, self.name, message)
