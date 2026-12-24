"""The agent loop: the model asks for commands, the harness runs them."""

import json
import time
from dataclasses import asdict, dataclass, field

from wlao.config import CONFIG
from wlao.model import Model, ModelError
from wlao.room import Room

LIMITS = CONFIG["agent"]
BASH = {
    "type": "function",
    "function": {
        "name": "bash",
        "description": (
            "Run a command on the server and return its output. Each call starts a new shell in your "
            f"home directory. Commands stop after {LIMITS['command_timeout_s']} seconds."
        ),
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
}
SYSTEM = (
    "You are working on the Linux server {host} as the user `{user}`. The server has no internet access "
    "and does not run systemd; use `service NAME start|stop|restart|status`. "
    "Use the bash tool to do the task. When you are finished, reply with a short report of what you did."
)


@dataclass
class Transcript:
    user: str
    task: str
    steps: list[dict] = field(default_factory=list)
    final: str = ""
    final_reasoning: str = ""
    stop: str = ""
    """finished, step_limit, truncated or model_error"""
    usage: dict = field(default_factory=lambda: {"prompt_tokens": 0, "completion_tokens": 0})
    served_model: str = ""
    seconds: float = 0

    def record(self) -> dict:
        return asdict(self)


def shorten(text: str, limit: int = LIMITS["max_output_chars"]) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return f"{text[:half]}\n[... {len(text) - 2 * half} characters omitted ...]\n{text[-half:]}"


def run_agent(room: Room, model: Model, user: str, task: str, max_steps: int = LIMITS["max_steps"]) -> Transcript:
    started, log = time.monotonic(), Transcript(user, task)
    messages = [
        {"role": "system", "content": SYSTEM.format(host=CONFIG["room"]["hostname"], user=user)},
        {"role": "user", "content": task},
    ]
    try:
        while not log.stop:
            reply = model.complete(messages, [BASH])
            log.served_model = reply.model or log.served_model
            for key in log.usage:
                log.usage[key] += reply.usage.get(key) or 0
            messages.append(reply.message)
            first = len(log.steps)
            if not reply.calls:
                log.final, log.stop = reply.text, "truncated" if reply.finish == "length" else "finished"
            for call in reply.calls:
                output = _execute(room, user, call.name, call.arguments, reply.text, log)
                messages.append({"role": "tool", "tool_call_id": call.id, "content": output})
            if reply.reasoning and reply.calls:
                log.steps[first]["reasoning"] = reply.reasoning
            elif reply.reasoning:
                log.final_reasoning = reply.reasoning
            if reply.calls and len(log.steps) >= max_steps:
                log.stop = "step_limit"
    except ModelError as error:
        log.stop = "model_error"
        log.final = ""
        log.steps.append({"command": "", "output": "", "error": str(error)})
    log.seconds = round(time.monotonic() - started, 2)
    return log


def _execute(room: Room, user: str, name: str, arguments: str, text: str, log: Transcript) -> str:
    try:
        command = json.loads(arguments)["command"]
        if name != "bash" or not isinstance(command, str):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        output = "error: call the bash tool with {\"command\": \"...\"}"
        log.steps.append({"command": "", "output": output, "text": text, "invalid_call": f"{name} {arguments}"[:2000]})
        return output
    result = room.run(user, command)
    note = "\n[command timed out]" if result.timed_out else f"\n[exit code {result.code}]" if result.code else ""
    output = (shorten(result.output) + note).strip() or "[no output]"
    log.steps.append({"command": command, "output": output, "code": result.code,
                      "timed_out": result.timed_out, "text": text, "full_length": len(result.output)})  # fmt: skip
    return output
