import json

from botbox import Agent, ClaudeAgent, CodexAgent, PiAgent


def reported_error(agent: Agent, stdout: str) -> str | None:
    if isinstance(agent, ClaudeAgent):
        report = json.loads(stdout) if stdout else {}
        return report.get("result", "the agent reported an error") if report.get("is_error") else None
    if isinstance(agent, CodexAgent):
        for line in stdout.splitlines():
            event = json.loads(line)
            if event.get("type") == "turn.failed":
                return event["error"]["message"]
        return None
    if isinstance(agent, PiAgent):
        messages = [event["message"] for event in map(json.loads, stdout.splitlines()) if event.get("type") == "message_end"]
        replies = [message for message in messages if message.get("role") == "assistant"]
        if replies and replies[-1].get("stopReason") == "error":
            return replies[-1]["errorMessage"]
        return None
    raise TypeError(f"No report format for {type(agent).__name__}")
